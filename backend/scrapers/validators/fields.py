"""Email / phone / lead validators and primary-field selection."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from email_validator import EmailNotValidError, validate_email

from scrapers.extractors.email_extractor import FAKE_PATTERNS
from scrapers.extractors.phone_extractor import normalize_phone

OFFICIAL_EMAIL_PREFIXES = (
    "info@",
    "office@",
    "principal@",
    "admin@",
    "admissions@",
    "admission@",
    "registrar@",
    "support@",
    "contact@",
    "enquiry@",
    "inquiry@",
    "helpdesk@",
)


def is_valid_email(email: str) -> bool:
    if not email:
        return False
    lower = email.lower().strip()
    if any(p in lower for p in FAKE_PATTERNS):
        return False
    if lower.endswith((".png", ".jpg", ".gif", ".webp", ".svg")):
        return False
    try:
        validate_email(lower, check_deliverability=False)
        return True
    except EmailNotValidError:
        return False


def normalize_email(email: str) -> str | None:
    if not is_valid_email(email):
        return None
    return email.lower().strip()


def select_primary_email(emails: list[str], website: str | None = None) -> tuple[str | None, list[str]]:
    unique = list(dict.fromkeys(e for e in (normalize_email(x) for x in emails) if e))
    if not unique:
        return None, []

    domain = None
    if website:
        host = urlparse(website if "://" in website else f"https://{website}").hostname or ""
        domain = host.lower().removeprefix("www.")

    def score(email: str) -> tuple[int, int]:
        local_domain = email.split("@", 1)[-1]
        official = 0
        if domain and (local_domain == domain or local_domain.endswith("." + domain)):
            official = 2
        elif not any(g in local_domain for g in ("gmail.com", "yahoo.", "hotmail.", "outlook.")):
            official = 1
        prefix_bonus = 1 if any(email.startswith(p) for p in OFFICIAL_EMAIL_PREFIXES) else 0
        # Prefer non-gmail
        gmail_penalty = -1 if "gmail.com" in local_domain else 0
        return (official + prefix_bonus + gmail_penalty, -len(email))

    ranked = sorted(unique, key=score, reverse=True)
    return ranked[0], ranked[1:]


def select_primary_phone(phones: list[str]) -> tuple[str | None, list[str]]:
    unique = list(dict.fromkeys(p for p in (normalize_phone(x) for x in phones) if p))
    if not unique:
        return None, []
    # Prefer +91 landlines (shorter national significant for landline often) then mobiles
    def score(phone: str) -> int:
        digits = re.sub(r"\D", "", phone)
        if digits.startswith("91") and len(digits) == 12 and digits[2] in "6789":
            return 2  # mobile
        return 3  # likely office/landline preferred slightly

    ranked = sorted(unique, key=score, reverse=True)
    return ranked[0], ranked[1:]


def normalize_institution_name(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", (name or "").strip())
    cleaned = cleaned.strip("|-–— ")
    return cleaned
