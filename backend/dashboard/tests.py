from datetime import date, timedelta
from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from leasing.models import Lease, Tenant
from leasing.services import activate_lease, add_months
from properties.models import Building, Property, Unit


class DashboardTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("mgr", password="StrongPass123!", role=User.Role.PROPERTY_MANAGER)
        self.tenant_user = User.objects.create_user("ten", password="StrongPass123!", role=User.Role.TENANT)
        prop = Property.objects.create(name="P", address_line="1", city="Karachi")
        building = Building.objects.create(property=prop, name="B")
        self.occupied = Unit.objects.create(building=building, unit_number="1", base_rent=Decimal("500"))
        Unit.objects.create(building=building, unit_number="2", base_rent=Decimal("500"))
        tenant = Tenant.objects.create(user=self.tenant_user, full_name="Dash Tenant")
        start = date.today() - timedelta(days=2)
        activate_lease(Lease.objects.create(
            tenant=tenant, unit=self.occupied, start_date=start,
            end_date=add_months(start, 12) - timedelta(days=1), monthly_rent=Decimal("500"), status=Lease.Status.DRAFT,
        ))

    def test_management_summary_counts_occupancy(self):
        self.client.force_authenticate(self.manager)
        response = self.client.get("/api/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        occupancy = response.data["occupancy"]
        self.assertEqual(occupancy["total_units"], 2)
        self.assertEqual(occupancy["occupied"], 1)
        self.assertEqual(occupancy["occupancy_rate"], 50.0)
        self.assertEqual(response.data["leases"]["by_status"]["active"], 1)
        self.assertIn("overdue_count", response.data["rent"])

    def test_tenant_summary_is_limited_to_own_data(self):
        self.client.force_authenticate(self.tenant_user)
        response = self.client.get("/api/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["role"], "tenant")
        self.assertIsNotNone(response.data["lease"])
        self.assertNotIn("occupancy", response.data)
