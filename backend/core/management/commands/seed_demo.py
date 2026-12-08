from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from inspections.models import Inspection
from leasing.models import Lease, RentCharge, Tenant
from leasing.services import activate_lease, add_months, record_payment
from maintenance.models import MaintenanceNote, MaintenanceRequest
from maintenance.services import assign_request, change_status
from properties.models import Building, Property, Unit

DEMO_PASSWORD = "DemoPass123!"


class Command(BaseCommand):
    help = "Create demo users, properties, leases, payments, maintenance and inspections. Safe to re-run."

    def handle(self, *args, **options):
        if User.objects.filter(username="admin").exists():
            self.stdout.write("Demo data already present; skipping. Delete the database to reseed.")
            return
        with transaction.atomic():
            self._seed()
        self.stdout.write(self.style.SUCCESS("Demo data created. Logins use password: " + DEMO_PASSWORD))

    def _seed(self):
        admin = User.objects.create_user("admin", "admin@propertyops.local", DEMO_PASSWORD, role=User.Role.ADMINISTRATOR, is_staff=True, is_superuser=True)
        manager = User.objects.create_user("manager", "manager@propertyops.local", DEMO_PASSWORD, role=User.Role.PROPERTY_MANAGER, first_name="Sara", last_name="Khan")
        maintenance_tech = User.objects.create_user("technician", "tech@propertyops.local", DEMO_PASSWORD, role=User.Role.PROPERTY_MANAGER, first_name="Omar", last_name="Ali")

        harbor = Property.objects.create(
            name="Harbor View Residences", address_line="12 Marina Road", city="Karachi", country="Pakistan",
            description="Mid-rise residential block with sea-facing units.", manager=manager,
        )
        garden = Property.objects.create(
            name="Garden Court", address_line="48 Park Lane", city="Lahore", country="Pakistan",
            description="Low-rise apartments with shared gardens.", manager=manager,
        )
        tower_a = Building.objects.create(property=harbor, name="Tower A", floors=6)
        tower_b = Building.objects.create(property=harbor, name="Tower B", floors=4)
        block_1 = Building.objects.create(property=garden, name="Block 1", floors=3)

        units = {}
        specs = [
            (tower_a, "A-101", 1, 2, Decimal("1.0"), 850, Decimal("95000")),
            (tower_a, "A-102", 1, 1, Decimal("1.0"), 620, Decimal("72000")),
            (tower_a, "A-201", 2, 3, Decimal("2.0"), 1200, Decimal("140000")),
            (tower_b, "B-101", 1, 2, Decimal("2.0"), 940, Decimal("105000")),
            (tower_b, "B-301", 3, 1, Decimal("1.0"), 580, Decimal("68000")),
            (block_1, "G-01", 1, 2, Decimal("1.5"), 900, Decimal("55000")),
            (block_1, "G-02", 1, 3, Decimal("2.0"), 1100, Decimal("65000")),
        ]
        for building, number, floor, beds, baths, sqft, rent in specs:
            units[number] = Unit.objects.create(
                building=building, unit_number=number, floor=floor, bedrooms=beds,
                bathrooms=baths, square_feet=sqft, base_rent=rent,
            )
        units["B-301"].status = Unit.Status.MAINTENANCE
        units["B-301"].save(update_fields=["status"])

        today = date.today()
        tenants_data = [
            ("Ayesha Rahman", "ayesha", "ayesha@example.com", "A-101", today - timedelta(days=120), 12, Decimal("95000")),
            ("Bilal Hussain", "bilal", "bilal@example.com", "A-201", today - timedelta(days=60), 12, Decimal("140000")),
            ("Hina Malik", "hina", "hina@example.com", "G-01", today - timedelta(days=400), 12, Decimal("55000")),
        ]
        for full_name, username, email, unit_number, start, term_months, rent in tenants_data:
            tenant_user = User.objects.create_user(username, email, DEMO_PASSWORD, role=User.Role.TENANT, first_name=full_name.split()[0], last_name=full_name.split()[-1])
            tenant = Tenant.objects.create(user=tenant_user, full_name=full_name, email=email, phone="+92 300 0000000", emergency_contact="Family contact on file")
            end = add_months(start, term_months) - timedelta(days=1)
            lease = Lease.objects.create(
                tenant=tenant, unit=units[unit_number], start_date=start, end_date=end,
                monthly_rent=rent, deposit=rent * 2, status=Lease.Status.DRAFT,
            )
            activate_lease(lease)
            # Pay the first few months for the first tenant, leave the second partially paid.
            charges = list(lease.charges.order_by("due_date"))
            for index, charge in enumerate(charges):
                if full_name.startswith("Ayesha") and index < 3:
                    record_payment(charge, charge.amount, charge.due_date + timedelta(days=2), "bank_transfer", reference=f"TRX-{charge.pk:05d}", recorded_by=manager)
                elif full_name.startswith("Bilal") and index == 0:
                    record_payment(charge, charge.amount / 2, charge.due_date + timedelta(days=5), "cash", reference="CASH-001", recorded_by=manager)
                elif full_name.startswith("Hina") and index < 6:
                    record_payment(charge, charge.amount, charge.due_date, "check", reference=f"CHK-{charge.pk:05d}", recorded_by=manager)

        # Lease that has already ended, to demonstrate the expired state.
        old_tenant = Tenant.objects.create(full_name="Zeeshan Ali", email="zeeshan@example.com")
        expired = Lease.objects.create(
            tenant=old_tenant, unit=units["G-02"], start_date=today - timedelta(days=500),
            end_date=today - timedelta(days=130), monthly_rent=Decimal("65000"), status=Lease.Status.DRAFT,
        )
        activate_lease(expired)
        Lease.objects.filter(pk=expired.pk).update(status=Lease.Status.EXPIRED)
        units["G-02"].status = Unit.Status.AVAILABLE
        units["G-02"].save(update_fields=["status"])

        request_one = MaintenanceRequest.objects.create(
            unit=units["A-101"], reported_by=Tenant.objects.get(full_name="Ayesha Rahman"),
            title="Kitchen tap is leaking", description="Constant drip from the mixer tap under the sink.",
            priority=MaintenanceRequest.Priority.MEDIUM,
        )
        assign_request(request_one, maintenance_tech)
        change_status(request_one, MaintenanceRequest.Status.IN_PROGRESS)
        MaintenanceNote.objects.create(request=request_one, author=maintenance_tech, body="Cartridge ordered, visit scheduled Thursday.")

        request_two = MaintenanceRequest.objects.create(
            unit=units["A-201"], reported_by=Tenant.objects.get(full_name="Bilal Hussain"),
            title="Air conditioner not cooling", description="Unit blows warm air since last night.",
            priority=MaintenanceRequest.Priority.URGENT,
        )
        assign_request(request_two, manager)

        Inspection.objects.create(
            unit=units["A-101"], inspector=manager, inspected_on=today - timedelta(days=30),
            overall_condition=Inspection.Condition.GOOD, summary="Move-in condition confirmed",
            notes="Walls and floors in good order. Smoke detector tested.",
        )
        Inspection.objects.create(
            unit=units["G-01"], inspector=manager, inspected_on=today - timedelta(days=14),
            overall_condition=Inspection.Condition.FAIR, summary="Minor wear on balcony railing",
            notes="Paint peeling on railing. Schedule repainting at next maintenance window.",
        )
        self.stdout.write(f"Seeded {User.objects.count()} users, {Unit.objects.count()} units, {RentCharge.objects.count()} rent charges.")
