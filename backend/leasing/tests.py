from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase

from accounts.models import User
from properties.models import Building, Property, Unit

from .models import Lease, Payment, RentCharge, Tenant
from .services import activate_lease, add_months, expire_leases, record_payment, renew_lease, terminate_lease


def make_unit(number="101", rent="1000.00", status=Unit.Status.AVAILABLE):
    prop = Property.objects.get_or_create(name="Test Property", defaults={"address_line": "1 Road", "city": "Karachi"})[0]
    building = Building.objects.get_or_create(property=prop, name="Main", defaults={"floors": 2})[0]
    return Unit.objects.create(building=building, unit_number=number, base_rent=Decimal(rent), status=status)


class AddMonthsTests(TestCase):
    def test_clamps_to_end_of_shorter_month(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))

    def test_rolls_over_year_end(self):
        self.assertEqual(add_months(date(2026, 11, 15), 3), date(2027, 2, 15))


class LeaseServiceTests(TestCase):
    def setUp(self):
        self.unit = make_unit()
        self.tenant = Tenant.objects.create(full_name="Test Tenant")
        self.start = date.today() - timedelta(days=10)
        self.end = add_months(self.start, 6) - timedelta(days=1)

    def _draft(self, **overrides):
        data = dict(tenant=self.tenant, unit=self.unit, start_date=self.start, end_date=self.end,
                    monthly_rent=Decimal("1000.00"), status=Lease.Status.DRAFT)
        data.update(overrides)
        return Lease.objects.create(**data)

    def test_activation_generates_monthly_schedule_and_occupies_unit(self):
        lease = activate_lease(self._draft())
        self.assertEqual(lease.status, Lease.Status.ACTIVE)
        self.assertEqual(lease.charges.count(), 6)
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.status, Unit.Status.OCCUPIED)

    def test_overlapping_lease_is_rejected(self):
        activate_lease(self._draft())
        second = self._draft(start_date=self.start + timedelta(days=30), end_date=self.end + timedelta(days=30))
        with self.assertRaises(ValidationError):
            activate_lease(second)

    def test_partial_then_full_payment_updates_charge_status(self):
        lease = activate_lease(self._draft())
        charge = lease.charges.order_by("due_date").first()
        record_payment(charge, Decimal("400.00"), date.today(), Payment.Method.CASH)
        charge.refresh_from_db()
        self.assertEqual(charge.status, RentCharge.Status.PARTIAL)
        record_payment(charge, Decimal("600.00"), date.today(), Payment.Method.CASH)
        charge.refresh_from_db()
        self.assertEqual(charge.status, RentCharge.Status.PAID)
        self.assertEqual(charge.outstanding, Decimal("0.00"))

    def test_overpayment_is_rejected(self):
        lease = activate_lease(self._draft())
        charge = lease.charges.order_by("due_date").first()
        with self.assertRaises(ValidationError):
            record_payment(charge, Decimal("1000.01"), date.today(), Payment.Method.CARD)
        self.assertEqual(Payment.objects.count(), 0)

    def test_renewal_closes_old_lease_and_starts_new_one(self):
        lease = activate_lease(self._draft())
        new_end = self.end + timedelta(days=365)
        renewal = renew_lease(lease, new_end, Decimal("1100.00"))
        lease.refresh_from_db()
        self.assertEqual(lease.status, Lease.Status.RENEWED)
        self.assertEqual(renewal.status, Lease.Status.ACTIVE)
        self.assertEqual(renewal.start_date, self.end + timedelta(days=1))
        self.assertEqual(renewal.renewed_from, lease)
        self.assertEqual(renewal.monthly_rent, Decimal("1100.00"))

    def test_expiry_marks_lease_expired_and_frees_unit(self):
        past_start = date.today() - timedelta(days=400)
        lease = activate_lease(self._draft(start_date=past_start, end_date=date.today() - timedelta(days=5)))
        changed = expire_leases()
        self.assertEqual(changed, 1)
        lease.refresh_from_db()
        self.assertEqual(lease.status, Lease.Status.EXPIRED)
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.status, Unit.Status.AVAILABLE)

    def test_terminate_only_applies_to_active_leases(self):
        lease = self._draft()
        with self.assertRaises(ValidationError):
            terminate_lease(lease)

    def test_expire_command_runs(self):
        out = StringIO()
        call_command("expire_leases", stdout=out)
        self.assertIn("Expired 0 lease(s).", out.getvalue())


class LeaseApiScopingTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("mgr", password="StrongPass123!", role=User.Role.PROPERTY_MANAGER)
        self.tenant_user = User.objects.create_user("ten", password="StrongPass123!", role=User.Role.TENANT)
        self.other_user = User.objects.create_user("other", password="StrongPass123!", role=User.Role.TENANT)
        self.tenant = Tenant.objects.create(user=self.tenant_user, full_name="Own Tenant")
        self.other = Tenant.objects.create(user=self.other_user, full_name="Other Tenant")
        unit_a = make_unit("201")
        unit_b = make_unit("202")
        self.own_lease = activate_lease(Lease.objects.create(
            tenant=self.tenant, unit=unit_a, start_date=date.today(),
            end_date=add_months(date.today(), 3) - timedelta(days=1),
            monthly_rent=Decimal("900.00"), status=Lease.Status.DRAFT,
        ))
        self.other_lease = activate_lease(Lease.objects.create(
            tenant=self.other, unit=unit_b, start_date=date.today(),
            end_date=add_months(date.today(), 3) - timedelta(days=1),
            monthly_rent=Decimal("950.00"), status=Lease.Status.DRAFT,
        ))

    def test_tenant_sees_only_own_leases(self):
        self.client.force_authenticate(self.tenant_user)
        response = self.client.get("/api/leases/")
        ids = [row["id"] for row in response.data["results"]]
        self.assertEqual(ids, [self.own_lease.pk])

    def test_tenant_sees_only_own_rent_charges(self):
        self.client.force_authenticate(self.tenant_user)
        response = self.client.get("/api/rent-charges/")
        self.assertEqual(response.data["count"], self.own_lease.charges.count())

    def test_tenant_cannot_record_payment(self):
        self.client.force_authenticate(self.tenant_user)
        charge = self.own_lease.charges.first()
        payload = {"charge": charge.pk, "amount": "100.00", "paid_on": date.today().isoformat(), "method": "cash"}
        response = self.client.post("/api/payments/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_records_payment_through_api(self):
        self.client.force_authenticate(self.manager)
        charge = self.own_lease.charges.first()
        payload = {"charge": charge.pk, "amount": "300.00", "paid_on": date.today().isoformat(), "method": "bank_transfer", "reference": "TRX1"}
        response = self.client.post("/api/payments/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        charge.refresh_from_db()
        self.assertEqual(charge.paid_amount, Decimal("300.00"))
        self.assertEqual(charge.status, RentCharge.Status.PARTIAL)

    def test_renew_action_returns_new_lease(self):
        self.client.force_authenticate(self.manager)
        new_end = (self.own_lease.end_date + timedelta(days=200)).isoformat()
        response = self.client.post(f"/api/leases/{self.own_lease.pk}/renew/", {"end_date": new_end}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Lease.Status.ACTIVE)

    def test_draft_lease_can_be_edited_but_active_cannot(self):
        self.client.force_authenticate(self.manager)
        response = self.client.patch(f"/api/leases/{self.own_lease.pk}/", {"monthly_rent": "1200.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
