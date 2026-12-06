from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    RegisterView,
    current_user_view,
    HospitalViewSet,
    PatientViewSet,
    AppointmentViewSet,
    EPrescriptionViewSet,
    AdmissionViewSet,
    tpa_analytics_dashboard,
)

router = DefaultRouter()
router.register(r"hospitals", HospitalViewSet, basename="hospital")
router.register(r"patients", PatientViewSet, basename="patient")
router.register(r"appointments", AppointmentViewSet, basename="appointment")
router.register(r"prescriptions", EPrescriptionViewSet, basename="prescription")
router.register(r"admissions", AdmissionViewSet, basename="admission")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", TokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", current_user_view, name="auth-me"),
    path("analytics/dashboard/", tpa_analytics_dashboard, name="tpa-analytics"),
    path("", include(router.urls)),
]