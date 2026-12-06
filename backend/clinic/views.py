from django.shortcuts import render

# Create your views here.
import logging
from datetime import timedelta
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework import viewsets, generics, status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    User,
    Hospital,
    PatientProfile,
    DeduplicationAudit,
    Appointment,
    EPrescription,
    AdmissionRecord,
)
from .serializers import (
    RegisterSerializer,
    HospitalSerializer,
    PatientProfileSerializer,
    DeduplicationAuditSerializer,
    AppointmentSerializer,
    EPrescriptionSerializer,
    AdmissionRecordSerializer,
)
from .permissions import IsAdminOrStaff, IsTPAAdmin

logger = logging.getLogger("clinic")


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        logger.info(f"New user registered: {user.username} ({user.role})")
        return Response(
            {
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": user.role,
                },
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user_view(request):
    user = request.user
    patient_id = getattr(getattr(user, "patient_profile", None), "id", None)
    return Response(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "patient_profile_id": patient_id,
        }
    )


class HospitalViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Hospital.objects.all().order_by("name")
    serializer_class = HospitalSerializer
    permission_classes = [IsAuthenticated]


class PatientViewSet(viewsets.ModelViewSet):
    serializer_class = PatientProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = PatientProfile.objects.all().order_by("-created_at")
        q = self.request.query_params.get("search", "").strip()
        if q:
            qs = qs.filter(
                Q(full_name__icontains=q)
                | Q(master_uhid__icontains=q)
                | Q(phone_normalized__icontains=q)
                | Q(insurance_policy_no__icontains=q)
            )
        if self.request.user.role == "PATIENT":
            return qs.filter(user=self.request.user)
        return qs


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Appointment.objects.select_related("patient", "hospital").all()
        if self.request.user.role == "PATIENT":
            qs = qs.filter(patient__user=self.request.user)

        search = self.request.query_params.get("search", "").strip()
        hospital_code = self.request.query_params.get("hospital", "").strip()
        status_filter = self.request.query_params.get("status", "").strip()

        if search:
            qs = qs.filter(
                Q(patient__full_name__icontains=search)
                | Q(doctor_name__icontains=search)
                | Q(normalized_icd10__icontains=search)
                | Q(raw_symptoms_text__icontains=search)
            )
        if hospital_code:
            qs = qs.filter(hospital__code=hospital_code)
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    def perform_create(self, serializer):
        appt = serializer.save()
        logger.info(f"Appointment #{appt.id} booked for {appt.patient.master_uhid} at {appt.hospital.code}")


class EPrescriptionViewSet(viewsets.ModelViewSet):
    queryset = EPrescription.objects.select_related("appointment__patient", "appointment__hospital").all().order_by("-issued_at")
    serializer_class = EPrescriptionSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdminOrStaff()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == "PATIENT":
            qs = qs.filter(appointment__patient__user=self.request.user)
        return qs


class AdmissionViewSet(viewsets.ModelViewSet):
    queryset = AdmissionRecord.objects.select_related("patient", "hospital").all().order_by("-admitted_at")
    serializer_class = AdmissionRecordSerializer

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdminOrStaff()]
        return [IsAuthenticated()]


@api_view(["GET"])
@permission_classes([IsAdminOrStaff])
def tpa_analytics_dashboard(request):
    """
    Computes core Jaipur TPA clinical & operational KPIs:
    1. Average Length of Stay (ALOS) excluding flagged missing-discharge anomalies
    2. Bed Occupancy Rate across all 4 network hospitals
    3. 30-Day Readmission Rate
    4. Data Hygiene Audit stats (merged duplicates & uncoded free-text diagnoses)
    """
    admissions = list(AdmissionRecord.objects.select_related("patient", "hospital").all())
    valid_completed_stays = [
        a.length_of_stay_days
        for a in admissions
        if a.discharged_at is not None and not a.missing_discharge_flagged
    ]
    alos_days = round(sum(valid_completed_stays) / len(valid_completed_stays), 2) if valid_completed_stays else 0.0

    total_beds = Hospital.objects.aggregate(total=Sum("total_beds"))["total"] or 1
    active_inpatients = sum(1 for a in admissions if a.discharged_at is None and not a.missing_discharge_flagged)
    bed_occupancy_pct = round((active_inpatients / total_beds) * 100, 2)

    # Calculate 30-day readmissions per patient
    by_patient = {}
    for adm in sorted(admissions, key=lambda x: x.admitted_at):
        by_patient.setdefault(adm.patient_id, []).append(adm)

    discharged_episodes = 0
    readmissions_30d = 0
    for pat_adms in by_patient.values():
        for idx, curr in enumerate(pat_adms):
            if curr.discharged_at and not curr.missing_discharge_flagged:
                discharged_episodes += 1
                if idx + 1 < len(pat_adms):
                    gap_days = (pat_adms[idx + 1].admitted_at - curr.discharged_at).total_seconds() / 86400.0
                    if 0 <= gap_days <= 30:
                        readmissions_30d += 1

    readmission_rate_pct = round((readmissions_30d / discharged_episodes) * 100, 2) if discharged_episodes else 0.0

    # Hospital-level breakdown for Recharts
    hospital_breakdown = []
    for hosp in Hospital.objects.all():
        h_adms = [a for a in admissions if a.hospital_id == hosp.id]
        h_active = sum(1 for a in h_adms if a.discharged_at is None and not a.missing_discharge_flagged)
        h_billed = sum(float(a.billed_amount_inr) for a in h_adms)
        hospital_breakdown.append(
            {
                "code": hosp.code,
                "name": hosp.name,
                "zone": hosp.zone,
                "total_beds": hosp.total_beds,
                "active_inpatients": h_active,
                "occupancy_pct": round((h_active / hosp.total_beds) * 100, 1),
                "total_billed_inr": h_billed,
            }
        )

    merge_logs = DeduplicationAuditSerializer(DeduplicationAudit.objects.all().order_by("-merged_at"), many=True).data

    return Response(
        {
            "kpis": {
                "average_length_of_stay_days": alos_days,
                "bed_occupancy_rate_pct": bed_occupancy_pct,
                "readmission_30d_rate_pct": readmission_rate_pct,
                "active_inpatients": active_inpatients,
                "total_network_beds": total_beds,
                "duplicates_merged_count": len(merge_logs),
                "missing_discharge_anomalies": sum(1 for a in admissions if a.missing_discharge_flagged),
                "pending_icd10_reviews": Appointment.objects.filter(needs_coding_review=True).count(),
            },
            "hospital_breakdown": hospital_breakdown,
            "deduplication_logs": merge_logs,
        }
    )