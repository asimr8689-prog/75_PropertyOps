from django.db.models import Q
from rest_framework import viewsets

from accounts.permissions import ManagementWriteTenantRead

from .models import Building, Property, Unit
from .serializers import BuildingSerializer, PropertySerializer, UnitSerializer


class PropertyViewSet(viewsets.ModelViewSet):
    """Tenants only see properties in which they currently or previously leased a unit."""

    serializer_class = PropertySerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        queryset = Property.objects.select_related("manager").all()
        if not self.request.user.is_management:
            queryset = queryset.filter(buildings__units__leases__tenant__user=self.request.user).distinct()
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(city__icontains=search))
        return queryset


class BuildingViewSet(viewsets.ModelViewSet):
    serializer_class = BuildingSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        queryset = Building.objects.select_related("property").all()
        if not self.request.user.is_management:
            queryset = queryset.filter(units__leases__tenant__user=self.request.user).distinct()
        property_id = self.request.query_params.get("property")
        if property_id:
            queryset = queryset.filter(property_id=property_id)
        return queryset


class UnitViewSet(viewsets.ModelViewSet):
    serializer_class = UnitSerializer
    permission_classes = [ManagementWriteTenantRead]

    def get_queryset(self):
        queryset = Unit.objects.select_related("building__property").all()
        user = self.request.user
        if not user.is_management:
            queryset = queryset.filter(leases__tenant__user=user).distinct()
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("building"):
            queryset = queryset.filter(building_id=params["building"])
        if params.get("property"):
            queryset = queryset.filter(building__property_id=params["property"])
        if params.get("search"):
            queryset = queryset.filter(unit_number__icontains=params["search"])
        return queryset
