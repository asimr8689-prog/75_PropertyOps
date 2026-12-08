"""Business rules for leases, rent schedules and payments.

Views call these functions rather than manipulating status fields directly, so
the same rules apply to the API, the management command and the seed script.
"""
import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import ValidationError

from properties.models import Unit

from .models import Lease, Payment, RentCharge


def add_months(source, months):
    """Return the date `months` after `source`, clamped to the last day of the target month."""
    month_index = source.month - 1 + months
    year = source.year + month_index // 12
    month = month_index % 12 + 1
    day = min(source.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def sync_unit_status(unit):
    """Mark a unit occupied while a lease covers today; otherwise release it (unless under maintenance)."""
    unit = Unit.objects.select_for_update().get(pk=unit.pk)
    today = date.today()
    covered = Lease.objects.filter(
        unit=unit,
        status=Lease.Status.ACTIVE,
        start_date__lte=today,
        end_date__gte=today,
    ).exists()
    if covered:
        unit.status = Unit.Status.OCCUPIED
    elif unit.status == Unit.Status.OCCUPIED:
        unit.status = Unit.Status.AVAILABLE
    unit.save(update_fields=["status"])
    return unit


def generate_rent_schedule(lease):
    """Create one monthly charge per anniversary of the lease start date, within the term."""
    created = []
    index = 0
    due = lease.start_date
    while due <= lease.end_date:
        charge, was_created = RentCharge.objects.get_or_create(
            lease=lease,
            due_date=due,
            defaults={"amount": lease.monthly_rent},
        )
        if was_created:
            created.append(charge)
        index += 1
        due = add_months(lease.start_date, index)
    return created


def _assert_no_overlap(lease):
    overlapping = Lease.objects.filter(
        unit=lease.unit,
        status__in=[Lease.Status.ACTIVE, Lease.Status.DRAFT],
        start_date__lte=lease.end_date,
        end_date__gte=lease.start_date,
    ).exclude(pk=lease.pk)
    if overlapping.exists():
        raise ValidationError({"unit": "This unit already has an active or draft lease for those dates."})


@transaction.atomic
def activate_lease(lease):
    if lease.status not in (Lease.Status.DRAFT,):
        raise ValidationError({"status": f"Only draft leases can be activated (current: {lease.status})."})
    _assert_no_overlap(lease)
    lease.status = Lease.Status.ACTIVE
    lease.save(update_fields=["status"])
    generate_rent_schedule(lease)
    sync_unit_status(lease.unit)
    return lease


@transaction.atomic
def renew_lease(lease, new_end_date, new_monthly_rent=None):
    """Close the current lease and start a new one the day after it ends."""
    if lease.status != Lease.Status.ACTIVE:
        raise ValidationError({"status": "Only active leases can be renewed."})
    new_start = lease.end_date + timedelta(days=1)
    if new_end_date <= new_start:
        raise ValidationError({"end_date": "Renewal end date must be after the new start date."})
    rent = Decimal(new_monthly_rent) if new_monthly_rent is not None else lease.monthly_rent
    if rent <= 0:
        raise ValidationError({"monthly_rent": "Monthly rent must be greater than zero."})

    lease.status = Lease.Status.RENEWED
    lease.save(update_fields=["status"])

    renewal = Lease.objects.create(
        tenant=lease.tenant,
        unit=lease.unit,
        start_date=new_start,
        end_date=new_end_date,
        monthly_rent=rent,
        deposit=lease.deposit,
        status=Lease.Status.DRAFT,
        renewed_from=lease,
    )
    return activate_lease(renewal)


@transaction.atomic
def terminate_lease(lease):
    if lease.status != Lease.Status.ACTIVE:
        raise ValidationError({"status": "Only active leases can be terminated."})
    lease.status = Lease.Status.TERMINATED
    lease.save(update_fields=["status"])
    sync_unit_status(lease.unit)
    return lease


@transaction.atomic
def expire_leases(today=None):
    """Mark active leases whose end date has passed as expired. Returns the number changed."""
    today = today or date.today()
    expired = list(
        Lease.objects.select_for_update().filter(status=Lease.Status.ACTIVE, end_date__lt=today).select_related("unit")
    )
    for lease in expired:
        lease.status = Lease.Status.EXPIRED
        lease.save(update_fields=["status"])
        sync_unit_status(lease.unit)
    return len(expired)


def refresh_charge_status(charge):
    if charge.paid_amount >= charge.amount:
        charge.status = RentCharge.Status.PAID
    elif charge.paid_amount > 0:
        charge.status = RentCharge.Status.PARTIAL
    else:
        charge.status = RentCharge.Status.PENDING
    charge.save(update_fields=["paid_amount", "status"])
    return charge


@transaction.atomic
def record_payment(charge, amount, paid_on, method, reference="", recorded_by=None):
    """Record a manual payment against a rent charge. No payment gateway is involved."""
    charge = RentCharge.objects.select_for_update().get(pk=charge.pk)
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    if charge.status == RentCharge.Status.PAID:
        raise ValidationError({"charge": "This charge is already fully paid."})
    if amount > charge.outstanding:
        raise ValidationError({"amount": f"Payment exceeds the outstanding balance of {charge.outstanding}."})

    payment = Payment.objects.create(
        charge=charge,
        amount=amount,
        paid_on=paid_on,
        method=method,
        reference=reference,
        recorded_by=recorded_by,
    )
    charge.paid_amount = charge.paid_amount + amount
    refresh_charge_status(charge)
    return payment
