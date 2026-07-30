"""Phone number extraction and normalization for India-first datasets."""
from __future__ import annotations

import re

import phonenumbers
from bs4 import BeautifulSoup

PHONE_CANDIDATE_RE = re.compile(
    r"(?:\+?\d[\d\s\-().]{7,}\d)",
)


def extract_phones_from_html(html: str, region: str = "IN") -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    phones: list[str] = []

    for a in soup.select('a[href^="tel:"]'):
        href = a.get("href", "")
        phones.append(href.replace("tel:", "").strip())

    # Prefer visible text over raw HTML to avoid CSS/JS false positives
    text = soup.get_text(" ", strip=True)
    phones.extend(PHONE_CANDIDATE_RE.findall(text))
    normalized = [p for p in (normalize_phone(x, region) for x in phones) if p]
    # Drop numbers that look like years / IDs (too short after country code)
    cleaned = []
    for p in normalized:
        digits = re.sub(r"\D", "", p)
        if len(digits) < 10 or len(digits) > 15:
            continue
        cleaned.append(p)
    return list(dict.fromkeys(cleaned))


def normalize_phone(raw: str, region: str = "IN") -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    try:
        parsed = phonenumbers.parse(cleaned, region)
        if not phonenumbers.is_possible_number(parsed):
            return None
        if not phonenumbers.is_valid_number(parsed):
            # Keep possible Indian landlines that may fail strict validation
            if region == "IN" and phonenumbers.is_possible_number(parsed):
                return phonenumbers.format_number(
                    parsed, phonenumbers.PhoneNumberFormat.E164
                )
            return None
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        digits = re.sub(r"\D", "", cleaned)
        if len(digits) == 10 and digits[0] in "6789":
            return f"+91{digits}"
        if len(digits) == 12 and digits.startswith("91"):
            return f"+{digits}"
        return None
