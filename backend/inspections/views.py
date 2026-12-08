from rest_framework import viewsets

from accounts.permissions import IsManagement

from .models import Inspection
from .serializers import InspectionSerializer


class InspectionViewSet(viewsets.ModelViewSet):
    """Inspection records are internal to management; tenants have no access."""

    serializer_class = InspectionSerializer
    permission_classes = [IsManagement]

    def get_queryset(self):
        queryset = Inspection.objects.select_related("unit__building__property", "inspector")
        params = self.request.query_params
        if params.get("unit"):
            queryset = queryset.filter(unit_id=params["unit"])
        if params.get("condition"):
            queryset = queryset.filter(overall_condition=params["condition"])
        return queryset

    def perform_create(self, serializer):
        serializer.save(inspector=self.request.user)
