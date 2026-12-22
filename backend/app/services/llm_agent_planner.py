"""LangGraph-orchestrated 9-agent TripWise AI planner.

Uses a REAL compiled `langgraph.graph.StateGraph(TripState)` with:
- Shared `TripState` (`TypedDict` with `Annotated[..., operator.add]` reducers)
- Sequential grounding: `START -> supervisor -> trip_requirement -> destination_research`
- Parallel fan-out: `destination_research -> [transportation, accommodation, food, activity]`
- Fan-in: `[transportation, accommodation, food, activity] -> budget`
- Conditional budget routing: `budget --(over_budget & <4 iters)--> itinerary_optimizer -> budget`
  and `budget --(within_budget or max iters or no swap)--> END`

Every domain node calls `generate_structured_json()` through the centralized
multi-provider LLMService (Groq -> Gemini -> OpenRouter -> NVIDIA NIM -> Hugging Face)
with per-provider KeyManager rotation. Financial totals and the 5% contingency reserve
are computed strictly by pure Python `Decimal` math (`budget_engine.py`).
"""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app.services.budget_engine import (
    BudgetLineItem,
    BudgetSummary,
    analyze_budget_shortfall,
    calculate_budget,
    q2,
)
from app.services.llm_service import generate_structured_json
from app.services.relevance_validator import validate_itinerary
from app.services.research_service import ResearchBundle, ResearchProvider, get_research_provider
from app.services.trip_context import TripContext

MAX_OPTIMIZATION_ITERATIONS = 4
MAX_DAY_COVERAGE_REPAIR_ATTEMPTS = 3

GRAPH_NODE_NAMES: tuple[str, ...] = (
    "supervisor",
    "trip_requirement",
    "destination_research",
    "transportation",
    "accommodation",
    "food",
    "activity",
    "budget",
    "itinerary_optimizer",
)

# ---------------------------------------------------------------------------
# Strict Pydantic schemas validated on EVERY agent node's LLM output
# ---------------------------------------------------------------------------


class SupervisorOut(BaseModel):
    strategy_summary: str
    focus_areas: list[str] = Field(default_factory=list)


class RequirementOut(BaseModel):
    normalized_destination: str
    num_days: int
    nights: int
    rooms_needed: int
    daily_target_hint_inr: float = 0.0
    key_constraints: list[str] = Field(default_factory=list)


class DestinationResearchOut(BaseModel):
    overview: str
    recommended_neighborhoods: list[str] = Field(default_factory=list)
    best_time_notes: str = ""
    practical_tips: list[str] = Field(default_factory=list)


class TransportOption(BaseModel):
    title: str
    description: str
    location_name: str
    estimated_unit_cost_inr: float = Field(ge=0)
    duration_minutes: int = Field(default=60, ge=5)
    source_url: str | None = None


class TransportationOut(BaseModel):
    summary: str
    items: list[TransportOption] = Field(min_length=1)
    cheaper_alternative: TransportOption | None = None


class AccommodationOption(BaseModel):
    title: str
    description: str
    neighborhood: str
    stay_type: str = "budget_hotel"
    pricing_unit: str = "per_room_per_night"
    estimated_nightly_cost_inr: float = Field(ge=0)
    cost_tier: str = "budget"
    source_url: str | None = None


class AccommodationOut(BaseModel):
    summary: str
    selected: AccommodationOption
    budget_alternative: AccommodationOption | None = None
    compared_options: list[AccommodationOption] = Field(default_factory=list)


class MealItem(BaseModel):
    day_number: int = Field(ge=1)
    meal_type: str = "lunch"
    title: str
    description: str
    location_name: str
    start_time_hhmm: str = "13:00"
    estimated_cost_per_person_inr: float = Field(ge=0)
    source_url: str | None = None


class FoodOut(BaseModel):
    summary: str
    meals: list[MealItem] = Field(min_length=1)


class ActivityItem(BaseModel):
    day_number: int = Field(ge=1)
    title: str
    description: str
    location_name: str
    start_time_hhmm: str = "10:00"
    duration_minutes: int = Field(default=90, ge=15)
    estimated_cost_per_person_inr: float = Field(ge=0)
    source_url: str | None = None


class DayTheme(BaseModel):
    day_number: int = Field(ge=1)
    theme_title: str


class ActivityOut(BaseModel):
    summary: str
    day_themes: list[DayTheme] = Field(default_factory=list)
    activities: list[ActivityItem] = Field(min_length=1)


class BudgetCommentaryOut(BaseModel):
    feasibility_note: str
    biggest_cost_driver: str
    saving_suggestions: list[str] = Field(default_factory=list)


class OptimizationAdjustment(BaseModel):
    target_category: str
    action_description: str
    new_title: str
    new_description: str = ""
    new_unit_cost_inr: float = Field(ge=0)
    new_cost_tier: str = "economy"
    source_url: str | None = None


class OptimizerOut(BaseModel):
    rationale: str
    adjustments: list[OptimizationAdjustment] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Output containers matching TripPersistence layer
# ---------------------------------------------------------------------------


@dataclass
class RealPlannedItem:
    day_number: int
    sort_order: int
    category: str
    title: str
    description: str
    start_time: time | None
    duration_minutes: int
    location_name: str
    unit_cost: Decimal
    quantity: int
    cost_tier: str
    provenance: str = "estimated"
    source_url: str | None = None
    is_locked: bool = False
    allocation_scope: str = "daily"
    is_selected: bool = True
    check_in_date: date | None = None
    check_out_date: date | None = None
    stay_nights: int | None = None

    @property
    def total_cost(self) -> Decimal:
        return q2(q2(self.unit_cost) * Decimal(self.quantity))


@dataclass
class RealAgentEvent:
    event_seq: int
    agent_name: str
    status: str
    duration_ms: int
    input_summary: dict[str, Any]
    output_summary: dict[str, Any]


@dataclass
class RealPlannedTripResult:
    days: list[dict[str, Any]]
    items: list[RealPlannedItem]
    budget: BudgetSummary
    events: list[RealAgentEvent]
    swap_history: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    optimization_iterations: int = 0
    providers_used: list[str] = field(default_factory=list)
    trip_context: TripContext | None = None
    research_bundle: ResearchBundle | None = None
    accommodation_options: list[dict[str, Any]] = field(default_factory=list)
    validation_report: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Shared LangGraph State (parallel-safe via Annotated[..., operator.add])
# ---------------------------------------------------------------------------


class TripState(TypedDict, total=False):
    ctx: TripContext
    only_provider: str | None
    research: ResearchBundle
    locked_items: list[RealPlannedItem]

    # Agent outputs
    sup_out: SupervisorOut
    req_out: RequirementOut
    res_out: DestinationResearchOut
    trn_out: TransportationOut
    acc_out: AccommodationOut
    food_out: FoodOut
    act_out: ActivityOut
    grounding: str
    compared_options: list[dict[str, Any]]

    # Assembled plan & budget loop
    days: list[dict[str, Any]]
    items: list[RealPlannedItem]
    budget: BudgetSummary
    optimization_iterations: int
    optimizer_stop: bool
    budget_commented: bool

    # Parallel-safe append reducers for tracing
    events: Annotated[list[RealAgentEvent], operator.add]
    swap_history: Annotated[list[dict[str, Any]], operator.add]
    providers_used: Annotated[list[str], operator.add]


# ---------------------------------------------------------------------------
# Pure helper functions
# ---------------------------------------------------------------------------


def _safe_parse_time(hhmm: str, fallback: str = "10:00") -> time:
    raw = (hhmm or fallback).strip()
    parts = raw.split(":")
    try:
        h = max(0, min(23, int(parts[0])))
        m = max(0, min(59, int(parts[1]))) if len(parts) > 1 else 0
        return time(hour=h, minute=m)
    except (ValueError, IndexError):
        fh, fm = fallback.split(":")
        return time(hour=int(fh), minute=int(fm))


def _missing_day_numbers(day_numbers: list[int], duration_days: int) -> list[int]:
    covered_days = {day for day in day_numbers if 1 <= day <= duration_days}
    return sorted(set(range(1, duration_days + 1)) - covered_days)


def _verified_url(candidate: str | None, valid_urls: set[str]) -> tuple[str | None, str]:
    if candidate:
        clean = candidate.strip()
        if clean in valid_urls:
            return clean, "web_researched"
    return None, "estimated"


def _record_meta(
    provider: str, model: str, fallbacks: list[Any], summary: dict[str, Any]
) -> dict[str, Any]:
    out = dict(summary)
    out["provider"] = provider
    out["model"] = model
    out["fallback_events"] = [f.to_dict() for f in fallbacks]
    return out


def _stay_quantity(opt: AccommodationOption, ctx: TripContext) -> int:
    if (opt.pricing_unit or "").lower() == "per_bed_per_night":
        return ctx.nights * ctx.traveler_count
    return ctx.nights * ctx.rooms_needed


def _is_budget_item(item: RealPlannedItem) -> bool:
    return item.category != "transport" or item.is_selected


def _calc_budget_for_items(items: list[RealPlannedItem], ctx: TripContext) -> BudgetSummary:
    return calculate_budget(
        [
            BudgetLineItem(category=i.category, unit_cost=i.unit_cost, quantity=i.quantity)
            for i in items
            if _is_budget_item(i)
        ],
        target_budget=ctx.total_budget,
        traveler_count=ctx.traveler_count,
        currency=ctx.currency,
        contingency_percent=ctx.contingency_percent,
    )


def _assemble_items(state: TripState) -> tuple[list[dict[str, Any]], list[RealPlannedItem]]:
    ctx = state["ctx"]
    research = state["research"]
    valid_urls = research.valid_urls
    res_out = state["res_out"]
    trn_out = state["trn_out"]
    acc_out = state["acc_out"]
    food_out = state["food_out"]
    act_out = state["act_out"]
    diet_label = ", ".join(ctx.dietary_restrictions) or "Standard local options"

    theme_map = {t.day_number: t.theme_title for t in act_out.day_themes}
    days: list[dict[str, Any]] = [
        {
            "day_number": d,
            "calendar_date": ctx.start_date + timedelta(days=d - 1),
            "theme_title": theme_map.get(d, f"Day {d} in {ctx.destination}"),
            "notes": res_out.best_time_notes
            or f"Generated for {ctx.destination} ({ctx.travel_style} style · {diet_label}).",
        }
        for d in range(1, ctx.duration_days + 1)
    ]

    items: list[RealPlannedItem] = list(state.get("locked_items") or [])

    stay_sel = acc_out.selected
    stay_url, stay_prov = _verified_url(stay_sel.source_url, valid_urls)
    if not any(i.category == "accommodation" and i.is_locked for i in items):
        items.append(
            RealPlannedItem(
                day_number=1,
                sort_order=0,
                category="accommodation",
                title=stay_sel.title,
                description=f"{stay_sel.description} [{stay_sel.stay_type} · {ctx.nights} night(s) · {stay_sel.pricing_unit}]",
                start_time=time(14, 0),
                duration_minutes=30,
                location_name=stay_sel.neighborhood,
                unit_cost=q2(stay_sel.estimated_nightly_cost_inr),
                quantity=_stay_quantity(stay_sel, ctx),
                cost_tier=stay_sel.cost_tier or "budget",
                provenance=stay_prov,
                source_url=stay_url,
                allocation_scope="trip",
                check_in_date=ctx.start_date,
                check_out_date=ctx.start_date + timedelta(days=ctx.nights),
                stay_nights=ctx.nights,
            )
        )

    transport_options = list(trn_out.items[:2])
    if trn_out.cheaper_alternative is not None:
        alternative = trn_out.cheaper_alternative
        alternative_key = (
            alternative.title.strip().casefold(),
            alternative.location_name.strip().casefold(),
            q2(alternative.estimated_unit_cost_inr),
        )
        existing_keys = {
            (
                option.title.strip().casefold(),
                option.location_name.strip().casefold(),
                q2(option.estimated_unit_cost_inr),
            )
            for option in transport_options
        }
        if alternative_key not in existing_keys:
            transport_options.append(alternative)

    locked_transport_selected = any(
        item.category == "transport" and item.is_locked and item.is_selected
        for item in items
    )
    cheapest_option = min(
        transport_options,
        key=lambda option: q2(option.estimated_unit_cost_inr),
    )
    for idx, t in enumerate(transport_options):
        t_url, t_prov = _verified_url(t.source_url, valid_urls)
        items.append(
            RealPlannedItem(
                day_number=1,
                sort_order=idx + 1,
                category="transport",
                title=t.title,
                description=t.description,
                start_time=time(8, 30),
                duration_minutes=t.duration_minutes,
                location_name=t.location_name,
                unit_cost=q2(t.estimated_unit_cost_inr),
                quantity=ctx.traveler_count,
                cost_tier="budget",
                provenance=t_prov,
                source_url=t_url,
                is_selected=not locked_transport_selected and t is cheapest_option,
            )
        )

    for idx, a in enumerate(act_out.activities):
        dnum = max(1, min(ctx.duration_days, a.day_number))
        a_url, a_prov = _verified_url(a.source_url, valid_urls)
        items.append(
            RealPlannedItem(
                day_number=dnum,
                sort_order=10 + idx,
                category="activity",
                title=a.title,
                description=a.description,
                start_time=_safe_parse_time(a.start_time_hhmm, "10:00"),
                duration_minutes=a.duration_minutes,
                location_name=a.location_name,
                unit_cost=q2(a.estimated_cost_per_person_inr),
                quantity=ctx.traveler_count,
                cost_tier="budget",
                provenance=a_prov,
                source_url=a_url,
            )
        )

    for idx, m in enumerate(food_out.meals):
        dnum = max(1, min(ctx.duration_days, m.day_number))
        fallback_t = "13:00" if m.meal_type.lower() == "lunch" else "19:45"
        m_url, m_prov = _verified_url(m.source_url, valid_urls)
        items.append(
            RealPlannedItem(
                day_number=dnum,
                sort_order=20 + idx,
                category="food",
                title=m.title,
                description=m.description,
                start_time=_safe_parse_time(m.start_time_hhmm, fallback_t),
                duration_minutes=75,
                location_name=m.location_name,
                unit_cost=q2(m.estimated_cost_per_person_inr),
                quantity=ctx.traveler_count,
                cost_tier="budget",
                provenance=m_prov,
                source_url=m_url,
            )
        )

    return days, items


# ---------------------------------------------------------------------------
# The 9 LangGraph Agent Nodes
# ---------------------------------------------------------------------------


def _node_supervisor(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    sup_out, sup_resp = generate_structured_json(
        (
            "You are the TripWise AI Supervisor Agent. Plan a destination-authentic strategy "
            f"strictly for {ctx.destination} within HARD TOTAL group cap {ctx.currency} {ctx.total_budget} "
            f"(available before contingency: {ctx.currency} {ctx.available_planned_spend}). "
            "Never use generic coastal/heritage/religious themes unless they truly fit the destination."
        ),
        f"{ctx.to_prompt_block()}\n\n{research.to_prompt_block(['attraction', 'tips'], limit_per_cat=2)}",
        SupervisorOut,
        only_provider=state.get("only_provider"),
        agent_name="Supervisor Agent",
        max_tokens=1000,
    )
    return {
        "sup_out": sup_out,
        "events": [
            RealAgentEvent(
                0,
                "supervisor",
                "completed",
                sup_resp.latency_ms,
                {"trip_context": ctx.to_summary_dict(), "orchestrator": "langgraph"},
                _record_meta(
                    sup_resp.provider,
                    sup_resp.model,
                    sup_resp.fallback_events,
                    {"summary": sup_out.strategy_summary, "focus_areas": sup_out.focus_areas},
                ),
            )
        ],
        "providers_used": [sup_resp.provider],
    }


def _node_trip_requirement(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    req_out, req_resp = generate_structured_json(
        "You are the Trip Requirement Agent. Normalize the canonical TripContext constraints accurately. Never change budget scope, traveler count, duration, or destination.",
        ctx.to_prompt_block(),
        RequirementOut,
        only_provider=state.get("only_provider"),
        agent_name="Trip Requirement Agent",
        max_tokens=1000,
    )
    return {
        "req_out": req_out,
        "events": [
            RealAgentEvent(
                0,
                "trip_requirement",
                "completed",
                req_resp.latency_ms,
                {"travelers": ctx.traveler_count, "total_budget": str(ctx.total_budget), "budget_scope": ctx.budget_scope},
                _record_meta(
                    req_resp.provider,
                    req_resp.model,
                    req_resp.fallback_events,
                    {"constraints": req_out.key_constraints, "rooms_needed": ctx.rooms_needed, "nights": ctx.nights},
                ),
            )
        ],
        "providers_used": [req_resp.provider],
    }


def _node_destination_research(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    sup_out = state["sup_out"]
    res_out, res_resp = generate_structured_json(
        (
            f"You are the Destination Research Agent for {ctx.destination}. "
            "Synthesize authentic attractions, neighborhoods, and practical tips for the destination. "
            "Cite ONLY facts present in the research block; never claim live web search if research is unavailable."
        ),
        f"{ctx.to_prompt_block()}\n\n{research.to_prompt_block(['attraction', 'tips'])}\nSupervisor focus: {sup_out.strategy_summary}",
        DestinationResearchOut,
        only_provider=state.get("only_provider"),
        agent_name="Destination Research Agent",
        max_tokens=1200,
    )
    grounding = (
        f"Overview: {res_out.overview}\n"
        f"Neighborhoods: {', '.join(res_out.recommended_neighborhoods)}\n"
        f"Tips: {', '.join(res_out.practical_tips)}"
    )
    return {
        "res_out": res_out,
        "grounding": grounding,
        "events": [
            RealAgentEvent(
                0,
                "destination_research",
                "completed",
                res_resp.latency_ms,
                {"destination": ctx.destination, "research_provider": research.provider, "research_status": research.status},
                _record_meta(
                    res_resp.provider,
                    res_resp.model,
                    res_resp.fallback_events,
                    {
                        "neighborhoods": res_out.recommended_neighborhoods[:5],
                        "overview": res_out.overview[:220],
                        "research": research.to_summary_dict(),
                    },
                ),
            )
        ],
        "providers_used": [res_resp.provider],
    }


def _node_transportation(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    trn_out, trn_resp = generate_structured_json(
        (
            f"You are the Transportation Agent. Propose 1–2 mutually exclusive outbound journey options for "
            f"{ctx.traveler_count} traveler(s) from {ctx.origin} to {ctx.destination}, staying under "
            f"{ctx.currency} {ctx.category_guide['transport']} total for the whole group if feasible. "
            "These options describe alternate ways to make the same journey; they are not additive legs. "
            "Also provide one cheaper_alternative (e.g. train or bus), which may duplicate an item. "
            "Only include source_url if it appears verbatim in the research block."
        ),
        f"{ctx.to_prompt_block()}\n{state['grounding']}\n\n{research.to_prompt_block(['transport'])}",
        TransportationOut,
        only_provider=state.get("only_provider"),
        agent_name="Transportation Agent",
        max_tokens=1200,
    )
    return {
        "trn_out": trn_out,
        "events": [
            RealAgentEvent(
                0,
                "transportation",
                "completed",
                trn_resp.latency_ms,
                {"origin": ctx.origin, "destination": ctx.destination, "transport_cap": str(ctx.category_guide["transport"])},
                _record_meta(
                    trn_resp.provider,
                    trn_resp.model,
                    trn_resp.fallback_events,
                    {"summary": trn_out.summary, "options_count": len(trn_out.items)},
                ),
            )
        ],
        "providers_used": [trn_resp.provider],
    }


def _node_accommodation(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    priority_instruction = (
        "BUDGET PRIORITY (MANDATORY): Prioritize 1. Hostels, 2. Dormitories, 3. Budget guesthouses, "
        "4. Affordable hotels. Do NOT suggest expensive or luxury hotels unless the budget clearly allows it."
        if ctx.is_budget_tight
        and not any("luxury" in p.lower() or "premium" in p.lower() for p in ctx.accommodation_preferences)
        else "Recommend well-connected stays matching the budget and accommodation preferences."
    )
    acc_out, acc_resp = generate_structured_json(
        (
            f"You are the Accommodation Agent for {ctx.destination}. {priority_instruction} "
            f"Keep total stay cost across ALL {ctx.nights} night(s) and {ctx.traveler_count} traveler(s) "
            f"({ctx.rooms_needed} room(s) OR {ctx.traveler_count} dorm beds) under {ctx.currency} {ctx.category_guide['accommodation']}. "
            "Set pricing_unit to 'per_bed_per_night' for dorms/hostel beds or 'per_room_per_night' for private rooms. "
            "Return a cheaper `budget_alternative` and 2–3 `compared_options`. "
            "Only include source_url if it appears verbatim in the research block; never claim live room availability."
        ),
        f"{ctx.to_prompt_block()}\n{state['grounding']}\n\n{research.to_prompt_block(['accommodation'])}",
        AccommodationOut,
        only_provider=state.get("only_provider"),
        agent_name="Accommodation Agent",
        max_tokens=1600,
    )
    compared_options = [o.model_dump() for o in (acc_out.compared_options or [acc_out.selected])]
    return {
        "acc_out": acc_out,
        "compared_options": compared_options,
        "events": [
            RealAgentEvent(
                0,
                "accommodation",
                "completed",
                acc_resp.latency_ms,
                {"nights": ctx.nights, "rooms": ctx.rooms_needed, "stay_cap": str(ctx.category_guide["accommodation"])},
                _record_meta(
                    acc_resp.provider,
                    acc_resp.model,
                    acc_resp.fallback_events,
                    {
                        "summary": acc_out.summary,
                        "selected": acc_out.selected.title,
                        "stay_type": acc_out.selected.stay_type,
                        "compared_options": compared_options,
                    },
                ),
            )
        ],
        "providers_used": [acc_resp.provider],
    }


def _node_food(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    diet_label = ", ".join(ctx.dietary_restrictions) or "Standard local options"
    system_prompt = (
        f"You are the Food Agent for {ctx.destination}. Recommend up to 2 affordable local meals per day "
        f"(lunch and dinner) for ALL {ctx.duration_days} day(s) strictly honoring dietary preference: {diet_label}. "
        f"Include at least one researched, destination-appropriate meal for every day_number from 1 through {ctx.duration_days}; "
        "do not invent restaurants or use generic placeholder meals. Keep total food cost for ALL "
        f"{ctx.traveler_count} travelers under {ctx.currency} {ctx.category_guide['food']}. "
        "Only include source_url if verbatim from the research block."
    )
    research_prompt = f"{ctx.to_prompt_block()}\n{state['grounding']}\n\n{research.to_prompt_block(['food'])}"
    food_out, food_resp = generate_structured_json(
        system_prompt,
        research_prompt,
        FoodOut,
        only_provider=state.get("only_provider"),
        agent_name="Food Agent",
        max_tokens=5000,
    )
    missing_days = _missing_day_numbers(
        [meal.day_number for meal in food_out.meals], ctx.duration_days
    )
    food_repair_attempts = 0
    while missing_days and food_repair_attempts < MAX_DAY_COVERAGE_REPAIR_ATTEMPTS:
        food_repair_attempts += 1
        missing_this_attempt = set(missing_days)
        repair_out, food_resp = generate_structured_json(
            system_prompt,
            (
                f"{research_prompt}\n\nAdd researched, non-duplicate meal recommendations ONLY for "
                f"the uncovered day_number(s) {missing_days}. Return at least one real, destination-appropriate "
                "meal for each listed day. Do not repeat existing meals, invent a restaurant, or use a "
                "placeholder. Preserve the existing recommendations shown here:\n"
                f"{food_out.model_dump_json()}"
            ),
            FoodOut,
            only_provider=state.get("only_provider"),
            agent_name="Food Agent day-coverage repair",
            max_tokens=6000,
        )
        existing_meals = list(food_out.meals)
        seen_meals = {
            (meal.day_number, meal.title.strip().casefold())
            for meal in existing_meals
        }
        for meal in repair_out.meals:
            meal_key = (meal.day_number, meal.title.strip().casefold())
            if meal.day_number in missing_this_attempt and meal_key not in seen_meals:
                existing_meals.append(meal)
                seen_meals.add(meal_key)
        food_out = FoodOut(summary=food_out.summary, meals=existing_meals)
        missing_days = _missing_day_numbers(
            [meal.day_number for meal in food_out.meals], ctx.duration_days
        )
    if missing_days:
        raise ValueError(
            f"Food Agent omitted itinerary day(s) {missing_days} after "
            f"{food_repair_attempts} correction attempt(s)."
        )
    return {
        "food_out": food_out,
        "events": [
            RealAgentEvent(
                0,
                "food",
                "completed",
                food_resp.latency_ms,
                {"dietary": diet_label, "days": ctx.duration_days, "food_cap": str(ctx.category_guide["food"])},
                _record_meta(
                    food_resp.provider,
                    food_resp.model,
                    food_resp.fallback_events,
                    {
                        "summary": food_out.summary,
                        "meals_count": len(food_out.meals),
                        "scheduled_days": sorted({meal.day_number for meal in food_out.meals}),
                        "coverage_repair_attempts": food_repair_attempts,
                    },
                ),
            )
        ],
        "providers_used": [food_resp.provider],
    }


def _node_activity(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    stops_hint = {"relaxed": 1, "balanced": 1, "packed": 2}.get(ctx.travel_style, 1)
    interests_label = ", ".join(ctx.interests) or "Iconic destination experiences"
    system_prompt = (
        f"You are the Activity Agent for {ctx.destination}. ONLY propose real attractions located inside {ctx.destination}! "
        "Use only named places supported by the verified web research; do not invent venues, tours, markets, "
        "or one-off events. Never propose a bonfire or any open-fire activity. "
        f"Propose a destination-accurate theme for each day (1..{ctx.duration_days}) and about {stops_hint} "
        f"distinct, researched activities per day matching style '{ctx.travel_style}' and interests '{interests_label}'. "
        f"Include at least one real, research-supported activity for every day_number from 1 through {ctx.duration_days}; "
        "do not invent attractions, reuse one activity across days, or use placeholders. Keep total activity fees for ALL "
        f"{ctx.traveler_count} travelers under {ctx.currency} {ctx.category_guide['activity']} (0 for free landmarks). "
        "Only include source_url if verbatim from the research block."
    )
    research_prompt = (
        f"{ctx.to_prompt_block()}\n{state['grounding']}\n\n"
        f"{research.to_prompt_block(['attraction'], limit_per_cat=8)}"
    )
    act_out, act_resp = generate_structured_json(
        system_prompt,
        research_prompt,
        ActivityOut,
        only_provider=state.get("only_provider"),
        agent_name="Activity Agent",
        max_tokens=5500,
    )
    missing_days = _missing_day_numbers(
        [activity.day_number for activity in act_out.activities], ctx.duration_days
    )
    activity_repair_attempts = 0
    while missing_days and activity_repair_attempts < MAX_DAY_COVERAGE_REPAIR_ATTEMPTS:
        activity_repair_attempts += 1
        missing_this_attempt = set(missing_days)
        repair_out, act_resp = generate_structured_json(
            system_prompt,
            (
                f"{research_prompt}\n\nAdd real, research-supported recommendations ONLY for uncovered "
                f"day_number(s) {missing_days}. Return at least one distinct attraction or activity for each "
                "listed day, using places supported by the research block. Do not invent venues, repeat an "
                "existing activity, or use placeholders. Preserve existing recommendations shown here:\n"
                f"{act_out.model_dump_json()}"
            ),
            ActivityOut,
            only_provider=state.get("only_provider"),
            agent_name="Activity Agent day-coverage repair",
            max_tokens=6000,
        )
        existing_activities = list(act_out.activities)
        seen_activities = {activity.title.strip().casefold() for activity in existing_activities}
        for activity in repair_out.activities:
            activity_key = activity.title.strip().casefold()
            if activity.day_number in missing_this_attempt and activity_key not in seen_activities:
                existing_activities.append(activity)
                seen_activities.add(activity_key)
        existing_themes = {theme.day_number: theme for theme in act_out.day_themes}
        for theme in repair_out.day_themes:
            if theme.day_number in missing_this_attempt:
                existing_themes.setdefault(theme.day_number, theme)
        act_out = ActivityOut(
            summary=act_out.summary,
            day_themes=list(existing_themes.values()),
            activities=existing_activities,
        )
        missing_days = _missing_day_numbers(
            [activity.day_number for activity in act_out.activities], ctx.duration_days
        )
    if missing_days:
        raise ValueError(
            f"Activity Agent omitted itinerary day(s) {missing_days} after "
            f"{activity_repair_attempts} correction attempt(s)."
        )
    return {
        "act_out": act_out,
        "events": [
            RealAgentEvent(
                0,
                "activity",
                "completed",
                act_resp.latency_ms,
                {"pace": ctx.travel_style, "interests": interests_label, "activity_cap": str(ctx.category_guide["activity"])},
                _record_meta(
                    act_resp.provider,
                    act_resp.model,
                    act_resp.fallback_events,
                    {
                        "summary": act_out.summary,
                        "activities_count": len(act_out.activities),
                        "scheduled_days": sorted(
                            {activity.day_number for activity in act_out.activities}
                        ),
                        "coverage_repair_attempts": activity_repair_attempts,
                    },
                ),
            )
        ],
        "providers_used": [act_resp.provider],
    }


def _node_budget(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    updates: dict[str, Any] = {}

    if "items" not in state or not state["items"]:
        days, items = _assemble_items(state)
        updates["days"] = days
        updates["items"] = items
    else:
        items = state["items"]

    budget = _calc_budget_for_items(items, ctx)
    updates["budget"] = budget

    # Run LLM budget commentary only on the initial evaluation (subsequent passes are deterministic re-checks)
    if not state.get("budget_commented"):
        shortfall_info = analyze_budget_shortfall(budget)
        bud_out, bud_resp = generate_structured_json(
            "You are the Budget Agent. Review the authoritative Python-calculated totals for the ENTIRE group. Never contradict or recompute totals.",
            (
                f"Target Total Cap (all {ctx.traveler_count} travelers): {ctx.currency} {budget.target_budget}\n"
                f"Available before {ctx.contingency_percent}% contingency: {ctx.currency} {ctx.available_planned_spend}\n"
                f"Accommodation: {budget.accommodation_total}, Transport: {budget.transport_total}, "
                f"Food: {budget.food_total}, Activities: {budget.activities_total}, "
                f"Contingency: {budget.contingency_total}\n"
                f"Grand Total: {budget.grand_total}, Variance: {budget.variance}, Status: {budget.status}"
            ),
            BudgetCommentaryOut,
            only_provider=state.get("only_provider"),
            agent_name="Budget Agent",
            max_tokens=1000,
        )
        updates["budget_commented"] = True
        updates["events"] = [
            RealAgentEvent(
                0,
                "budget",
                "completed",
                bud_resp.latency_ms,
                {"engine": "python_decimal + llm_commentary", "iteration": 0},
                _record_meta(
                    bud_resp.provider,
                    bud_resp.model,
                    bud_resp.fallback_events,
                    {
                        "grand_total": str(budget.grand_total),
                        "available_planned_spend": str(ctx.available_planned_spend),
                        "variance": str(budget.variance),
                        "status": budget.status,
                        "largest_category": shortfall_info["largest_category"],
                        "feasibility_note": bud_out.feasibility_note,
                    },
                ),
            )
        ]
        updates["providers_used"] = [bud_resp.provider]

    return updates


def _node_itinerary_optimizer(state: TripState) -> dict[str, Any]:
    ctx = state["ctx"]
    research = state["research"]
    valid_urls = research.valid_urls
    acc_out = state["acc_out"]
    items = list(state["items"])
    budget = state["budget"]
    iterations = state.get("optimization_iterations", 0) + 1
    info = analyze_budget_shortfall(budget)
    unlocked_items = [
        i
        for i in items
        if not i.is_locked
        and i.unit_cost > 0
        and (i.category != "transport" or i.is_selected)
    ]

    if not unlocked_items:
        return {"optimization_iterations": iterations, "optimizer_stop": True}

    applied = False
    new_swaps: list[dict[str, Any]] = []

    # Iteration 1: deterministic hostel/guesthouse backup alternative swap if cheaper
    if iterations == 1 and acc_out.budget_alternative is not None:
        acc_candidates = [i for i in unlocked_items if i.category == "accommodation"]
        if acc_candidates:
            cur = acc_candidates[0]
            alt = acc_out.budget_alternative
            alt_qty = _stay_quantity(alt, ctx)
            alt_total = q2(q2(alt.estimated_nightly_cost_inr) * Decimal(alt_qty))
            if alt_total < cur.total_cost:
                old_title, old_total = cur.title, cur.total_cost
                alt_url, alt_prov = _verified_url(alt.source_url, valid_urls)
                cur.title = alt.title
                cur.description = f"{alt.description} [{alt.stay_type} · {ctx.nights} night(s) · {alt.pricing_unit}]"
                cur.location_name = alt.neighborhood
                cur.unit_cost = q2(alt.estimated_nightly_cost_inr)
                cur.quantity = alt_qty
                cur.cost_tier = "economy"
                cur.source_url = alt_url
                cur.provenance = alt_prov
                saved = q2(old_total - cur.total_cost)
                new_swaps.append(
                    {
                        "iteration": iterations,
                        "category": "accommodation",
                        "before": f"{old_title} (₹{old_total})",
                        "after": f"{cur.title} (₹{cur.total_cost})",
                        "saved_amount": str(saved),
                        "reason": "Switched to budget hostel/guesthouse alternative to meet total cap.",
                    }
                )
                applied = True
                new_budget = _calc_budget_for_items(items, ctx)
                return {
                    "items": items,
                    "budget": new_budget,
                    "optimization_iterations": iterations,
                    "optimizer_stop": False,
                    "swap_history": new_swaps,
                    "events": [
                        RealAgentEvent(
                            0,
                            "itinerary_optimizer",
                            "completed",
                            0,
                            {"iteration": iterations, "strategy": "budget_accommodation_swap"},
                            {
                                "provider": "python_decimal",
                                "model": "deterministic_swap",
                                "applied": True,
                                "new_grand_total": str(new_budget.grand_total),
                                "new_status": new_budget.status,
                            },
                        )
                    ],
                }

    # LLM Optimizer for real option replacements targeting largest unlocked category
    target_summary = "\n".join(
        f"- [{i.category}] {i.title} | unit={i.unit_cost} qty={i.quantity} total={i.total_cost} "
        f"selected={i.is_selected} locked={i.is_locked}"
        for i in items
    )
    opt_out, opt_resp = generate_structured_json(
        (
            f"You are the Itinerary Optimizer Agent (iteration {iterations}/{MAX_OPTIMIZATION_ITERATIONS}). "
            f"The total trip exceeds HARD cap {ctx.currency} {ctx.total_budget} by {ctx.currency} {abs(budget.variance)}. "
            "Replace the MOST EXPENSIVE UNLOCKED selected item(s) with REAL cheaper alternatives "
            "(hostel/dorm, bus/train, street food, free landmark). Never change or count an "
            "unselected transportation alternative as a trip expense. "
            "NEVER touch locked=True items. Always provide a real new_title and honest new_description."
        ),
        (
            f"{ctx.to_prompt_block()}\n\nLargest category: {info['largest_category']} ({info['largest_amount']})\n"
            f"Current items:\n{target_summary}\n\n{research.to_prompt_block()}"
        ),
        OptimizerOut,
        only_provider=state.get("only_provider"),
        agent_name="Itinerary Optimizer",
        max_tokens=1200,
    )
    for adj in opt_out.adjustments:
        cat = adj.target_category.strip().lower()
        cands = [i for i in unlocked_items if i.category == cat]
        if not cands:
            continue
        target_item = max(cands, key=lambda x: x.total_cost)
        new_unit = q2(adj.new_unit_cost_inr)
        if new_unit < target_item.unit_cost and adj.new_title.strip():
            old_title, old_total = target_item.title, target_item.total_cost
            a_url, a_prov = _verified_url(adj.source_url, valid_urls)
            target_item.title = adj.new_title.strip()
            if adj.new_description.strip():
                target_item.description = adj.new_description.strip()
            target_item.unit_cost = new_unit
            target_item.cost_tier = adj.new_cost_tier or "economy"
            target_item.source_url = a_url
            target_item.provenance = a_prov
            saved = q2(old_total - target_item.total_cost)
            new_swaps.append(
                {
                    "iteration": iterations,
                    "category": cat,
                    "before": f"{old_title} (₹{old_total})",
                    "after": f"{target_item.title} (₹{target_item.total_cost})",
                    "saved_amount": str(saved),
                    "reason": adj.action_description[:200],
                }
            )
            applied = True
            break

    new_budget = _calc_budget_for_items(items, ctx)
    return {
        "items": items,
        "budget": new_budget,
        "optimization_iterations": iterations,
        "optimizer_stop": not applied,
        "swap_history": new_swaps,
        "events": [
            RealAgentEvent(
                0,
                "itinerary_optimizer",
                "completed",
                opt_resp.latency_ms,
                {"iteration": iterations, "largest_category": info["largest_category"]},
                _record_meta(
                    opt_resp.provider,
                    opt_resp.model,
                    opt_resp.fallback_events,
                    {
                        "rationale": opt_out.rationale[:200],
                        "applied": applied,
                        "new_grand_total": str(new_budget.grand_total),
                        "new_status": new_budget.status,
                    },
                ),
            )
        ],
        "providers_used": [opt_resp.provider],
    }


def _route_after_budget(state: TripState) -> Literal["optimize", "end"]:
    budget = state["budget"]
    iters = state.get("optimization_iterations", 0)
    stopped = state.get("optimizer_stop", False)
    if budget.status == "over_budget" and iters < MAX_OPTIMIZATION_ITERATIONS and not stopped:
        return "optimize"
    return "end"


def build_trip_graph() -> StateGraph:
    """Build the real 9-agent LangGraph `StateGraph` with parallel fan-out and budget loop."""
    builder = StateGraph(TripState)
    builder.add_node("supervisor", _node_supervisor)
    builder.add_node("trip_requirement", _node_trip_requirement)
    builder.add_node("destination_research", _node_destination_research)
    builder.add_node("transportation", _node_transportation)
    builder.add_node("accommodation", _node_accommodation)
    builder.add_node("food", _node_food)
    builder.add_node("activity", _node_activity)
    builder.add_node("budget", _node_budget)
    builder.add_node("itinerary_optimizer", _node_itinerary_optimizer)

    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", "trip_requirement")
    builder.add_edge("trip_requirement", "destination_research")

    # Parallel fan-out of the 4 independent domain specialists
    builder.add_edge("destination_research", "transportation")
    builder.add_edge("destination_research", "accommodation")
    builder.add_edge("destination_research", "food")
    builder.add_edge("destination_research", "activity")

    # Fan-in to deterministic budget evaluation
    builder.add_edge(["transportation", "accommodation", "food", "activity"], "budget")

    # Conditional budget gating loop (max 4 iterations)
    builder.add_conditional_edges(
        "budget",
        _route_after_budget,
        {
            "optimize": "itinerary_optimizer",
            "end": END,
        },
    )
    builder.add_edge("itinerary_optimizer", "budget")
    return builder


TRIP_GRAPH = build_trip_graph().compile()


# ---------------------------------------------------------------------------
# Public Entrypoint (invokes the compiled LangGraph `TRIP_GRAPH`)
# ---------------------------------------------------------------------------


def generate_real_llm_plan(
    *,
    origin_city: str,
    destination_name: str,
    start_date: date,
    end_date: date,
    traveler_count: int,
    target_budget: Decimal,
    budget_scope: Literal["total", "per_person"] = "total",
    currency: str = "INR",
    contingency_percent: Decimal = Decimal(5),
    pace: str = "balanced",
    dietary_preferences: list[str] | None = None,
    interests: list[str] | None = None,
    accommodation_preferences: list[str] | None = None,
    transportation_preferences: list[str] | None = None,
    accessibility_requirements: list[str] | None = None,
    user_instructions: str = "",
    only_provider: str | None = None,
    research_provider: ResearchProvider | None = None,
    locked_items: list[RealPlannedItem] | None = None,
) -> RealPlannedTripResult:
    """Invoke the compiled 9-agent LangGraph `TRIP_GRAPH` for real trip planning."""
    ctx = TripContext.build(
        origin=origin_city,
        destination=destination_name,
        start_date=start_date,
        end_date=end_date,
        traveler_count=traveler_count,
        budget_amount=target_budget,
        budget_scope=budget_scope,
        currency=currency,
        contingency_percent=contingency_percent,
        travel_style=pace,
        dietary_restrictions=dietary_preferences,
        interests=interests,
        accommodation_preferences=accommodation_preferences,
        transportation_preferences=transportation_preferences,
        accessibility_requirements=accessibility_requirements,
        user_instructions=user_instructions,
    )

    rp = research_provider or get_research_provider()
    research = rp.search_destination(
        ctx.destination,
        origin=ctx.origin,
        dietary_preferences=ctx.dietary_restrictions,
        travel_dates_hint=f"{ctx.start_date.strftime('%B %Y')}",
    )

    initial_state: TripState = {
        "ctx": ctx,
        "only_provider": only_provider,
        "research": research,
        "locked_items": list(locked_items or []),
        "optimization_iterations": 0,
        "optimizer_stop": False,
        "budget_commented": False,
        "events": [],
        "swap_history": [],
        "providers_used": [],
    }

    final_state = TRIP_GRAPH.invoke(initial_state)

    # Assign deterministic sequential event_seq values (safe for DB unique constraint)
    raw_events: list[RealAgentEvent] = final_state.get("events", [])
    ordered_events = [
        RealAgentEvent(
            event_seq=idx + 1,
            agent_name=ev.agent_name,
            status=ev.status,
            duration_ms=ev.duration_ms,
            input_summary=ev.input_summary,
            output_summary=ev.output_summary,
        )
        for idx, ev in enumerate(raw_events)
    ]

    providers_used = list(
        dict.fromkeys(
            p
            for p in final_state.get("providers_used", [])
            if isinstance(p, str) and p not in {"python_decimal", "tavily"}
        )
    )
    days = final_state["days"]
    items = final_state["items"]
    budget = final_state["budget"]
    swap_history = final_state.get("swap_history", [])
    iterations = final_state.get("optimization_iterations", 0)

    validation = validate_itinerary(
        destination=ctx.destination,
        expected_days=ctx.duration_days,
        expected_nights=ctx.nights,
        traveler_count=ctx.traveler_count,
        days=days,
        items=items,
        valid_research_urls=research.valid_urls,
    )
    if validation.issues:
        raise ValueError("Generated itinerary failed validation: " + "; ".join(validation.issues))

    warnings: list[str] = [
        f"Generated via real multi-agent LLM inference on LangGraph StateGraph ({', '.join(providers_used)}). "
        f"Web research: {research.provider} ({research.status}, {len(research.results)} source(s))."
    ]
    if research.warning:
        warnings.append(research.warning)
    if budget.status == "over_budget":
        final_info = analyze_budget_shortfall(budget)
        warnings.append(
            f"OVER BUDGET: Estimated total {ctx.currency} {budget.grand_total} exceeds cap "
            f"{ctx.currency} {ctx.total_budget} by {ctx.currency} {final_info['shortfall']} "
            f"(largest driver: {final_info['largest_category']}). "
            f"Suggestion: {' '.join(final_info['suggestions'][:2])}"
        )
    warnings.extend(validation.issues)
    warnings.extend(validation.warnings)

    return RealPlannedTripResult(
        days=days,
        items=items,
        budget=budget,
        events=ordered_events,
        swap_history=swap_history,
        warnings=warnings,
        optimization_iterations=iterations,
        providers_used=providers_used,
        trip_context=ctx,
        research_bundle=research,
        accommodation_options=final_state.get("compared_options", []),
        validation_report=validation.to_dict(),
    )
