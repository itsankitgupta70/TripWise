"""Deterministic Python budget engine using exact Decimal arithmetic (zero LLM math)."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")


def q2(value: Decimal | float | str) -> Decimal:
    """Round any numeric value deterministically to 2 decimal places."""
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class BudgetLineItem:
    category: str  # transport | accommodation | food | activity
    unit_cost: Decimal
    quantity: int = 1

    @property
    def line_total(self) -> Decimal:
        return q2(q2(self.unit_cost) * Decimal(self.quantity))


@dataclass(frozen=True)
class BudgetSummary:
    currency: str
    target_budget: Decimal
    transport_total: Decimal
    accommodation_total: Decimal
    food_total: Decimal
    activities_total: Decimal
    subtotal: Decimal
    contingency_percent: Decimal
    contingency_total: Decimal
    grand_total: Decimal
    variance: Decimal  # target - grand_total (>= 0 means within budget)
    per_person_total: Decimal
    status: str  # within_budget | over_budget


def normalize_total_budget(
    amount: Decimal | float | str,
    budget_scope: str,
    traveler_count: int,
) -> Decimal:
    """Convert entered budget explicitly into TOTAL group budget (never confuse scopes)."""
    if traveler_count < 1:
        raise ValueError("traveler_count must be at least 1")
    amt = q2(amount)
    if amt <= Decimal("0.00"):
        raise ValueError("budget amount must be greater than zero")
    scope = (budget_scope or "total").strip().lower()
    if scope == "per_person":
        return q2(amt * Decimal(traveler_count))
    if scope == "total":
        return amt
    raise ValueError(f"Unsupported budget_scope: {budget_scope}")


def compute_available_planned_spend(
    total_budget: Decimal | float | str,
    contingency_percent: Decimal | float | str = Decimal(5),
) -> Decimal:
    """Reserve contingency BEFORE allocating spend: available = B / (1 + pct/100)."""
    target = q2(total_budget)
    pct = q2(contingency_percent)
    divisor = Decimal(1) + (pct / Decimal(100))
    return q2(target / divisor)


def analyze_budget_shortfall(
    summary: BudgetSummary,
) -> dict[str, object]:
    """Identify exact shortfall and largest expense categories for the optimizer loop."""
    categories = [
        ("accommodation", summary.accommodation_total),
        ("transport", summary.transport_total),
        ("food", summary.food_total),
        ("activity", summary.activities_total),
    ]
    categories.sort(key=lambda pair: pair[1], reverse=True)
    shortfall = q2(abs(summary.variance)) if summary.status == "over_budget" else Decimal("0.00")
    largest_cat, largest_amt = categories[0]
    suggestions: list[str] = []
    if summary.status == "over_budget":
        suggestions.append(
            f"Reduce {largest_cat} (currently {summary.currency} {largest_amt}) first — it is the largest expense."
        )
        suggestions.append(
            f"Total cap is {summary.currency} {summary.target_budget}; shortfall including {summary.contingency_percent}% contingency is {summary.currency} {shortfall}."
        )
        suggestions.append(
            "Consider hostels/dormitories, shared public transport, fewer paid attractions, or a shorter duration."
        )
    return {
        "status": summary.status,
        "shortfall": str(shortfall),
        "largest_category": largest_cat,
        "largest_amount": str(largest_amt),
        "ranked_categories": [{"category": c, "amount": str(a)} for c, a in categories],
        "suggestions": suggestions,
    }


def calculate_budget(
    items: Iterable[BudgetLineItem],
    *,
    target_budget: Decimal | float | str,
    traveler_count: int,
    currency: str = "INR",
    contingency_percent: Decimal | float | str = Decimal(5),
) -> BudgetSummary:
    """Compute exact category subtotals, contingency buffer, variance, and per-person split."""
    if traveler_count < 1:
        raise ValueError("traveler_count must be at least 1")

    target = q2(target_budget)
    if target <= Decimal("0.00"):
        raise ValueError("target_budget must be greater than zero")

    pct = q2(contingency_percent)
    if pct < Decimal("0.00") or pct > Decimal("25.00"):
        raise ValueError("contingency_percent must be between 0 and 25")

    totals = {
        "transport": Decimal("0.00"),
        "accommodation": Decimal("0.00"),
        "food": Decimal("0.00"),
        "activity": Decimal("0.00"),
    }
    for item in items:
        if item.category not in totals:
            raise ValueError(f"Unknown budget category: {item.category}")
        totals[item.category] = q2(totals[item.category] + item.line_total)

    subtotal = q2(sum(totals.values(), Decimal("0.00")))
    contingency_total = q2(subtotal * (pct / Decimal(100)))
    grand_total = q2(subtotal + contingency_total)
    variance = q2(target - grand_total)
    per_person = q2(grand_total / Decimal(traveler_count))
    status = "within_budget" if variance >= Decimal("0.00") else "over_budget"

    return BudgetSummary(
        currency=currency.upper(),
        target_budget=target,
        transport_total=totals["transport"],
        accommodation_total=totals["accommodation"],
        food_total=totals["food"],
        activities_total=totals["activity"],
        subtotal=subtotal,
        contingency_percent=pct,
        contingency_total=contingency_total,
        grand_total=grand_total,
        variance=variance,
        per_person_total=per_person,
        status=status,
    )
