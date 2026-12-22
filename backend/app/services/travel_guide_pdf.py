"""Generate downloadable travel guides from persisted trip data."""

from __future__ import annotations

import math
from datetime import date
from decimal import Decimal
from html import escape
from io import BytesIO
from typing import Any
from urllib.parse import parse_qsl, quote, urlsplit

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.operations import BudgetEstimate, ResearchDocument
from app.models.trip import ItineraryDay, ItineraryItem, Trip

IVORY = colors.HexColor("#F8F3E8")
FOREST = colors.HexColor("#214A3A")
TERRACOTTA = colors.HexColor("#B65E45")
INK = colors.HexColor("#29332F")
MUTED = colors.HexColor("#68736D")
PALE_GREEN = colors.HexColor("#E9EEE8")
SENSITIVE_QUERY_KEYS = {
    "access_token",
    "api_key",
    "apikey",
    "auth",
    "auth_token",
    "authorization",
    "awsaccesskeyid",
    "client_secret",
    "credential",
    "key",
    "password",
    "policy",
    "secret",
    "session_id",
    "session",
    "signature",
    "sig",
    "token",
    "jwt",
}


class InvalidTripDataError(ValueError):
    """Raised when persisted trip fields cannot be represented consistently."""


def _safe_http_url(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip()
    if any(ord(character) < 32 for character in candidate):
        return None
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    if parsed.username or parsed.password:
        return None
    if any(
        key.casefold().replace("-", "_") in SENSITIVE_QUERY_KEYS
        or key.casefold().replace("-", "_").endswith(("_token", "_secret"))
        for key, _ in parse_qsl(parsed.query)
    ):
        return None
    return parsed._replace(fragment="").geturl()


def _text(value: object) -> str:
    text = str(value).replace("₹", "INR ")
    text = text.encode("cp1252", errors="replace").decode("cp1252")
    return escape(text, quote=False).replace("\r\n", "\n").replace("\n", "<br/>")


def _paragraph_link(label: str, url: str) -> str:
    return (
        f'<link href="{escape(url, quote=True)}" color="#214A3A">'
        f"<u>{_text(label)}</u></link>"
    )


def _metadata(item: ItineraryItem) -> dict[str, Any]:
    return item.metadata_json if isinstance(item.metadata_json, dict) else {}


def _is_selected(item: ItineraryItem) -> bool:
    return item.category != "transport" or bool(_metadata(item).get("is_selected", True))


def _item_address(item: ItineraryItem) -> str | None:
    for key in ("full_address", "address"):
        value = _metadata(item).get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _item_directions(item: ItineraryItem) -> str | None:
    for key in ("written_directions", "directions"):
        value = _metadata(item).get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _coordinates(item: ItineraryItem) -> tuple[float, float] | None:
    if item.latitude is None or item.longitude is None:
        return None
    latitude = float(item.latitude)
    longitude = float(item.longitude)
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        return None
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        return None
    return latitude, longitude


def _map_target(item: ItineraryItem) -> str | None:
    coordinates = _coordinates(item)
    if coordinates is not None:
        return f"{coordinates[0]:.6f},{coordinates[1]:.6f}"
    return _item_address(item) or (item.location_name.strip() if item.location_name else None)


def _maps_search_url(item: ItineraryItem) -> str | None:
    target = _map_target(item)
    if not target:
        return None
    return f"https://www.google.com/maps/search/?api=1&query={quote(target, safe='')}"


def _maps_directions_url(trip: Trip, item: ItineraryItem) -> str | None:
    target = _map_target(item)
    if not target or not trip.origin_city.strip():
        return None
    origin = quote(trip.origin_city.strip(), safe="")
    destination = quote(target, safe="")
    return (
        "https://www.google.com/maps/dir/?api=1"
        f"&origin={origin}&destination={destination}"
    )


def _currency(value: Decimal, currency: str) -> str:
    return f"{currency.upper()} {value:,.2f}"


def _date_label(value: date | None) -> str:
    return value.strftime("%A, %d %B %Y") if value else "Date not saved"


def _make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "CoverKicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=TERRACOTTA,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName="Times-Bold",
            fontSize=36,
            leading=42,
            textColor=FOREST,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontName="Times-Italic",
            fontSize=15,
            leading=21,
            textColor=INK,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "section": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading1"],
            fontName="Times-Bold",
            fontSize=21,
            leading=25,
            textColor=FOREST,
            spaceBefore=8,
            spaceAfter=6,
        ),
        "day": ParagraphStyle(
            "DayHeading",
            parent=base["Heading1"],
            fontName="Times-Bold",
            fontSize=18,
            leading=22,
            textColor=FOREST,
            spaceBefore=12,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "item": ParagraphStyle(
            "ItemHeading",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=INK,
            spaceBefore=7,
            spaceAfter=2,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "GuideBody",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=INK,
            spaceAfter=4,
        ),
        "small": ParagraphStyle(
            "GuideSmall",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=MUTED,
            spaceAfter=3,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
        ),
        "table_body": ParagraphStyle(
            "TableBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=INK,
        ),
        "table_right": ParagraphStyle(
            "TableRight",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=INK,
            alignment=TA_RIGHT,
        ),
        "center": ParagraphStyle(
            "Center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=INK,
            alignment=TA_CENTER,
        ),
    }


def _draw_page(canvas_obj: canvas.Canvas, doc: SimpleDocTemplate) -> None:
    width, height = A4
    canvas_obj.saveState()
    canvas_obj.setFillColor(IVORY)
    canvas_obj.rect(0, 0, width, height, fill=1, stroke=0)
    canvas_obj.setStrokeColor(TERRACOTTA)
    canvas_obj.setLineWidth(0.7)
    canvas_obj.line(18 * mm, 16 * mm, width - 18 * mm, 16 * mm)
    canvas_obj.setFont("Helvetica", 7.5)
    canvas_obj.setFillColor(MUTED)
    canvas_obj.drawString(18 * mm, 10.5 * mm, "TRIPWISE  /  PERSONAL TRAVEL GUIDE")
    canvas_obj.drawRightString(width - 18 * mm, 10.5 * mm, f"{doc.page}")
    canvas_obj.restoreState()


def _section(title: str, styles: dict[str, ParagraphStyle]) -> list[object]:
    return [
        Paragraph(_text(title), styles["section"]),
        HRFlowable(width="100%", thickness=1, color=TERRACOTTA, spaceAfter=8),
    ]


def _item_links(trip: Trip, item: ItineraryItem) -> str:
    links: list[str] = []
    map_url = _maps_search_url(item)
    directions_url = _maps_directions_url(trip, item)
    source_url = _safe_http_url(item.source_url)
    if map_url:
        links.append(_paragraph_link("Google Maps location", map_url))
    if directions_url:
        links.append(_paragraph_link("Directions", directions_url))
    if source_url:
        links.append(_paragraph_link("Saved source / booking link", source_url))
    return "  |  ".join(links)


def _append_item(
    story: list[object],
    trip: Trip,
    item: ItineraryItem,
    styles: dict[str, ParagraphStyle],
    *,
    show_cost: bool = True,
) -> None:
    story.append(Paragraph(_text(item.title), styles["item"]))
    details: list[str] = []
    if item.start_time is not None:
        details.append(f"Time: {_text(item.start_time.strftime('%H:%M'))}")
    if item.duration_minutes is not None:
        details.append(f"Duration: {_text(item.duration_minutes)} minutes")
    if show_cost:
        details.append(f"Saved cost: {_text(_currency(item.total_cost, trip.currency))}")
    story.append(
        Paragraph(
            "  |  ".join(details) if details else "Timing details not saved.",
            styles["small"],
        )
    )

    location = item.location_name.strip() if item.location_name else None
    address = _item_address(item)
    coordinates = _coordinates(item)
    story.append(
        Paragraph(
            f"Location: {_text(location) if location else 'Not saved.'}"
            f" | Full address: {_text(address) if address else 'Not saved.'}",
            styles["body"],
        )
    )
    if coordinates is not None:
        story.append(
            Paragraph(
                f"Coordinates: {_text(f'{coordinates[0]:.6f}, {coordinates[1]:.6f}')}",
                styles["small"],
            )
        )
    description = item.description.strip() if item.description else None
    story.append(
        Paragraph(
            _text(description) if description else "Description not saved.",
            styles["body"],
        )
    )
    written_directions = _item_directions(item)
    if written_directions:
        story.append(Paragraph(f"Written directions: {_text(written_directions)}", styles["body"]))
    links = _item_links(trip, item)
    if links:
        story.append(Paragraph(links, styles["small"]))


def _build_budget_table(
    trip: Trip, budget: BudgetEstimate, styles: dict[str, ParagraphStyle]
) -> Table:
    rows = [
        [
            Paragraph("Category", styles["table_header"]),
            Paragraph("Amount", styles["table_header"]),
        ],
        [
            Paragraph("Accommodation", styles["table_body"]),
            Paragraph(_currency(budget.accommodation_total, trip.currency), styles["table_right"]),
        ],
        [
            Paragraph("Transportation (selected options only)", styles["table_body"]),
            Paragraph(_currency(budget.transport_total, trip.currency), styles["table_right"]),
        ],
        [
            Paragraph("Food &amp; dining", styles["table_body"]),
            Paragraph(_currency(budget.food_total, trip.currency), styles["table_right"]),
        ],
        [
            Paragraph("Activities", styles["table_body"]),
            Paragraph(_currency(budget.activities_total, trip.currency), styles["table_right"]),
        ],
        [
            Paragraph("Contingency", styles["table_body"]),
            Paragraph(_currency(budget.contingency_total, trip.currency), styles["table_right"]),
        ],
        [
            Paragraph("<b>Grand total</b>", styles["table_body"]),
            Paragraph(f"<b>{_currency(budget.grand_total, trip.currency)}</b>", styles["table_right"]),
        ],
        [
            Paragraph(f"Per person ({trip.traveler_count} travellers)", styles["table_body"]),
            Paragraph(_currency(budget.per_person_total, trip.currency), styles["table_right"]),
        ],
    ]
    table = Table(rows, colWidths=[116 * mm, 48 * mm], repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_GREEN]),
                ("LINEBELOW", (0, 0), (-1, 0), 0.8, TERRACOTTA),
                ("LINEABOVE", (0, 6), (-1, 6), 0.8, TERRACOTTA),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D7D1C6")),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E0DBD1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def _research_links(
    days: list[ItineraryDay], documents: list[ResearchDocument]
) -> list[tuple[str, str]]:
    links: dict[str, str] = {}
    for day in days:
        for item in day.items:
            url = _safe_http_url(item.source_url)
            if url:
                links.setdefault(url, item.title)
    for document in documents:
        url = _safe_http_url(document.source_url)
        if url:
            links.setdefault(url, document.title)
    return [(label, url) for url, label in links.items()]


def build_travel_guide_pdf(
    trip: Trip,
    days: list[ItineraryDay],
    budget: BudgetEstimate,
    research_documents: list[ResearchDocument] | None = None,
) -> bytes:
    """Render a premium-styled PDF using only the supplied persisted trip records."""
    if trip.end_date < trip.start_date:
        raise InvalidTripDataError("Trip end date must not precede its start date.")

    styles = _make_styles()
    duration_days = (trip.end_date - trip.start_date).days + 1
    nights = max(0, (trip.end_date - trip.start_date).days)
    ordered_days = sorted(days, key=lambda day: day.day_number)
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=22 * mm,
        bottomMargin=24 * mm,
        title=f"{trip.destination_name} Travel Guide",
        author="TripWise",
        subject="Saved itinerary and trip budget",
    )
    story: list[object] = [
        Spacer(1, 30 * mm),
        Paragraph("TRIPWISE  /  PERSONAL EDITION", styles["cover_kicker"]),
        Paragraph(_text(trip.destination_name), styles["cover_title"]),
        Paragraph("Your considered guide to the journey", styles["cover_subtitle"]),
        Spacer(1, 4 * mm),
        HRFlowable(width="22%", thickness=2, color=TERRACOTTA, hAlign="CENTER", spaceAfter=18),
        Paragraph(_text(trip.title), styles["cover_subtitle"]),
        Spacer(1, 12 * mm),
    ]

    overview = [
        ["FROM", "TRAVELLERS", "DURATION", "TRIP NIGHTS"],
        [
            trip.origin_city,
            str(trip.traveler_count),
            f"{duration_days} days",
            str(nights),
        ],
    ]
    overview_table = Table(overview, colWidths=[41 * mm] * 4, hAlign="CENTER")
    overview_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Times-Roman"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.5, TERRACOTTA),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, TERRACOTTA),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.extend(
        [
            overview_table,
            Spacer(1, 10 * mm),
            Paragraph(
                f"{_text(_date_label(trip.start_date))} to "
                f"{_text(_date_label(trip.end_date))}",
                styles["center"],
            ),
            PageBreak(),
        ]
    )

    story.extend(_section("Trip overview", styles))
    story.append(
        Paragraph(
            f"<b>Destination:</b> {_text(trip.destination_name)}"
            f" &nbsp;&nbsp; <b>Origin:</b> {_text(trip.origin_city)}",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            f"<b>Travel dates:</b> {_text(_date_label(trip.start_date))} to "
            f"{_text(_date_label(trip.end_date))} ({duration_days} days, {nights} nights)"
            f" &nbsp;&nbsp; <b>Travellers:</b> {trip.traveler_count}",
            styles["body"],
        )
    )
    if trip.destination is not None:
        region = ", ".join(
            value
            for value in (trip.destination.state_or_region, trip.destination.country)
            if value
        )
        if region:
            story.append(Paragraph(_text(region), styles["small"]))
        if trip.destination.summary:
            story.append(Paragraph(_text(trip.destination.summary), styles["body"]))

    story.extend(_section("Accommodation", styles))
    stays = [
        item
        for day in ordered_days
        for item in day.items
        if item.category == "accommodation"
    ]
    if not stays:
        story.append(Paragraph("No accommodation details were saved.", styles["body"]))
    for stay in stays:
        _append_item(story, trip, stay, styles)
        metadata = _metadata(stay)
        check_in = metadata.get("check_in_date")
        check_out = metadata.get("check_out_date")
        stay_nights = metadata.get("stay_nights")
        stay_nights_label = (
            str(stay_nights)
            if isinstance(stay_nights, int) and stay_nights >= 0
            else "Not saved"
        )
        story.append(
            Paragraph(
                f"Check-in: {_text(check_in) if check_in else 'Not saved'}"
                f" | Check-out: {_text(check_out) if check_out else 'Not saved'}"
                f" | Nights: {stay_nights_label}",
                styles["small"],
            )
        )
    story.append(
        Paragraph(
            "Accommodation is shown as a stay and included once in the trip-level budget; "
            "it is not treated as a daily activity.",
            styles["small"],
        )
    )

    story.extend(_section("Transportation options", styles))
    transport_items = [
        (day.day_number, item)
        for day in ordered_days
        for item in day.items
        if item.category == "transport"
    ]
    selected_transport = [(day_no, item) for day_no, item in transport_items if _is_selected(item)]
    alternatives = [(day_no, item) for day_no, item in transport_items if not _is_selected(item)]
    if not selected_transport:
        story.append(
            Paragraph(
                "No selected transportation option was saved. Any listed alternatives are not "
                "included in the trip budget.",
                styles["body"],
            )
        )
    for day_no, option in selected_transport:
        story.append(Paragraph(f"Selected | Day {day_no}: {_text(option.title)}", styles["item"]))
        story.append(
            Paragraph(
                f"Saved cost: {_text(_currency(option.total_cost, trip.currency))}",
                styles["small"],
            )
        )
        if option.description:
            story.append(Paragraph(_text(option.description), styles["body"]))
        links = _item_links(trip, option)
        if links:
            story.append(Paragraph(links, styles["small"]))
    if alternatives:
        story.append(Paragraph("Other saved options (not selected or budgeted)", styles["item"]))
        for day_no, option in alternatives:
            story.append(
                Paragraph(
                    f"Day {day_no}: {_text(option.title)} — "
                    f"{_text(_currency(option.total_cost, trip.currency))}; "
                    "alternative only, excluded from totals.",
                    styles["body"],
                )
            )
            links = _item_links(trip, option)
            if links:
                story.append(Paragraph(links, styles["small"]))

    story.extend(_section("Trip budget", styles))
    story.append(_build_budget_table(trip, budget, styles))
    story.append(
        Paragraph(
            f"Budget status: {_text(budget.status.replace('_', ' '))}. "
            f"Target: {_text(_currency(budget.target_budget, trip.currency))}; "
            f"variance: {_text(_currency(budget.variance, trip.currency))}.",
            styles["small"],
        )
    )

    story.append(PageBreak())
    story.extend(_section("Day-by-day itinerary", styles))
    if not ordered_days:
        story.append(Paragraph("No daily itinerary data has been saved.", styles["body"]))
    for day in ordered_days:
        theme = day.theme_title or f"Day {day.day_number}"
        story.append(Paragraph(f"Day {day.day_number} | {_text(theme)}", styles["day"]))
        story.append(Paragraph(_text(_date_label(day.calendar_date)), styles["small"]))
        if day.notes:
            story.append(Paragraph(_text(day.notes), styles["body"]))

        day_items = [
            item
            for item in sorted(day.items, key=lambda value: (value.sort_order, str(value.start_time or "")))
            if item.category != "accommodation"
            and (item.category != "transport" or _is_selected(item))
        ]
        if not day_items:
            story.append(Paragraph("No itinerary items were saved for this day.", styles["body"]))
        for item in day_items:
            _append_item(
                story,
                trip,
                item,
                styles,
                show_cost=item.category != "transport",
            )
        story.append(Spacer(1, 3 * mm))

    story.extend(_section("Research and booking links", styles))
    links = _research_links(ordered_days, research_documents or [])
    if not links:
        story.append(Paragraph("No research or booking source URLs were saved.", styles["body"]))
    for label, url in links:
        story.append(
            Paragraph(
                f"{_text(label)} — {_paragraph_link(url, url)}",
                styles["body"],
            )
        )

    story.extend(_section("Offline navigation notes", styles))
    story.append(
        Paragraph(
            "This PDF preserves the itinerary descriptions, saved location names, addresses, "
            "coordinates and written directions that were available at export time. Missing "
            "details are identified rather than inferred. Google Maps and external source or "
            "booking links require an internet connection. No static map image is embedded.",
            styles["body"],
        )
    )

    def uncompressed_canvas(*args: Any, **kwargs: Any) -> canvas.Canvas:
        kwargs["pageCompression"] = 0
        return canvas.Canvas(*args, **kwargs)

    document.build(
        story,
        onFirstPage=_draw_page,
        onLaterPages=_draw_page,
        canvasmaker=uncompressed_canvas,
    )
    return output.getvalue()
