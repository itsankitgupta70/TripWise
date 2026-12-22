"use client";

import { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import {
  ArrowLeft,
  Compass,
  ExternalLink,
  MapPin,
  Route,
} from "lucide-react";
import { DownloadGuideButton } from "@/components/shared/download-guide-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { getUserErrorMessage } from "@/lib/errors";
import {
  buildGoogleMapsSearchUrl,
  buildMapStops,
  buildSegmentedRouteUrls,
  getDayMarkerColor,
  openDirectionsWithGeolocation,
} from "@/lib/maps";
import { cn } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpTripDetail } from "@/types/mvp";

const TripMapCanvas = dynamic(
  () => import("@/features/map/trip-map-canvas").then((mod) => mod.TripMapCanvas),
  {
    ssr: false,
    loading: () => <Skeleton className="h-[440px] w-full rounded-xl lg:h-[560px]" />,
  }
);

export default function TripMapPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [trip, setTrip] = useState<MvpTripDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dayFilter, setDayFilter] = useState<number | "all">("all");
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await mvpApi.getTrip(id);
        if (active) setTrip(data);
      } catch (err) {
        if (active) setError(getUserErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [id]);

  const allStops = useMemo(() => {
    if (!trip) return [];
    return buildMapStops(trip.days, trip.destination_name, dayFilter);
  }, [trip, dayFilter]);

  const coordStops = useMemo(
    () => allStops.filter((s) => s.hasCoords),
    [allStops]
  );

  const addressOnlyStops = useMemo(
    () => allStops.filter((s) => !s.hasCoords),
    [allStops]
  );

  const routeSegments = useMemo(
    () => buildSegmentedRouteUrls(allStops.map((s) => s.query)),
    [allStops]
  );

  const selectedStop =
    allStops.find((s) => s.key === selectedKey) ?? allStops[0] ?? null;

  if (loading) {
    return (
      <div className="flex flex-col gap-5">
        <Skeleton className="h-16 w-2/3" />
        <Skeleton className="h-[440px] w-full rounded-xl" />
      </div>
    );
  }

  if (error || !trip) {
    return <ErrorState message={error ?? "Trip not found."} />;
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-5 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>Interactive Map &amp; Google Maps Directions</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            {trip.title}
          </DisplayHeading>
          <p className="mt-1 font-sans text-[13.5px] text-warm-gray-700">
            {trip.origin_city} → {trip.destination_name} · Route sequence follows scheduled order
            (not distance-optimized).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <DownloadGuideButton tripId={trip.id} tripTitle={trip.title} />
          <Button variant="outline" size="sm" asChild>
            <Link href={`/trips/${trip.id}`}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Return to Itinerary
            </Link>
          </Button>
        </div>
      </div>

      {/* Day Filters + Multi-Stop Route Links */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setDayFilter("all");
              setSelectedKey(null);
            }}
            className={cn(
              "rounded-lg px-3.5 py-2 font-heading text-[12.5px] font-semibold cursor-pointer",
              dayFilter === "all"
                ? "bg-forest text-ivory"
                : "border border-warm-gray-200 bg-ivory-elevated text-warm-gray-700 hover:bg-ivory-muted"
            )}
          >
            All Days
          </button>
          {trip.days.map((day) => (
            <button
              key={day.id}
              type="button"
              onClick={() => {
                setDayFilter(day.day_number);
                setSelectedKey(null);
              }}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 font-heading text-[12.5px] font-semibold cursor-pointer",
                dayFilter === day.day_number
                  ? "bg-forest text-ivory"
                  : "border border-warm-gray-200 bg-ivory-elevated text-warm-gray-700 hover:bg-ivory-muted"
              )}
            >
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: getDayMarkerColor(day.day_number) }}
              />
              Day {day.day_number}
            </button>
          ))}
        </div>

        {routeSegments.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {routeSegments.map((seg) => (
              <a
                key={seg.segmentNumber}
                href={seg.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg bg-forest px-3.5 py-2 font-heading text-[12.5px] font-semibold text-ivory transition-colors hover:bg-forest-hover"
              >
                <Route className="h-3.5 w-3.5" />
                {seg.label} ({seg.stopsCount} stops)
              </a>
            ))}
          </div>
        ) : null}
      </div>

      {/* Empty State */}
      {allStops.length === 0 ? (
        <Card className="p-10 text-center">
          <MapPin className="mx-auto h-8 w-8 text-warm-gray-400" />
          <h2 className="mt-3 font-heading text-[17px] font-semibold text-charcoal">
            No mappable locations found
          </h2>
          <p className="mt-1 font-sans text-[13.5px] text-warm-gray-700">
            This selection has no itinerary stops with saved coordinates or physical addresses.
          </p>
          <Button variant="outline" size="sm" asChild className="mt-4">
            <Link href={`/trips/${trip.id}`}>Return to Itinerary</Link>
          </Button>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Map Column */}
          <div className="flex flex-col gap-4 lg:col-span-8">
            {coordStops.length > 0 ? (
              <TripMapCanvas
                stops={coordStops}
                selectedKey={selectedStop?.key ?? null}
                onSelectStop={(k) => setSelectedKey(k)}
              />
            ) : (
              <Card className="flex min-h-[260px] flex-col items-center justify-center border-dashed p-8 text-center">
                <Compass className="h-8 w-8 text-terracotta" />
                <h2 className="mt-3 font-heading text-[16px] font-semibold text-charcoal">
                  Coordinates not saved for these stops
                </h2>
                <p className="mt-1 max-w-md font-sans text-[13px] text-warm-gray-700">
                  TripWise AI never fabricates map pins. Open any stop below in Google Maps to
                  view its exact location and turn-by-turn directions.
                </p>
              </Card>
            )}

            {/* Selected Stop Detail Panel */}
            {selectedStop ? (
              <Card className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant="forest"
                        style={{ backgroundColor: getDayMarkerColor(selectedStop.dayNumber) }}
                      >
                        Day {selectedStop.dayNumber}
                      </Badge>
                      <Badge variant="sage">
                        {selectedStop.hasCoords ? "Pinned Coordinates" : "Address Search Only"}
                      </Badge>
                    </div>
                    <h3 className="mt-2 font-heading text-[18px] font-semibold text-charcoal">
                      {selectedStop.locationName}
                    </h3>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <a
                      href={buildGoogleMapsSearchUrl(selectedStop.query)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-warm-gray-200 bg-ivory-elevated px-3 py-1.5 font-heading text-[12px] font-semibold text-charcoal hover:bg-ivory-muted"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                      View on Map
                    </a>
                    <button
                      type="button"
                      onClick={() => openDirectionsWithGeolocation(selectedStop.query)}
                      className="inline-flex items-center gap-1 rounded-lg bg-forest px-3 py-1.5 font-heading text-[12px] font-semibold text-ivory hover:bg-forest-hover cursor-pointer"
                    >
                      <Route className="h-3.5 w-3.5" />
                      Get Directions
                    </button>
                  </div>
                </div>

                <ul className="mt-4 flex flex-col gap-2 border-t border-warm-gray-200 pt-3">
                  {selectedStop.items.map((item) => (
                    <li
                      key={item.id}
                      className="flex flex-wrap items-center justify-between gap-2 text-[13px]"
                    >
                      <div>
                        <span className="font-heading font-semibold text-charcoal">
                          {item.start_time ? `${item.start_time.slice(0, 5)} · ` : ""}
                          {item.title}
                        </span>{" "}
                        <span className="capitalize text-warm-gray-700">({item.category})</span>
                      </div>
                      <Link
                        href={`/trips/${trip.id}`}
                        className="font-sans text-[12px] font-medium text-forest underline underline-offset-2"
                      >
                        View in Itinerary
                      </Link>
                    </li>
                  ))}
                </ul>
              </Card>
            ) : null}
          </div>

          {/* Right Column: Day-Wise Route Sequence */}
          <aside className="flex flex-col gap-4 lg:col-span-4">
            <Card className="p-5">
              <div className="flex items-center justify-between">
                <h2 className="font-heading text-[15px] font-semibold text-charcoal">
                  Route Sequence ({allStops.length})
                </h2>
                {addressOnlyStops.length > 0 ? (
                  <Badge variant="terracotta" className="text-[10.5px]">
                    {addressOnlyStops.length} address-only
                  </Badge>
                ) : null}
              </div>
              <ol className="mt-3 flex max-h-[520px] flex-col gap-2 overflow-y-auto pr-1">
                {allStops.map((stop, idx) => {
                  const isActive = selectedStop?.key === stop.key;
                  return (
                    <li key={stop.key}>
                      <button
                        type="button"
                        onClick={() => setSelectedKey(stop.key)}
                        className={cn(
                          "w-full rounded-xl border p-3 text-left transition-colors cursor-pointer",
                          isActive
                            ? "border-forest bg-forest-soft/60"
                            : "border-warm-gray-200 bg-ivory hover:bg-ivory-muted"
                        )}
                      >
                        <div className="flex items-start gap-2.5">
                          <span
                            className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full font-heading text-[11px] font-bold text-ivory"
                            style={{ backgroundColor: getDayMarkerColor(stop.dayNumber) }}
                          >
                            {idx + 1}
                          </span>
                          <div className="min-w-0 flex-1">
                            <p className="truncate font-heading text-[13.5px] font-semibold text-charcoal">
                              {stop.locationName}
                            </p>
                            <p className="mt-0.5 font-sans text-[11.5px] text-warm-gray-700">
                              Day {stop.dayNumber} · {stop.items.length} stop(s) ·{" "}
                              {stop.hasCoords ? "Pinned" : "Google Maps only"}
                            </p>
                          </div>
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </Card>
          </aside>
        </div>
      )}
    </div>
  );
}
