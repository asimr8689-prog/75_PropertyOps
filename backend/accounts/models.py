from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Application user with one of three roles: administrator, property manager or tenant."""

    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        PROPERTY_MANAGER = "property_manager", "Property Manager"
        TENANT = "tenant", "Tenant"

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.TENANT)

    @property
    def is_management(self):
        return self.role in (self.Role.ADMINISTRATOR, self.Role.PROPERTY_MANAGER)

    @property
    def is_administrator(self):
        return self.role == self.Role.ADMINISTRATOR

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
