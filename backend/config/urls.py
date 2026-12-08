from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import CurrentUserView, UserViewSet
from dashboard.views import DashboardView
from inspections.views import InspectionViewSet
from leasing.views import LeaseViewSet, PaymentViewSet, RentChargeViewSet, TenantViewSet
from maintenance.views import MaintenanceRequestViewSet
from properties.views import BuildingViewSet, PropertyViewSet, UnitViewSet

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("properties", PropertyViewSet, basename="property")
router.register("buildings", BuildingViewSet, basename="building")
router.register("units", UnitViewSet, basename="unit")
router.register("tenants", TenantViewSet, basename="tenant")
router.register("leases", LeaseViewSet, basename="lease")
router.register("rent-charges", RentChargeViewSet, basename="rent-charge")
router.register("payments", PaymentViewSet, basename="payment")
router.register("maintenance", MaintenanceRequestViewSet, basename="maintenance")
router.register("inspections", InspectionViewSet, basename="inspection")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/me/", CurrentUserView.as_view(), name="current_user"),
    path("api/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/", include(router.urls)),
]
