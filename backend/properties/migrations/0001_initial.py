import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Property",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150)),
                ("address_line", models.CharField(max_length=255)),
                ("city", models.CharField(max_length=100)),
                ("country", models.CharField(blank=True, default="", max_length=100)),
                ("description", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("manager", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="managed_properties", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["name"],
                "verbose_name_plural": "properties",
            },
        ),
        migrations.CreateModel(
            name="Building",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("floors", models.PositiveSmallIntegerField(default=1)),
                ("property", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="buildings", to="properties.property")),
            ],
            options={
                "ordering": ["property__name", "name"],
                "constraints": [
                    models.UniqueConstraint(fields=("property", "name"), name="unique_building_name_per_property"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Unit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("unit_number", models.CharField(max_length=20)),
                ("floor", models.PositiveSmallIntegerField(default=1)),
                ("bedrooms", models.PositiveSmallIntegerField(default=1)),
                ("bathrooms", models.DecimalField(decimal_places=1, default=1, max_digits=3)),
                ("square_feet", models.PositiveIntegerField(default=0)),
                ("base_rent", models.DecimalField(decimal_places=2, max_digits=10)),
                ("status", models.CharField(choices=[("available", "Available"), ("occupied", "Occupied"), ("maintenance", "Under maintenance")], default="available", max_length=20)),
                ("building", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="units", to="properties.building")),
            ],
            options={
                "ordering": ["building__property__name", "building__name", "unit_number"],
                "constraints": [
                    models.UniqueConstraint(fields=("building", "unit_number"), name="unique_unit_number_per_building"),
                ],
            },
        ),
    ]
