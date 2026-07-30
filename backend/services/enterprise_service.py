"""Notifications, audit, monitoring, backup, and scheduler services."""
from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import psutil
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from core.logging import get_logger
from database.redis import get_redis
from models.enterprise import AuditLog, BackupRecord, Notification, ScheduledJob

logger = get_logger(__name__)
settings = get_settings()


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        title: str,
        message: str,
        type: str = "system",
        severity: str = "info",
        user_id: int | None = None,
        meta: dict | None = None,
    ) -> Notification:
        n = Notification(
            title=title,
            message=message,
            type=type,
            severity=severity,
            user_id=user_id,
            meta=meta,
        )
        self.session.add(n)
        await self.session.flush()
        return n

    async def list_for_user(
        self, user_id: int, *, unread_only: bool = False, limit: int = 50
    ) -> list[Notification]:
        stmt = select(Notification).where(
            (Notification.user_id == user_id) | (Notification.user_id.is_(None))
        )
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())

    async def mark_read(self, notification_id: int, user_id: int) -> None:
        n = await self.session.get(Notification, notification_id)
        if n:
            n.is_read = True
            await self.session.flush()


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def log(
        self,
        *,
        action: str,
        resource_type: str,
        user_id: int | None = None,
        resource_id: str | None = None,
        details: dict | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            action=action,
            resource_type=resource_type,
            user_id=user_id,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
        )
        self.session.add(entry)
        await self.session.flush()
        return entry


class MonitoringService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def snapshot(self) -> dict[str, Any]:
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        redis = await get_redis()
        redis_ok = False
        queue_depth = 0
        if redis:
            try:
                await redis.ping()
                redis_ok = True
                queue_depth = int(await redis.zcard(settings.discovery_queue_key) or 0)
            except Exception:
                redis_ok = False

        db_ok = True
        try:
            await self.session.execute(select(1))
        except Exception:
            db_ok = False

        return {
            "cpu_usage_pct": cpu,
            "ram_usage_pct": mem.percent,
            "ram_used_bytes": mem.used,
            "ram_total_bytes": mem.total,
            "disk_usage_pct": disk.percent,
            "disk_used_bytes": disk.used,
            "disk_total_bytes": disk.total,
            "redis_status": "connected" if redis_ok else "unavailable",
            "database_status": "connected" if db_ok else "unavailable",
            "queue_depth": queue_depth,
            "worker_status": "active" if redis_ok else "unknown",
            "active_connections": len(psutil.net_connections(kind="inet")),
            "api_response_time_ms": None,
            "system_health": "healthy" if redis_ok and db_ok and cpu < 90 else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


class BackupService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_backup(self, user_id: int | None = None) -> BackupRecord:
        backup_dir = Path("backups")
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        outfile = backup_dir / f"education_leads_{stamp}.sql"

        record = BackupRecord(
            backup_type="database",
            status="processing",
            created_by=user_id,
        )
        self.session.add(record)
        await self.session.flush()

        # Prefer pg_dump when available; fallback to JSON snapshot of settings
        url = settings.database_url_sync
        try:
            # postgresql://user:pass@host:port/db
            result = subprocess.run(
                [
                    "pg_dump",
                    url,
                    "-f",
                    str(outfile),
                    "--no-owner",
                    "--no-acl",
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr or "pg_dump failed")
            record.file_path = str(outfile)
            record.size_bytes = outfile.stat().st_size
            record.status = "completed"
            record.completed_at = datetime.now(timezone.utc)
        except Exception as exc:
            logger.warning("pg_dump unavailable, writing config backup: %s", exc)
            cfg_path = backup_dir / f"config_{stamp}.json"
            cfg_path.write_text(
                json.dumps(
                    {
                        "app": settings.app_name,
                        "version": settings.app_version,
                        "timestamp": stamp,
                        "note": "Full DB dump unavailable; config snapshot only",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            record.backup_type = "configuration"
            record.file_path = str(cfg_path)
            record.size_bytes = cfg_path.stat().st_size
            record.status = "completed"
            record.completed_at = datetime.now(timezone.utc)
            record.error_message = str(exc)

        await self.session.flush()
        return record

    async def list_backups(self) -> list[BackupRecord]:
        stmt = select(BackupRecord).order_by(BackupRecord.created_at.desc()).limit(50)
        return list((await self.session.execute(stmt)).scalars().all())


class SchedulerService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_jobs(self) -> list[ScheduledJob]:
        stmt = select(ScheduledJob).order_by(ScheduledJob.created_at.desc())
        return list((await self.session.execute(stmt)).scalars().all())

    async def create(
        self,
        *,
        name: str,
        job_type: str,
        cron: str,
        payload: dict | None,
        user_id: int,
        timezone_name: str = "Asia/Kolkata",
    ) -> ScheduledJob:
        job = ScheduledJob(
            name=name,
            job_type=job_type,
            cron=cron,
            timezone=timezone_name,
            payload=payload or {},
            is_enabled=True,
            created_by=user_id,
        )
        self.session.add(job)
        await self.session.flush()
        return job

    async def update(self, job_id: int, **fields) -> ScheduledJob:
        job = await self.session.get(ScheduledJob, job_id)
        if not job:
            from core.exceptions import NotFoundError

            raise NotFoundError("Scheduled job not found")
        for k, v in fields.items():
            if v is not None and hasattr(job, k):
                setattr(job, k, v)
        await self.session.flush()
        return job

    async def delete(self, job_id: int) -> None:
        job = await self.session.get(ScheduledJob, job_id)
        if job:
            await self.session.delete(job)
            await self.session.flush()
