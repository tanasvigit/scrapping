# Database Schema (summary)

## Core

- `users` — auth + RBAC (`admin|manager|operator|viewer`)
- `education_leads` — institutions (arrays for additional emails/phones, JSONB enrichment)
- `discovery_jobs` — job lifecycle + checkpoint fields
- `export_jobs` — export history
- `app_settings` — keyed settings
- `app_logs` — operational logs

## Enterprise

- `notifications` — in-app alerts
- `scheduled_jobs` — cron definitions
- `audit_logs` — security/audit trail
- `backup_records` — backup metadata
- `lead_history` — revalidation/change history

## Indexes (leads)

`institution_name`, `website`, `city`, `state`, `country`, `primary_email`, `primary_phone`, `google_maps_url`, composites `(state,city)`, `(institution_type,state)`, `created_at`.

Migrations: `backend/alembic/versions/`. Dev also auto-creates via SQLAlchemy + `ensure_discovery_job_columns`.
