from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    ROLE_CHOICES = (
        ("PATIENT", "Patient"),
        ("STAFF", "Clinic Staff"),
        ("ADMIN", "TPA Admin"),
    )
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default="PATIENT")
    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"


class Hospital(models.Model):
    code = models.CharField(max_length=20, unique=True)  # e.g., JPR-SMS, JPR-FOR, JPR-NAR, JPR-MAN
    name = models.CharField(max_length=150)
    zone = models.CharField(max_length=80)  # e.g., Malviya Nagar, Vaishali Nagar, Tonk Road, Sitapura
    total_beds = models.PositiveIntegerField(default=100)

    def __str__(self):
        return f"{self.name} ({self.code})"


class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="patient_profile")
    master_uhid = models.CharField(max_length=30, unique=True)  # Canonical deduplicated UHID
    legacy_ids = models.JSONField(default=list, blank=True)     # Tracks merged duplicate hospital IDs
    full_name = models.CharField(max_length=150)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=15, default="Other")
    phone_normalized = models.CharField(max_length=15, db_index=True)
    insurance_policy_no = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} [{self.master_uhid}]"


class DeduplicationAudit(models.Model):
    master_patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name="merge_logs")
    source_hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    discarded_legacy_id = models.CharField(max_length=50)
    match_reason = models.CharField(max_length=200)
    merged_at = models.DateTimeField(auto_now_add=True)


class Appointment(models.Model):
    STATUS_CHOICES = (
        ("SCHEDULED", "Scheduled"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    )
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name="appointments")
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="appointments")
    doctor_name = models.CharField(max_length=120)
    department = models.CharField(max_length=80)
    scheduled_at = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="SCHEDULED")
    raw_symptoms_text = models.TextField(blank=True)
    normalized_icd10 = models.CharField(max_length=120, blank=True)
    needs_coding_review = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-scheduled_at"]


class EPrescription(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name="prescription")
    prescribed_by = models.CharField(max_length=120)
    diagnosis_raw = models.CharField(max_length=255)
    diagnosis_icd10 = models.CharField(max_length=120)
    medications = models.JSONField(default=list)  # [{"name": "...", "dosage": "...", "days": 5}]
    clinical_notes = models.TextField(blank=True)
    lab_report_file = models.FileField(upload_to="lab_reports/%Y/%m/", null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)


class AdmissionRecord(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name="admissions")
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="admissions")
    ward_type = models.CharField(max_length=50, default="General")
    diagnosis_raw = models.CharField(max_length=255)
    diagnosis_icd10 = models.CharField(max_length=120, blank=True)
    admitted_at = models.DateTimeField()
    discharged_at = models.DateTimeField(null=True, blank=True)  # Null = active stay OR missing discharge anomaly
    missing_discharge_flagged = models.BooleanField(default=False)
    billed_amount_inr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tpa_claim_approved = models.BooleanField(default=False)

    @property
    def length_of_stay_days(self):
        end_time = self.discharged_at or timezone.now()
        delta = (end_time - self.admitted_at).total_seconds() / 86400.0
        return round(max(delta, 0.5), 2)