"""Email extraction from HTML and text."""
from __future__ import annotations

import re
from urllib.parse import unquote

from bs4 import BeautifulSoup

EMAIL_RE = re.compile(
    r"(?:mailto:)?([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})",
    re.IGNORECASE,
)

FAKE_PATTERNS = (
    "example.com",
    "email.com",
    "domain.com",
    "yourdomain",
    "sentry.io",
    "wixpress.com",
    "cloudflare",
    "schema.org",
    "placeholder",
    "test@test",
    "noreply@",
    "no-reply@",
)


def extract_emails_from_html(html: str) -> list[str]:
    emails: list[str] = []
    soup = BeautifulSoup(html, "html.parser")

    for a in soup.select('a[href^="mailto:"]'):
        href = a.get("href", "")
        addr = href.replace("mailto:", "").split("?")[0].strip()
        if addr:
            emails.append(unquote(addr))

    text = soup.get_text(" ", strip=True)
    emails.extend(EMAIL_RE.findall(html))
    emails.extend(EMAIL_RE.findall(text))
    return emails


def extract_emails_from_text(text: str) -> list[str]:
    return EMAIL_RE.findall(text or "")
