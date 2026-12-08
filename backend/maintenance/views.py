from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import ManagementWriteTenantRead
from leasing.models import Lease

from .models import MaintenanceNote, MaintenanceRequest
from .serializers import (
    MaintenanceAssignSerializer,
    MaintenanceNoteSerializer,
    MaintenanceRequestSerializer,
    MaintenanceStatusSerializer,
)
from .services import assign_request, change_status

User = get_user_model()


class MaintenanceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = MaintenanceRequestSerializer
    permission_classes = [ManagementWriteTenantRead]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        queryset = MaintenanceRequest.objects.select_related("unit__building__property", "reported_by", "assigned_to").prefetch_related("notes__author")
        if not user.is_management:
            queryset = queryset.filter(reported_by__user=user)
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("priority"):
            queryset = queryset.filter(priority=params["priority"])
        if params.get("unit"):
            queryset = queryset.filter(unit_id=params["unit"])
        if params.get("search"):
            queryset = queryset.filter(Q(title__icontains=params["search"]) | Q(description__icontains=params["search"]))
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        reporter = None
        if not user.is_management:
            reporter = getattr(user, "tenant_profile", None)
            if reporter is None:
                raise ValidationError({"reported_by": "Your account is not linked to a tenant record."})
        serializer.save(reported_by=reporter)

    def perform_update(self, serializer):
        # Status and assignment have dedicated actions with validated transitions.
        for field, action_name in (("status", "update-status"), ("assigned_to", "assign")):
            if field in self.request.data:
                raise ValidationError({field: f"Use the /{action_name}/ action to change this field."})
        serializer.save()

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        payload = MaintenanceAssignSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        user = User.objects.filter(pk=payload.validated_data["assigned_to"]).first()
        if user is None:
            raise ValidationError({"assigned_to": "User not found."})
        req = assign_request(self.get_object(), user)
        return Response(self.get_serializer(req).data)

    @action(detail=True, methods=["post"], url_path="update-status")
    def update_status(self, request, pk=None):
        payload = MaintenanceStatusSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        req = self.get_object()
        change_status(req, payload.validated_data["status"])
        note = payload.validated_data.get("note", "").strip()
        if note:
            MaintenanceNote.objects.create(request=req, author=request.user, body=note)
        return Response(self.get_serializer(req).data)

    @action(detail=True, methods=["post"])
    def notes(self, request, pk=None):
        req = self.get_object()
        serializer = MaintenanceNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.is_management and not (
            req.reported_by and req.reported_by.user_id == request.user.pk
        ):
            return Response({"detail": "You cannot add notes to this request."}, status=status.HTTP_403_FORBIDDEN)
        serializer.save(request=req, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
