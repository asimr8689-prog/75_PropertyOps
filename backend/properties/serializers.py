from rest_framework import serializers

from .models import Building, Property, Unit


class PropertySerializer(serializers.ModelSerializer):
    manager_name = serializers.CharField(source="manager.get_full_name", read_only=True)
    building_count = serializers.IntegerField(source="buildings.count", read_only=True)
    unit_count = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = [
            "id", "name", "address_line", "city", "country", "description",
            "manager", "manager_name", "building_count", "unit_count", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_unit_count(self, obj):
        return Unit.objects.filter(building__property=obj).count()


class BuildingSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(source="property.name", read_only=True)

    class Meta:
        model = Building
        fields = ["id", "property", "property_name", "name", "floors"]
        read_only_fields = ["id"]

    def validate_floors(self, value):
        if value < 1:
            raise serializers.ValidationError("A building must have at least one floor.")
        return value


class UnitSerializer(serializers.ModelSerializer):
    property_id = serializers.IntegerField(source="building.property_id", read_only=True)
    property_name = serializers.CharField(source="building.property.name", read_only=True)
    building_name = serializers.CharField(source="building.name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Unit
        fields = [
            "id", "building", "building_name", "property_id", "property_name", "unit_number",
            "floor", "bedrooms", "bathrooms", "square_feet", "base_rent", "status", "status_display",
        ]
        read_only_fields = ["id"]

    def validate_base_rent(self, value):
        if value <= 0:
            raise serializers.ValidationError("Base rent must be greater than zero.")
        return value

    def validate_status(self, value):
        # Occupancy is driven by lease activation/expiry; managers may only set
        # available or maintenance manually.
        if value == Unit.Status.OCCUPIED:
            raise serializers.ValidationError("Occupied status is set automatically by active leases.")
        return value

    def validate(self, attrs):
        instance = self.instance
        if instance and instance.status == Unit.Status.OCCUPIED and attrs.get("status") == Unit.Status.AVAILABLE:
            raise serializers.ValidationError({"status": "Terminate or expire the active lease before freeing this unit."})
        return attrs
