from datetime import date, timedelta
from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from properties.models import Building, Property, Unit


class InspectionTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("mgr", password="StrongPass123!", role=User.Role.PROPERTY_MANAGER)
        self.tenant = User.objects.create_user("ten", password="StrongPass123!", role=User.Role.TENANT)
        prop = Property.objects.create(name="P", address_line="1", city="Karachi")
        self.unit = Unit.objects.create(building=Building.objects.create(property=prop, name="B"), unit_number="5", base_rent=Decimal("700"))

    def test_manager_records_inspection_with_inspector_set(self):
        self.client.force_authenticate(self.manager)
        payload = {
            "unit": self.unit.pk, "inspected_on": date.today().isoformat(),
            "overall_condition": "good", "summary": "Clean and dry", "notes": "",
        }
        response = self.client.post("/api/inspections/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["inspector_name"], "mgr")

    def test_future_inspection_date_is_rejected(self):
        self.client.force_authenticate(self.manager)
        payload = {
            "unit": self.unit.pk, "inspected_on": (date.today() + timedelta(days=3)).isoformat(),
            "overall_condition": "fair", "summary": "Too early",
        }
        response = self.client.post("/api/inspections/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_tenant_has_no_access_to_inspections(self):
        self.client.force_authenticate(self.tenant)
        self.assertEqual(self.client.get("/api/inspections/").status_code, status.HTTP_403_FORBIDDEN)
