from rest_framework import serializers
from django.utils import timezone
from .models import (
    User,
    Hospital,
    PatientProfile,
    DeduplicationAudit,
    Appointment,
    EPrescription,
    AdmissionRecord,
)
from .management.commands.seed_hospitals import map_diagnosis_to_icd10, normalize_phone


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "role", "phone", "full_name")

    def validate_role(self, value):
        if value not in ("PATIENT", "STAFF", "ADMIN"):
            raise serializers.ValidationError("Invalid role specified.")
        return value

    def create(self, validated_data):
        full_name = validated_data.pop("full_name", validated_data["username"])
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()

        if user.role == "PATIENT":
            count = PatientProfile.objects.count() + 5001
            PatientProfile.objects.create(
                user=user,
                master_uhid=f"JPR-UHID-{count}",
                full_name=full_name,
                phone_normalized=normalize_phone(user.phone),
            )
        return user


class HospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = "__all__"


class PatientProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PatientProfile
        fields = "__all__"


class DeduplicationAuditSerializer(serializers.ModelSerializer):
    master_uhid = serializers.CharField(source="master_patient.master_uhid", read_only=True)
    master_name = serializers.CharField(source="master_patient.full_name", read_only=True)
    hospital_name = serializers.CharField(source="source_hospital.name", read_only=True)

    class Meta:
        model = DeduplicationAudit
        fields = "__all__"


class EPrescriptionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="appointment.patient.full_name", read_only=True)
    hospital_name = serializers.CharField(source="appointment.hospital.name", read_only=True)

    class Meta:
        model = EPrescription
        fields = "__all__"
        read_only_fields = ("diagnosis_icd10", "issued_at")

    def validate_medications(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError("At least one medication entry is required.")
        return value

    def create(self, validated_data):
        icd, _ = map_diagnosis_to_icd10(validated_data.get("diagnosis_raw", ""))
        validated_data["diagnosis_icd10"] = icd
        rx = super().create(validated_data)
        rx.appointment.status = "COMPLETED"
        rx.appointment.normalized_icd10 = icd
        rx.appointment.needs_coding_review = False
        rx.appointment.save()
        return rx


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    master_uhid = serializers.CharField(source="patient.master_uhid", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    prescription = EPrescriptionSerializer(read_only=True)

    class Meta:
        model = Appointment
        fields = "__all__"
        read_only_fields = ("normalized_icd10", "needs_coding_review", "created_at")

    def validate_doctor_name(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Doctor name must be at least 3 characters.")
        return value.strip()

    def create(self, validated_data):
        icd, needs_review = map_diagnosis_to_icd10(validated_data.get("raw_symptoms_text", ""))
        validated_data["normalized_icd10"] = icd
        validated_data["needs_coding_review"] = needs_review
        return super().create(validated_data)


class AdmissionRecordSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    length_of_stay_days = serializers.FloatField(read_only=True)

    class Meta:
        model = AdmissionRecord
        fields = "__all__"
        read_only_fields = ("diagnosis_icd10",)

    def validate(self, attrs):
        admitted = attrs.get("admitted_at") or (self.instance.admitted_at if self.instance else None)
        discharged = attrs.get("discharged_at")
        if admitted and discharged and discharged < admitted:
            raise serializers.ValidationError({"discharged_at": "Discharge time cannot be earlier than admission time."})
        return attrs

    def create(self, validated_data):
        icd, _ = map_diagnosis_to_icd10(validated_data.get("diagnosis_raw", ""))
        validated_data["diagnosis_icd10"] = icd
        return super().create(validated_data)