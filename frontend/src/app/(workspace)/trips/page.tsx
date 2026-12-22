"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Plus, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { CardSkeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { DeleteTripDialog } from "@/features/trips/delete-trip-dialog";
import { getUserErrorMessage } from "@/lib/errors";
import { cn, formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpTripSummary } from "@/types/mvp";

const filters = ["all", "planned", "draft"] as const;

export default function SavedTripsPage() {
  const router = useRouter();
  const [trips, setTrips] = useState<MvpTripSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<(typeof filters)[number]>("all");

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setTrips(await mvpApi.listTrips());
    } catch (err) {
      setError(getUserErrorMessage(err));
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
        if (active) setError(getUserErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    return trips.filter((t) => {
      const matchStatus = statusFilter === "all" || t.status === statusFilter;
      const q = query.trim().toLowerCase();
      const matchQuery =
        !q ||
        t.title.toLowerCase().includes(q) ||
        t.destination_name.toLowerCase().includes(q);
      return matchStatus && matchQuery;
    });
  }, [trips, query, statusFilter]);

  const handleDeleted = (tripId: string) => {
    setTrips((prev) => prev.filter((t) => t.id !== tripId));
  };

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-6 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>Saved Journeys</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            Your Trips
          </DisplayHeading>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-60">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-warm-gray-400" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search destination..."
              className="pl-9"
            />
          </div>
          <Button asChild>
            <Link href="/trips/new">
              <Plus className="h-4 w-4" />
              New Trip
            </Link>
          </Button>
        </div>
      </div>

      <div className="flex gap-2">
        {filters.map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => setStatusFilter(f)}
            className={cn(
              "rounded-lg px-3.5 py-2 font-heading text-[13px] font-semibold capitalize transition-colors cursor-pointer",
              statusFilter === f
                ? "bg-forest text-ivory"
                : "border border-warm-gray-200 bg-ivory-elevated text-warm-gray-700 hover:bg-ivory-muted"
            )}
          >
            {f}
          </button>
        ))}
      </div>

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      {loading ? (
        <div className="grid gap-6 md:grid-cols-3">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No matching trips"
          description="Create a new trip in the wizard or clear your current search filter."
          actionLabel="Plan a Trip"
          onAction={() => router.push("/trips/new")}
        />
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((trip) => (
            <Card key={trip.id} className="flex flex-col overflow-hidden p-0">
              <div className="relative aspect-[4/3] bg-forest">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={trip.image_url || "/images/hero-udaipur.webp"}
                  alt={trip.destination_name}
                  className="h-full w-full object-cover"
                />
                <div className="absolute left-3 top-3">
                  <Badge variant={trip.status === "planned" ? "forest" : "neutral"}>
                    {trip.status}
                  </Badge>
                </div>
              </div>
              <div className="flex flex-1 flex-col p-5">
                <h2 className="font-display text-[24px] font-normal leading-tight text-charcoal">
                  {trip.title}
                </h2>
                <p className="mt-1 font-sans text-[13px] text-warm-gray-700 tabular-nums">
                  {trip.start_date} – {trip.end_date} · {trip.traveler_count}{" "}
                  traveler(s)
                </p>
                <div className="mt-auto flex items-center justify-between border-t border-warm-gray-200 pt-4 mt-5">
                  <div>
                    <p className="font-heading text-[10.5px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      {trip.latest_budget ? "Estimated" : "Target Cap"}
                    </p>
                    <p className="font-heading text-[15px] font-bold text-charcoal tabular-nums">
                      {trip.latest_budget
                        ? formatCurrency(trip.latest_budget.grand_total, trip.currency)
                        : formatCurrency(trip.total_budget, trip.currency)}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <DeleteTripDialog
                      tripId={trip.id}
                      tripTitle={trip.title}
                      onDeleted={handleDeleted}
                    />
                    <Button size="sm" asChild>
                      <Link href={`/trips/${trip.id}`}>
                        Open
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </Button>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
