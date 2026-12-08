from datetime import date, timedelta
from decimal import Decimal

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase

from accounts.models import User
from leasing.models import Lease, Tenant
from leasing.services import activate_lease, add_months
from properties.models import Building, Property, Unit

from .models import MaintenanceRequest
from .services import assign_request, change_status

S = MaintenanceRequest.Status


class MaintenanceApiTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("mgr", password="StrongPass123!", role=User.Role.PROPERTY_MANAGER)
        self.tenant_user = User.objects.create_user("ten", password="StrongPass123!", role=User.Role.TENANT)
        self.stranger_user = User.objects.create_user("str", password="StrongPass123!", role=User.Role.TENANT)
        prop = Property.objects.create(name="P", address_line="1", city="Karachi")
        building = Building.objects.create(property=prop, name="B")
        self.unit = Unit.objects.create(building=building, unit_number="1A", base_rent=Decimal("800"))
        self.other_unit = Unit.objects.create(building=building, unit_number="1B", base_rent=Decimal("800"))
        self.tenant = Tenant.objects.create(user=self.tenant_user, full_name="Leaseholder")
        Tenant.objects.create(user=self.stranger_user, full_name="Stranger")
        start = date.today() - timedelta(days=5)
        activate_lease(Lease.objects.create(
            tenant=self.tenant, unit=self.unit, start_date=start,
            end_date=add_months(start, 12) - timedelta(days=1), monthly_rent=Decimal("800"), status=Lease.Status.DRAFT,
        ))

    def test_tenant_can_report_issue_for_leased_unit(self):
        self.client.force_authenticate(self.tenant_user)
        payload = {"unit": self.unit.pk, "title": "Broken lock", "description": "Front door lock sticks.", "priority": "high"}
        response = self.client.post("/api/maintenance/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], S.OPEN)
        self.assertEqual(MaintenanceRequest.objects.get().reported_by, self.tenant)

    def test_tenant_cannot_report_issue_for_other_unit(self):
        self.client.force_authenticate(self.tenant_user)
        payload = {"unit": self.other_unit.pk, "title": "Leak", "description": "Water on the floor."}
        response = self.client.post("/api/maintenance/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_tenant_only_sees_own_requests(self):
        self.client.force_authenticate(self.tenant_user)
        self.client.post("/api/maintenance/", {"unit": self.unit.pk, "title": "Broken lock", "description": "Sticks."}, format="json")
        self.client.force_authenticate(self.stranger_user)
        response = self.client.get("/api/maintenance/")
        self.assertEqual(response.data["count"], 0)

    def test_manager_assigns_and_progresses_request(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.")
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"/api/maintenance/{req.pk}/assign/", {"assigned_to": self.manager.pk}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], S.ASSIGNED)
        response = self.client.post(f"/api/maintenance/{req.pk}/update-status/", {"status": "in_progress", "note": "Technician on site"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], S.IN_PROGRESS)
        self.assertEqual(len(response.data["notes"]), 1)

    def test_invalid_status_jump_is_rejected(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.")
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"/api/maintenance/{req.pk}/update-status/", {"status": "resolved"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_status_cannot_be_patched_directly(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.")
        self.client.force_authenticate(self.manager)
        response = self.client.patch(f"/api/maintenance/{req.pk}/", {"status": "closed"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resolving_sets_resolved_at(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.")
        assign_request(req, self.manager)
        change_status(req, S.IN_PROGRESS)
        change_status(req, S.RESOLVED)
        self.assertIsNotNone(req.resolved_at)

    def test_closed_request_cannot_change(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.", status=S.CLOSED)
        with self.assertRaises(ValidationError):
            change_status(req, S.OPEN)

    def test_tenant_cannot_assign_or_update_status(self):
        req = MaintenanceRequest.objects.create(unit=self.unit, title="Heater", description="No heat.")
        self.client.force_authenticate(self.tenant_user)
        response = self.client.post(f"/api/maintenance/{req.pk}/update-status/", {"status": "in_progress"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
