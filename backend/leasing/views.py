from datetime import date, timedelta

from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import ManagementWriteTenantRead

from .models import Lease, Payment, RentCharge, Tenant
from .serializers import (
    LeaseSerializer,
    PaymentSerializer,
    RentChargeSerializer,
    RentRenewSerializer,
    TenantSerializer,
)
from .services import activate_lease, record_payment, renew_lease, terminate_lease


class TenantViewSet(viewsets.ModelViewSet):
    serializer_class = TenantSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        user = self.request.user
        queryset = Tenant.objects.all()
        if not user.is_management:
            queryset = queryset.filter(user=user)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(Q(full_name__icontains=search) | Q(email__icontains=search))
        return queryset


class LeaseViewSet(viewsets.ModelViewSet):
    serializer_class = LeaseSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        user = self.request.user
        queryset = Lease.objects.select_related("tenant", "unit__building__property").all()
        if not user.is_management:
            queryset = queryset.filter(tenant__user=user)
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("expiring") == "1":
            today = date.today()
            queryset = queryset.filter(
                status=Lease.Status.ACTIVE,
                end_date__range=(today, today + timedelta(days=60)),
            )
        if params.get("search"):
            queryset = queryset.filter(tenant__full_name__icontains=params["search"])
        return queryset

    def perform_update(self, serializer):
        if serializer.instance.status != Lease.Status.DRAFT:
            raise ValidationError({"status": "Only draft leases can be edited. Renew an active lease instead."})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status != Lease.Status.DRAFT:
            raise ValidationError({"status": "Only draft leases can be deleted. Terminate active leases instead."})
        instance.delete()

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        lease = activate_lease(self.get_object())
        return Response(self.get_serializer(lease).data)

    @action(detail=True, methods=["post"])
    def renew(self, request, pk=None):
        payload = RentRenewSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        renewal = renew_lease(
            self.get_object(),
            payload.validated_data["end_date"],
            payload.validated_data.get("monthly_rent"),
        )
        return Response(self.get_serializer(renewal).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def terminate(self, request, pk=None):
        lease = terminate_lease(self.get_object())
        return Response(self.get_serializer(lease).data)


class RentChargeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Rent schedule rows. Created automatically when a lease is activated."""

    serializer_class = RentChargeSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        user = self.request.user
        queryset = RentCharge.objects.select_related("lease__tenant", "lease__unit__building__property")
        if not user.is_management:
            queryset = queryset.filter(lease__tenant__user=user)
        params = self.request.query_params
        if params.get("lease"):
            queryset = queryset.filter(lease_id=params["lease"])
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("overdue") == "1":
            queryset = queryset.exclude(status=RentCharge.Status.PAID).filter(due_date__lt=date.today())
        return queryset


class PaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Payments are recorded, never edited or deleted, to keep the ledger intact."""

    serializer_class = PaymentSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        user = self.request.user
        queryset = Payment.objects.select_related("charge__lease__tenant")
        if not user.is_management:
            queryset = queryset.filter(charge__lease__tenant__user=user)
        if self.request.query_params.get("charge"):
            queryset = queryset.filter(charge_id=self.request.query_params["charge"])
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = record_payment(
            charge=serializer.validated_data["charge"],
            amount=serializer.validated_data["amount"],
            paid_on=serializer.validated_data["paid_on"],
            method=serializer.validated_data.get("method", Payment.Method.BANK_TRANSFER),
            reference=serializer.validated_data.get("reference", ""),
            recorded_by=request.user,
        )
        return Response(self.get_serializer(payment).data, status=status.HTTP_201_CREATED)
