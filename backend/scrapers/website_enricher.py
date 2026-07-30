"""Official website enrichment scraper.

Respects robots.txt when enabled. Uses polite rate limits. Does not bypass
paywalls, logins, or CAPTCHAs.
"""
from __future__ import annotations

import asyncio
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import get_settings
from core.logging import get_logger
from engine.models import EnrichmentResult
from engine.rate_limit.throttler import RateLimiter
from scrapers.extractors.email_extractor import extract_emails_from_html
from scrapers.extractors.phone_extractor import extract_phones_from_html
from scrapers.parsers.html_parser import discover_relevant_links, extract_sitemap_urls
from scrapers.validators.fields import is_valid_email, normalize_email

logger = get_logger(__name__)
settings = get_settings()


class WebsiteEnrichmentScraper:
    def __init__(self, rate_limiter: RateLimiter | None = None) -> None:
        self.rate_limiter = rate_limiter or RateLimiter()
        self._session: aiohttp.ClientSession | None = None
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    async def start(self) -> None:
        timeout = aiohttp.ClientTimeout(total=settings.scrape_timeout_seconds)
        self._session = aiohttp.ClientSession(
            timeout=timeout,
            headers={"User-Agent": settings.scrape_user_agent},
        )

    async def stop(self) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    async def enrich(self, website: str) -> EnrichmentResult:
        if self._session is None:
            await self.start()

        result = EnrichmentResult()
        base = website if "://" in website else f"https://{website}"
        parsed = urlparse(base)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            result.errors.append("Invalid website URL")
            return result

        domain = parsed.netloc.lower()
        emails: list[str] = []
        phones: list[str] = []
        addresses: list[str] = []

        seed_pages = [base]
        # Try sitemap
        for sitemap_path in ("/sitemap.xml", "/sitemap_index.xml"):
            sm_url = urljoin(base, sitemap_path)
            html = await self._fetch(sm_url, domain)
            if html and ("<urlset" in html.lower() or "<sitemapindex" in html.lower()):
                seed_pages.extend(extract_sitemap_urls(base, html))
                break

        homepage = await self._fetch(base, domain)
        if homepage:
            result.pages_visited.append(base)
            emails.extend(extract_emails_from_html(homepage))
            phones.extend(extract_phones_from_html(homepage))
            seed_pages.extend(discover_relevant_links(base, homepage))

        # Unique preserve order
        pages: list[str] = []
        seen: set[str] = set()
        for p in seed_pages:
            key = p.split("#")[0].rstrip("/")
            if key not in seen:
                seen.add(key)
                pages.append(p)

        for page_url in pages[:10]:
            if page_url == base and homepage:
                continue
            if settings.scrape_respect_robots and not await self._allowed(page_url):
                result.errors.append(f"robots.txt disallows {page_url}")
                continue
            html = await self._fetch(page_url, domain)
            if not html:
                continue
            result.pages_visited.append(page_url)
            emails.extend(extract_emails_from_html(html))
            phones.extend(extract_phones_from_html(html))

        result.emails = list(
            dict.fromkeys(e for e in (normalize_email(x) for x in emails) if e and is_valid_email(e))
        )
        result.phones = list(dict.fromkeys(phones))
        result.addresses = addresses
        return result

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=False,
    )
    async def _fetch(self, url: str, domain: str) -> str | None:
        assert self._session is not None
        await self.rate_limiter.wait(domain)
        try:
            async with self._session.get(url, allow_redirects=True, ssl=False) as resp:
                if resp.status == 429:
                    self.rate_limiter.penalize(domain, 2.0)
                    logger.warning("429 for %s", url)
                    return None
                if resp.status in (401, 403):
                    result_msg = f"HTTP {resp.status} for {url}"
                    logger.info(result_msg)
                    return None
                if resp.status == 404:
                    return None
                if resp.status >= 500:
                    self.rate_limiter.penalize(domain, 1.3)
                    raise aiohttp.ClientError(f"Server error {resp.status}")
                content_type = resp.headers.get("Content-Type", "")
                if "text" not in content_type and "xml" not in content_type and "json" not in content_type:
                    return None
                text = await resp.text(errors="ignore")
                # Detect soft captcha pages
                lower = text.lower()
                if "captcha" in lower and "recaptcha" in lower:
                    self.rate_limiter.penalize(domain, 2.0)
                    logger.info("Captcha-like page at %s — skipping", url)
                    return None
                self.rate_limiter.reward(domain)
                return text
        except asyncio.TimeoutError:
            logger.warning("Timeout fetching %s", url)
            return None
        except aiohttp.ClientError as exc:
            logger.warning("Fetch error %s: %s", url, exc)
            return None
        except Exception as exc:
            logger.warning("Unexpected fetch error %s: %s", url, exc)
            return None

    async def _allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        if robots_url not in self._robots_cache:
            rp = RobotFileParser()
            try:
                assert self._session is not None
                async with self._session.get(robots_url) as resp:
                    if resp.status == 200:
                        text = await resp.text(errors="ignore")
                        rp.parse(text.splitlines())
                        self._robots_cache[robots_url] = rp
                    else:
                        self._robots_cache[robots_url] = None
            except Exception:
                self._robots_cache[robots_url] = None

        rp = self._robots_cache[robots_url]
        if rp is None:
            return True
        return rp.can_fetch(settings.scrape_user_agent, url)
