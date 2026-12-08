from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from leasing.models import Lease, RentCharge, Tenant
from maintenance.models import MaintenanceRequest
from properties.models import Unit


class DashboardView(APIView):
    """Management sees portfolio-wide statistics; tenants see their own lease and balance."""

    def get(self, request):
        if request.user.is_management:
            return Response(self._management_summary())
        return Response(self._tenant_summary(request.user))

    def _management_summary(self):
        today = date.today()
        units = Unit.objects.aggregate(
            total=Count("id"),
            occupied=Count("id", filter=Q(status=Unit.Status.OCCUPIED)),
            available=Count("id", filter=Q(status=Unit.Status.AVAILABLE)),
            maintenance=Count("id", filter=Q(status=Unit.Status.MAINTENANCE)),
        )
        total = units["total"] or 0
        occupancy_rate = round(units["occupied"] * 100 / total, 1) if total else 0.0

        lease_counts = {row["status"]: row["count"] for row in Lease.objects.values("status").annotate(count=Count("id"))}
        leases = {choice: lease_counts.get(choice, 0) for choice, _ in Lease.Status.choices}
        expiring = Lease.objects.filter(
            status=Lease.Status.ACTIVE,
            end_date__range=(today, today + timedelta(days=60)),
        ).count()

        charges = RentCharge.objects.aggregate(
            billed=Sum("amount"),
            collected=Sum("paid_amount"),
        )
        billed = charges["billed"] or Decimal("0.00")
        collected = charges["collected"] or Decimal("0.00")
        overdue_qs = RentCharge.objects.exclude(status=RentCharge.Status.PAID).filter(due_date__lt=today)
        overdue = overdue_qs.aggregate(count=Count("id"), amount=Sum("amount"), paid=Sum("paid_amount"))
        overdue_amount = (overdue["amount"] or Decimal("0.00")) - (overdue["paid"] or Decimal("0.00"))

        maintenance_rows = {row["status"]: row["count"] for row in MaintenanceRequest.objects.values("status").annotate(count=Count("id"))}
        maintenance = {choice: maintenance_rows.get(choice, 0) for choice, _ in MaintenanceRequest.Status.choices}
        open_urgent = MaintenanceRequest.objects.filter(
            priority=MaintenanceRequest.Priority.URGENT,
        ).exclude(status__in=[MaintenanceRequest.Status.RESOLVED, MaintenanceRequest.Status.CLOSED]).count()

        return {
            "as_of": today.isoformat(),
            "occupancy": {
                "total_units": total,
                "occupied": units["occupied"] or 0,
                "available": units["available"] or 0,
                "maintenance": units["maintenance"] or 0,
                "occupancy_rate": occupancy_rate,
            },
            "leases": {
                "by_status": leases,
                "expiring_within_60_days": expiring,
            },
            "rent": {
                "total_billed": str(billed),
                "total_collected": str(collected),
                "outstanding": str(billed - collected),
                "overdue_count": overdue["count"] or 0,
                "overdue_amount": str(overdue_amount),
            },
            "maintenance": {
                "by_status": maintenance,
                "open_urgent": open_urgent,
            },
            "tenants": Tenant.objects.count(),
        }

    def _tenant_summary(self, user):
        today = date.today()
        tenant = getattr(user, "tenant_profile", None)
        if tenant is None:
            return {"role": "tenant", "lease": None, "balance": "0.00", "open_requests": 0}
        lease = (
            Lease.objects.filter(tenant=tenant, status=Lease.Status.ACTIVE)
            .select_related("unit__building__property")
            .order_by("-start_date")
            .first()
        )
        balance = RentCharge.objects.filter(lease__tenant=tenant).exclude(status=RentCharge.Status.PAID).aggregate(
            billed=Sum("amount"), paid=Sum("paid_amount")
        )
        outstanding = (balance["billed"] or Decimal("0.00")) - (balance["paid"] or Decimal("0.00"))
        open_requests = MaintenanceRequest.objects.filter(reported_by=tenant).exclude(
            status__in=[MaintenanceRequest.Status.RESOLVED, MaintenanceRequest.Status.CLOSED]
        ).count()
        overdue_count = RentCharge.objects.filter(lease__tenant=tenant, due_date__lt=today).exclude(
            status=RentCharge.Status.PAID
        ).count()
        return {
            "role": "tenant",
            "lease": None
            if lease is None
            else {
                "unit": lease.unit.label,
                "end_date": lease.end_date.isoformat(),
                "monthly_rent": str(lease.monthly_rent),
            },
            "balance": str(outstanding),
            "overdue_count": overdue_count,
            "open_requests": open_requests,
        }
