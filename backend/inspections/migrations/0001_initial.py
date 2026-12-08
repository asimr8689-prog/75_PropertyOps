import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("properties", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Inspection",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("inspected_on", models.DateField()),
                ("overall_condition", models.CharField(choices=[("good", "Good"), ("fair", "Fair"), ("poor", "Poor")], default="good", max_length=10)),
                ("summary", models.CharField(max_length=200)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("unit", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="inspections", to="properties.unit")),
                ("inspector", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="inspections", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-inspected_on", "-id"],
            },
        ),
    ]
