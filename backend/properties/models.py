from django.conf import settings
from django.db import models


class Property(models.Model):
    name = models.CharField(max_length=150)
    address_line = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_properties",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.name


class Building(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="buildings")
    name = models.CharField(max_length=100)
    floors = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["property__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["property", "name"], name="unique_building_name_per_property"),
        ]

    def __str__(self):
        return f"{self.property.name} – {self.name}"


class Unit(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        OCCUPIED = "occupied", "Occupied"
        MAINTENANCE = "maintenance", "Under maintenance"

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="units")
    unit_number = models.CharField(max_length=20)
    floor = models.PositiveSmallIntegerField(default=1)
    bedrooms = models.PositiveSmallIntegerField(default=1)
    bathrooms = models.DecimalField(max_digits=3, decimal_places=1, default=1)
    square_feet = models.PositiveIntegerField(default=0)
    base_rent = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)

    class Meta:
        ordering = ["building__property__name", "building__name", "unit_number"]
        constraints = [
            models.UniqueConstraint(fields=["building", "unit_number"], name="unique_unit_number_per_building"),
        ]

    @property
    def property(self):
        return self.building.property

    @property
    def label(self):
        return f"{self.building.property.name} · {self.building.name} · {self.unit_number}"

    def __str__(self):
        return self.label
