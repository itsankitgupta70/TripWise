"""MVP endpoints for destinations, trips, deterministic planning, and budget explorer."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import CurrentOwner, verify_trip_ownership
from app.db.base import utcnow
from app.db.session import get_db
from app.models.operations import (
    AgentExecutionRecord,
    AgentRun,
    BudgetEstimate,
    ResearchDocument,
)
from app.models.trip import Destination, ItineraryDay, ItineraryItem, Trip
from app.models.user import User
from app.schemas.mvp import (
    AgentExecutionRecordOut,
    AgentRunOut,
    BudgetBreakdownResponse,
    BudgetEstimateOut,
    CreateTripRequest,
    DestinationOut,
    ItineraryDayOut,
    ItineraryItemOut,
    RecalculateBudgetRequest,
    TripDetailOut,
    TripSummaryOut,
    UpdateItemRequest,
)
from app.services.budget_engine import BudgetLineItem, calculate_budget, q2
from app.services.demo_planner import (
    CATALOG_DESTINATIONS,
    DESTINATION_BY_KEY,
    generate_deterministic_demo_plan,
)
from app.services.llm_agent_planner import RealPlannedItem, generate_real_llm_plan
from app.services.llm_service import AllProvidersFailedError
from app.services.travel_guide_pdf import InvalidTripDataError, build_travel_guide_pdf

router = APIRouter(tags=["mvp"])

DEMO_USER_EMAIL = "demo@tripwise.local"


def _get_or_create_demo_user(db: Session) -> User:
    """Single persisted academic demo owner (avoids auth blocker during exam sprint)."""
    user = db.execute(select(User).where(User.email == DEMO_USER_EMAIL)).scalar_one_or_none()
    if user is None:
        user = User(
            email=DEMO_USER_EMAIL,
            password_hash="demo-sprint-no-login",
            full_name="Academic Demo Reviewer",
            role="demo",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def _resolve_image_url(destination_name: str) -> str:
    low = destination_name.strip().lower()
    for key, dest in DESTINATION_BY_KEY.items():
        if key in low or low in key:
            return str(dest["image_url"])
    return "/images/hero-udaipur.webp"


def _latest_budget(db: Session, trip_id: UUID) -> BudgetEstimate | None:
    return db.execute(
        select(BudgetEstimate)
        .where(BudgetEstimate.trip_id == trip_id)
        .order_by(BudgetEstimate.version.desc())
        .limit(1)
    ).scalar_one_or_none()


def _latest_agent_run(db: Session, trip_id: UUID) -> AgentRun | None:
    return db.execute(
        select(AgentRun)
        .options(selectinload(AgentRun.records))
        .where(AgentRun.trip_id == trip_id)
        .order_by(AgentRun.started_at.desc())
        .limit(1)
    ).scalar_one_or_none()


def _item_metadata(item: ItineraryItem) -> dict[str, Any]:
    return item.metadata_json or {}


def _item_is_selected(item: ItineraryItem) -> bool:
    if item.category != "transport":
        return True
    return bool(_item_metadata(item).get("is_selected", True))


def _item_allocation_scope(item: ItineraryItem) -> str:
    scope = _item_metadata(item).get("allocation_scope")
    if scope in {"daily", "trip"}:
        return scope
    return "trip" if item.category == "accommodation" else "daily"


def _metadata_date(value: object, fallback: date | None) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return fallback
    return fallback


def _recalculate_and_persist_budget(
    db: Session,
    trip: Trip,
    *,
    target_budget: Decimal | None = None,
    contingency_percent: Decimal = Decimal(5),
    agent_run_id: UUID | None = None,
) -> BudgetEstimate:
    items = db.execute(
        select(ItineraryItem)
        .join(ItineraryDay, ItineraryItem.day_id == ItineraryDay.id)
        .where(ItineraryDay.trip_id == trip.id)
    ).scalars().all()

    effective_target = q2(target_budget) if target_budget is not None else q2(trip.total_budget)
    summary = calculate_budget(
        [
            BudgetLineItem(category=i.category, unit_cost=i.unit_cost, quantity=i.quantity)
            for i in items
            if _item_is_selected(i)
        ],
        target_budget=effective_target,
        traveler_count=trip.traveler_count,
        currency=trip.currency,
        contingency_percent=contingency_percent,
    )

    max_ver = db.execute(
        select(func.coalesce(func.max(BudgetEstimate.version), 0)).where(
            BudgetEstimate.trip_id == trip.id
        )
    ).scalar_one()

    est = BudgetEstimate(
        trip_id=trip.id,
        agent_run_id=agent_run_id,
        currency=summary.currency,
        target_budget=summary.target_budget,
        transport_total=summary.transport_total,
        accommodation_total=summary.accommodation_total,
        food_total=summary.food_total,
        activities_total=summary.activities_total,
        contingency_total=summary.contingency_total,
        grand_total=summary.grand_total,
        variance=summary.variance,
        per_person_total=summary.per_person_total,
        status=summary.status,
        version=int(max_ver) + 1,
    )
    db.add(est)
    if target_budget is not None:
        trip.total_budget = effective_target
    db.commit()
    db.refresh(est)
    return est


def _serialize_trip_detail(db: Session, trip: Trip) -> TripDetailOut:
    days = db.execute(
        select(ItineraryDay)
        .options(selectinload(ItineraryDay.items))
        .where(ItineraryDay.trip_id == trip.id)
        .order_by(ItineraryDay.day_number.asc())
    ).scalars().all()

    day_outs: list[ItineraryDayOut] = []
    for day in days:
        sorted_items = sorted(day.items, key=lambda x: (x.sort_order, str(x.start_time or "")))
        serialized_items: list[ItineraryItemOut] = []
        for item in sorted_items:
            metadata = _item_metadata(item)
            stay_nights = metadata.get("stay_nights")
            if item.category == "accommodation":
                if not isinstance(stay_nights, int) or stay_nights < 1:
                    stay_nights = max(1, (trip.end_date - trip.start_date).days)
            else:
                stay_nights = None
            serialized_items.append(
                ItineraryItemOut.model_validate(item).model_copy(
                    update={
                        "allocation_scope": _item_allocation_scope(item),
                        "is_selected": _item_is_selected(item),
                        "check_in_date": (
                            _metadata_date(metadata.get("check_in_date"), trip.start_date)
                            if item.category == "accommodation"
                            else None
                        ),
                        "check_out_date": (
                            _metadata_date(metadata.get("check_out_date"), trip.end_date)
                            if item.category == "accommodation"
                            else None
                        ),
                        "stay_nights": stay_nights,
                    }
                )
            )
        day_outs.append(
            ItineraryDayOut(
                id=day.id,
                day_number=day.day_number,
                calendar_date=day.calendar_date,
                theme_title=day.theme_title,
                notes=day.notes,
                items=serialized_items,
            )
        )

    latest_b = _latest_budget(db, trip.id)
    latest_run = _latest_agent_run(db, trip.id)
    run_out = None
    if latest_run is not None:
        sorted_recs = sorted(latest_run.records, key=lambda r: r.event_seq)
        run_out = AgentRunOut(
            id=latest_run.id,
            trip_id=latest_run.trip_id,
            status=latest_run.status,
            optimization_iterations=latest_run.optimization_iterations,
            swap_history=latest_run.swap_history,
            warnings=latest_run.warnings,
            error_message=latest_run.error_message,
            started_at=latest_run.started_at,
            completed_at=latest_run.completed_at,
            records=[AgentExecutionRecordOut.model_validate(r) for r in sorted_recs],
        )

    return TripDetailOut(
        id=trip.id,
        title=trip.title,
        origin_city=trip.origin_city,
        destination_name=trip.destination_name,
        start_date=trip.start_date,
        end_date=trip.end_date,
        traveler_count=trip.traveler_count,
        total_budget=trip.total_budget,
        currency=trip.currency,
        pace=trip.pace,
        dietary_preferences=trip.dietary_preferences or [],
        interests=trip.interests or [],
        status=trip.status,
        created_at=trip.created_at,
        updated_at=trip.updated_at,
        image_url=_resolve_image_url(trip.destination_name),
        latest_budget=BudgetEstimateOut.model_validate(latest_b) if latest_b else None,
        days=day_outs,
        latest_agent_run=run_out,
    )


@router.get("/destinations", response_model=list[DestinationOut])
def list_destinations(db: Session = Depends(get_db)) -> list[DestinationOut]:
    rows = db.execute(select(Destination).order_by(Destination.name.asc())).scalars().all()
    if rows:
        return [DestinationOut.model_validate(r) for r in rows]
    return [DestinationOut(**d) for d in CATALOG_DESTINATIONS]


@router.get("/trips", response_model=list[TripSummaryOut])
def list_trips(
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> list[TripSummaryOut]:
    if owner.user is not None:
        stmt = (
            select(Trip)
            .where(Trip.user_id == owner.user.id)
            .order_by(Trip.updated_at.desc())
        )
    else:
        assert owner.guest_session is not None
        stmt = (
            select(Trip)
            .where(Trip.guest_session_id == owner.guest_session.id)
            .order_by(Trip.updated_at.desc())
        )
    trips = db.execute(stmt).scalars().all()
    results: list[TripSummaryOut] = []
    for trip in trips:
        latest_b = _latest_budget(db, trip.id)
        results.append(
            TripSummaryOut(
                id=trip.id,
                title=trip.title,
                origin_city=trip.origin_city,
                destination_name=trip.destination_name,
                start_date=trip.start_date,
                end_date=trip.end_date,
                traveler_count=trip.traveler_count,
                total_budget=trip.total_budget,
                currency=trip.currency,
                pace=trip.pace,
                dietary_preferences=trip.dietary_preferences or [],
                interests=trip.interests or [],
                status=trip.status,
                created_at=trip.created_at,
                updated_at=trip.updated_at,
                image_url=_resolve_image_url(trip.destination_name),
                latest_budget=BudgetEstimateOut.model_validate(latest_b) if latest_b else None,
            )
        )
    return results


@router.post("/trips", response_model=TripDetailOut, status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: CreateTripRequest,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> TripDetailOut:
    num_days = (payload.end_date - payload.start_date).days + 1
    title = (payload.title or f"{payload.destination_name} · {num_days}-Day Journey").strip()

    trip = Trip(
        user_id=owner.user.id if owner.user is not None else None,
        guest_session_id=owner.guest_session.id if owner.guest_session is not None else None,
        title=title,
        origin_city=payload.origin_city.strip(),
        destination_name=payload.destination_name.strip(),
        start_date=payload.start_date,
        end_date=payload.end_date,
        traveler_count=payload.traveler_count,
        total_budget=q2(payload.total_budget),
        currency=payload.currency,
        pace=payload.pace,
        dietary_preferences=payload.dietary_preferences,
        interests=payload.interests,
        status="draft",
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return _serialize_trip_detail(db, trip)


@router.get("/trips/{trip_id}", response_model=TripDetailOut)
def get_trip(
    trip_id: UUID,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> TripDetailOut:
    trip = verify_trip_ownership(trip_id, owner, db)
    return _serialize_trip_detail(db, trip)


@router.delete("/trips/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(
    trip_id: UUID,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> Response:
    trip = verify_trip_ownership(trip_id, owner, db)
    db.delete(trip)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/trips/{trip_id}/plan", response_model=TripDetailOut)
def plan_trip(
    trip_id: UUID,
    owner: CurrentOwner,
    mode: str = "llm",
    provider: str | None = None,
    db: Session = Depends(get_db),
) -> TripDetailOut:
    """Execute real multi-provider LLM 9-agent planning and persist to PostgreSQL.

    Never silently falls back to demo content when LLM providers fail.
    Pass `?mode=demo` explicitly if deterministic demo planning is desired.
    """
    trip = verify_trip_ownership(trip_id, owner, db)

    settings = get_settings()
    is_demo = mode.strip().lower() == "demo"

    # Collect existing user-locked items so re-planning NEVER replaces them
    existing_days = db.execute(
        select(ItineraryDay)
        .options(selectinload(ItineraryDay.items))
        .where(ItineraryDay.trip_id == trip.id)
    ).scalars().all()
    preserved_locked: list[RealPlannedItem] = []
    for d in existing_days:
        for it in d.items:
            if it.is_locked:
                preserved_locked.append(
                    RealPlannedItem(
                        day_number=d.day_number,
                        sort_order=it.sort_order,
                        category=it.category,
                        title=it.title,
                        description=it.description or "",
                        start_time=it.start_time,
                        duration_minutes=it.duration_minutes or 60,
                        location_name=it.location_name or trip.destination_name,
                        unit_cost=q2(it.unit_cost),
                        quantity=it.quantity,
                        cost_tier=it.cost_tier or "user_locked",
                        provenance=it.provenance,
                        source_url=it.source_url,
                        is_locked=True,
                        allocation_scope=_item_allocation_scope(it),
                        is_selected=_item_is_selected(it),
                        check_in_date=_metadata_date(
                            _item_metadata(it).get("check_in_date"), trip.start_date
                        ),
                        check_out_date=_metadata_date(
                            _item_metadata(it).get("check_out_date"), trip.end_date
                        ),
                        stay_nights=(
                            _item_metadata(it).get("stay_nights")
                            if isinstance(_item_metadata(it).get("stay_nights"), int)
                            else max(1, (trip.end_date - trip.start_date).days)
                            if it.category == "accommodation"
                            else None
                        ),
                    )
                )

    if is_demo:
        result = generate_deterministic_demo_plan(
            destination_name=trip.destination_name,
            start_date=trip.start_date,
            end_date=trip.end_date,
            traveler_count=trip.traveler_count,
            target_budget=trip.total_budget,
            currency=trip.currency,
            contingency_percent=Decimal(str(settings.default_contingency_percent)),
            pace=trip.pace,
            dietary_preferences=trip.dietary_preferences or [],
        )
        exec_mode = "deterministic_demo"
    else:
        run_started = utcnow()
        try:
            result = generate_real_llm_plan(
                origin_city=trip.origin_city,
                destination_name=trip.destination_name,
                start_date=trip.start_date,
                end_date=trip.end_date,
                traveler_count=trip.traveler_count,
                target_budget=trip.total_budget,
                currency=trip.currency,
                contingency_percent=Decimal(str(settings.default_contingency_percent)),
                pace=trip.pace,
                dietary_preferences=trip.dietary_preferences or [],
                interests=trip.interests or [],
                only_provider=provider,
                locked_items=preserved_locked,
            )
            exec_mode = "real_llm"
        except (AllProvidersFailedError, ValueError) as exc:
            # Persist honest failed agent_run record in PostgreSQL (never fake success!)
            failed_run = AgentRun(
                trip_id=trip.id,
                status="failed",
                optimization_iterations=0,
                swap_history=[],
                warnings=["All real LLM attempts failed; no deterministic fallback was used."],
                error_message=str(exc),
                started_at=run_started,
                completed_at=utcnow(),
            )
            db.add(failed_run)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from exc

    # Persist real web research documents (deduplicated within batch AND against DB)
    research_bundle = getattr(result, "research_bundle", None)
    if research_bundle is not None and research_bundle.results:
        seen_hashes: set[str] = set()
        for r_item in research_bundle.results:
            c_hash = r_item.content_hash()
            if c_hash in seen_hashes:
                continue
            seen_hashes.add(c_hash)
            exists = db.execute(
                select(ResearchDocument.id).where(ResearchDocument.content_hash == c_hash)
            ).scalar_one_or_none()
            if exists is None:
                db.add(
                    ResearchDocument(
                        destination_id=trip.destination_id,
                        title=r_item.name[:220],
                        source_type="web_researched",
                        source_url=r_item.source_url,
                        content_hash=c_hash,
                    )
                )

    # Clear previous generated days for clean idempotent re-plan
    for d in existing_days:
        db.delete(d)
    db.flush()

    day_map: dict[int, ItineraryDay] = {}
    for d_data in result.days:
        day_obj = ItineraryDay(
            trip_id=trip.id,
            day_number=d_data["day_number"],
            calendar_date=d_data["calendar_date"],
            theme_title=d_data["theme_title"],
            notes=d_data["notes"],
        )
        db.add(day_obj)
        db.flush()
        day_map[day_obj.day_number] = day_obj

    for item in result.items:
        day_obj = day_map[item.day_number]
        db.add(
            ItineraryItem(
                day_id=day_obj.id,
                sort_order=item.sort_order,
                category=item.category,
                title=item.title,
                description=item.description,
                start_time=item.start_time,
                duration_minutes=item.duration_minutes,
                location_name=item.location_name,
                latitude=getattr(item, "latitude", None),
                longitude=getattr(item, "longitude", None),
                unit_cost=q2(item.unit_cost),
                quantity=item.quantity,
                total_cost=item.total_cost,
                cost_tier=item.cost_tier,
                provenance=item.provenance,
                source_url=getattr(item, "source_url", None),
                is_locked=bool(getattr(item, "is_locked", False)),
                metadata_json={
                    "execution_mode": exec_mode,
                    "allocation_scope": item.allocation_scope,
                    "is_selected": item.is_selected,
                    **(
                        {
                            "check_in_date": item.check_in_date.isoformat(),
                            "check_out_date": item.check_out_date.isoformat(),
                            "stay_nights": item.stay_nights,
                        }
                        if item.category == "accommodation"
                        and item.check_in_date is not None
                        and item.check_out_date is not None
                        and item.stay_nights is not None
                        else {}
                    ),
                },
            )
        )

    run = AgentRun(
        trip_id=trip.id,
        status="completed",
        optimization_iterations=result.optimization_iterations,
        swap_history=result.swap_history,
        warnings=result.warnings,
        started_at=utcnow(),
        completed_at=utcnow(),
    )
    db.add(run)
    db.flush()

    for ev in result.events:
        db.add(
            AgentExecutionRecord(
                agent_run_id=run.id,
                event_seq=ev.event_seq,
                agent_name=ev.agent_name,
                attempt_number=1,
                status=ev.status,
                duration_ms=ev.duration_ms,
                input_summary=ev.input_summary,
                output_summary=ev.output_summary,
            )
        )

    trip.status = "planned"
    db.commit()
    db.refresh(trip)

    _recalculate_and_persist_budget(
        db,
        trip,
        contingency_percent=Decimal(str(settings.default_contingency_percent)),
        agent_run_id=run.id,
    )
    return _serialize_trip_detail(db, trip)


@router.get("/trips/{trip_id}/budget", response_model=BudgetBreakdownResponse)
def get_trip_budget(
    trip_id: UUID,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> BudgetBreakdownResponse:
    trip = verify_trip_ownership(trip_id, owner, db)

    latest = _latest_budget(db, trip.id)
    if latest is None:
        latest = _recalculate_and_persist_budget(db, trip)

    days = db.execute(
        select(ItineraryDay)
        .options(selectinload(ItineraryDay.items))
        .where(ItineraryDay.trip_id == trip.id)
        .order_by(ItineraryDay.day_number.asc())
    ).scalars().all()

    by_day: list[dict[str, Any]] = []
    daily_total = Decimal("0.00")
    trip_level_total = Decimal("0.00")
    for day in days:
        daily_items = [
            item
            for item in day.items
            if _item_allocation_scope(item) == "daily" and _item_is_selected(item)
        ]
        total = q2(sum((item.total_cost for item in daily_items), Decimal("0.00")))
        daily_total = q2(daily_total + total)
        trip_level_total = q2(
            trip_level_total
            + sum(
                (
                    item.total_cost
                    for item in day.items
                    if _item_allocation_scope(item) == "trip" and _item_is_selected(item)
                ),
                Decimal("0.00"),
            )
        )
        by_day.append(
            {
                "day_number": day.day_number,
                "theme_title": day.theme_title or f"Day {day.day_number}",
                "total": str(total),
                "item_count": len(daily_items),
            }
        )

    grand = latest.grand_total if latest.grand_total > 0 else Decimal("1.00")
    by_category: list[dict[str, Any]] = [
        {"category": "accommodation", "label": "Accommodation", "amount": str(latest.accommodation_total), "share": float(q2(latest.accommodation_total / grand * 100))},
        {"category": "activity", "label": "Activities", "amount": str(latest.activities_total), "share": float(q2(latest.activities_total / grand * 100))},
        {"category": "food", "label": "Food & Dining", "amount": str(latest.food_total), "share": float(q2(latest.food_total / grand * 100))},
        {"category": "transport", "label": "Transportation", "amount": str(latest.transport_total), "share": float(q2(latest.transport_total / grand * 100))},
        {"category": "contingency", "label": "Contingency Buffer", "amount": str(latest.contingency_total), "share": float(q2(latest.contingency_total / grand * 100))},
    ]

    latest_run = _latest_agent_run(db, trip.id)
    return BudgetBreakdownResponse(
        trip_id=trip.id,
        traveler_count=trip.traveler_count,
        latest=BudgetEstimateOut.model_validate(latest),
        daily_total=str(daily_total),
        trip_level_total=str(trip_level_total),
        by_day=by_day,
        by_category=by_category,
        swap_history=latest_run.swap_history if latest_run else [],
        warnings=latest_run.warnings if latest_run else [],
    )


@router.get(
    "/trips/{trip_id}/export/pdf",
    response_class=Response,
    responses={
        200: {
            "description": "Download the saved trip travel guide as a PDF.",
            "content": {
                "application/pdf": {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        }
    },
)
def export_trip_pdf(
    trip_id: UUID,
    owner: CurrentOwner,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    trip = verify_trip_ownership(trip_id, owner, db)

    days = db.execute(
        select(ItineraryDay)
        .options(selectinload(ItineraryDay.items))
        .where(ItineraryDay.trip_id == trip.id)
        .order_by(ItineraryDay.day_number.asc())
    ).scalars().all()
    research_documents = (
        db.execute(
            select(ResearchDocument)
            .where(ResearchDocument.destination_id == trip.destination_id)
            .order_by(ResearchDocument.fetched_at.desc())
        )
        .scalars()
        .all()
        if trip.destination_id is not None
        else []
    )
    budget = _latest_budget(db, trip.id)
    if budget is None:
        budget = _recalculate_and_persist_budget(db, trip)
    try:
        pdf_content = build_travel_guide_pdf(
            trip,
            days,
            budget,
            research_documents,
        )
    except InvalidTripDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="tripwise-travel-guide.pdf"'},
    )


@router.post("/trips/{trip_id}/budget/recalculate", response_model=BudgetEstimateOut)
def recalculate_budget(
    trip_id: UUID,
    payload: RecalculateBudgetRequest,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> BudgetEstimateOut:
    trip = verify_trip_ownership(trip_id, owner, db)
    est = _recalculate_and_persist_budget(
        db,
        trip,
        target_budget=payload.target_budget,
        contingency_percent=payload.contingency_percent,
    )
    return BudgetEstimateOut.model_validate(est)


@router.patch("/trips/{trip_id}/items/{item_id}", response_model=TripDetailOut)
def update_itinerary_item(
    trip_id: UUID,
    item_id: UUID,
    payload: UpdateItemRequest,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> TripDetailOut:
    trip = verify_trip_ownership(trip_id, owner, db)
    item = db.execute(
        select(ItineraryItem)
        .join(ItineraryDay, ItineraryItem.day_id == ItineraryDay.id)
        .where(ItineraryItem.id == item_id, ItineraryDay.trip_id == trip.id)
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Itinerary item not found.")

    if payload.title is not None:
        item.title = payload.title.strip()
    if payload.unit_cost is not None:
        item.unit_cost = q2(payload.unit_cost)
    if payload.quantity is not None:
        item.quantity = payload.quantity
    if payload.is_locked is not None:
        item.is_locked = payload.is_locked
    if payload.is_selected is not None:
        if item.category != "transport":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only transportation options can be selected.",
            )
        options = db.execute(
            select(ItineraryItem)
            .join(ItineraryDay, ItineraryItem.day_id == ItineraryDay.id)
            .where(ItineraryDay.trip_id == trip.id, ItineraryItem.category == "transport")
        ).scalars().all()
        if payload.is_selected:
            for option in options:
                option.metadata_json = {
                    **_item_metadata(option),
                    "allocation_scope": _item_allocation_scope(option),
                    "is_selected": option.id == item.id,
                }
        elif _item_is_selected(item) and not any(
            option.id != item.id and _item_is_selected(option) for option in options
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Select another transportation option before deselecting this one.",
            )
        else:
            item.metadata_json = {
                **_item_metadata(item),
                "allocation_scope": _item_allocation_scope(item),
                "is_selected": False,
            }
    item.total_cost = q2(item.unit_cost * Decimal(item.quantity))

    db.commit()
    _recalculate_and_persist_budget(db, trip)
    return _serialize_trip_detail(db, trip)


@router.delete("/trips/{trip_id}/items/{item_id}", response_model=TripDetailOut)
def delete_itinerary_item(
    trip_id: UUID,
    item_id: UUID,
    owner: CurrentOwner,
    db: Session = Depends(get_db),
) -> TripDetailOut:
    trip = verify_trip_ownership(trip_id, owner, db)
    item = db.execute(
        select(ItineraryItem)
        .join(ItineraryDay, ItineraryItem.day_id == ItineraryDay.id)
        .where(ItineraryItem.id == item_id, ItineraryDay.trip_id == trip.id)
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Itinerary item not found.")

    db.delete(item)
    db.commit()
    _recalculate_and_persist_budget(db, trip)
    return _serialize_trip_detail(db, trip)
