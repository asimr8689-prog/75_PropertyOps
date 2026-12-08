from datetime import date

from rest_framework import serializers

from .models import Inspection


class InspectionSerializer(serializers.ModelSerializer):
    unit_label = serializers.CharField(source="unit.label", read_only=True)
    inspector_name = serializers.CharField(source="inspector.username", read_only=True)
    condition_display = serializers.CharField(source="get_overall_condition_display", read_only=True)

    class Meta:
        model = Inspection
        fields = [
            "id", "unit", "unit_label", "inspector", "inspector_name", "inspected_on",
            "overall_condition", "condition_display", "summary", "notes", "created_at",
        ]
        read_only_fields = ["id", "inspector", "created_at"]

    def validate_inspected_on(self, value):
        if value > date.today():
            raise serializers.ValidationError("Inspection date cannot be in the future.")
        return value

    def validate_summary(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Summary must be at least 3 characters.")
        return value.strip()
