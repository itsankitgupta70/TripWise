"""Destination relevance, provenance, and itinerary constraint validator.

Runs deterministically in Python BEFORE persisting any LLM-generated itinerary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Iconic landmarks strongly bound to ONE city/region — caught if leaked into another destination.
CITY_EXCLUSIVE_LANDMARKS: dict[str, set[str]] = {
    "mumbai": {"gateway of india", "marine drive", "elephanta caves", "juhu beach", "chhatrapati shivaji", "colaba causeway", "bandra worli sea link"},
    "jaipur": {"hawa mahal", "amber fort", "amer fort", "nahargarh fort", "jantar mantar jaipur", "jal mahal", "chokhi dhani"},
    "udaipur": {"lake pichola", "fateh sagar", "jagdish temple", "saheliyon ki bari", "city palace udaipur", "sajjangarh"},
    "delhi": {"india gate", "qutub minar", "red fort delhi", "humayun's tomb", "lotus temple", "chandni chowk"},
    "agra": {"taj mahal", "agra fort", "fatehpur sikri", "mehtab bagh"},
    "goa": {"baga beach", "calangute beach", "basilica of bom jesus", "chapora fort", "dudhsagar falls"},
    "kyoto": {"fushimi inari", "kinkaku-ji", "arashiyama bamboo", "kiyomizu-dera", "gion district"},
    "rishikesh": {"laxman jhula", "ram jhula", "triveni ghat", "beatles ashram"},
    "varanasi": {"dashashwamedh ghat", "kashi vishwanath", "assi ghat", "sarnath"},
    "hyderabad": {"charminar", "golconda fort", "hussain sagar", "ramoji film city"},
}

LIVE_CLAIM_PHRASES = (
    "live availability confirmed",
    "booking confirmed",
    "rooms available right now",
    "verified live price",
    "instant confirmation",
)
PROHIBITED_ACTIVITY_TERMS = ("bonfire", "open fire", "beach fire")


@dataclass
class ValidationReport:
    is_valid: bool
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "issues": self.issues,
            "warnings": self.warnings,
        }


def validate_itinerary(
    *,
    destination: str,
    expected_days: int,
    expected_nights: int,
    traveler_count: int,
    days: list[dict[str, Any]],
    items: list[Any],
    valid_research_urls: set[str] | None = None,
) -> ValidationReport:
    """Validate destination accuracy, duplicates, URLs, duration, and honesty rules."""
    issues: list[str] = []
    warnings: list[str] = []
    dest_low = destination.strip().lower()
    allowed_urls = valid_research_urls or set()

    # 1. Exact requested duration
    actual_days = len(days)
    if actual_days != expected_days:
        issues.append(f"Expected {expected_days} itinerary day(s), got {actual_days}.")

    # 2. Cross-city landmark mismatch guard
    foreign_hits: list[str] = []
    for item in items:
        text = f"{item.title} {item.description or ''} {item.location_name or ''}".lower()
        for city, landmarks in CITY_EXCLUSIVE_LANDMARKS.items():
            if city in dest_low or dest_low in city:
                continue
            for lm in landmarks:
                if lm in text:
                    foreign_hits.append(f"'{item.title}' references '{lm}' ({city.title()}, not {destination})")
    if foreign_hits:
        issues.append("Destination mismatch detected: " + "; ".join(foreign_hits[:5]))

    # 3. Duplicate activity/meal titles
    seen_activities: set[str] = set()
    for item in items:
        if item.category in {"activity", "food"}:
            norm = item.title.strip().lower()
            if norm in seen_activities:
                warnings.append(f"Duplicate {item.category} title detected: '{item.title}'.")
            seen_activities.add(norm)

    # 4. No fabricated URLs or fake live-availability claims
    for item in items:
        url = getattr(item, "source_url", None)
        if url and url not in allowed_urls:
            issues.append(f"Unverified/fabricated source URL removed on '{item.title}'.")
        desc_low = f"{item.title} {item.description or ''}".lower()
        if item.category == "activity" and any(
            term in desc_low for term in PROHIBITED_ACTIVITY_TERMS
        ):
            issues.append(f"Prohibited open-fire activity detected on '{item.title}'.")
        for phrase in LIVE_CLAIM_PHRASES:
            if phrase in desc_low:
                issues.append(f"Prohibited live-availability claim '{phrase}' in '{item.title}'.")

    # 5. Negative cost guard
    for item in items:
        if item.unit_cost < 0:
            issues.append(f"Negative cost on '{item.title}'.")

    # 6. Accommodation & traveler count sanity
    acc_items = [i for i in items if i.category == "accommodation"]
    if not acc_items:
        warnings.append("No accommodation item present in itinerary.")
    else:
        total_acc_units = sum(i.quantity for i in acc_items)
        if total_acc_units < expected_nights:
            warnings.append(
                f"Accommodation quantity ({total_acc_units}) is less than {expected_nights} night(s)."
            )

    if traveler_count < 1:
        issues.append("Invalid traveler_count < 1.")

    return ValidationReport(is_valid=len(issues) == 0, issues=issues, warnings=warnings)
