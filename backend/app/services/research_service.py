"""Pluggable web research service (Tavily Search API initial provider).

Rules:
- Reads TAVILY_API_KEY strictly from backend Settings (.env).
- NEVER invents URLs, prices, ratings, or live room availability.
- If a result has no reliable price, marks price_status="unknown" and leaves
  extracted_price_inr=None so downstream agents explicitly label estimates.
- If TAVILY_API_KEY is missing or the API fails, returns an honest
  status="unavailable" bundle with zero fabricated results.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger("tripwise.research")

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
PRICE_INR_RE = re.compile(r"(?:₹|INR|Rs\.?)\s*([0-9][0-9,]{1,7})(?:\s*[-–to]+\s*(?:₹|INR|Rs\.?)?\s*([0-9][0-9,]{1,7}))?", re.IGNORECASE)


@dataclass
class ResearchResultItem:
    category: str  # attraction | free_activity | accommodation | transport | intercity_transport | food | tips
    name: str
    location: str
    description: str
    price_text: str | None
    extracted_price_inr: float | None
    price_status: str  # researched | unknown
    source_url: str
    retrieved_at: str
    confidence_status: str = "web_researched"
    price_unit: str = "unknown"  # per_person | per_night | per_room | per_bed | unknown

    def content_hash(self) -> str:
        raw = f"{self.category}|{self.source_url}|{self.name}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "name": self.name,
            "location": self.location,
            "description": self.description,
            "price_text": self.price_text,
            "extracted_price_inr": self.extracted_price_inr,
            "price_status": self.price_status,
            "price_unit": self.price_unit,
            "source_url": self.source_url,
            "retrieved_at": self.retrieved_at,
            "confidence_status": self.confidence_status,
        }


@dataclass
class ResearchBundle:
    provider: str
    status: str  # completed | unavailable | failed
    destination: str
    retrieved_at: str
    results: list[ResearchResultItem] = field(default_factory=list)
    queries_run: list[str] = field(default_factory=list)
    warning: str | None = None

    @property
    def valid_urls(self) -> set[str]:
        return {r.source_url for r in self.results if r.source_url.startswith(("http://", "https://"))}

    def by_category(self, category: str) -> list[ResearchResultItem]:
        return [r for r in self.results if r.category == category]

    def to_prompt_block(self, categories: list[str] | None = None, limit_per_cat: int = 4) -> str:
        if not self.results:
            return (
                f"=== WEB RESEARCH ({self.provider.upper()} — {self.status.upper()}) ===\n"
                f"{self.warning or 'No web research results available.'}\n"
                "Do NOT invent source URLs, verified prices, or live availability. "
                "Mark all costs as estimated."
            )
        cats = categories or ["attraction", "accommodation", "transport", "food", "tips"]
        lines = [f"=== VERIFIED WEB RESEARCH ({self.provider.upper()} · retrieved {self.retrieved_at}) ==="]
        for cat in cats:
            items = self.by_category(cat)[:limit_per_cat]
            if not items:
                continue
            lines.append(f"[{cat.upper()}]")
            for it in items:
                price_info = (
                    f"price={it.price_text} (researched)"
                    if it.price_status == "researched" and it.price_text
                    else "price=unknown (estimate honestly)"
                )
                lines.append(f"- {it.name} | {price_info} | url={it.source_url} | {it.description[:180]}")
        lines.append("Only cite URLs listed above verbatim. Never invent URLs or claim live room availability.")
        return "\n".join(lines)

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "status": self.status,
            "destination": self.destination,
            "retrieved_at": self.retrieved_at,
            "sources_found": len(self.results),
            "queries_run": self.queries_run,
            "warning": self.warning,
            "results": [r.to_dict() for r in self.results],
        }


class ResearchProvider(Protocol):
    name: str

    def search_destination(
        self,
        destination: str,
        *,
        origin: str = "",
        dietary_preferences: list[str] | None = None,
        travel_dates_hint: str = "",
    ) -> ResearchBundle: ...


def _extract_price(text: str) -> tuple[str | None, float | None, str, str]:
    match = PRICE_INR_RE.search(text or "")
    if not match:
        return None, None, "unknown", "unknown"
    raw_low = match.group(1).replace(",", "")
    try:
        val = float(raw_low)
    except ValueError:
        return None, None, "unknown", "unknown"
    if val < 20 or val > 250000:
        return None, None, "unknown", "unknown"
    low_txt = (text or "").lower()
    if "per bed" in low_txt or "dorm" in low_txt:
        unit = "per_bed"
    elif "per room" in low_txt:
        unit = "per_room"
    elif "per night" in low_txt or "/night" in low_txt:
        unit = "per_night"
    elif "per person" in low_txt or "per head" in low_txt or "entry" in low_txt:
        unit = "per_person"
    else:
        unit = "unknown"
    return match.group(0).strip(), val, "researched", unit


def _is_valid_http_url(url: str) -> bool:
    u = (url or "").strip()
    return u.startswith("https://") or u.startswith("http://")


class TavilyResearchProvider:
    """Real web research provider backed by Tavily Search API."""

    name = "tavily"

    def __init__(self, settings: Settings | None = None, timeout: float = 12.0) -> None:
        self._settings = settings or get_settings()
        self._timeout = timeout

    def search_destination(
        self,
        destination: str,
        *,
        origin: str = "",
        dietary_preferences: list[str] | None = None,
        travel_dates_hint: str = "",
    ) -> ResearchBundle:
        now_iso = datetime.now(UTC).isoformat()
        api_key = (self._settings.tavily_api_key or "").strip()
        if not api_key:
            logger.info("Web research skipped | provider=tavily reason=missing_api_key")
            return ResearchBundle(
                provider=self.name,
                status="unavailable",
                destination=destination,
                retrieved_at=now_iso,
                results=[],
                warning=(
                    "TAVILY_API_KEY is not configured in backend/.env. "
                    "Web research was skipped; all recommendations and prices are LLM estimates (unverified)."
                ),
            )

        diet_hint = " ".join(dietary_preferences or [])
        query_specs = [
            ("accommodation", f"budget hostels dormitories in {destination} price INR {travel_dates_hint}".strip()),
            ("accommodation", f"affordable guesthouses budget hotels in {destination} price INR {travel_dates_hint}".strip()),
            ("transport", f"local transportation fares metro bus auto in {destination}"),
            ("transport", f"cheapest train bus intercity transport from {origin or 'India'} to {destination} fare INR"),
            ("food", f"affordable local {diet_hint} restaurants street food in {destination} average cost".strip()),
            ("attraction", f"top tourist attractions and entry fees in {destination} official"),
            ("attraction", f"free activities and sightseeing places in {destination}"),
        ]

        results: list[ResearchResultItem] = []
        queries_run: list[str] = []
        errors: list[str] = []

        try:
            with httpx.Client(timeout=self._timeout) as client:
                for cat, query in query_specs:
                    queries_run.append(query)
                    resp = client.post(
                        TAVILY_SEARCH_URL,
                        json={
                            "api_key": api_key,
                            "query": query,
                            "search_depth": "basic",
                            "max_results": 3,
                            "include_answer": False,
                        },
                    )
                    if resp.status_code != 200:
                        msg = f"{cat}: HTTP {resp.status_code}"
                        errors.append(msg)
                        logger.warning("Tavily search failed | %s", msg)
                        continue
                    data = resp.json()
                    for item in data.get("results") or []:
                        url = str(item.get("url") or "").strip()
                        if not _is_valid_http_url(url):
                            continue
                        title = str(item.get("title") or "").strip()[:180]
                        snippet = str(item.get("content") or "").strip()[:350]
                        if not title:
                            continue
                        p_text, p_val, p_status, p_unit = _extract_price(f"{title} {snippet}")
                        results.append(
                            ResearchResultItem(
                                category=cat,
                                name=title,
                                location=destination,
                                description=snippet,
                                price_text=p_text,
                                extracted_price_inr=p_val,
                                price_status=p_status,
                                price_unit=p_unit,
                                source_url=url,
                                retrieved_at=now_iso,
                                confidence_status="web_researched",
                            )
                        )
        except Exception as exc:
            err_name = type(exc).__name__
            logger.warning("Tavily research error | destination=%s error=%s", destination, err_name)
            errors.append(err_name)

        if not results:
            return ResearchBundle(
                provider=self.name,
                status="failed" if errors else "unavailable",
                destination=destination,
                retrieved_at=now_iso,
                results=[],
                queries_run=queries_run,
                warning=(
                    f"Tavily returned no usable results ({', '.join(errors) or 'empty'}). "
                    "Recommendations are unverified LLM estimates."
                ),
            )

        warning = f"Some queries failed: {', '.join(errors)}." if errors else None
        logger.info("Web research completed | provider=tavily destination=%s results=%d", destination, len(results))
        return ResearchBundle(
            provider=self.name,
            status="completed",
            destination=destination,
            retrieved_at=now_iso,
            results=results,
            queries_run=queries_run,
            warning=warning,
        )


def get_research_provider(settings: Settings | None = None) -> ResearchProvider:
    return TavilyResearchProvider(settings=settings)
