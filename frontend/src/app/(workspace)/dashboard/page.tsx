"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Calendar, MapPin, Plus, Users, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { DeleteTripDialog } from "@/features/trips/delete-trip-dialog";
import { getUserErrorMessage } from "@/lib/errors";
import { landingDestinations } from "@/lib/landing-data";
import { formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpTripSummary } from "@/types/mvp";

export default function DashboardPage() {
  const router = useRouter();
  const [trips, setTrips] = useState<MvpTripSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadTrips = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await mvpApi.listTrips();
      setTrips(data);
    } catch (err) {
      setError(getUserErrorMessage(err, "Could not reach the FastAPI backend."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    mvpApi
      .listTrips()
      .then((data) => {
        if (active) setTrips(data);
      })
      .catch((err: unknown) => {
        if (active)
          setError(getUserErrorMessage(err, "Could not reach the FastAPI backend."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleDeleted = (tripId: string) => {
    setTrips((prev) => prev.filter((t) => t.id !== tripId));
  };

  const heroTrip = trips.find((t) => t.status === "planned") ?? trips[0] ?? null;

  return (
    <div className="flex flex-col gap-10">
      {/* Greeting Band */}
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-7 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>Academic Demo Workspace</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            Your Travel Desk
          </DisplayHeading>
          <p className="mt-1.5 font-sans text-[14.5px] text-warm-gray-700">
            Create a trip, inspect the multi-agent planning trace, and reopen
            saved itineraries persisted in PostgreSQL.
          </p>
        </div>
        <Button size="lg" asChild>
          <Link href="/trips/new">
            <Plus className="h-4 w-4" />
            Plan New Trip
          </Link>
        </Button>
      </div>

      {error ? (
        <ErrorState
          title="Backend connection required"
          message={error}
          onRetry={() => void loadTrips()}
        />
      ) : null}

      {loading ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <Skeleton className="h-56 w-full rounded-xl lg:col-span-12" />
          <Skeleton className="h-48 w-full rounded-xl lg:col-span-8" />
          <Skeleton className="h-48 w-full rounded-xl lg:col-span-4" />
        </div>
      ) : null}

      {/* Hero Resume Card */}
      {!loading && heroTrip ? (
        <Card className="grid overflow-hidden p-0 md:grid-cols-12">
          <div className="relative min-h-[210px] bg-forest md:col-span-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={heroTrip.image_url || "/images/hero-udaipur.webp"}
              alt={heroTrip.destination_name}
              className="h-full w-full object-cover"
            />
          </div>
          <div className="flex flex-col justify-between gap-5 p-6 md:col-span-8 lg:p-8">
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge
                    variant={
                      heroTrip.latest_budget?.status === "within_budget"
                        ? "forest"
                        : heroTrip.latest_budget?.status === "over_budget"
                          ? "terracotta"
                          : "neutral"
                    }
                  >
                    {heroTrip.status === "planned"
                      ? heroTrip.latest_budget?.status === "within_budget"
                        ? "Planned · Within Budget"
                        : "Planned · Over Budget"
                      : "Draft"}
                  </Badge>
                  <Badge variant="sage">Demo Planner</Badge>
                </div>
                <h2 className="mt-3 font-display text-[32px] font-normal leading-tight text-charcoal">
                  {heroTrip.title}
                </h2>
                <div className="mt-2 flex flex-wrap items-center gap-4 font-sans text-[13.5px] text-warm-gray-700">
                  <span className="inline-flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5" />
                    {heroTrip.origin_city} → {heroTrip.destination_name}
                  </span>
                  <span className="inline-flex items-center gap-1.5 tabular-nums">
                    <Calendar className="h-3.5 w-3.5" />
                    {heroTrip.start_date} – {heroTrip.end_date}
                  </span>
                  <span className="inline-flex items-center gap-1.5 tabular-nums">
                    <Users className="h-3.5 w-3.5" />
                    {heroTrip.traveler_count} traveler(s)
                  </span>
                </div>
              </div>

              <div className="sm:text-right">
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                  {heroTrip.latest_budget ? "Estimated / Cap" : "Target Budget"}
                </p>
                <p className="mt-0.5 font-heading text-[20px] font-bold text-forest tabular-nums">
                  {heroTrip.latest_budget
                    ? `${formatCurrency(heroTrip.latest_budget.grand_total, heroTrip.currency)} / ${formatCurrency(heroTrip.total_budget, heroTrip.currency)}`
                    : formatCurrency(heroTrip.total_budget, heroTrip.currency)}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 border-t border-warm-gray-200 pt-4">
              <Button size="sm" asChild>
                <Link href={`/trips/${heroTrip.id}`}>
                  Open Itinerary
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </Button>
              <Button variant="outline" size="sm" asChild>
                <Link href={`/trips/${heroTrip.id}/planning`}>
                  Agent Pipeline
                </Link>
              </Button>
              <Button variant="ghost" size="sm" asChild>
                <Link href={`/trips/${heroTrip.id}/budget`}>
                  <Wallet className="h-3.5 w-3.5" />
                  Budget Explorer
                </Link>
              </Button>
              <div className="sm:ml-auto">
                <DeleteTripDialog
                  tripId={heroTrip.id}
                  tripTitle={heroTrip.title}
                  onDeleted={handleDeleted}
                />
              </div>
            </div>
          </div>
        </Card>
      ) : null}

      {/* Lower 8 / 4 Split */}
      {!loading ? (
        <div className="grid gap-8 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-heading text-[17px] font-semibold text-charcoal">
                Saved Trips ({trips.length})
              </h2>
              {trips.length > 0 ? (
                <Link
                  href="/trips"
                  className="font-heading text-[13px] font-semibold text-forest hover:underline"
                >
                  View all →
                </Link>
              ) : null}
            </div>

            {trips.length === 0 && !error ? (
              <EmptyState
                title="No saved trips yet"
                description="Launch the 4-step Trip Creation Wizard to generate your first day-wise itinerary and deterministic INR budget."
                actionLabel="Plan Your First Trip"
                onAction={() => router.push("/trips/new")}
              />
            ) : (
              <div className="flex flex-col gap-3">
                {trips.slice(0, 5).map((trip) => (
                  <div
                    key={trip.id}
                    className="flex flex-col justify-between gap-3 rounded-xl border border-warm-gray-200 bg-ivory-elevated p-5 transition-shadow hover:shadow-editorial-sm sm:flex-row sm:items-center"
                  >
                    <Link
                      href={`/trips/${trip.id}`}
                      className="min-w-0 flex-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest rounded-md"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-heading text-[16px] font-semibold text-charcoal hover:text-forest transition-colors">
                          {trip.title}
                        </span>
                        <Badge
                          variant={trip.status === "planned" ? "forest" : "neutral"}
                        >
                          {trip.status}
                        </Badge>
                      </div>
                      <p className="mt-1 font-sans text-[13px] text-warm-gray-700 tabular-nums">
                        {trip.start_date} – {trip.end_date} · {trip.traveler_count}{" "}
                        traveler(s) · {trip.pace} pace
                      </p>
                    </Link>
                    <div className="flex items-center gap-2 shrink-0">
                      <Link
                        href={`/trips/${trip.id}`}
                        className="inline-flex items-center gap-2 font-heading text-[15px] font-semibold text-charcoal tabular-nums hover:text-forest transition-colors"
                      >
                        {trip.latest_budget
                          ? formatCurrency(trip.latest_budget.grand_total, trip.currency)
                          : formatCurrency(trip.total_budget, trip.currency)}
                        <ArrowRight className="h-4 w-4 text-warm-gray-400" />
                      </Link>
                      <DeleteTripDialog
                        tripId={trip.id}
                        tripTitle={trip.title}
                        onDeleted={handleDeleted}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <aside className="flex flex-col gap-5 lg:col-span-4">
            <h2 className="font-heading text-[17px] font-semibold text-charcoal">
              Start From a Curated Guide
            </h2>
            <div className="flex flex-col gap-3">
              {landingDestinations.map((dest) => (
                <Link
                  key={dest.slug}
                  href={`/trips/new?destination=${dest.slug}`}
                  className="group flex items-center gap-3.5 rounded-xl border border-warm-gray-200 bg-ivory-elevated p-3 transition-shadow hover:shadow-editorial-sm"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={dest.image}
                    alt={dest.name}
                    className="h-16 w-20 shrink-0 rounded-lg object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <p className="font-display text-[20px] leading-tight text-charcoal">
                      {dest.name}
                    </p>
                    <p className="truncate font-sans text-[12px] text-warm-gray-700 tabular-nums">
                      Est. {formatCurrency(dest.dailyBudgetMin)}–
                      {formatCurrency(dest.dailyBudgetMax)}/day
                    </p>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-warm-gray-400 transition-transform group-hover:translate-x-0.5 group-hover:text-forest" />
                </Link>
              ))}
            </div>
          </aside>
        </div>
      ) : null}
    </div>
  );
}
