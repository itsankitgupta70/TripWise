"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Sparkles, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { getUserErrorMessage } from "@/lib/errors";
import { cn, formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpTripDetail } from "@/types/mvp";

const agentLabels: Record<string, string> = {
  supervisor: "0. Supervisor",
  trip_requirement: "1. Trip Requirement",
  destination_research: "2. Destination Research",
  transportation: "3. Transportation",
  accommodation: "4. Accommodation",
  food: "5. Food Agent",
  activity: "6. Activity Agent",
  budget: "7. Budget Engine (Python)",
  itinerary_optimizer: "8. Itinerary Optimizer",
};

export default function TripPlanningPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [trip, setTrip] = useState<MvpTripDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const run = async () => {
      try {
        setTrip(await mvpApi.getTrip(id));
      } catch (err) {
        setError(getUserErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void run();
  }, [id]);

  if (loading) {
    return (
      <div className="flex flex-col gap-5">
        <Skeleton className="h-16 w-2/3" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    );
  }

  if (error || !trip) {
    return <ErrorState message={error ?? "Trip not found."} />;
  }

  const run = trip.latest_agent_run;
  const records = run?.records ?? [];
  const hasOpt = (run?.optimization_iterations ?? 0) > 0;

  const findLast = (agent: string) =>
    [...records].reverse().find((r) => r.agent_name === agent);

  return (
    <div className="flex flex-col gap-7">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-6 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>Multi-Agent Execution Trace</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            {trip.title}
          </DisplayHeading>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <Badge variant={run?.status === "failed" ? "destructive" : "forest"}>
              <Sparkles className="h-3 w-3" />
              {run?.status === "failed"
                ? "LLM Execution Failed"
                : run?.warnings?.some((w) => w.includes("real multi-agent LLM"))
                  ? "Real LLM Multi-Agent Run"
                  : "Deterministic Demo Run"}
            </Badge>
            <Badge variant="sage">
              Persisted in PostgreSQL · {records.length} event(s)
            </Badge>
            {trip.latest_budget ? (
              <Badge
                variant={
                  trip.latest_budget.status === "within_budget"
                    ? "forest"
                    : "terracotta"
                }
                className="tabular-nums"
              >
                {trip.latest_budget.status === "within_budget"
                  ? "Within Budget"
                  : "Over Budget"}{" "}
                · {formatCurrency(trip.latest_budget.grand_total, trip.currency)}
              </Badge>
            ) : null}
          </div>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Button variant="outline" asChild>
            <Link href={`/trips/${trip.id}/budget`}>
              <Wallet className="h-4 w-4" />
              Budget Explorer
            </Link>
          </Button>
          <Button asChild>
            <Link href={`/trips/${trip.id}`}>
              Open Itinerary
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        </div>
      </div>

      {/* Honest Notice */}
      {run?.warnings?.length ? (
        <div className="rounded-xl border border-terracotta/40 bg-terracotta-soft px-5 py-3.5 font-sans text-[13.5px] text-charcoal">
          {run.warnings.map((w, i) => (
            <p key={i} className={i > 0 ? "mt-1 font-medium text-terracotta-ink" : ""}>
              {w}
            </p>
          ))}
        </div>
      ) : null}

      {/* Visual Pipeline Grid */}
      <Card className="p-6">
        <p className="font-heading text-[12px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700 mb-3">
          Stage 1 · Validation &amp; Grounding
        </p>
        <div className="grid gap-3 md:grid-cols-3">
          {(["supervisor", "trip_requirement", "destination_research"] as const).map((key) => {
            const rec = findLast(key);
            return (
              <div
                key={key}
                className="rounded-xl border border-forest/40 bg-forest-soft p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-heading text-[13.5px] font-semibold text-charcoal">
                    {agentLabels[key]}
                  </span>
                  <CheckCircle2 className="h-4 w-4 text-forest" />
                </div>
                <p className="mt-1 font-sans text-[12px] text-warm-gray-700 tabular-nums">
                  {rec
                    ? `${rec.status} · ${rec.duration_ms ?? 0}ms${
                        typeof rec.output_summary?.provider === "string"
                          ? ` · ${rec.output_summary.provider}`
                          : ""
                      }${
                        typeof rec.output_summary?.model === "string"
                          ? ` (${rec.output_summary.model})`
                          : ""
                      }`
                    : "Pending"}
                </p>
                {Array.isArray(rec?.output_summary?.fallback_events) &&
                rec.output_summary.fallback_events.length > 0 ? (
                  <div className="mt-2">
                    <Badge variant="terracotta" className="text-[10.5px]">
                      Fallback ({rec.output_summary.fallback_events.length} attempt
                      {rec.output_summary.fallback_events.length === 1 ? "" : "s"})
                    </Badge>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>

        <p className="font-heading text-[12px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700 mt-6 mb-3">
          Stage 2 · Parallel Domain Specialists
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {(["transportation", "accommodation", "food", "activity"] as const).map((key) => {
            const rec = findLast(key);
            return (
              <div
                key={key}
                className="rounded-xl border border-forest/40 bg-forest-soft p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-heading text-[13px] font-semibold text-charcoal">
                    {agentLabels[key]}
                  </span>
                  <CheckCircle2 className="h-4 w-4 text-forest" />
                </div>
                <p className="mt-1 font-sans text-[12px] text-warm-gray-700 tabular-nums">
                  {rec
                    ? `${rec.duration_ms ?? 0}ms${
                        typeof rec.output_summary?.provider === "string"
                          ? ` · ${rec.output_summary.provider}`
                          : ""
                      }`
                    : "Pending"}
                </p>
                {Array.isArray(rec?.output_summary?.fallback_events) &&
                rec.output_summary.fallback_events.length > 0 ? (
                  <div className="mt-2">
                    <Badge variant="terracotta" className="text-[10.5px]">
                      Fallback ({rec.output_summary.fallback_events.length})
                    </Badge>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>

        <p className="font-heading text-[12px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700 mt-6 mb-3">
          Stage 3 · Deterministic Budget Gate &amp; Bounded Optimizer Loop
        </p>
        <div className="grid gap-3 md:grid-cols-2">
          <div className="rounded-xl border border-forest/50 bg-forest-soft p-4">
            <div className="flex items-center justify-between">
              <span className="font-heading text-[14px] font-semibold text-charcoal">
                {agentLabels.budget}
              </span>
              <Badge variant="forest">Decimal Math</Badge>
            </div>
            <p className="mt-1.5 font-sans text-[12.5px] text-warm-gray-700 tabular-nums">
              Final total:{" "}
              <strong>
                {trip.latest_budget
                  ? formatCurrency(trip.latest_budget.grand_total, trip.currency)
                  : "—"}
              </strong>{" "}
              vs. cap {formatCurrency(trip.total_budget, trip.currency)}
            </p>
          </div>
          <div
            className={cn(
              "rounded-xl border p-4",
              hasOpt
                ? "border-terracotta-deep bg-terracotta-soft"
                : "border-warm-gray-200 bg-ivory"
            )}
          >
            <div className="flex items-center justify-between">
              <span className="font-heading text-[14px] font-semibold text-charcoal">
                {agentLabels.itinerary_optimizer}
              </span>
              <Badge variant={hasOpt ? "terracotta" : "sage"}>
                {hasOpt ? `Triggered ${run?.optimization_iterations}×` : "Not Needed"}
              </Badge>
            </div>
            <p className="mt-1.5 font-sans text-[12.5px] text-warm-gray-700">
              {hasOpt
                ? `Applied ${run?.swap_history.length ?? 0} cost-swap(s) to reduce total spend.`
                : "Initial draft fit within the target budget cap."}
            </p>
          </div>
        </div>
      </Card>

      {/* Research & Accommodation Comparison Snapshot */}
      {(() => {
        const resRec = findLast("destination_research");
        const accRec = findLast("accommodation");
        const research = (resRec?.output_summary?.research ?? null) as
          | {
              provider?: string;
              status?: string;
              sources_found?: number;
              warning?: string;
              results?: Array<{
                name?: string;
                category?: string;
                price_text?: string | null;
                price_status?: string;
                price_unit?: string;
                source_url?: string;
              }>;
            }
          | null;
        const compared = Array.isArray(accRec?.output_summary?.compared_options)
          ? (accRec.output_summary.compared_options as Array<{
              title?: string;
              stay_type?: string;
              neighborhood?: string;
              estimated_nightly_cost_inr?: number;
              pricing_unit?: string;
            }>)
          : [];
        if (!research && compared.length === 0) return null;
        return (
          <div className="grid gap-4 lg:grid-cols-2">
            {research ? (
              <Card className="p-5">
                <p className="font-heading text-[11.5px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700">
                  Web Research Status
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <Badge variant={research.status === "completed" ? "forest" : "terracotta"}>
                    {research.provider ?? "tavily"} · {research.status ?? "unavailable"}
                  </Badge>
                  <Badge variant="sage" className="tabular-nums">
                    {research.sources_found ?? 0} source(s) found
                  </Badge>
                </div>
                {research.warning ? (
                  <p className="mt-2 font-sans text-[12.5px] text-warm-gray-700">
                    {research.warning}
                  </p>
                ) : null}
                {Array.isArray(research.results) && research.results.length > 0 ? (
                  <ul className="mt-3 flex flex-col gap-1.5 border-t border-warm-gray-200 pt-2.5 text-[12px]">
                    {research.results.slice(0, 5).map((r, idx) => (
                      <li key={idx} className="flex items-center justify-between gap-2">
                        <a
                          href={r.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="truncate font-medium text-forest underline underline-offset-2 hover:text-terracotta-ink"
                        >
                          {r.name || r.source_url}
                        </a>
                        <span className="shrink-0 text-warm-gray-700">
                          {r.price_status === "researched" && r.price_text
                            ? `${r.price_text}${r.price_unit && r.price_unit !== "unknown" ? ` (${r.price_unit})` : ""}`
                            : "unverified"}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </Card>
            ) : null}
            {compared.length > 0 ? (
              <Card className="p-5">
                <p className="font-heading text-[11.5px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700">
                  Accommodation Options Compared
                </p>
                <ul className="mt-2.5 flex flex-col gap-2">
                  {compared.slice(0, 3).map((opt, idx) => (
                    <li
                      key={idx}
                      className="flex items-center justify-between gap-2 border-b border-warm-gray-200 pb-2 text-[13px] last:border-0 last:pb-0"
                    >
                      <div>
                        <span className="font-heading font-semibold text-charcoal">
                          {opt.title || "Option"}
                        </span>{" "}
                        <span className="text-warm-gray-700">
                          · {opt.stay_type || "stay"} ({opt.neighborhood || trip.destination_name})
                        </span>
                      </div>
                      <span className="font-heading font-semibold text-forest tabular-nums">
                        ₹{opt.estimated_nightly_cost_inr ?? "—"}
                      </span>
                    </li>
                  ))}
                </ul>
              </Card>
            ) : null}
          </div>
        );
      })()}

      {/* Persisted Execution Record Transcript */}
      <Card className="overflow-hidden p-0">
        <div className="border-b border-warm-gray-200 bg-ivory-muted px-6 py-3.5 font-heading text-[12px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700">
          Persisted Execution Records (`agent_execution_records`)
        </div>
        <div className="overflow-x-auto bg-[#1C2723] p-5 font-mono text-[12px] leading-relaxed text-[#E8EDE9]">
          {records.map((rec) => (
            <div key={rec.id} className="py-1 border-b border-white/5 last:border-0">
              <span className="text-[#E7BA96]">seq={String(rec.event_seq).padStart(2, "0")}</span>{" "}
              | <span className="font-semibold">{rec.agent_name}</span> | {rec.status} |{" "}
              <span className="text-white/60">{rec.duration_ms ?? 0}ms</span> |{" "}
              <span className="text-white/80">
                {JSON.stringify(rec.output_summary ?? {})}
              </span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
