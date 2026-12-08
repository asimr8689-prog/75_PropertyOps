from django.conf import settings
from django.db import models

from properties.models import Unit


class Inspection(models.Model):
    class Condition(models.TextChoices):
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"
        POOR = "poor", "Poor"

    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="inspections")
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inspections",
    )
    inspected_on = models.DateField()
    overall_condition = models.CharField(max_length=10, choices=Condition.choices, default=Condition.GOOD)
    summary = models.CharField(max_length=200)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-inspected_on", "-id"]

    def __str__(self):
        return f"Inspection of {self.unit} on {self.inspected_on}"
