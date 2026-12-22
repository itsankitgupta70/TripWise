"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  BedDouble,
  Compass,
  ExternalLink,
  Lock,
  Map as MapIcon,
  MapPin,
  Route,
  TrainFront,
  Trash2,
  Unlock,
  UtensilsCrossed,
  Wallet,
} from "lucide-react";
import { toast } from "sonner";
import { DownloadGuideButton } from "@/components/shared/download-guide-button";
import { Badge, ProvenanceBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { getUserErrorMessage } from "@/lib/errors";
import {
  buildGoogleMapsSearchUrl,
  getLocationQuery,
  hasPhysicalLocation,
  openDirectionsWithGeolocation,
} from "@/lib/maps";
import { cn, formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpItineraryItem, MvpTripDetail } from "@/types/mvp";

const categoryMeta = {
  transport: { label: "Transit", Icon: TrainFront, dot: "bg-warm-gray-400" },
  accommodation: { label: "Stay", Icon: BedDouble, dot: "bg-forest" },
  food: { label: "Dining", Icon: UtensilsCrossed, dot: "bg-terracotta" },
  activity: { label: "Activity", Icon: Compass, dot: "bg-sage" },
} as const;

export default function TripWorkspacePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [trip, setTrip] = useState<MvpTripDetail | null>(null);
  const [activeDay, setActiveDay] = useState<number>(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyItemId, setBusyItemId] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await mvpApi.getTrip(id);
        setTrip(data);
        if (data.days.length > 0) setActiveDay(data.days[0].day_number);
      } catch (err) {
        setError(getUserErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, [id]);

  const toggleLock = async (item: MvpItineraryItem) => {
    setBusyItemId(item.id);
    try {
      const updated = await mvpApi.updateItem(id, item.id, {
        is_locked: !item.is_locked,
      });
      setTrip(updated);
      toast.success(!item.is_locked ? "Stop locked" : "Stop unlocked");
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setBusyItemId(null);
    }
  };

  const removeItem = async (item: MvpItineraryItem) => {
    setBusyItemId(item.id);
    try {
      const updated = await mvpApi.deleteItem(id, item.id);
      setTrip(updated);
      toast.success("Item removed & budget recalculated");
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setBusyItemId(null);
    }
  };

  const selectTransport = async (item: MvpItineraryItem) => {
    setBusyItemId(item.id);
    try {
      const updated = await mvpApi.updateItem(id, item.id, { is_selected: true });
      setTrip(updated);
      toast.success("Transportation selected; budget recalculated");
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setBusyItemId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-5">
        <Skeleton className="h-44 w-full rounded-xl" />
        <Skeleton className="h-80 w-full rounded-xl" />
      </div>
    );
  }

  if (error || !trip) {
    return <ErrorState message={error ?? "Trip not found."} />;
  }

  const currentDay = trip.days.find((d) => d.day_number === activeDay);
  const dayTotal = (currentDay?.items ?? []).reduce(
    (sum, item) =>
      item.allocation_scope === "daily" && item.is_selected
        ? sum + Number.parseFloat(item.total_cost)
        : sum,
    0
  );
  const budget = trip.latest_budget;

  return (
    <div className="flex flex-col gap-7">
      {/* Editorial Cover Banner */}
      <div className="relative overflow-hidden rounded-2xl border border-warm-gray-200 bg-forest text-ivory">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={trip.image_url || "/images/hero-udaipur.webp"}
          alt={trip.destination_name}
          className="absolute inset-0 h-full w-full object-cover object-center opacity-55"
        />
        <div className="relative z-10 flex flex-col justify-between gap-6 bg-gradient-to-t from-[#16231F]/90 via-[#16231F]/45 to-transparent p-7 lg:flex-row lg:items-end lg:p-9">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge className="bg-ivory/15 text-ivory">
                {trip.origin_city} → {trip.destination_name}
              </Badge>
              <Badge className="bg-terracotta text-[#1d1b18]">
                {trip.latest_agent_run?.warnings?.some((w) =>
                  w.toLowerCase().includes("real multi-agent llm")
                )
                  ? "Real LLM Multi-Agent Plan"
                  : "Deterministic Demo Plan"}
              </Badge>
            </div>
            <h1 className="mt-3 font-display text-[36px] font-normal leading-tight lg:text-[44px]">
              {trip.title}
            </h1>
            <p className="mt-1.5 font-sans text-[14px] text-ivory/85 tabular-nums">
              {trip.start_date} – {trip.end_date} · {trip.traveler_count}{" "}
              traveler(s) · {trip.pace} pace ·{" "}
              {trip.dietary_preferences.join(", ") || "Standard"}
            </p>
          </div>

          {budget ? (
            <div className="rounded-xl border border-ivory/20 bg-[#16231F]/70 px-5 py-3.5 backdrop-blur-sm">
              <p className="font-heading text-[10.5px] font-semibold uppercase tracking-[0.1em] text-[#E7BA96]">
                {budget.status === "within_budget" ? "Within Budget" : "Over Budget"}
              </p>
              <p className="mt-0.5 font-heading text-[22px] font-bold tabular-nums">
                {formatCurrency(budget.grand_total, budget.currency)}{" "}
                <span className="text-[13px] font-normal text-ivory/70">
                  / {formatCurrency(budget.target_budget, budget.currency)}
                </span>
              </p>
            </div>
          ) : null}
        </div>
      </div>

      {/* Workspace Sub-Navigation */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-warm-gray-200 pb-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="default" asChild>
            <Link href={`/trips/${trip.id}`}>Itinerary</Link>
          </Button>
          <Button size="sm" variant="outline" asChild>
            <Link href={`/trips/${trip.id}/map`}>
              <MapIcon className="h-3.5 w-3.5" />
              View Trip Map
            </Link>
          </Button>
          <Button size="sm" variant="outline" asChild>
            <Link href={`/trips/${trip.id}/budget`}>
              <Wallet className="h-3.5 w-3.5" />
              Budget Explorer
            </Link>
          </Button>
          <Button size="sm" variant="ghost" asChild>
            <Link href={`/trips/${trip.id}/planning`}>Agent Execution Trace</Link>
          </Button>
        </div>
        <DownloadGuideButton tripId={trip.id} tripTitle={trip.title} />
      </div>

      {/* Main Split View */}
      <div className="grid gap-8 lg:grid-cols-12">
        {/* Left: Day-wise Schedule */}
        <div className="lg:col-span-8">
          <div className="flex flex-wrap gap-2 pb-4">
            {trip.days.map((day) => (
              <button
                key={day.id}
                type="button"
                onClick={() => setActiveDay(day.day_number)}
                className={cn(
                  "rounded-lg px-4 py-2 font-heading text-[13px] font-semibold transition-colors cursor-pointer",
                  activeDay === day.day_number
                    ? "bg-forest text-ivory"
                    : "border border-warm-gray-200 bg-ivory-elevated text-warm-gray-700 hover:bg-ivory-muted"
                )}
              >
                Day {day.day_number}
              </button>
            ))}
          </div>

          {currentDay ? (
            <div>
              <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
                <div>
                  <h2 className="font-display text-[28px] font-normal text-charcoal">
                    {currentDay.theme_title || `Day ${currentDay.day_number}`}
                  </h2>
                  {currentDay.calendar_date ? (
                    <p className="font-sans text-[13px] text-warm-gray-700 tabular-nums">
                      {currentDay.calendar_date}
                    </p>
                  ) : null}
                </div>
                <p className="font-heading text-[14px] font-semibold text-forest tabular-nums">
                  Day Subtotal: {formatCurrency(dayTotal, trip.currency)}
                </p>
              </div>

              <div className="flex flex-col gap-3">
                {currentDay.items.length === 0 ? (
                  <Card className="p-6 text-center">
                    <p className="font-heading text-[15px] font-semibold text-charcoal">
                      No itinerary items for Day {currentDay.day_number}
                    </p>
                    <p className="mt-1 font-sans text-[13px] text-warm-gray-700">
                      This day has no saved activities, meals, or transfers.
                    </p>
                  </Card>
                ) : null}
                {currentDay.items.map((item) => {
                  const meta = categoryMeta[item.category];
                  const Icon = meta.Icon;
                  return (
                    <Card
                      key={item.id}
                      className={cn(
                        "grid gap-4 p-4 sm:grid-cols-[66px_14px_1fr_auto] sm:items-start",
                        item.is_locked && "border-forest/60 bg-forest-soft/35"
                      )}
                    >
                      <div className="font-heading text-[12.5px] font-semibold text-warm-gray-700 tabular-nums sm:pt-1">
                        {item.start_time ? item.start_time.slice(0, 5) : "Flex"}
                      </div>
                      <div className="hidden pt-2 sm:block">
                        <span className={cn("block h-2.5 w-2.5 rounded-full", meta.dot)} />
                      </div>
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <Icon className="h-4 w-4 text-forest" />
                          <h3 className="font-heading text-[15px] font-semibold text-charcoal">
                            {item.title}
                          </h3>
                          {item.is_locked ? (
                            <Badge variant="forest">Locked</Badge>
                          ) : null}
                          {item.category === "transport" ? (
                            <span
                              className={cn(
                                "rounded-full px-2 py-0.5 font-sans text-[10.5px] font-medium",
                                item.is_selected
                                  ? "bg-forest-soft text-forest"
                                  : "bg-ivory-muted text-warm-gray-700"
                              )}
                            >
                              {item.is_selected
                                ? "Selected · included in budget"
                                : "Alternative · not budgeted"}
                            </span>
                          ) : null}
                          {item.allocation_scope === "trip" ? (
                            <span className="rounded-full bg-forest-soft px-2 py-0.5 font-sans text-[10.5px] font-medium text-forest">
                              Stay · {item.stay_nights ?? "multi"} night(s)
                            </span>
                          ) : null}
                        </div>
                        {item.description ? (
                          <p className="mt-1 font-sans text-[13.5px] leading-relaxed text-warm-gray-700">
                            {item.description}
                          </p>
                        ) : null}
                        {item.allocation_scope === "trip" ? (
                          <p className="mt-1 font-sans text-[12px] text-warm-gray-700">
                          Check-in {item.check_in_date ?? trip.start_date} · Check-out{" "}
                          {item.check_out_date ?? trip.end_date}; cost is counted once for the trip.
                          </p>
                        ) : null}
                        <div className="mt-2.5 flex flex-wrap items-center gap-2">
                          {item.location_name ? (
                            <span className="inline-flex items-center gap-1 font-sans text-[12px] text-warm-gray-700">
                              <MapPin className="h-3 w-3" />
                              {item.location_name}
                            </span>
                          ) : null}
                          <ProvenanceBadge type={item.provenance} />
                          {item.source_url ? (
                            <a
                              href={item.source_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="font-sans text-[11.5px] font-medium text-forest underline underline-offset-2 hover:text-terracotta-ink"
                            >
                              Source
                            </a>
                          ) : null}
                          <span className="font-sans text-[11.5px] text-warm-gray-700 tabular-nums">
                            {formatCurrency(item.unit_cost, trip.currency)} × {item.quantity}
                          </span>
                        </div>
                        {hasPhysicalLocation(item) ? (() => {
                          const locQuery = getLocationQuery(item, trip.destination_name);
                          if (!locQuery) return null;
                          return (
                            <div className="mt-2.5 flex flex-wrap items-center gap-2">
                              <a
                                href={buildGoogleMapsSearchUrl(locQuery)}
                                target="_blank"
                                rel="noopener noreferrer"
                                aria-label={`View ${item.title} on Google Maps`}
                                className="inline-flex items-center gap-1 rounded-md border border-warm-gray-200 bg-ivory px-2.5 py-1 font-heading text-[11px] font-semibold text-charcoal hover:bg-ivory-muted"
                              >
                                <ExternalLink className="h-3 w-3" />
                                View on Map
                              </a>
                              <button
                                type="button"
                                aria-label={`Get directions to ${item.title}`}
                                onClick={() => openDirectionsWithGeolocation(locQuery)}
                                className="inline-flex items-center gap-1 rounded-md bg-forest px-2.5 py-1 font-heading text-[11px] font-semibold text-ivory hover:bg-forest-hover cursor-pointer"
                              >
                                <Route className="h-3 w-3" />
                                Get Directions
                              </button>
                            </div>
                          );
                        })() : null}
                      </div>
                      <div className="flex items-center justify-between gap-3 sm:flex-col sm:items-end">
                        <span className="font-heading text-[16px] font-bold text-charcoal tabular-nums">
                          {formatCurrency(item.total_cost, trip.currency)}
                        </span>
                        <div className="flex items-center gap-1">
                          {item.category === "transport" && !item.is_selected ? (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={busyItemId !== null}
                              onClick={() => void selectTransport(item)}
                            >
                              Select
                            </Button>
                          ) : null}
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            disabled={busyItemId === item.id}
                            aria-label={item.is_locked ? "Unlock item" : "Lock item"}
                            onClick={() => void toggleLock(item)}
                          >
                            {item.is_locked ? (
                              <Lock className="h-3.5 w-3.5 text-forest" />
                            ) : (
                              <Unlock className="h-3.5 w-3.5 text-warm-gray-400" />
                            )}
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            disabled={busyItemId === item.id}
                            aria-label={`Remove ${item.title}`}
                            onClick={() => void removeItem(item)}
                          >
                            <Trash2 className="h-3.5 w-3.5 text-destructive" />
                          </Button>
                        </div>
                      </div>
                    </Card>
                  );
                })}
              </div>
            </div>
          ) : (
            <Card className="p-6 text-center">
              <p className="font-heading text-[15px] font-semibold text-charcoal">
                {trip.days.length === 0
                  ? "No itinerary days have been saved yet"
                  : `Day ${activeDay} is not available`}
              </p>
              <p className="mt-1 font-sans text-[13px] text-warm-gray-700">
                {trip.days.length === 0
                  ? "Generate a trip plan to create its day-by-day itinerary."
                  : "Choose one of the available itinerary days above."}
              </p>
            </Card>
          )}
        </div>

        {/* Right: Sticky Summary & Budget Snapshot */}
        <aside className="lg:col-span-4">
          <div className="sticky top-24 flex flex-col gap-5">
            {budget ? (
              <Card className="p-6">
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.1em] text-terracotta-ink">
                  Deterministic Python Summary
                </p>
                <div className="mt-4 flex flex-col gap-2.5 text-[13.5px] tabular-nums">
                  <div className="flex justify-between">
                    <span className="text-warm-gray-700">Accommodation</span>
                    <span className="font-semibold">
                      {formatCurrency(budget.accommodation_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-warm-gray-700">Activities</span>
                    <span className="font-semibold">
                      {formatCurrency(budget.activities_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-warm-gray-700">Food &amp; Dining</span>
                    <span className="font-semibold">
                      {formatCurrency(budget.food_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-warm-gray-700">Transportation</span>
                    <span className="font-semibold">
                      {formatCurrency(budget.transport_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between border-t border-warm-gray-200 pt-2.5">
                    <span className="text-warm-gray-700">Contingency (5%)</span>
                    <span className="font-semibold">
                      {formatCurrency(budget.contingency_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between border-t border-warm-gray-200 pt-2.5 text-[15px]">
                    <span className="font-heading font-bold">Grand Total</span>
                    <span className="font-heading font-bold text-forest">
                      {formatCurrency(budget.grand_total, budget.currency)}
                    </span>
                  </div>
                  <div className="flex justify-between text-[12.5px] text-warm-gray-700">
                    <span>Per Person ({trip.traveler_count})</span>
                    <span>{formatCurrency(budget.per_person_total, budget.currency)}</span>
                  </div>
                </div>
                <Button variant="outline" size="sm" asChild className="mt-5 w-full">
                  <Link href={`/trips/${trip.id}/budget`}>
                    Inspect Full Budget Breakdown
                  </Link>
                </Button>
              </Card>
            ) : null}

            <Card className="p-5">
              <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700">
                Provenance &amp; Honesty Note
              </p>
              <p className="mt-2 font-sans text-[13px] leading-relaxed text-warm-gray-700">
                All prices shown are <strong>estimated / seeded ranges</strong>{" "}
                for academic demonstration—not live booking quotes. Totals are
                recalculated deterministically in Python on every item edit.
              </p>
            </Card>
          </div>
        </aside>
      </div>
    </div>
  );
}
