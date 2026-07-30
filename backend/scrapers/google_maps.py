"""Google Maps discovery scraper using Playwright.

Collects only publicly visible listing data. Does not attempt to bypass
CAPTCHA, login walls, or access controls. On challenge detection the scraper
stops the current query, logs the event, and continues politely.
"""
from __future__ import annotations

import re
from typing import Awaitable, Callable, Optional
from urllib.parse import quote_plus, unquote, urlparse

from config.settings import get_settings
from core.logging import get_logger
from engine.models import DiscoveredPlace, SearchQuery
from engine.rate_limit.throttler import RateLimiter
from scrapers.extractors.phone_extractor import normalize_phone

logger = get_logger(__name__)
settings = get_settings()

POSTAL_RE = re.compile(r"\b(\d{6})\b")
COORD_RE = re.compile(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)|@(-?\d+\.\d+),(-?\d+\.\d+)")
BANNED_NAMES = {
    "results",
    "result",
    "sponsored",
    "google maps",
    "maps",
    "search results",
    "photo",
    "about",
}


class CaptchaDetectedError(Exception):
    pass


class GoogleMapsScraper:
    DOMAIN = "google_maps"

    def __init__(self, rate_limiter: RateLimiter | None = None) -> None:
        self.rate_limiter = rate_limiter or RateLimiter(per_minute=20)
        self._browser = None
        self._playwright = None

    async def start(self) -> None:
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=settings.playwright_headless,
            args=["--disable-blink-features=AutomationControlled"],
        )

    async def stop(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._browser = None
        self._playwright = None

    async def discover(
        self,
        search: SearchQuery,
        *,
        max_results: int = 100,
        on_place: Optional[Callable[[DiscoveredPlace], Awaitable[None]]] = None,
    ) -> list[DiscoveredPlace]:
        if self._browser is None:
            await self.start()

        await self.rate_limiter.wait(self.DOMAIN)
        context = await self._browser.new_context(
            user_agent=settings.scrape_user_agent,
            locale="en-IN",
            viewport={"width": 1365, "height": 900},
        )
        page = await context.new_page()
        places: list[DiscoveredPlace] = []
        seen: set[str] = set()

        try:
            url = f"https://www.google.com/maps/search/{quote_plus(search.query)}"
            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=settings.scrape_timeout_seconds * 1000,
            )
            await page.wait_for_timeout(2500)

            if await self._is_challenge(page):
                self.rate_limiter.penalize(self.DOMAIN, 2.0)
                raise CaptchaDetectedError(f"Challenge page for query: {search.query}")

            await self._accept_consent_if_present(page)

            # Single-result redirect
            if "/maps/place/" in page.url:
                place = await self._parse_place_panel(page, search)
                if place:
                    places.append(place)
                    if on_place:
                        await on_place(place)
                return places

            feed = await self._get_results_feed(page)
            if feed is None:
                logger.warning("No results feed for query: %s", search.query)
                return places

            scrolls = 0
            stagnant = 0
            while len(places) < max_results and scrolls < settings.google_maps_max_scrolls:
                before = len(places)
                cards = await feed.query_selector_all("a[href*='/maps/place/']")
                for card in cards:
                    if len(places) >= max_results:
                        break
                    href = await card.get_attribute("href")
                    if not href:
                        continue
                    maps_url = href if href.startswith("http") else f"https://www.google.com{href}"
                    maps_key = maps_url.split("?")[0]
                    if maps_key in seen:
                        continue
                    seen.add(maps_key)

                    place = await self._place_from_card(card, maps_url, search)
                    # Always open panel for website / phone / address details
                    try:
                        await card.click(timeout=4000)
                        await page.wait_for_timeout(1400)
                        detailed = await self._parse_place_panel(
                            page, search, maps_url=maps_url
                        )
                        await self.rate_limiter.wait(self.DOMAIN)
                        if detailed:
                            if place:
                                # Prefer card name if panel title is weak
                                if place.name and (
                                    not detailed.name
                                    or detailed.name.lower() in BANNED_NAMES
                                ):
                                    detailed.name = place.name
                                # Fill missing fields from card parse
                                detailed.latitude = detailed.latitude or place.latitude
                                detailed.longitude = detailed.longitude or place.longitude
                            place = detailed
                    except Exception as exc:
                        logger.debug("Card detail open failed: %s", exc)

                    if place is None:
                        continue
                    if place.name.lower() in BANNED_NAMES:
                        continue
                    if place.google_maps_url and place.google_maps_url in {
                        p.google_maps_url for p in places if p.google_maps_url
                    }:
                        continue
                    places.append(place)
                    if on_place:
                        await on_place(place)

                await feed.evaluate(
                    "el => { el.scrollTop = el.scrollTop + el.clientHeight; }"
                )
                await page.wait_for_timeout(1200)
                scrolls += 1
                if len(places) == before:
                    stagnant += 1
                    if stagnant >= 3:
                        break
                else:
                    stagnant = 0

            self.rate_limiter.reward(self.DOMAIN)
        finally:
            await context.close()

        return places

    async def _place_from_card(self, card, maps_url: str, search: SearchQuery) -> DiscoveredPlace | None:
        try:
            aria = (await card.get_attribute("aria-label")) or ""
            name = aria.strip() or (await card.inner_text() or "").split("\n")[0].strip()
            name = re.sub(r"\s+", " ", name).strip()
            if not name or name.lower() in BANNED_NAMES or len(name) < 3:
                # Try nested heading
                heading = await card.query_selector("div.fontHeadlineSmall, .qBF1Pd, .section-result-title")
                if heading:
                    name = (await heading.inner_text() or "").strip()
            if not name or name.lower() in BANNED_NAMES or len(name) < 3:
                # Derive from URL slug
                name = self._name_from_maps_url(maps_url)
            if not name or name.lower() in BANNED_NAMES:
                return None

            lat, lng = self._coords_from_url(maps_url)
            return DiscoveredPlace(
                name=name,
                google_maps_url=maps_url.split("?")[0],
                website=None,
                phones=[],
                address=None,
                postal_code=None,
                city=search.location.city,
                state=search.location.state,
                country=search.location.country or "India",
                business_category=None,
                latitude=lat,
                longitude=lng,
                source="google_maps",
                source_url=maps_url.split("?")[0],
                raw={"query": search.query, "aria_label": aria},
            )
        except Exception as exc:
            logger.debug("Card parse failed: %s", exc)
            return None

    def _name_from_maps_url(self, url: str) -> str | None:
        try:
            # /maps/place/Delhi+Public+School/...
            path = urlparse(url).path
            parts = path.split("/maps/place/")
            if len(parts) < 2:
                return None
            slug = parts[1].split("/")[0]
            name = unquote(slug.replace("+", " ")).strip()
            return name if name and name.lower() not in BANNED_NAMES else None
        except Exception:
            return None

    def _coords_from_url(self, url: str) -> tuple[float | None, float | None]:
        m = COORD_RE.search(url or "")
        if not m:
            return None, None
        if m.group(1) and m.group(2):
            return float(m.group(1)), float(m.group(2))
        if m.group(3) and m.group(4):
            return float(m.group(3)), float(m.group(4))
        return None, None

    async def _is_challenge(self, page) -> bool:
        content = (await page.content()).lower()
        markers = ("unusual traffic", "captcha", "recaptcha", "detected unusual")
        return any(m in content for m in markers)

    async def _accept_consent_if_present(self, page) -> None:
        for selector in (
            "button:has-text('Accept all')",
            "button:has-text('I agree')",
            "button:has-text('Accept')",
        ):
            try:
                btn = page.locator(selector).first
                if await btn.count() > 0:
                    await btn.click(timeout=2000)
                    await page.wait_for_timeout(800)
                    return
            except Exception:
                continue

    async def _get_results_feed(self, page):
        for selector in ('div[role="feed"]', 'div[aria-label*="Results"]'):
            feed = await page.query_selector(selector)
            if feed:
                return feed
        return None

    async def _parse_place_panel(
        self, page, search: SearchQuery, maps_url: str | None = None
    ) -> DiscoveredPlace | None:
        try:
            # Prefer main place title, not sidebar "Results"
            name = None
            for selector in (
                "h1.DUwQIb",
                "h1.fontHeadlineLarge",
                "div[role='main'] h1",
                "h1",
            ):
                candidate = await self._text(page, selector)
                if candidate and candidate.lower() not in BANNED_NAMES:
                    name = candidate
                    break
            if not name:
                name = self._name_from_maps_url(maps_url or page.url)
            if not name or name.lower() in BANNED_NAMES:
                return None

            address = await self._button_text(page, "Address")
            phone_raw = await self._button_text(page, "Phone")
            website = await self._website(page)
            category = await self._text(page, "button[jsaction*='category']")
            rating, reviews = await self._rating(page)

            current_url = page.url
            maps = maps_url or current_url
            if maps.startswith("/"):
                maps = "https://www.google.com" + maps

            lat, lng = self._coords_from_url(current_url)
            if lat is None:
                lat, lng = self._coords_from_url(maps)

            postal = None
            if address:
                m = POSTAL_RE.search(address)
                postal = m.group(1) if m else None

            phone = normalize_phone(phone_raw) if phone_raw else None
            city = search.location.city
            state = search.location.state
            if address:
                city, state = self._infer_city_state(address, city, state)

            return DiscoveredPlace(
                name=name.strip(),
                google_maps_url=maps.split("?")[0],
                website=website,
                phones=[phone] if phone else [],
                address=address,
                postal_code=postal,
                city=city,
                state=state,
                country=search.location.country or "India",
                business_category=category,
                latitude=lat,
                longitude=lng,
                google_rating=rating,
                review_count=reviews,
                source="google_maps",
                source_url=maps.split("?")[0],
                raw={"query": search.query, "category": category},
            )
        except Exception as exc:
            logger.warning("Place panel parse failed: %s", exc)
            return None

    async def _text(self, page, selector: str) -> str | None:
        try:
            loc = page.locator(selector).first
            if await loc.count() == 0:
                return None
            text = await loc.inner_text(timeout=2000)
            return text.strip() if text else None
        except Exception:
            return None

    async def _button_text(self, page, label: str) -> str | None:
        try:
            btn = page.locator(f"button[aria-label*='{label}']").first
            if await btn.count() == 0:
                btn = page.locator(f"button[data-item-id*='{label.lower()}']").first
            if await btn.count() == 0:
                return None
            aria = await btn.get_attribute("aria-label")
            if aria and ":" in aria:
                return aria.split(":", 1)[1].strip()
            return (await btn.inner_text()).strip()
        except Exception:
            return None

    async def _website(self, page) -> str | None:
        try:
            link = page.locator("a[data-item-id='authority']").first
            if await link.count() == 0:
                link = page.locator("a[aria-label*='Website']").first
            if await link.count() == 0:
                return None
            href = await link.get_attribute("href")
            if not href:
                return None
            if "url?q=" in href:
                from urllib.parse import parse_qs, urlparse as up

                q = parse_qs(up(href).query).get("q", [None])[0]
                return q
            return href
        except Exception:
            return None

    async def _rating(self, page) -> tuple[float | None, int | None]:
        try:
            text = await self._text(page, "div.F7nice")
            if not text:
                return None, None
            rating_m = re.search(r"(\d+(?:\.\d+)?)", text)
            rest = text.replace(rating_m.group(0), "", 1) if rating_m else text
            reviews_m = re.search(r"([\d,]+)", rest)
            rating = float(rating_m.group(1)) if rating_m else None
            reviews = int(reviews_m.group(1).replace(",", "")) if reviews_m else None
            return rating, reviews
        except Exception:
            return None, None

    def _infer_city_state(
        self, address: str, city: str | None, state: str | None
    ) -> tuple[str | None, str | None]:
        parts = [p.strip() for p in address.split(",") if p.strip()]
        if len(parts) >= 2 and not city:
            for part in reversed(parts[:-1]):
                if POSTAL_RE.search(part):
                    continue
                if part.lower() in ("india", "in"):
                    continue
                if not city:
                    city = POSTAL_RE.sub("", part).strip()
                    continue
                if not state:
                    state = POSTAL_RE.sub("", part).strip()
                    break
        return city, state
