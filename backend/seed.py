"""Seed default admin user and sample data for local development."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import select

from core.security import hash_password
from database.session import AsyncSessionLocal, init_db
from models.discovery_job import DiscoveryJob, JobStatus
from models.education_lead import EducationLead
from models.log import AppLog
from models.user import User, UserRole
from services.settings_service import SettingsService


SAMPLE_LEADS = [
    {
        "institution_name": "Delhi Public School, R.K. Puram",
        "institution_type": "school",
        "website": "https://www.dpsrkp.net",
        "city": "New Delhi",
        "state": "Delhi",
        "country": "India",
        "primary_email": "info@dpsrkp.net",
        "primary_phone": "+911126115412",
        "status": "verified",
        "address": "Sector 12, R.K. Puram, New Delhi",
        "postal_code": "110022",
    },
    {
        "institution_name": "Indian Institute of Technology Bombay",
        "institution_type": "university",
        "website": "https://www.iitb.ac.in",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "primary_email": "webmaster@iitb.ac.in",
        "primary_phone": "+912225767101",
        "status": "verified",
        "address": "Powai, Mumbai",
        "postal_code": "400076",
    },
    {
        "institution_name": "St. Xavier's College, Mumbai",
        "institution_type": "college",
        "website": "https://xaviers.edu",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "primary_email": "admin@xaviers.edu",
        "primary_phone": "+912222614944",
        "status": "enriched",
        "address": "5, Mahapalika Marg, Mumbai",
        "postal_code": "400001",
    },
    {
        "institution_name": "National Institute of Technology Trichy",
        "institution_type": "university",
        "website": "https://www.nitt.edu",
        "city": "Tiruchirappalli",
        "state": "Tamil Nadu",
        "country": "India",
        "primary_email": "deanap@nitt.edu",
        "primary_phone": "+914312500300",
        "status": "verified",
        "address": "Tanjore Main Road, National Highway 67",
        "postal_code": "620015",
    },
    {
        "institution_name": "Kendriya Vidyalaya Hebbal",
        "institution_type": "school",
        "website": "https://hebbal.kvs.ac.in",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "primary_email": "kvhebbal@gmail.com",
        "primary_phone": "+918023432145",
        "status": "new",
        "address": "Hebbal, Bengaluru",
        "postal_code": "560024",
    },
]


async def seed() -> None:
    from database.schema_utils import ensure_discovery_job_columns
    from database.session import async_engine

    await init_db()
    await ensure_discovery_job_columns(async_engine)
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == "admin@educationleads.in")
        )
        admin = result.scalar_one_or_none()
        if admin is None:
            admin = User(
                email="admin@educationleads.in",
                hashed_password=hash_password("Admin@12345"),
                full_name="Platform Admin",
                role=UserRole.ADMIN,
                is_active=True,
            )
            session.add(admin)
            print("Created admin: admin@educationleads.in / Admin@12345")

        # Create a Manager demo user as well
        for email, name, role, password in [
            ("operator@educationleads.in", "Lead Operator", UserRole.OPERATOR, "Operator@123"),
            ("viewer@educationleads.in", "Lead Viewer", UserRole.VIEWER, "Viewer@123"),
            ("manager@educationleads.in", "Lead Manager", UserRole.MANAGER, "Manager@123"),
        ]:
            existing = (
                await session.execute(select(User).where(User.email == email))
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    User(
                        email=email,
                        hashed_password=hash_password(password),
                        full_name=name,
                        role=role,
                        is_active=True,
                    )
                )
                print(f"Created {role.value}: {email} / {password}")

        lead_count = (
            await session.execute(select(EducationLead).limit(1))
        ).scalar_one_or_none()
        if lead_count is None:
            for lead in SAMPLE_LEADS:
                session.add(EducationLead(**lead))
            print(f"Seeded {len(SAMPLE_LEADS)} sample institutions")

        job_exists = (
            await session.execute(select(DiscoveryJob).limit(1))
        ).scalar_one_or_none()
        if job_exists is None:
            session.add(
                DiscoveryJob(
                    name="CBSE Schools - Delhi",
                    institution_type="school",
                    country="India",
                    state="Delhi",
                    keywords="CBSE Schools",
                    max_results=500,
                    concurrency=10,
                    status=JobStatus.COMPLETED.value,
                    progress=100,
                    total_found=42,
                    total_enriched=38,
                    created_by=1,
                )
            )
            session.add(
                DiscoveryJob(
                    name="Engineering Colleges - Karnataka",
                    institution_type="college",
                    country="India",
                    state="Karnataka",
                    keywords="Engineering Colleges",
                    max_results=1000,
                    concurrency=20,
                    status=JobStatus.PENDING.value,
                    progress=0,
                    created_by=1,
                )
            )
            print("Seeded sample discovery jobs")

        log_exists = (
            await session.execute(select(AppLog).limit(1))
        ).scalar_one_or_none()
        if log_exists is None:
            session.add(
                AppLog(
                    level="info",
                    category="system",
                    message="Platform initialized with seed data",
                    source="seed.py",
                )
            )

        await SettingsService(session).ensure_defaults()
        await session.commit()
        print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
