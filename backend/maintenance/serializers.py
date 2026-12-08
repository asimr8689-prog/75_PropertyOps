from rest_framework import serializers

from leasing.models import Lease

from .models import MaintenanceNote, MaintenanceRequest


class MaintenanceNoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.get_full_name", read_only=True)

    class Meta:
        model = MaintenanceNote
        fields = ["id", "body", "author", "author_name", "created_at"]
        read_only_fields = ["id", "author", "created_at"]


class MaintenanceRequestSerializer(serializers.ModelSerializer):
    unit_label = serializers.CharField(source="unit.label", read_only=True)
    reported_by_name = serializers.CharField(source="reported_by.full_name", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.username", read_only=True)
    notes = MaintenanceNoteSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = MaintenanceRequest
        fields = [
            "id", "unit", "unit_label", "reported_by", "reported_by_name", "title", "description",
            "priority", "status", "status_display", "assigned_to", "assigned_to_name",
            "created_at", "updated_at", "resolved_at", "notes",
        ]
        read_only_fields = ["id", "reported_by", "status", "assigned_to", "created_at", "updated_at", "resolved_at"]

    def validate_title(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Title must be at least 3 characters.")
        return value.strip()

    def validate_unit(self, value):
        request = self.context.get("request")
        if request and not request.user.is_management:
            allowed = Lease.objects.filter(
                tenant__user=request.user,
                unit=value,
                status=Lease.Status.ACTIVE,
            ).exists()
            if not allowed:
                raise serializers.ValidationError("You can only report issues for a unit you currently lease.")
        return value


class MaintenanceStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=MaintenanceRequest.Status.choices)
    note = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class MaintenanceAssignSerializer(serializers.Serializer):
    assigned_to = serializers.IntegerField()
