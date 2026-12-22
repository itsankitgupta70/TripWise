"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { getUserErrorMessage } from "@/lib/errors";
import { cn, formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";
import type { MvpBudgetBreakdown } from "@/types/mvp";

const barColors: Record<string, string> = {
  accommodation: "bg-forest",
  activity: "bg-sage",
  food: "bg-terracotta",
  transport: "bg-warm-gray-400",
  contingency: "bg-warm-gray-200",
};

export default function BudgetExplorerPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [data, setData] = useState<MvpBudgetBreakdown | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [perPerson, setPerPerson] = useState(false);
  const [newCap, setNewCap] = useState("");
  const [recalcBusy, setRecalcBusy] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await mvpApi.getBudget(id);
        setData(res);
        setNewCap(String(Math.round(Number.parseFloat(res.latest.target_budget))));
      } catch (err) {
        setError(getUserErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, [id]);

  const handleRecalc = async () => {
    const target = Number.parseFloat(newCap);
    if (!Number.isFinite(target) || target <= 0) {
      toast.error("Enter a positive target budget.");
      return;
    }
    setRecalcBusy(true);
    try {
      await mvpApi.recalculateBudget(id, {
        target_budget: target,
        contingency_percent: 5,
      });
      const updated = await mvpApi.getBudget(id);
      setData(updated);
      toast.success("Budget recalculated deterministically in Python");
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setRecalcBusy(false);
    }
  };

  if (loading) return <Skeleton className="h-96 w-full rounded-xl" />;
  if (error || !data) return <ErrorState message={error ?? "Budget unavailable."} />;

  const latest = data.latest;
  const divisor = perPerson ? Math.max(1, data.traveler_count) : 1;
  const fmt = (val: string) =>
    formatCurrency(Number.parseFloat(val) / divisor, latest.currency);
  const varianceNum = Number.parseFloat(latest.variance);

  return (
    <div className="flex flex-col gap-7">
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-6 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>Deterministic Python Math · Decimal Precision</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            Budget Explorer
          </DisplayHeading>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-lg border border-warm-gray-200 bg-ivory-muted p-1">
            <button
              type="button"
              onClick={() => setPerPerson(false)}
              className={cn(
                "rounded-md px-3 py-1.5 font-heading text-[12px] font-semibold cursor-pointer",
                !perPerson ? "bg-ivory-elevated text-forest shadow-editorial-xs" : "text-warm-gray-700"
              )}
            >
              Total Trip
            </button>
            <button
              type="button"
              onClick={() => setPerPerson(true)}
              className={cn(
                "rounded-md px-3 py-1.5 font-heading text-[12px] font-semibold cursor-pointer",
                perPerson ? "bg-ivory-elevated text-forest shadow-editorial-xs" : "text-warm-gray-700"
              )}
            >
              Per Person ({data.traveler_count})
            </button>
          </div>
          <Button variant="outline" size="sm" asChild>
            <Link href={`/trips/${id}`}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Itinerary
            </Link>
          </Button>
        </div>
      </div>

      {/* Honest Infeasible / Over-Budget Banner */}
      {latest.status === "over_budget" ? (
        <div className="rounded-xl border border-terracotta-deep/60 bg-terracotta-soft px-5 py-4 font-sans text-[13.5px] text-charcoal">
          <p className="font-heading font-semibold text-terracotta-ink">
            Budget Status: Over Budget / Infeasible Under Current Constraints
          </p>
          <p className="mt-1 tabular-nums">
            Shortfall including 5% contingency:{" "}
            <strong>{fmt(String(Math.abs(varianceNum)))}</strong>. Consider switching to
            hostel dormitories, reducing trip duration, or increasing the group budget cap.
          </p>
          {data.warnings?.filter((w) => w.toUpperCase().includes("OVER BUDGET")).map((w, i) => (
            <p key={i} className="mt-1 text-[12.5px] text-warm-gray-900">
              {w}
            </p>
          ))}
        </div>
      ) : null}

      {/* 4-Col Hairline KPI Strip */}
      <div className="grid overflow-hidden rounded-xl border border-warm-gray-200 bg-ivory-elevated sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Target Cap", value: fmt(latest.target_budget), tone: "text-charcoal" },
          { label: "Estimated Total", value: fmt(latest.grand_total), tone: "text-forest" },
          {
            label: varianceNum >= 0 ? "Under Budget By" : "Over Budget By",
            value: fmt(String(Math.abs(varianceNum))),
            tone: varianceNum >= 0 ? "text-[#1f4a3b]" : "text-terracotta-ink",
          },
          {
            label: "Contingency Reserve (5%)",
            value: fmt(latest.contingency_total),
            tone: "text-charcoal",
          },
        ].map((kpi, idx) => (
          <div
            key={kpi.label}
            className={cn(
              "p-6",
              idx > 0 && "border-t border-warm-gray-200 lg:border-l lg:border-t-0"
            )}
          >
            <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
              {kpi.label}
            </p>
            <p className={cn("mt-1.5 font-heading text-[26px] font-bold tabular-nums", kpi.tone)}>
              {kpi.value}
            </p>
          </div>
        ))}
      </div>

      {/* Main Split */}
      <div className="grid gap-7 lg:grid-cols-12">
        <div className="flex flex-col gap-6 lg:col-span-7">
          <Card className="p-6">
            <h2 className="font-heading text-[16px] font-semibold text-charcoal">
              Category Allocation
            </h2>
            <div className="mt-4 flex h-4 w-full overflow-hidden rounded-full bg-ivory-muted">
              {data.by_category.map((cat) => (
                <div
                  key={cat.category}
                  style={{ width: `${Math.max(0, cat.share)}%` }}
                  className={barColors[cat.category] ?? "bg-warm-gray-400"}
                  title={`${cat.label}: ${cat.share}%`}
                />
              ))}
            </div>

            <div className="mt-5 overflow-x-auto">
              <table className="w-full border-collapse text-left text-[13.5px]">
                <thead>
                  <tr className="border-b border-warm-gray-200 bg-ivory-muted font-heading text-[11px] uppercase tracking-[0.06em] text-warm-gray-700">
                    <th className="px-3 py-2.5">Category</th>
                    <th className="px-3 py-2.5">Amount</th>
                    <th className="px-3 py-2.5 text-right">Share</th>
                  </tr>
                </thead>
                <tbody className="tabular-nums">
                  {data.by_category.map((cat) => (
                    <tr key={cat.category} className="border-b border-warm-gray-200 last:border-0">
                      <td className="px-3 py-2.5 font-medium">{cat.label}</td>
                      <td className="px-3 py-2.5">{fmt(cat.amount)}</td>
                      <td className="px-3 py-2.5 text-right text-warm-gray-700">
                        {cat.share.toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card className="p-6">
            <h2 className="font-heading text-[16px] font-semibold text-charcoal">
              Day-by-Day Spend Breakdown
            </h2>
            <p className="mt-1 font-sans text-[12.5px] text-warm-gray-700">
              Daily spend excludes trip-level stays and unselected transportation alternatives.
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full border-collapse text-left text-[13.5px]">
                <thead>
                  <tr className="border-b border-warm-gray-200 bg-ivory-muted font-heading text-[11px] uppercase tracking-[0.06em] text-warm-gray-700">
                    <th className="px-3 py-2.5">Day</th>
                    <th className="px-3 py-2.5">Theme</th>
                    <th className="px-3 py-2.5 text-right">Items</th>
                    <th className="px-3 py-2.5 text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="tabular-nums">
                  {data.by_day.map((day) => (
                    <tr key={day.day_number} className="border-b border-warm-gray-200 last:border-0">
                      <td className="px-3 py-2.5 font-semibold">Day {day.day_number}</td>
                      <td className="px-3 py-2.5 text-warm-gray-700">{day.theme_title}</td>
                      <td className="px-3 py-2.5 text-right">{day.item_count}</td>
                      <td className="px-3 py-2.5 text-right font-semibold">{fmt(day.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-4 rounded-lg bg-ivory-muted px-4 py-3 font-sans text-[12.5px] text-warm-gray-700">
              <p>
                Daily expenses: <strong>{fmt(data.daily_total)}</strong> · Trip-level stays:{" "}
                <strong>{fmt(data.trip_level_total)}</strong>
              </p>
              <p className="mt-1">
                Planned subtotal before contingency:{" "}
                <strong>
                  {fmt(
                    String(
                      Number.parseFloat(latest.grand_total) -
                        Number.parseFloat(latest.contingency_total)
                    )
                  )}
                </strong>
              </p>
            </div>
          </Card>
        </div>

        <aside className="flex flex-col gap-6 lg:col-span-5">
          <Card className="p-6">
            <h2 className="font-heading text-[16px] font-semibold text-charcoal">
              Adjust Target Cap
            </h2>
            <p className="mt-1 font-sans text-[13px] text-warm-gray-700">
              Creates a new versioned <code>budget_estimates</code> snapshot in
              PostgreSQL using Python <code>Decimal</code> math.
            </p>
            <div className="mt-4 flex flex-col gap-3">
              <FormField id="new-cap" label={`Target Budget (${latest.currency})`}>
                <Input
                  id="new-cap"
                  type="number"
                  className="tabular-nums"
                  value={newCap}
                  onChange={(e) => setNewCap(e.target.value)}
                />
              </FormField>
              <Button disabled={recalcBusy} onClick={() => void handleRecalc()}>
                <RefreshCw className={cn("h-4 w-4", recalcBusy && "animate-spin")} />
                Recalculate Deterministically
              </Button>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-heading text-[16px] font-semibold text-charcoal">
                Optimizer Swap Audit Log
              </h2>
              <Badge variant={data.swap_history.length > 0 ? "terracotta" : "sage"}>
                {data.swap_history.length} swap(s)
              </Badge>
            </div>
            {data.swap_history.length > 0 ? (
              <p className="mt-1.5 font-heading text-[13px] font-semibold text-forest tabular-nums">
                Total Savings Achieved:{" "}
                {formatCurrency(
                  data.swap_history.reduce(
                    (acc, sw) => acc + (Number.parseFloat(sw.saved_amount) || 0),
                    0
                  ),
                  latest.currency
                )}
              </p>
            ) : null}
            {data.swap_history.length === 0 ? (
              <p className="mt-3 font-sans text-[13px] text-warm-gray-700">
                No swaps needed — the initial itinerary fit within your target budget.
              </p>
            ) : (
              <div className="mt-4 flex flex-col gap-3">
                {data.swap_history.map((sw, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-terracotta/40 bg-terracotta-soft p-4 text-[12.5px]"
                  >
                    <p className="font-heading font-semibold text-terracotta-ink">
                      Iteration {sw.iteration} · {sw.category}
                    </p>
                    <p className="mt-1 text-warm-gray-900">Before: {sw.before}</p>
                    <p className="text-warm-gray-900">After: {sw.after}</p>
                    <p className="mt-1.5 font-heading font-bold text-forest tabular-nums">
                      Saved: {formatCurrency(sw.saved_amount, latest.currency)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </aside>
      </div>
    </div>
  );
}
