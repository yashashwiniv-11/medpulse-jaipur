import re
from datetime import datetime, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from clinic.models import (
    User,
    Hospital,
    PatientProfile,
    DeduplicationAudit,
    Appointment,
    EPrescription,
    AdmissionRecord,
)

# ICD-10 Free-Text Normalization Dictionary
ICD10_RULES = [
    (r"sugar|dm2|diabet|hyperglyc", "E11.9 - Type 2 diabetes mellitus without complications"),
    (r"bp|hypertens|high blood pressure|htn", "I10 - Essential (primary) hypertension"),
    (r"chest pain|angina|mi\b|cardiac", "I20.9 - Angina pectoris, unspecified"),
    (r"dengue|viral fever|pyrexia|high fever", "A90 - Dengue fever [classical dengue]"),
    (r"\bfever\b|\bcold\b|cough|uri\b|sore throat", "J06.9 - Acute upper respiratory infection, unspecified"),
    (r"wheez|asthma|sob|breathless", "J45.909 - Unspecified asthma, uncomplicated"),
    (r"fracture|ortho|knee pain|joint", "M25.569 - Pain in unspecified knee"),
]


def normalize_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    return digits[-10:] if len(digits) >= 10 else digits


def map_diagnosis_to_icd10(free_text: str):
    cleaned = (free_text or "").strip().lower()
    for pattern, icd_label in ICD10_RULES:
        if re.search(pattern, cleaned):
            return icd_label, False
    return "R69 - Illness, unspecified (Needs Coding Review)", True


class Command(BaseCommand):
    help = "Seeds 4 Jaipur TPA hospitals with messy OPD, admission, lab, and billing records."

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Resetting existing clinic seed data..."))
        DeduplicationAudit.objects.all().delete()
        EPrescription.objects.all().delete()
        AdmissionRecord.objects.all().delete()
        Appointment.objects.all().delete()
        PatientProfile.objects.all().delete()
        Hospital.objects.all().delete()

        # 1. Seed 4 Jaipur Network Hospitals
        hospitals_data = [
            {"code": "JPR-SMS", "name": "Sawai Man Singh Polyclinic", "zone": "Tonk Road", "total_beds": 120},
            {"code": "JPR-FOR", "name": "Fortis Escorts Jaipur", "zone": "Malviya Nagar", "total_beds": 95},
            {"code": "JPR-NAR", "name": "Narayana Multispeciality", "zone": "Pratap Nagar", "total_beds": 80},
            {"code": "JPR-MAN", "name": "Manipal Hospital Jaipur", "zone": "Vidhyadhar Nagar", "total_beds": 105},
        ]
        hospitals = {h["code"]: Hospital.objects.create(**h) for h in hospitals_data}

        # 2. Create Demo Accounts (TPA Admin, Clinic Staff, Patient)
        admin_user, _ = User.objects.get_or_create(
            username="admin_jaipur",
            defaults={"email": "admin@medpulsejaipur.in", "role": "ADMIN", "is_staff": True, "is_superuser": True},
        )
        admin_user.set_password("Admin@1234")
        admin_user.save()

        staff_user, _ = User.objects.get_or_create(
            username="dr_sharma",
            defaults={"email": "sharma@medpulsejaipur.in", "role": "STAFF", "first_name": "Rohan", "last_name": "Sharma"},
        )
        staff_user.set_password("Staff@1234")
        staff_user.save()

        patient_user, _ = User.objects.get_or_create(
            username="aarav_mehta",
            defaults={"email": "aarav@example.com", "role": "PATIENT", "first_name": "Aarav", "last_name": "Mehta"},
        )
        patient_user.set_password("Patient@1234")
        patient_user.save()

        # 3. Raw Messy Patient Feed Across 4 Hospitals (Includes Duplicate Registrations!)
        raw_patients = [
            {"hospital": "JPR-SMS", "legacy_id": "SMS-1001", "name": "Aarav Mehta", "dob": "1988-04-12", "gender": "Male", "phone": "+91-98290-11223", "policy": "TPA-RJ-8801", "user": patient_user},
            # Duplicate of Aarav Mehta registered at Fortis with different ID & formatting
            {"hospital": "JPR-FOR", "legacy_id": "FOR-8842", "name": "Aarav K. Mehta", "dob": "1988-04-12", "gender": "Male", "phone": "09829011223", "policy": "TPA-RJ-8801", "user": None},
            {"hospital": "JPR-NAR", "legacy_id": "NAR-309", "name": "Priya Rathore", "dob": "1994-09-23", "gender": "Female", "phone": "98291 44556", "policy": "TPA-RJ-8802", "user": None},
            # Duplicate of Priya Rathore at Manipal
            {"hospital": "JPR-MAN", "legacy_id": "MAN-551", "name": "Priya Rathore", "dob": "1994-09-23", "gender": "Female", "phone": "+919829144556", "policy": "TPA-RJ-8802", "user": None},
            {"hospital": "JPR-FOR", "legacy_id": "FOR-9011", "name": "Devendra Singh", "dob": "1975-11-02", "gender": "Male", "phone": "94140-77889", "policy": "TPA-RJ-8803", "user": None},
            {"hospital": "JPR-SMS", "legacy_id": "SMS-1044", "name": "Kavita Joshi", "dob": "1982-06-19", "gender": "Female", "phone": "98280-99001", "policy": "TPA-RJ-8804", "user": None},
            {"hospital": "JPR-MAN", "legacy_id": "MAN-612", "name": "Mohit Agarwal", "dob": "1991-01-30", "gender": "Male", "phone": "97845-33221", "policy": "TPA-RJ-8805", "user": None},
        ]

        canonical_patients = {}
        uhid_counter = 5001

        for rec in raw_patients:
            norm_phone = normalize_phone(rec["phone"])
            dob_obj = datetime.strptime(rec["dob"], "%Y-%m-%d").date()
            dedup_key = (norm_phone, dob_obj)

            if dedup_key in canonical_patients:
                master = canonical_patients[dedup_key]
                if rec["legacy_id"] not in master.legacy_ids:
                    master.legacy_ids.append(rec["legacy_id"])
                    master.save()
                DeduplicationAudit.objects.create(
                    master_patient=master,
                    source_hospital=hospitals[rec["hospital"]],
                    discarded_legacy_id=rec["legacy_id"],
                    match_reason=f"Matched normalized phone ({norm_phone}) + DOB ({dob_obj})",
                )
            else:
                master = PatientProfile.objects.create(
                    user=rec["user"],
                    master_uhid=f"JPR-UHID-{uhid_counter}",
                    legacy_ids=[rec["legacy_id"]],
                    full_name=rec["name"],
                    dob=dob_obj,
                    gender=rec["gender"],
                    phone_normalized=norm_phone,
                    insurance_policy_no=rec["policy"],
                )
                canonical_patients[dedup_key] = master
                uhid_counter += 1

        patients_list = list(canonical_patients.values())
        now = timezone.now()

        # 4. Seed Messy OPD Visits & E-Prescriptions (Free-text diagnoses -> ICD-10)
        opd_cases = [
            (patients_list[0], "JPR-SMS", "Dr. Rohan Sharma", "Endocrinology", -5, "COMPLETED", "uncontrolled high sugar & fatigue since 2 weeks", [{"name": "Metformin 500mg", "dosage": "1-0-1", "days": 30}]),
            (patients_list[1], "JPR-NAR", "Dr. Meera Nair", "General Medicine", -3, "COMPLETED", "high fever 103F with body ache (suspected dengue)", [{"name": "Paracetamol 650mg", "dosage": "SOS", "days": 5}]),
            (patients_list[2], "JPR-FOR", "Dr. Vikram Sethi", "Cardiology", -1, "COMPLETED", "exertional chest pain radiating to left arm", [{"name": "Aspirin 75mg", "dosage": "0-1-0", "days": 15}]),
            (patients_list[3], "JPR-SMS", "Dr. Anjali Verma", "Pulmonology", 1, "SCHEDULED", "nighttime wheezing and mild sob", []),
            (patients_list[4], "JPR-MAN", "Dr. K. K. Pareek", "Internal Medicine", 2, "SCHEDULED", "general weakness & vague giddiness", []),  # Triggers unmapped ICD-10 review flag!
        ]

        for pat, h_code, doc, dept, day_offset, status_val, raw_sym, meds in opd_cases:
            icd_code, needs_review = map_diagnosis_to_icd10(raw_sym)
            appt = Appointment.objects.create(
                patient=pat,
                hospital=hospitals[h_code],
                doctor_name=doc,
                department=dept,
                scheduled_at=now + timedelta(days=day_offset),
                status=status_val,
                raw_symptoms_text=raw_sym,
                normalized_icd10=icd_code,
                needs_coding_review=needs_review,
            )
            if status_val == "COMPLETED" and meds:
                EPrescription.objects.create(
                    appointment=appt,
                    prescribed_by=doc,
                    diagnosis_raw=raw_sym,
                    diagnosis_icd10=icd_code,
                    medications=meds,
                    clinical_notes=f"Auto-coded from free-text '{raw_sym}'. Follow-up advised in 14 days.",
                )

        # 5. Seed Inpatient Admissions (Includes Missing Discharge Dates & 30-Day Readmissions!)
        admissions_seed = [
            # Completed stay (4 days)
            (patients_list[2], "JPR-FOR", "ICU", "acute angina episode", now - timedelta(days=25), now - timedelta(days=21), False, Decimal("68500.00"), True),
            # 30-day readmission of the SAME patient (Devendra Singh) 12 days after discharge!
            (patients_list[2], "JPR-FOR", "Cardiac Ward", "recurrent chest pain", now - timedelta(days=9), now - timedelta(days=5), False, Decimal("42000.00"), True),
            # Completed stay (3 days)
            (patients_list[1], "JPR-NAR", "General", "dengue fever with low platelets", now - timedelta(days=14), now - timedelta(days=11), False, Decimal("24500.00"), True),
            # Active inpatient stay (admitted 2 days ago, still admitted -> valid open stay)
            (patients_list[0], "JPR-SMS", "Semi-Private", "high sugar ketoacidosis check", now - timedelta(days=2), None, False, Decimal("18000.00"), False),
            # Messy record: admitted 48 days ago with MISSING discharge date -> flagged anomaly!
            (patients_list[3], "JPR-MAN", "General", "uncontrolled bp", now - timedelta(days=48), None, True, Decimal("31000.00"), False),
            # Active inpatient stay at Manipal
            (patients_list[4], "JPR-MAN", "General", "viral fever observation", now - timedelta(days=1), None, False, Decimal("9500.00"), False),
        ]

        for pat, h_code, ward, raw_dx, adm_at, dis_at, missing_flag, bill, approved in admissions_seed:
            icd_code, _ = map_diagnosis_to_icd10(raw_dx)
            AdmissionRecord.objects.create(
                patient=pat,
                hospital=hospitals[h_code],
                ward_type=ward,
                diagnosis_raw=raw_dx,
                diagnosis_icd10=icd_code,
                admitted_at=adm_at,
                discharged_at=dis_at,
                missing_discharge_flagged=missing_flag,
                billed_amount_inr=bill,
                tpa_claim_approved=approved,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Hospital.objects.count()} hospitals, {PatientProfile.objects.count()} deduplicated patients "
            f"({DeduplicationAudit.objects.count()} duplicates merged), {Appointment.objects.count()} appointments, "
            f"and {AdmissionRecord.objects.count()} admissions."
        ))