"""HTML helpers and contact-page discovery."""
from __future__ import annotations

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

CONTACT_HINTS = ("contact", "reach-us", "get-in-touch", "enquiry", "inquiry")
ABOUT_HINTS = ("about", "about-us", "who-we-are")
ADMISSION_HINTS = ("admission", "admissions", "apply", "enrol", "enroll")


def discover_relevant_links(base_url: str, html: str, limit: int = 12) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    found: list[str] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        path = (parsed.path or "").lower()
        text = (a.get_text(" ", strip=True) or "").lower()
        blob = f"{path} {text}"
        score = 0
        if any(h in blob for h in CONTACT_HINTS):
            score = 3
        elif any(h in blob for h in ADMISSION_HINTS):
            score = 2
        elif any(h in blob for h in ABOUT_HINTS):
            score = 1
        if score == 0:
            continue
        key = absolute.split("#")[0].rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        found.append((score, absolute))

    found.sort(key=lambda x: x[0], reverse=True)
    return [u for _, u in found[:limit]]


def extract_sitemap_urls(base_url: str, sitemap_xml: str, limit: int = 30) -> list[str]:
    soup = BeautifulSoup(sitemap_xml, "lxml-xml")
    urls = []
    for loc in soup.find_all("loc"):
        url = (loc.get_text() or "").strip()
        if url:
            urls.append(url)
        if len(urls) >= limit:
            break
    if not urls:
        return []
    # Prefer contact/about/admission URLs
    ranked = sorted(
        urls,
        key=lambda u: (
            3 if any(h in u.lower() for h in CONTACT_HINTS) else
            2 if any(h in u.lower() for h in ADMISSION_HINTS) else
            1 if any(h in u.lower() for h in ABOUT_HINTS) else
            0
        ),
        reverse=True,
    )
    return ranked[:limit]
