from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("manager1", "m@example.com", "StrongPass123!", role=User.Role.PROPERTY_MANAGER)

    def test_obtain_token_with_valid_credentials(self):
        response = self.client.post("/api/auth/token/", {"username": "manager1", "password": "StrongPass123!"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_invalid_password_is_rejected(self):
        response = self.client.post("/api/auth/token/", {"username": "manager1", "password": "wrong"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_endpoint_returns_role(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["role"], User.Role.PROPERTY_MANAGER)

    def test_anonymous_requests_are_rejected(self):
        response = self.client.get("/api/properties/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RoleAccessTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="StrongPass123!", role=User.Role.ADMINISTRATOR)
        self.manager = User.objects.create_user("manager", password="StrongPass123!", role=User.Role.PROPERTY_MANAGER)
        self.tenant = User.objects.create_user("tenant", password="StrongPass123!", role=User.Role.TENANT)

    def test_administrator_can_list_users(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/users/").status_code, status.HTTP_200_OK)

    def test_manager_cannot_manage_users(self):
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.client.get("/api/users/").status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_cannot_create_properties(self):
        self.client.force_authenticate(self.tenant)
        payload = {"name": "Hack", "address_line": "1 Road", "city": "Karachi"}
        response = self.client.post("/api/properties/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_create_properties(self):
        self.client.force_authenticate(self.manager)
        payload = {"name": "Oak Court", "address_line": "1 Road", "city": "Karachi"}
        response = self.client.post("/api/properties/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_can_create_user_with_password(self):
        self.client.force_authenticate(self.admin)
        payload = {"username": "newmgr", "role": "property_manager", "password": "AnotherPass123!"}
        response = self.client.post("/api/users/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.get(username="newmgr").check_password("AnotherPass123!"))
