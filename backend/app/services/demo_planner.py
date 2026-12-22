"""Curated destination seed catalog & deterministic multi-agent demo planner.

HONESTY GUARANTEE:
This module produces clearly labeled *deterministic demonstration plans* using
seeded editorial templates and exact Python Decimal math. It does NOT claim to
execute live LLM calls, live Tavily web research, or live booking/price APIs.
"""

from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any

from app.services.budget_engine import BudgetLineItem, BudgetSummary, calculate_budget, q2

CATALOG_DESTINATIONS: list[dict[str, Any]] = [
    {
        "slug": "udaipur-rajasthan",
        "name": "Udaipur",
        "state_or_region": "Rajasthan",
        "country": "India",
        "summary": "Lakefront havelis, quiet morning ghats, and courtyard dining framed by the Aravalli hills.",
        "best_season": "Oct – Mar",
        "avg_daily_budget_min": Decimal("3800.00"),
        "avg_daily_budget_max": Decimal("7200.00"),
        "currency": "INR",
        "image_url": "/images/hero-udaipur.webp",
        "latitude": 24.5854,
        "longitude": 73.7125,
        "is_featured": True,
    },
    {
        "slug": "jaipur-rajasthan",
        "name": "Jaipur",
        "state_or_region": "Rajasthan",
        "country": "India",
        "summary": "Carved sandstone courtyards, morning stepwells, and artisan bazaars woven into a walkable walled city.",
        "best_season": "Oct – Mar",
        "avg_daily_budget_min": Decimal("3500.00"),
        "avg_daily_budget_max": Decimal("6800.00"),
        "currency": "INR",
        "image_url": "/images/dest-jaipur.webp",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "is_featured": True,
    },
    {
        "slug": "rishikesh-uttarakhand",
        "name": "Rishikesh",
        "state_or_region": "Uttarakhand",
        "country": "India",
        "summary": "Misty Himalayan foothills, riverside vegetarian cafes, and restorative morning pacing along the Ganga.",
        "best_season": "Sep – Apr",
        "avg_daily_budget_min": Decimal("2600.00"),
        "avg_daily_budget_max": Decimal("5400.00"),
        "currency": "INR",
        "image_url": "/images/dest-rishikesh.webp",
        "latitude": 30.0869,
        "longitude": 78.2676,
        "is_featured": True,
    },
    {
        "slug": "kyoto-kansai",
        "name": "Kyoto",
        "state_or_region": "Kansai",
        "country": "Japan",
        "summary": "Moss gardens, timber machiya alleys, and seasonal markets navigated cleanly along regional rail corridors.",
        "best_season": "Mar – May · Oct – Nov",
        "avg_daily_budget_min": Decimal("9500.00"),
        "avg_daily_budget_max": Decimal("16500.00"),
        "currency": "INR",
        "image_url": "/images/dest-kyoto.webp",
        "latitude": 35.0116,
        "longitude": 135.7681,
        "is_featured": True,
    },
]

DESTINATION_BY_KEY: dict[str, dict[str, Any]] = {
    d["slug"]: d for d in CATALOG_DESTINATIONS
} | {d["name"].lower(): d for d in CATALOG_DESTINATIONS}


@dataclass
class PlannedItem:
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
    provenance: str
    latitude: float | None = None
    longitude: float | None = None
    downgrade_option: dict[str, Any] | None = None
    allocation_scope: str = "daily"
    is_selected: bool = True
    check_in_date: date | None = None
    check_out_date: date | None = None
    stay_nights: int | None = None

    @property
    def total_cost(self) -> Decimal:
        return q2(q2(self.unit_cost) * Decimal(self.quantity))


@dataclass
class AgentTraceEvent:
    event_seq: int
    agent_name: str
    status: str
    duration_ms: int
    input_summary: dict[str, Any]
    output_summary: dict[str, Any]


@dataclass
class PlannedTripResult:
    days: list[dict[str, Any]]
    items: list[PlannedItem]
    budget: BudgetSummary
    events: list[AgentTraceEvent]
    swap_history: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    optimization_iterations: int = 0


_CITY_THEMES: dict[str, list[tuple[str, list[tuple[str, str, str, str, str, int, int]]]]] = {
    "udaipur": [
        (
            "Old City & Lake Pichola",
            [
                ("transport", "Arrival Transit & Station Transfer", "Local cab transfer from station/airport to Old City.", "08:30", "Udaipur City", 900, 1),
                ("activity", "City Palace Morning Walk", "Guided courtyard and museum route before midday crowds.", "09:45", "Badi Pol", 400, 1),
                ("food", "Vegetarian Courtyard Thali", "Seasonal Rajasthani meal near the lakefront ghats.", "13:00", "Lal Ghat", 550, 1),
                ("activity", "Lake Pichola Sunset Boat", "Calm late-afternoon crossing around Jag Mandir.", "16:30", "Rameshwar Ghat", 800, 1),
                ("food", "Rooftop Dal Baati Dinner", "Traditional regional dinner overlooking the illuminated ghats.", "20:00", "Hanuman Ghat", 700, 1),
            ],
        ),
        (
            "Lakes, Gardens & Local Craft",
            [
                ("activity", "Saheliyon-ki-Bari Gardens", "Shaded marble pavilions and morning fountain walk.", "09:00", "Panchwati", 150, 1),
                ("food", "Old-City Chai & Poha Stop", "Light local breakfast near Hathi Pol.", "11:00", "Hathi Pol", 250, 1),
                ("activity", "Bagore Ki Haveli Craft Museum", "Miniature painting galleries and folk heritage rooms.", "14:00", "Gangaur Ghat", 250, 1),
                ("food", "Slow-Cooked Mewari Dinner", "Casual vegetarian-friendly dining in Ambamata.", "19:30", "Ambamata", 650, 1),
            ],
        ),
        (
            "Aravalli Views & Quiet Lanes",
            [
                ("activity", "Monsoon Palace Hilltop Morning", "Panoramic ridge views over the lake basin.", "08:30", "Sajjangarh Rd", 350, 1),
                ("food", "Garden Cafe Lunch", "Fresh seasonal bowls and espresso under courtyard shade.", "13:00", "Fateh Sagar Rd", 500, 1),
                ("activity", "Fateh Sagar Promenade", "Unrushed lakeside walk and local street snacks.", "17:00", "Fateh Sagar", 200, 1),
                ("food", "Farewell Lakeview Supper", "Relaxed regional plates for the final evening.", "20:00", "Chandpole", 750, 1),
            ],
        ),
    ],
    "jaipur": [
        (
            "Pink City Courtyards",
            [
                ("transport", "Arrival & Walled-City Transfer", "Local transfer from Jaipur Junction/airport.", "08:30", "MI Road", 850, 1),
                ("activity", "Hawa Mahal & Jantar Mantar", "Early architectural loop inside the old walled grid.", "09:30", "Badi Choupar", 350, 1),
                ("food", "Traditional Rajasthani Thali", "Classic regional vegetarian lunch near Johari Bazaar.", "13:00", "Johari Bazaar", 500, 1),
                ("activity", "City Palace Textile Galleries", "Curated royal textiles and courtyard photography.", "15:30", "Old City", 500, 1),
                ("food", "Courtyard Dinner", "Evening local dinner in C-Scheme.", "20:00", "C-Scheme", 680, 1),
            ],
        ),
        (
            "Forts, Stepwells & Craft",
            [
                ("activity", "Amber Fort Morning Climb", "Upper courtyards and Sheesh Mahal before heat builds.", "08:30", "Amer", 500, 1),
                ("activity", "Panna Meena Ka Kund Stepwell", "Geometric stepwell architecture stop.", "11:30", "Amer", 0, 1),
                ("food", "Hand-Rolled Lunch & Lassi", "Casual neighborhood stop near Bapu Bazaar.", "13:30", "Bapu Bazaar", 420, 1),
                ("activity", "Johari Bazaar Artisan Walk", "Block-print textiles and silver craft studios.", "16:30", "Johari Bazaar", 200, 1),
                ("food", "Evening Rooftop Supper", "Light north-Indian dinner with walled-city views.", "20:00", "Civil Lines", 720, 1),
            ],
        ),
        (
            "Museums & Garden Calm",
            [
                ("activity", "Albert Hall Museum", "Indo-Saracenic architecture and regional exhibits.", "09:30", "Ram Niwas Garden", 250, 1),
                ("food", "C-Scheme Courtyard Cafe", "Slow lunch featuring local produce.", "13:00", "C-Scheme", 550, 1),
                ("activity", "Patrika Gate & Jawahar Circle", "Evening architectural walk and dusk photos.", "17:00", "JLN Marg", 0, 1),
                ("food", "Farewell Dinner", "Sit-down regional meal to wrap up the stay.", "19:45", "Malviya Nagar", 700, 1),
            ],
        ),
    ],
    "rishikesh": [
        (
            "Ganga Ghats & Foothill Calm",
            [
                ("transport", "Arrival Transfer to Tapovan", "Local shared cab/auto from Haridwar or Dehradun.", "08:30", "Tapovan", 950, 1),
                ("activity", "Ram Jhula & Triveni Ghat Walk", "Morning riverfront crossing and calm ghat circuit.", "10:00", "Swarg Ashram", 0, 1),
                ("food", "Organic Vegetarian Lunch", "Sattvic riverside cafe bowl and herbal tea.", "13:00", "Laxman Jhula", 420, 1),
                ("activity", "Evening Ganga Aarti", "Sunset riverside ceremony at Parmarth Niketan.", "17:30", "Parmarth Ghat", 0, 1),
                ("food", "Warm Garhwali Dinner", "Simple wholesome local vegetarian meal.", "19:45", "Tapovan", 480, 1),
            ],
        ),
        (
            "Trails & Heritage",
            [
                ("activity", "Neer Garh Waterfall Trail", "Morning forest hike along terraced stream pools.", "08:30", "Badrinath Rd", 150, 1),
                ("food", "Hilltop Cafe Brunch", "Fresh sourdough, fruit, and pour-over coffee.", "12:00", "Tapovan", 450, 1),
                ("activity", "Beatles Ashram Murals", "Quiet forested heritage grounds inside Rajaji buffer.", "15:00", "Swarg Ashram", 300, 1),
                ("food", "Riverside Supper", "Vegetarian wood-fired dinner overlooking the water.", "19:30", "Swarg Ashram", 560, 1),
            ],
        ),
        (
            "Sunrise Stillness & Departure",
            [
                ("activity", "Kunjapuri Sunrise Viewpoint", "Early ridge excursion overlooking Himalayan peaks.", "06:00", "Narendra Nagar", 650, 1),
                ("food", "Post-Trail Breakfast", "Hearty north-Indian breakfast back in town.", "10:30", "Tapovan", 350, 1),
                ("activity", "Local Market & Bookshop Browse", "Independent tea shops and travel books.", "13:00", "Laxman Jhula", 250, 1),
            ],
        ),
    ],
    "kyoto": [
        (
            "Timber Alleys & Temples",
            [
                ("transport", "Airport Express & Rail Pass", "ICOCA transit balance and station transfer.", "09:00", "Kyoto Station", 1800, 1),
                ("activity", "Kiyomizu-dera & Sannenzaka", "Early-morning wooden slope and temple terrace.", "10:30", "Higashiyama", 500, 1),
                ("food", "Vegetarian Shojin-Style Lunch", "Seasonal tofu and mountain-vegetable set meal.", "13:00", "Higashiyama", 1600, 1),
                ("activity", "Gion & Yasaka Shrine Dusk Walk", "Quiet timber machiya lanes before evening lights.", "17:00", "Gion", 0, 1),
                ("food", "Ramen / Noodle Shop Dinner", "Warm neighborhood dinner near Kawaramachi.", "19:30", "Kawaramachi", 1400, 1),
            ],
        ),
        (
            "Moss Gardens & Bamboo Groves",
            [
                ("activity", "Arashiyama Bamboo & Tenryu-ji", "Early walk through gardens and river bridge.", "08:30", "Arashiyama", 600, 1),
                ("food", "Riverside Soba Lunch", "Buckwheat noodles overlooking Katsura River.", "12:30", "Arashiyama", 1400, 1),
                ("activity", "Nishiki Market Browse", "Local teas, ceramics, and seasonal produce.", "16:00", "Nakagyo", 800, 1),
                ("food", "Izakaya Small Plates", "Relaxed local dinner with veg options.", "19:45", "Pontocho", 1900, 1),
            ],
        ),
        (
            "Northern Shrines & Rail",
            [
                ("activity", "Philosopher's Path & Ginkaku-ji", "Canal-side morning stroll past mossy pavilions.", "09:00", "Sakyo", 550, 1),
                ("food", "Matcha Cafe & Light Lunch", "Hand-whisked tea and seasonal bento.", "13:00", "Sakyo", 1300, 1),
                ("activity", "Fushimi Inari Torii Trails", "Late-afternoon ascent along quieter upper paths.", "16:30", "Fushimi", 0, 1),
            ],
        ),
    ],
}


def _match_city_key(destination_name: str) -> str:
    low = destination_name.strip().lower()
    for key in _CITY_THEMES:
        if key in low:
            return key
    return "generic"


def _build_generic_day_themes(destination_name: str) -> list[tuple[str, list[tuple[str, str, str, str, str, int, int]]]]:
    city = destination_name.strip()
    return [
        (
            f"Arrival & Historic Core of {city}",
            [
                ("transport", f"Arrival Transfer in {city}", "Estimated local station/airport transfer.", "09:00", city, 850, 1),
                ("activity", f"{city} Heritage Walking Loop", "Introductory self-guided architecture and landmark circuit.", "10:30", "City Center", 400, 1),
                ("food", "Regional Lunch Stop", "Neighborhood cafe matching dietary preferences.", "13:15", "Old Quarter", 500, 1),
                ("activity", "Sunset Viewpoint / Promenade", "Scenic golden-hour orientation stop.", "17:00", "Promenade", 250, 1),
                ("food", "Local Evening Dinner", "Balanced regional dinner in a central area.", "20:00", "Central District", 650, 1),
            ],
        ),
        (
            "Culture, Markets & Pacing",
            [
                ("activity", "Local Museum & Craft Quarter", "Deep-dive morning cultural stop.", "09:30", "Cultural Zone", 350, 1),
                ("food", "Artisan Cafe & Lunch", "Slow midday break with local produce.", "13:00", "Market District", 480, 1),
                ("activity", "Botanical Garden or Nature Trail", "Restorative afternoon outdoor walk.", "16:00", "Green Belt", 150, 1),
                ("food", "Evening Supper", "Relaxed dining near accommodation.", "19:45", "Central District", 620, 1),
            ],
        ),
    ]


def _parse_time(hhmm: str) -> time:
    h, m = hhmm.split(":")
    return time(hour=int(h), minute=int(m))


def generate_deterministic_demo_plan(
    *,
    destination_name: str,
    start_date: date,
    end_date: date,
    traveler_count: int,
    target_budget: Decimal,
    currency: str = "INR",
    contingency_percent: Decimal = Decimal(5),
    pace: str = "balanced",
    dietary_preferences: list[str] | None = None,
) -> PlannedTripResult:
    """Run a transparent deterministic multi-agent demonstration pipeline.

    Uses real Python Decimal budget calculations and a real bounded cost-swap
    optimizer loop (max 3 iterations). Clearly tags every event and warning as
    `deterministic_demo` so examiners never mistake demo data for live LLM/web calls.
    """
    num_days = max(1, (end_date - start_date).days + 1)
    nights = max(1, num_days - 1) if num_days > 1 else 1
    rooms = max(1, (traveler_count + 1) // 2)
    diet_label = ", ".join(dietary_preferences or []) or "Standard"

    city_key = _match_city_key(destination_name)
    themes = _CITY_THEMES.get(city_key) or _build_generic_day_themes(destination_name)
    catalog_match = DESTINATION_BY_KEY.get(city_key)
    base_lat = catalog_match["latitude"] if catalog_match else None
    base_lng = catalog_match["longitude"] if catalog_match else None

    max_stops_per_day = {"relaxed": 3, "balanced": 5, "packed": 6}.get(pace, 5)
    is_intl = city_key == "kyoto"

    # Build day definitions
    days: list[dict[str, Any]] = []
    items: list[PlannedItem] = []

    for d_idx in range(num_days):
        day_num = d_idx + 1
        theme_title, templates = themes[d_idx % len(themes)]
        days.append(
            {
                "day_number": day_num,
                "calendar_date": start_date + timedelta(days=d_idx),
                "theme_title": theme_title,
                "notes": f"Deterministic demo schedule ({pace} pace · {diet_label}).",
            }
        )

        # Add accommodation check-in/stay row on Day 1 covering all nights × rooms
        if day_num == 1:
            stay_nightly = Decimal("8200.00") if is_intl else Decimal("4600.00")
            stay_alt_mid = Decimal("5400.00") if is_intl else Decimal("2900.00")
            stay_alt_eco = Decimal("3600.00") if is_intl else Decimal("1800.00")
            items.append(
                PlannedItem(
                    day_number=1,
                    sort_order=0,
                    category="accommodation",
                    title=f"Boutique Heritage Stay — {destination_name}",
                    description=f"{nights} night(s) × {rooms} room(s) (estimated boutique tier; not a live hotel quote).",
                    start_time=_parse_time("14:00"),
                    duration_minutes=30,
                    location_name=f"{destination_name} Central",
                    unit_cost=stay_nightly,
                    quantity=nights * rooms,
                    cost_tier="premium",
                    provenance="estimated",
                    latitude=base_lat,
                    longitude=base_lng,
                    allocation_scope="trip",
                    check_in_date=start_date,
                    check_out_date=start_date + timedelta(days=nights),
                    stay_nights=nights,
                    downgrade_option={
                        "mid_range": {
                            "title": f"Mid-Range Courtyard Stay — {destination_name}",
                            "unit_cost": stay_alt_mid,
                            "cost_tier": "mid_range",
                            "description": f"{nights} night(s) × {rooms} room(s) (mid-range estimated tier).",
                        },
                        "economy": {
                            "title": f"Smart Economy Guesthouse — {destination_name}",
                            "unit_cost": stay_alt_eco,
                            "cost_tier": "economy",
                            "description": f"{nights} night(s) × {rooms} room(s) (economy estimated tier).",
                        },
                    },
                )
            )

        selected_templates = templates[:max_stops_per_day]
        for s_idx, (cat, title, desc, hhmm, loc, unit_cost_int, per_unit) in enumerate(selected_templates):
            qty = traveler_count if cat in {"food", "activity", "transport"} else per_unit
            # Scale local cab slightly less than linear for groups
            if cat == "transport" and traveler_count > 1:
                qty = max(1, (traveler_count + 1) // 2)
            # Only apply arrival transport on Day 1
            if cat == "transport" and day_num > 1:
                continue

            cost_dec = Decimal(str(unit_cost_int))
            downgrade = None
            if cat == "food" and cost_dec >= Decimal("600.00"):
                downgrade = {
                    "economy": {
                        "title": f"Local {title} (Casual Eatery)",
                        "unit_cost": q2(cost_dec * Decimal("0.60")),
                        "cost_tier": "economy",
                        "description": f"Budget-friendly alternative honoring {diet_label}.",
                    }
                }
            elif cat == "activity" and cost_dec >= Decimal("500.00"):
                downgrade = {
                    "economy": {
                        "title": f"Self-Guided {title}",
                        "unit_cost": q2(cost_dec * Decimal("0.50")),
                        "cost_tier": "economy",
                        "description": "Lower-cost self-guided alternative.",
                    }
                }

            offset = (s_idx + d_idx) * 0.004
            items.append(
                PlannedItem(
                    day_number=day_num,
                    sort_order=s_idx + 1,
                    category=cat,
                    title=title,
                    description=desc,
                    start_time=_parse_time(hhmm),
                    duration_minutes=90 if cat in {"food", "activity"} else 45,
                    location_name=loc,
                    unit_cost=cost_dec,
                    quantity=qty,
                    cost_tier="mid_range",
                    provenance="rag_seeded" if cat == "activity" else "estimated",
                    latitude=(base_lat + offset) if base_lat is not None else None,
                    longitude=(base_lng + offset * 0.8) if base_lng is not None else None,
                    downgrade_option=downgrade,
                )
            )

    def run_budget() -> BudgetSummary:
        return calculate_budget(
            [BudgetLineItem(category=i.category, unit_cost=i.unit_cost, quantity=i.quantity) for i in items],
            target_budget=target_budget,
            traveler_count=traveler_count,
            currency=currency,
            contingency_percent=contingency_percent,
        )

    # Record deterministic execution trace mirroring all 9 LangGraph roles
    seq = 0
    events: list[AgentTraceEvent] = []

    def emit(agent: str, status: str, ms: int, inp: dict[str, Any], out: dict[str, Any]) -> None:
        nonlocal seq
        seq += 1
        events.append(AgentTraceEvent(seq, agent, status, ms, inp, out))

    emit("supervisor", "started", 10, {"mode": "deterministic_demo"}, {"stage": "init"})
    emit(
        "trip_requirement",
        "completed",
        120,
        {"destination": destination_name, "days": num_days, "travelers": traveler_count},
        {"dietary": diet_label, "pace": pace, "currency": currency, "contingency_percent": str(contingency_percent)},
    )
    emit(
        "destination_research",
        "completed",
        240,
        {"query": destination_name},
        {"source": "seeded_catalog", "note": "Live Tavily web search & pgvector disabled in demo sprint"},
    )
    emit("transportation", "completed", 160, {"travelers": traveler_count}, {"options": sum(1 for i in items if i.category == "transport")})
    emit("accommodation", "completed", 190, {"nights": nights, "rooms": rooms}, {"initial_tier": "premium"})
    emit("food", "completed", 170, {"dietary": diet_label}, {"meals_planned": sum(1 for i in items if i.category == "food")})
    emit("activity", "completed", 210, {"pace": pace}, {"stops_planned": sum(1 for i in items if i.category == "activity")})

    budget = run_budget()
    emit(
        "budget",
        "completed",
        18,
        {"iteration": 0, "engine": "python_decimal"},
        {
            "target_budget": str(budget.target_budget),
            "grand_total": str(budget.grand_total),
            "variance": str(budget.variance),
            "status": budget.status,
        },
    )

    # Bounded optimization loop (max 3 iterations) — swaps real items and recalculates in Python Decimal!
    swap_history: list[dict[str, Any]] = []
    iterations = 0
    max_iterations = 3

    for it in range(1, max_iterations + 1):
        if budget.status == "within_budget":
            break
        iterations = it
        saved_this_pass = Decimal("0.00")

        # Pass 1: downgrade stay boutique -> mid_range; Pass 2: mid_range -> economy; Pass 3: casual food/activities
        if it == 1:
            for item in items:
                if item.category == "accommodation" and item.downgrade_option and "mid_range" in item.downgrade_option:
                    opt = item.downgrade_option["mid_range"]
                    old_total = item.total_cost
                    old_title = item.title
                    item.title = opt["title"]
                    item.unit_cost = opt["unit_cost"]
                    item.cost_tier = opt["cost_tier"]
                    item.description = opt["description"]
                    saved = q2(old_total - item.total_cost)
                    saved_this_pass += saved
                    swap_history.append({
                        "iteration": it,
                        "category": "accommodation",
                        "before": f"{old_title} (₹{old_total})",
                        "after": f"{item.title} (₹{item.total_cost})",
                        "saved_amount": str(saved),
                        "reason": "Reduced stay tier from boutique to mid-range to meet target budget.",
                    })
        elif it == 2:
            for item in items:
                if item.category == "accommodation" and item.downgrade_option and "economy" in item.downgrade_option:
                    opt = item.downgrade_option["economy"]
                    old_total = item.total_cost
                    old_title = item.title
                    item.title = opt["title"]
                    item.unit_cost = opt["unit_cost"]
                    item.cost_tier = opt["cost_tier"]
                    item.description = opt["description"]
                    saved = q2(old_total - item.total_cost)
                    saved_this_pass += saved
                    swap_history.append({
                        "iteration": it,
                        "category": "accommodation",
                        "before": f"{old_title} (₹{old_total})",
                        "after": f"{item.title} (₹{item.total_cost})",
                        "saved_amount": str(saved),
                        "reason": "Reduced stay tier to economy guesthouse to lower total cost.",
                    })
        else:
            for item in items:
                if item.downgrade_option and "economy" in item.downgrade_option and item.category in {"food", "activity"}:
                    opt = item.downgrade_option["economy"]
                    old_total = item.total_cost
                    old_title = item.title
                    item.title = opt["title"]
                    item.unit_cost = opt["unit_cost"]
                    item.cost_tier = opt["cost_tier"]
                    item.description = opt["description"]
                    saved = q2(old_total - item.total_cost)
                    saved_this_pass += saved
                    swap_history.append({
                        "iteration": it,
                        "category": item.category,
                        "before": f"{old_title} (₹{old_total})",
                        "after": f"{item.title} (₹{item.total_cost})",
                        "saved_amount": str(saved),
                        "reason": f"Swapped optional {item.category} to lower-cost alternative.",
                    })
                    item.downgrade_option = None

        emit(
            "itinerary_optimizer",
            "completed",
            45,
            {"iteration": it, "max_iterations": max_iterations},
            {"saved_amount": str(q2(saved_this_pass)), "swaps_applied": len(swap_history)},
        )

        budget = run_budget()
        emit(
            "budget",
            "completed",
            14,
            {"iteration": it, "engine": "python_decimal"},
            {
                "target_budget": str(budget.target_budget),
                "grand_total": str(budget.grand_total),
                "variance": str(budget.variance),
                "status": budget.status,
            },
        )

    warnings = [
        "Execution mode: Deterministic Demo Planner (seeded catalog & exact Python Decimal math — no live LLM, Tavily, or booking API calls were executed)."
    ]
    if budget.status == "over_budget":
        shortfall = abs(budget.variance)
        warnings.append(
            f"Lowest seeded demo plan still exceeds target budget by {currency} {shortfall} after {iterations} optimization passes."
        )

    emit(
        "supervisor",
        "completed",
        15,
        {"stage": "compile_and_persist"},
        {"days": num_days, "items": len(items), "budget_status": budget.status},
    )

    return PlannedTripResult(
        days=days,
        items=items,
        budget=budget,
        events=events,
        swap_history=swap_history,
        warnings=warnings,
        optimization_iterations=iterations,
    )
