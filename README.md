# MedPulse Jaipur — Smart Clinic, E-Prescription & Multi-Hospital Claims Platform

![CI Status](https://github.com/yashashwiniv-11/medpulse-jaipur/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django)
![React](https://img.shields.io/badge/React-Vite-61DAFB?logo=react)
![License](https://img.shields.io/badge/Status-Production%20Ready-success)

> **One unified healthcare portal connecting Patients, Clinic Doctors, and Health Insurance (TPA) Admins across 4 major hospitals in Jaipur.**

---

## Why I Built This (The Real-World Problem)

When a patient visits multiple hospitals in the same city—such as **Sawai Man Singh Polyclinic**, **Fortis Escorts Jaipur**, **Narayana Multispeciality**, and **Manipal Hospital Jaipur**—their medical history gets fragmented across disconnected systems:

1. **Duplicate Patient Profiles:** The same person gets registered under different hospital IDs (`SMS-1001` at one clinic, `FOR-8842` at another) because phone numbers are typed differently (`+91-98290-11223` vs `09829011223`).
2. **Unstructured Doctor Notes:** Busy clinicians type quick free-text symptoms like *"uncontrolled high sugar"* or *"chest pain"* instead of standardized medical codes, slowing down insurance claim approvals.
3. **Inaccurate Hospital Metrics:** Stale inpatient records missing discharge dates distort bed occupancy and hospital stay averages.

**MedPulse Jaipur** solves all three challenges in a single full-stack web application—giving patients instant appointment booking, doctors a paperless e-prescription workspace with lab report uploads, and insurance administrators live network analytics.

---

## How It Works (User Journeys)

### For Patients
* **Instant OPD Booking:** Book appointments across any of the 4 Jaipur network hospitals, choose a department/doctor, and describe symptoms in plain English.
* **Smart Symptom Triage:** The system automatically translates plain-English complaints into standardized **ICD-10 medical codes** in the background.
* **Digital Health Records:** View upcoming visits, download issued e-prescriptions, and access attached diagnostic lab reports anytime.

### For Clinic Doctors & Staff
* **Live OPD Queue:** Filter appointments by hospital branch, patient name, ICD-10 code, or visit status (`Scheduled`, `Completed`, `Cancelled`).
* **Digital E-Prescriptions + Lab Uploads:** Issue structured prescriptions with dosage schedules and upload PDF/image lab scans directly to the patient's record.
* **Inpatient Discharge & Claim Settlement:** Track active ward admissions, record patient discharges in one click, and approve TPA insurance claims.

### For TPA Insurance Admins
* **Executive Analytics Dashboard:** Monitor live operational KPIs powered by interactive **Recharts** visualizations:
  * **Average Length of Stay (ALOS):** Tracks real inpatient recovery duration while automatically excluding corrupted/missing-discharge outliers.
  * **Network Bed Occupancy (%):** Live bed utilization across all 400 network beds in Jaipur.
  * **30-Day Readmission Rate (%):** Detects whether a discharged patient is readmitted within 30 days across *any* network hospital.
* **Cross-Hospital Deduplication Audit Log:** Inspect every duplicate patient profile that was automatically merged into a single **Master UHID** (`JPR-UHID-XXXX`), complete with the exact matching rule used.

---

## System Architecture

```mermaid
flowchart LR
    User["Patient / Doctor / TPA Admin\nReact (Vite) + Recharts UI"] -->|HTTPS + Bearer JWT| API["Django REST Framework\nAuth, RBAC & Clinical Engine"]
    API -->|Django ORM| DB[("PostgreSQL / SQLite\nUnified Clinical Database")]
    API -->|Multipart Upload| Files["Diagnostic Lab Reports\n/media/lab_reports"]
    Push["GitHub Push / PR"] --> CI["GitHub Actions CI\nAutomated Pytest + React Build"]
    