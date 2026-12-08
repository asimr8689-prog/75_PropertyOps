from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from properties.models import Unit

from .models import Lease, Payment, RentCharge, Tenant

User = get_user_model()


class TenantSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True, required=False, allow_blank=False)
    password = serializers.CharField(write_only=True, required=False, allow_blank=False)
    has_login = serializers.SerializerMethodField()
    active_unit = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = [
            "id", "full_name", "email", "phone", "emergency_contact", "notes",
            "username", "password", "has_login", "active_unit", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_has_login(self, obj):
        return obj.user_id is not None

    def get_active_unit(self, obj):
        lease = obj.leases.filter(status=Lease.Status.ACTIVE, start_date__lte=date.today(), end_date__gte=date.today()).select_related("unit__building__property").first()
        return lease.unit.label if lease else None

    def validate(self, attrs):
        if attrs.get("password") and not attrs.get("username"):
            raise serializers.ValidationError({"username": "A username is required when creating a login."})
        if attrs.get("password"):
            validate_password(attrs["password"])
        if attrs.get("username") and User.objects.filter(username=attrs["username"]).exists():
            raise serializers.ValidationError({"username": "This username is already taken."})
        return attrs

    def create(self, validated_data):
        username = validated_data.pop("username", None)
        password = validated_data.pop("password", None)
        user = None
        if username and password:
            user = User.objects.create_user(
                username=username,
                password=password,
                email=validated_data.get("email", ""),
                role=User.Role.TENANT,
            )
        return Tenant.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("username", None)
        validated_data.pop("password", None)
        return super().update(instance, validated_data)


class LeaseSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source="tenant.full_name", read_only=True)
    unit_label = serializers.CharField(source="unit.label", read_only=True)
    unit_status = serializers.CharField(source="unit.status", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    days_remaining = serializers.SerializerMethodField()

    class Meta:
        model = Lease
        fields = [
            "id", "tenant", "tenant_name", "unit", "unit_label", "unit_status",
            "start_date", "end_date", "monthly_rent", "deposit", "status", "status_display",
            "renewed_from", "days_remaining", "created_at",
        ]
        read_only_fields = ["id", "status", "renewed_from", "created_at"]

    def get_days_remaining(self, obj):
        if obj.status != Lease.Status.ACTIVE:
            return None
        return max((obj.end_date - date.today()).days, 0)

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": "End date must be after the start date."})
        rent = attrs.get("monthly_rent", getattr(self.instance, "monthly_rent", None))
        if rent is not None and rent <= 0:
            raise serializers.ValidationError({"monthly_rent": "Monthly rent must be greater than zero."})
        unit = attrs.get("unit", getattr(self.instance, "unit", None))
        if unit and unit.status == Unit.Status.MAINTENANCE:
            raise serializers.ValidationError({"unit": "A unit under maintenance cannot be leased."})
        return attrs


class RentRenewSerializer(serializers.Serializer):
    end_date = serializers.DateField()
    monthly_rent = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, min_value=0.01)


class RentChargeSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source="lease.tenant.full_name", read_only=True)
    unit_label = serializers.CharField(source="lease.unit.label", read_only=True)
    outstanding = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    effective_status = serializers.CharField(read_only=True)

    class Meta:
        model = RentCharge
        fields = [
            "id", "lease", "tenant_name", "unit_label", "due_date", "amount", "paid_amount",
            "outstanding", "status", "effective_status",
        ]
        read_only_fields = fields


class PaymentSerializer(serializers.ModelSerializer):
    charge_due_date = serializers.DateField(source="charge.due_date", read_only=True)
    tenant_name = serializers.CharField(source="charge.lease.tenant.full_name", read_only=True)
    method_display = serializers.CharField(source="get_method_display", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id", "charge", "charge_due_date", "tenant_name", "amount", "paid_on",
            "method", "method_display", "reference", "recorded_by", "created_at",
        ]
        read_only_fields = ["id", "recorded_by", "created_at"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be greater than zero.")
        return value

    def validate(self, attrs):
        charge = attrs.get("charge")
        if charge is not None:
            if charge.status == RentCharge.Status.PAID:
                raise serializers.ValidationError({"charge": "This charge is already fully paid."})
            if attrs.get("amount") and attrs["amount"] > charge.outstanding:
                raise serializers.ValidationError({"amount": f"Payment exceeds the outstanding balance of {charge.outstanding}."})
        return attrs
