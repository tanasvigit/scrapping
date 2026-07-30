"""Generic discovery engine orchestrator.

Flow:
  SearchGenerator → Google Maps Discovery → Dedupe/Persist → Website Enrichment
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from config.settings import get_settings
from core.logging import get_logger
from engine.adapters import BusinessAdapter, get_adapter
from engine.checkpoint.store import CheckpointStore
from engine.models import JobCheckpoint, NormalizedLead, SearchQuery
from engine.persistence import LeadPersistenceService
from engine.queue.redis_queue import RedisQueue
from engine.rate_limit.throttler import RateLimiter
from engine.search.query_generator import SearchQueryGenerator
from models.discovery_job import DiscoveryJob, JobStatus
from models.log import AppLog
from scrapers.google_maps import CaptchaDetectedError, GoogleMapsScraper
from scrapers.website_enricher import WebsiteEnrichmentScraper
from scrapers.validators.fields import select_primary_email, select_primary_phone

logger = get_logger(__name__)
settings = get_settings()


class DiscoveryEngine:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        queue: RedisQueue,
        *,
        adapter: BusinessAdapter | None = None,
        category: str = "education",
    ) -> None:
        self.session_factory = session_factory
        self.queue = queue
        self.adapter = adapter or get_adapter(category)
        self.rate_limiter = RateLimiter()
        self.maps = GoogleMapsScraper(self.rate_limiter)
        self.enricher = WebsiteEnrichmentScraper(self.rate_limiter)
        self.checkpoint_store = CheckpointStore(queue.redis)
        self.query_generator = SearchQueryGenerator(adapter=self.adapter)
        self._shutdown = asyncio.Event()

    def request_shutdown(self) -> None:
        self._shutdown.set()

    async def run_job(self, job_id: int) -> None:
        await self.maps.start()
        await self.enricher.start()
        try:
            await self._execute(job_id)
        finally:
            await self.maps.stop()
            await self.enricher.stop()

    async def _execute(self, job_id: int) -> None:
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            if job is None:
                logger.error("Job %s not found", job_id)
                return

            job.status = JobStatus.RUNNING.value
            job.started_at = job.started_at or datetime.now(timezone.utc)
            job.error_message = None
            await session.commit()

        checkpoint = await self.checkpoint_store.load(job_id)
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            assert job is not None
            queries = self._build_queries(job)
            if checkpoint is None:
                checkpoint = JobCheckpoint(
                    job_id=job_id,
                    total_queries=len(queries),
                    remaining=len(queries),
                )
            else:
                checkpoint.total_queries = len(queries)
                checkpoint.remaining = max(len(queries) - checkpoint.query_index, 0)

        start_index = checkpoint.query_index
        completed_keys = set(checkpoint.completed_query_keys)
        started = time.monotonic()

        for idx in range(start_index, len(queries)):
            if self._shutdown.is_set():
                await self._mark_status(job_id, JobStatus.STOPPED.value)
                await self.checkpoint_store.save(checkpoint)
                return

            control = await self.queue.get_control(job_id)
            if control == "stop":
                await self._mark_status(job_id, JobStatus.STOPPED.value)
                await self.checkpoint_store.save(checkpoint)
                await self.queue.clear_control(job_id)
                return
            if control == "pause":
                await self._mark_status(job_id, JobStatus.PAUSED.value)
                await self.checkpoint_store.save(checkpoint)
                return

            query = queries[idx]
            qkey = self.query_generator.query_key(query)
            if qkey in completed_keys:
                checkpoint.query_index = idx + 1
                continue

            checkpoint.current_query = query.query
            checkpoint.current_state = query.location.state
            checkpoint.current_district = query.location.district
            checkpoint.current_city = query.location.city
            checkpoint.current_page = 0
            checkpoint.query_index = idx
            elapsed = max(time.monotonic() - started, 1)
            rate = max(checkpoint.discovered, 1) / elapsed
            remaining_q = len(queries) - idx
            checkpoint.estimated_seconds = int(remaining_q / max(rate, 0.01)) if checkpoint.discovered else None
            await self.checkpoint_store.save(checkpoint)
            await self._sync_job_progress(job_id, checkpoint)

            try:
                await self._process_query(job_id, query, checkpoint)
                completed_keys.add(qkey)
                checkpoint.completed_query_keys = list(completed_keys)[-5000:]
                checkpoint.query_index = idx + 1
                checkpoint.remaining = len(queries) - checkpoint.query_index
                progress = int((checkpoint.query_index / max(len(queries), 1)) * 100)
                await self._sync_job_progress(job_id, checkpoint, progress=progress)
                await self._log(
                    job_id,
                    f"Completed query: {query.query}",
                    details={"discovered": checkpoint.discovered, "saved": checkpoint.saved},
                )
            except CaptchaDetectedError as exc:
                checkpoint.failed += 1
                await self._log(job_id, str(exc), level="warning")
                await self.checkpoint_store.save(checkpoint)
                # Back off and continue to next query
                await asyncio.sleep(5)
            except Exception as exc:
                checkpoint.failed += 1
                logger.exception("Query failed: %s", query.query)
                await self._log(job_id, f"Query failed: {query.query}: {exc}", level="error")
                await self.checkpoint_store.save(checkpoint)

            # Cap by max_results
            async with self.session_factory() as session:
                job = await session.get(DiscoveryJob, job_id)
                if job and checkpoint.saved >= job.max_results:
                    break

        await self.checkpoint_store.save(checkpoint)
        await self._sync_job_progress(job_id, checkpoint, progress=100)
        await self._mark_status(job_id, JobStatus.COMPLETED.value)

        job_name = f"#{job_id}"
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            if job and job.name:
                job_name = job.name

        success_msg = (
            f"Scraping completed successfully for '{job_name}'. "
            f"Discovered {checkpoint.discovered} leads, saved {checkpoint.saved}, "
            f"enriched {checkpoint.enriched}."
        )
        await self._log(
            job_id,
            success_msg,
            level="info",
            details={
                "event": "scraping_completed",
                "discovered": checkpoint.discovered,
                "saved": checkpoint.saved,
                "enriched": checkpoint.enriched,
                "failed": checkpoint.failed,
            },
        )
        await self._notify_completion(
            job_id,
            title="Scraping completed successfully",
            message=success_msg,
            meta={
                "job_id": job_id,
                "discovered": checkpoint.discovered,
                "saved": checkpoint.saved,
                "enriched": checkpoint.enriched,
            },
        )

    def _build_queries(self, job: DiscoveryJob) -> list[SearchQuery]:
        auto_crawl = bool((job.config or {}).get("auto_crawl", settings.auto_crawl_india))
        # If user scoped city/state narrowly, don't expand entire India unless requested
        if job.city or job.district or job.state:
            auto_crawl = bool((job.config or {}).get("auto_crawl", False)) or (
                not job.city and not job.district and bool((job.config or {}).get("expand_state", True))
            )
            if job.city:
                auto_crawl = False

        # Limit query explosion for finite max_results
        max_queries = None
        if job.max_results <= 100:
            max_queries = max(job.max_results, 5)
        elif job.max_results <= 1000:
            max_queries = min(200, job.max_results)

        return self.query_generator.generate(
            institution_type=job.institution_type,
            state=job.state,
            district=job.district,
            city=job.city,
            keywords=job.keywords,
            auto_crawl=auto_crawl if not (job.city or job.state) else (True if job.state and not job.city else False),
            max_queries=max_queries,
        )

    async def _process_query(
        self, job_id: int, query: SearchQuery, checkpoint: JobCheckpoint
    ) -> None:
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            assert job is not None
            remaining_slots = max(job.max_results - checkpoint.saved, 0)
            if remaining_slots <= 0:
                return
            concurrency = max(1, min(job.concurrency, 20))

        places = await self.maps.discover(query, max_results=min(remaining_slots, 50))
        checkpoint.discovered += len(places)
        await self._log(job_id, f"Discovered {len(places)} places for '{query.query}'")

        # Enrich websites concurrently with bounded workers
        enriched_leads: list[NormalizedLead] = []
        sem = asyncio.Semaphore(concurrency)

        async def build_lead(place) -> NormalizedLead:
            async with sem:
                checkpoint.current_institution = place.name
                lead = self.adapter.normalize(place, job_id=job_id)
                if not settings.enrichment_enabled or not place.website:
                    return lead
                try:
                    enrichment = await self.enricher.enrich(place.website)
                    emails = enrichment.emails
                    phones = list(lead.additional_phones)
                    if lead.primary_phone:
                        phones.insert(0, lead.primary_phone)
                    phones.extend(enrichment.phones)
                    primary_email, extra_emails = select_primary_email(emails, place.website)
                    primary_phone, extra_phones = select_primary_phone(phones)
                    lead.primary_email = primary_email
                    lead.additional_emails = extra_emails
                    lead.primary_phone = primary_phone
                    lead.additional_phones = extra_phones
                    lead.status = "enriched"
                    lead.enrichment_data = {
                        **lead.enrichment_data,
                        "pages_visited": enrichment.pages_visited,
                        "enrichment_errors": enrichment.errors,
                    }
                    checkpoint.enriched += 1
                    await self._log(
                        job_id,
                        f"Enriched {place.name}: {len(emails)} emails, {len(enrichment.phones)} phones",
                    )
                except Exception as exc:
                    checkpoint.failed += 1
                    await self._log(
                        job_id,
                        f"Enrichment failed for {place.name}: {exc}",
                        level="warning",
                    )
                return lead

        if places:
            enriched_leads = list(await asyncio.gather(*(build_lead(p) for p in places)))

        async with self.session_factory() as session:
            persistence = LeadPersistenceService(session)
            for lead in enriched_leads:
                persistence.buffer(lead)
                if len(persistence._buffer) >= settings.scrape_batch_size:
                    saved, _ = await persistence.flush()
                    checkpoint.saved += saved
                    await session.commit()
                    await self.checkpoint_store.save(checkpoint)
            saved, _ = await persistence.flush()
            checkpoint.saved += saved
            await session.commit()
            await self.checkpoint_store.save(checkpoint)

    async def _sync_job_progress(
        self,
        job_id: int,
        checkpoint: JobCheckpoint,
        progress: Optional[int] = None,
    ) -> None:
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            if not job:
                return
            job.total_found = checkpoint.discovered
            job.total_enriched = checkpoint.enriched
            job.total_failed = checkpoint.failed
            job.total_saved = checkpoint.saved
            job.remaining = checkpoint.remaining
            job.estimated_seconds = checkpoint.estimated_seconds
            job.current_state = checkpoint.current_state
            job.current_district = checkpoint.current_district
            job.current_city = checkpoint.current_city
            job.current_query = checkpoint.current_query
            job.current_institution = checkpoint.current_institution
            job.checkpoint = checkpoint.model_dump(mode="json")
            if progress is not None:
                job.progress = min(max(progress, 0), 100)
            await session.commit()

    async def _mark_status(self, job_id: int, status: str) -> None:
        async with self.session_factory() as session:
            job = await session.get(DiscoveryJob, job_id)
            if not job:
                return
            job.status = status
            if status in (
                JobStatus.COMPLETED.value,
                JobStatus.FAILED.value,
                JobStatus.STOPPED.value,
            ):
                job.completed_at = datetime.now(timezone.utc)
                if status == JobStatus.COMPLETED.value:
                    job.progress = 100
            await session.commit()

    async def _notify_completion(
        self,
        job_id: int,
        *,
        title: str,
        message: str,
        meta: dict | None = None,
    ) -> None:
        try:
            from services.enterprise_service import NotificationService

            async with self.session_factory() as session:
                await NotificationService(session).create(
                    title=title,
                    message=message,
                    type="scraping",
                    severity="success",
                    meta=meta,
                )
                await session.commit()
        except Exception:
            logger.exception("Failed to create scraping completion notification")

    async def _log(
        self,
        job_id: int,
        message: str,
        *,
        level: str = "info",
        details: dict | None = None,
    ) -> None:
        logger.log(
            40 if level == "error" else 30 if level == "warning" else 20,
            "[job %s] %s",
            job_id,
            message,
        )
        try:
            async with self.session_factory() as session:
                session.add(
                    AppLog(
                        level=level,
                        category="scraping",
                        message=message,
                        details=details,
                        job_id=job_id,
                        source="DiscoveryEngine",
                    )
                )
                await session.commit()
        except Exception:
            logger.exception("Failed to persist scrape log")
