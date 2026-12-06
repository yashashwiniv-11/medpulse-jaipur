# MedPulse Jaipur — TPA Clinic Appointment, E-Prescription & Claims Platform

Full-stack healthcare operations and Third-Party Administrator (TPA) analytics platform built for a fictional Jaipur health-insurance network across **4 Jaipur hospitals** (`JPR-SMS`, `JPR-FOR`, `JPR-NAR`, `JPR-MAN`).

## System Architecture

```mermaid
flowchart LR
    Client["React (Vite) SPA\nVercel"] -->|HTTPS + Bearer JWT| API["Django REST API\nGunicorn on Render"]
    API -->|SQL / ORM| DB[("PostgreSQL\nSupabase")]
    API -->|Media Uploads| Storage["Lab Report Storage\n/media/lab_reports"]
    GH["GitHub Push / PR"] --> CI["GitHub Actions CI\nPytest + Vite Build"]
    