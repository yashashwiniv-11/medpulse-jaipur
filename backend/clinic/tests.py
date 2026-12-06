from django.test import TestCase

# Create your tests here.
import pytest
from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from rest_framework.test import APIClient
from clinic.models import User, Hospital, PatientProfile, Appointment, AdmissionRecord
from clinic.management.commands.seed_hospitals import map_diagnosis_to_icd10, normalize_phone


def test_icd10_free_text_normalization():
    icd, review = map_diagnosis_to_icd10("uncontrolled high sugar & fatigue")
    assert icd.startswith("E11.9")
    assert review is False

    unknown_icd, unknown_review = map_diagnosis_to_icd10("vague general giddiness")
    assert unknown_icd.startswith("R69")
    assert unknown_review is True


def test_phone_normalization():
    assert normalize_phone("+91-98290-11223") == "9829011223"
    assert normalize_phone("09829011223") == "9829011223"


@pytest.mark.django_db
def test_jwt_auth_and_refresh_flow():
    client = APIClient()
    res = client.post(
        "/api/auth/register/",
        {
            "username": "neha_jpr",
            "email": "neha@example.com",
            "password": "StrongPassword@123",
            "role": "PATIENT",
            "phone": "9829055511",
            "full_name": "Neha Sharma",
        },
        format="json",
    )
    assert res.status_code == 201
    assert "access" in res.data
    assert "refresh" in res.data

    refresh_res = client.post(
        "/api/auth/refresh/",
        {"refresh": res.data["refresh"]},
        format="json",
    )
    assert refresh_res.status_code == 200
    assert "access" in refresh_res.data


@pytest.mark.django_db
def test_rbac_blocks_patient_from_tpa_analytics():
    patient = User.objects.create_user(username="pat1", password="Password@123", role="PATIENT")
    client = APIClient()
    client.force_authenticate(user=patient)

    res = client.get("/api/analytics/dashboard/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_appointment_crud_search_and_kpis():
    admin = User.objects.create_user(username="tpa_admin", password="Password@123", role="ADMIN")
    hosp = Hospital.objects.create(code="JPR-TEST", name="Jaipur Test Hospital", zone="C-Scheme", total_beds=100)
    pat = PatientProfile.objects.create(
        master_uhid="JPR-UHID-9001",
        full_name="Ramesh Verma",
        phone_normalized="9829000001",
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    # Create appointment with free-text symptom
    create_res = client.post(
        "/api/appointments/",
        {
            "patient": pat.id,
            "hospital": hosp.id,
            "doctor_name": "Dr. A. K. Gupta",
            "department": "Cardiology",
            "scheduled_at": (timezone.now() + timedelta(days=1)).isoformat(),
            "raw_symptoms_text": "acute chest pain",
        },
        format="json",
    )
    assert create_res.status_code == 201
    assert create_res.data["normalized_icd10"].startswith("I20.9")

    # Search filter check
    search_res = client.get("/api/appointments/?search=Ramesh&hospital=JPR-TEST")
    assert search_res.status_code == 200
    assert len(search_res.data) == 1

    # Seed admissions to test ALOS, Bed Occupancy %, and 30-Day Readmission Rate
    now = timezone.now()
    AdmissionRecord.objects.create(
        patient=pat,
        hospital=hosp,
        diagnosis_raw="angina",
        admitted_at=now - timedelta(days=20),
        discharged_at=now - timedelta(days=16),  # 4-day stay
        billed_amount_inr=Decimal("30000.00"),
    )
    AdmissionRecord.objects.create(
        patient=pat,
        hospital=hosp,
        diagnosis_raw="angina relapse",
        admitted_at=now - timedelta(days=6),
        discharged_at=now - timedelta(days=4),  # 2-day stay, readmitted within 10 days!
        billed_amount_inr=Decimal("20000.00"),
    )
    # 1 active inpatient
    AdmissionRecord.objects.create(
        patient=pat,
        hospital=hosp,
        diagnosis_raw="observation",
        admitted_at=now - timedelta(days=1),
        discharged_at=None,
    )

    kpi_res = client.get("/api/analytics/dashboard/")
    assert kpi_res.status_code == 200
    kpis = kpi_res.data["kpis"]
    assert kpis["average_length_of_stay_days"] == 3.0
    assert kpis["bed_occupancy_rate_pct"] == 1.0
    assert kpis["readmission_30d_rate_pct"] == 100.0