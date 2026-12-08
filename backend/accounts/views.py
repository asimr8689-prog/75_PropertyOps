from rest_framework import viewsets
from rest_framework.generics import RetrieveAPIView

from .permissions import IsAdministrator
from .models import User
from .serializers import CurrentUserSerializer, UserSerializer


class CurrentUserView(RetrieveAPIView):
    serializer_class = CurrentUserSerializer

    def get_object(self):
        return self.request.user


class UserViewSet(viewsets.ModelViewSet):
    """User administration (administrators only)."""

    serializer_class = UserSerializer
    permission_classes = [IsAdministrator]

    def get_queryset(self):
        queryset = User.objects.all().order_by("username")
        role = self.request.query_params.get("role")
        search = self.request.query_params.get("search")
        if role:
            queryset = queryset.filter(role=role)
        if search:
            queryset = queryset.filter(username__icontains=search)
        return queryset
