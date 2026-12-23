"use client";

import { useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  Loader2,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { z } from "zod";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-context";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { getUserErrorMessage } from "@/lib/errors";
import { landingDestinations } from "@/lib/landing-data";
import { cn, formatCurrency } from "@/lib/utils";
import { mvpApi } from "@/services/mvp-api";

const steps = [
  "Destination & Dates",
  "Travelers & Budget",
  "Style & Dietary",
  "Review & Launch",
];

const dietaryOptions = [
  "Vegetarian",
  "Vegan",
  "Jain",
  "Halal",
  "Gluten-Free",
  "No Restrictions",
];
const interestOptions = [
  "Heritage",
  "Local Food",
  "Lakes & Nature",
  "Photography",
  "Markets",
  "Wellness",
];

const quickChoices = [
  {
    slug: "udaipur-rajasthan",
    name: "Udaipur",
    region: "Rajasthan",
    image: "/images/hero-udaipur.webp",
  },
  ...landingDestinations.map((d) => ({
    slug: d.slug,
    name: d.name,
    region: d.region,
    image: d.image,
  })),
];

const step0Schema = z
  .object({
    originCity: z.string().trim().min(2, "Enter a valid origin city (min 2 characters)."),
    destinationName: z
      .string()
      .trim()
      .min(2, "Enter a primary destination (min 2 characters)."),
    startDate: z.string().min(1, "Select a start date."),
    endDate: z.string().min(1, "Select an end date."),
  })
  .refine((data) => !data.startDate || !data.endDate || data.endDate >= data.startDate, {
    message: "End date must be on or after the start date.",
    path: ["endDate"],
  });

const step1Schema = z.object({
  travelerCount: z
    .number()
    .int("Travelers must be a whole number.")
    .min(1, "At least 1 traveler is required.")
    .max(20, "Maximum 20 travelers per trip."),
  totalBudget: z
    .number()
    .positive("Target budget must be greater than zero."),
});

type FieldErrors = Partial<
  Record<
    "originCity" | "destinationName" | "startDate" | "endDate" | "travelerCount" | "totalBudget",
    string
  >
>;

export function TripWizard() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const { isAuthenticated, isGuest, loading: authLoading } = useAuth();
  const query = params.toString();
  const requestedPath = `${pathname}${query ? `?${query}` : ""}`;
  const preselectSlug = params.get("destination");
  const matchedPre = quickChoices.find((c) => c.slug === preselectSlug);

  useEffect(() => {
    if (authLoading || isAuthenticated || isGuest) return;
    router.replace(`/login?next=${encodeURIComponent(requestedPath)}`);
  }, [authLoading, isAuthenticated, isGuest, requestedPath, router]);

  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);

  const [originCity, setOriginCity] = useState("Lucknow");
  const [destinationName, setDestinationName] = useState(
    matchedPre?.name ?? "Udaipur"
  );
  const [startDate, setStartDate] = useState("2027-01-14");
  const [endDate, setEndDate] = useState("2027-01-17");
  const [travelerCount, setTravelerCount] = useState(2);
  const [totalBudget, setTotalBudget] = useState("35000");
  const [pace, setPace] = useState<"relaxed" | "balanced" | "packed">("balanced");
  const [dietary, setDietary] = useState<string[]>(["Vegetarian"]);
  const [interests, setInterests] = useState<string[]>(["Heritage", "Local Food"]);

  const selectedPhoto = useMemo(() => {
    const low = destinationName.trim().toLowerCase();
    return (
      quickChoices.find((c) => low.includes(c.name.toLowerCase()))?.image ??
      "/images/hero-udaipur.webp"
    );
  }, [destinationName]);

  const numDays = useMemo(() => {
    const s = new Date(startDate);
    const e = new Date(endDate);
    if (Number.isNaN(s.getTime()) || Number.isNaN(e.getTime()) || e < s) return 0;
    return Math.round((e.getTime() - s.getTime()) / (1000 * 60 * 60 * 24)) + 1;
  }, [startDate, endDate]);

  const numericBudget = Number.parseFloat(totalBudget) || 0;
  const perPerson = travelerCount > 0 ? numericBudget / travelerCount : 0;

  if (authLoading || (!isAuthenticated && !isGuest)) {
    return (
      <div role="status" className="flex min-h-48 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-forest" />
        <span className="sr-only">Checking your session</span>
      </div>
    );
  }

  const clearError = (key: keyof FieldErrors) => {
    setFieldErrors((prev) => {
      if (!prev[key]) return prev;
      const next = { ...prev };
      delete next[key];
      return next;
    });
  };

  const toggleChip = (
    list: string[],
    value: string,
    setter: (v: string[]) => void
  ) => {
    setter(
      list.includes(value) ? list.filter((i) => i !== value) : [...list, value]
    );
  };

  const validateStep = (targetStep: number): boolean => {
    if (targetStep === 0) {
      const parsed = step0Schema.safeParse({
        originCity,
        destinationName,
        startDate,
        endDate,
      });
      if (!parsed.success) {
        const next: FieldErrors = {};
        for (const issue of parsed.error.issues) {
          const key = issue.path[0] as keyof FieldErrors | undefined;
          if (key && !next[key]) next[key] = issue.message;
        }
        setFieldErrors(next);
        toast.error(parsed.error.issues[0]?.message ?? "Please check your entries.");
        return false;
      }
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next.originCity;
        delete next.destinationName;
        delete next.startDate;
        delete next.endDate;
        return next;
      });
      return true;
    }

    if (targetStep === 1) {
      const parsed = step1Schema.safeParse({
        travelerCount,
        totalBudget: numericBudget,
      });
      if (!parsed.success) {
        const next: FieldErrors = {};
        for (const issue of parsed.error.issues) {
          const key = issue.path[0] as keyof FieldErrors | undefined;
          if (key && !next[key]) next[key] = issue.message;
        }
        setFieldErrors(next);
        toast.error(parsed.error.issues[0]?.message ?? "Please check travelers and budget.");
        return false;
      }
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next.travelerCount;
        delete next.totalBudget;
        return next;
      });
      return true;
    }

    return true;
  };

  const handleContinue = () => {
    setSubmitError(null);
    if (!validateStep(step)) return;
    setStep((s) => Math.min(3, s + 1));
  };

  const handleBack = () => {
    setSubmitError(null);
    setStep((s) => Math.max(0, s - 1));
  };

  const handleLaunch = async () => {
    setSubmitError(null);
    if (!validateStep(0)) {
      setStep(0);
      return;
    }
    if (!validateStep(1)) {
      setStep(1);
      return;
    }

    setSubmitting(true);
    try {
      const created = await mvpApi.createTrip({
        origin_city: originCity.trim(),
        destination_name: destinationName.trim(),
        start_date: startDate,
        end_date: endDate,
        traveler_count: travelerCount,
        total_budget: numericBudget,
        currency: "INR",
        pace,
        dietary_preferences: dietary,
        interests,
      });
      await mvpApi.planTrip(created.id);
      toast.success("Trip generated & saved in PostgreSQL", {
        description: "Multi-agent LLM itinerary persisted with Decimal budget.",
      });
      router.push(`/trips/${created.id}/planning`);
    } catch (err) {
      const msg = getUserErrorMessage(
        err,
        "Could not create or plan trip. Ensure FastAPI is running on port 8000 and PostgreSQL is migrated."
      );
      setSubmitError(msg);
      toast.error(msg);
      setSubmitting(false);
    }
  };

  return (
    <div className="flex flex-col gap-8">
      <div>
        <Eyebrow>Trip Creation Studio</Eyebrow>
        <DisplayHeading as="h1" size="md" className="mt-2">
          Plan a new journey
        </DisplayHeading>
      </div>

      {/* Horizontal Stepper */}
      <div className="grid grid-cols-2 gap-3 border-b border-warm-gray-200 pb-5 sm:grid-cols-4">
        {steps.map((label, idx) => (
          <button
            key={label}
            type="button"
            onClick={() => {
              if (idx <= step) {
                setSubmitError(null);
                setStep(idx);
              }
            }}
            className={cn(
              "text-left transition-colors cursor-pointer",
              idx === step
                ? "text-forest"
                : idx < step
                  ? "text-charcoal"
                  : "text-warm-gray-400 cursor-default"
            )}
          >
            <div className="font-heading text-[12px] font-semibold">
              0{idx + 1} · {label}
            </div>
            <div
              className={cn(
                "mt-2 h-[3px] w-full rounded-full transition-colors",
                idx <= step ? "bg-forest" : "bg-warm-gray-200"
              )}
            />
          </button>
        ))}
      </div>

      <div className="grid gap-8 lg:grid-cols-12">
        {/* Left Step Form */}
        <div className="lg:col-span-7">
          <Card className="p-7">
            {step === 0 ? (
              <div className="flex flex-col gap-5">
                <div>
                  <p className="mb-2.5 font-heading text-[13px] font-semibold text-charcoal">
                    Quick-Select Curated Destination
                  </p>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {quickChoices.map((c) => {
                      const active =
                        destinationName.trim().toLowerCase() ===
                        c.name.toLowerCase();
                      return (
                        <button
                          key={c.slug}
                          type="button"
                          onClick={() => {
                            setDestinationName(c.name);
                            clearError("destinationName");
                          }}
                          className={cn(
                            "overflow-hidden rounded-lg border text-left transition-all cursor-pointer",
                            active
                              ? "border-forest ring-2 ring-forest/20"
                              : "border-warm-gray-200 hover:border-sage-border"
                          )}
                        >
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img
                            src={c.image}
                            alt={c.name}
                            className="h-14 w-full object-cover"
                          />
                          <div className="px-2 py-1.5 font-heading text-[12px] font-semibold text-charcoal">
                            {c.name}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <FormField
                    id="origin"
                    label="Origin City"
                    error={fieldErrors.originCity}
                  >
                    <Input
                      id="origin"
                      aria-invalid={Boolean(fieldErrors.originCity)}
                      value={originCity}
                      onChange={(e) => {
                        setOriginCity(e.target.value);
                        clearError("originCity");
                      }}
                    />
                  </FormField>
                  <FormField
                    id="destination"
                    label="Primary Destination (MVP)"
                    error={fieldErrors.destinationName}
                  >
                    <Input
                      id="destination"
                      aria-invalid={Boolean(fieldErrors.destinationName)}
                      value={destinationName}
                      onChange={(e) => {
                        setDestinationName(e.target.value);
                        clearError("destinationName");
                      }}
                    />
                  </FormField>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <FormField
                    id="start-date"
                    label="Start Date"
                    error={fieldErrors.startDate}
                  >
                    <Input
                      id="start-date"
                      type="date"
                      aria-invalid={Boolean(fieldErrors.startDate)}
                      value={startDate}
                      onChange={(e) => {
                        setStartDate(e.target.value);
                        clearError("startDate");
                        clearError("endDate");
                      }}
                    />
                  </FormField>
                  <FormField
                    id="end-date"
                    label="End Date"
                    error={fieldErrors.endDate}
                  >
                    <Input
                      id="end-date"
                      type="date"
                      aria-invalid={Boolean(fieldErrors.endDate)}
                      value={endDate}
                      onChange={(e) => {
                        setEndDate(e.target.value);
                        clearError("endDate");
                      }}
                    />
                  </FormField>
                </div>
              </div>
            ) : null}

            {step === 1 ? (
              <div className="flex flex-col gap-5">
                <FormField
                  id="travelers"
                  label="Number of Travelers"
                  error={fieldErrors.travelerCount}
                  helperText="Rooms automatically scale at 2 travelers per room."
                >
                  <Input
                    id="travelers"
                    type="number"
                    min={1}
                    max={20}
                    aria-invalid={Boolean(fieldErrors.travelerCount)}
                    className="tabular-nums"
                    value={travelerCount}
                    onChange={(e) => {
                      setTravelerCount(Math.max(1, Number(e.target.value) || 0));
                      clearError("travelerCount");
                    }}
                  />
                </FormField>

                <FormField
                  id="budget"
                  label="Total Target Budget (INR)"
                  error={fieldErrors.totalBudget}
                  helperText={`Includes default 5% contingency reserve · Approx ${formatCurrency(perPerson)} per person.`}
                >
                  <Input
                    id="budget"
                    type="number"
                    min={1000}
                    step={500}
                    aria-invalid={Boolean(fieldErrors.totalBudget)}
                    className="tabular-nums"
                    value={totalBudget}
                    onChange={(e) => {
                      setTotalBudget(e.target.value);
                      clearError("totalBudget");
                    }}
                  />
                </FormField>

                <div className="flex flex-wrap gap-2">
                  {[20000, 30000, 45000, 75000].map((amt) => (
                    <button
                      key={amt}
                      type="button"
                      onClick={() => {
                        setTotalBudget(String(amt));
                        clearError("totalBudget");
                      }}
                      className={cn(
                        "rounded-lg border px-3 py-1.5 font-heading text-[12.5px] font-semibold tabular-nums cursor-pointer",
                        numericBudget === amt
                          ? "border-forest bg-forest-soft text-forest"
                          : "border-warm-gray-200 bg-ivory text-warm-gray-700 hover:bg-ivory-muted"
                      )}
                    >
                      {formatCurrency(amt)}
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            {step === 2 ? (
              <div className="flex flex-col gap-6">
                <div>
                  <p className="mb-2.5 font-heading text-[13px] font-semibold text-charcoal">
                    Preferred Travel Pace
                  </p>
                  <div className="grid gap-2.5 sm:grid-cols-3">
                    {(
                      [
                        { id: "relaxed", title: "Relaxed", sub: "2–3 stops/day" },
                        { id: "balanced", title: "Balanced", sub: "3–5 stops/day" },
                        { id: "packed", title: "Packed", sub: "Full days" },
                      ] as const
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setPace(opt.id)}
                        className={cn(
                          "rounded-xl border p-3.5 text-left transition-colors cursor-pointer",
                          pace === opt.id
                            ? "border-forest bg-forest-soft text-forest"
                            : "border-warm-gray-200 bg-ivory text-charcoal hover:bg-ivory-muted"
                        )}
                      >
                        <div className="font-heading text-[14px] font-semibold">
                          {opt.title}
                        </div>
                        <div className="font-sans text-[12px] text-warm-gray-700">
                          {opt.sub}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <p className="mb-2.5 font-heading text-[13px] font-semibold text-charcoal">
                    Dietary Preferences
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {dietaryOptions.map((opt) => {
                      const on = dietary.includes(opt);
                      return (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => toggleChip(dietary, opt, setDietary)}
                          className={cn(
                            "rounded-lg border px-3 py-2 font-heading text-[12.5px] font-semibold cursor-pointer",
                            on
                              ? "border-forest bg-forest-soft text-forest"
                              : "border-warm-gray-200 bg-ivory text-warm-gray-700 hover:bg-ivory-muted"
                          )}
                        >
                          {on ? <Check className="mr-1 inline h-3.5 w-3.5" /> : null}
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <p className="mb-2.5 font-heading text-[13px] font-semibold text-charcoal">
                    Interests
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {interestOptions.map((opt) => {
                      const on = interests.includes(opt);
                      return (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => toggleChip(interests, opt, setInterests)}
                          className={cn(
                            "rounded-lg border px-3 py-2 font-heading text-[12.5px] font-semibold cursor-pointer",
                            on
                              ? "border-forest bg-forest-soft text-forest"
                              : "border-warm-gray-200 bg-ivory text-warm-gray-700 hover:bg-ivory-muted"
                          )}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            ) : null}

            {step === 3 ? (
              <div className="flex flex-col gap-5">
                <div className="rounded-xl border border-forest/30 bg-forest-soft p-4">
                  <div className="flex items-center gap-2 font-heading text-[12.5px] font-semibold text-forest">
                    <Sparkles className="h-4 w-4" />
                    Real Multi-Provider LLM Execution
                  </div>
                  <p className="mt-1 font-sans text-[13px] leading-relaxed text-charcoal">
                    Submitting saves your trip in <strong>PostgreSQL</strong> and
                    runs all 9 TripWise AI agents via your configured LLM chain (
                    <strong>Groq → Gemini → OpenRouter → NVIDIA NIM</strong>).
                    Monetary totals and the 5% contingency reserve are always
                    computed strictly by Python <code>Decimal</code> math. All
                    prices are estimated INR ranges — never live booking quotes.
                  </p>
                </div>

                {submitError ? (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-[#f7e4e2] p-4 font-sans text-[13.5px] text-destructive"
                  >
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{submitError}</span>
                  </div>
                ) : null}

                <div className="grid gap-3 text-[14px] sm:grid-cols-2">
                  <div className="rounded-lg border border-warm-gray-200 bg-ivory p-3.5">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      Route
                    </span>
                    <p className="mt-1 font-heading font-semibold">
                      {originCity} → {destinationName}
                    </p>
                  </div>
                  <div className="rounded-lg border border-warm-gray-200 bg-ivory p-3.5">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      Duration &amp; Travelers
                    </span>
                    <p className="mt-1 font-heading font-semibold tabular-nums">
                      {numDays} day(s) · {travelerCount} traveler(s)
                    </p>
                  </div>
                  <div className="rounded-lg border border-warm-gray-200 bg-ivory p-3.5">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      Budget Cap (INR)
                    </span>
                    <p className="mt-1 font-heading font-semibold tabular-nums">
                      {formatCurrency(numericBudget)} (5% buffer incl.)
                    </p>
                  </div>
                  <div className="rounded-lg border border-warm-gray-200 bg-ivory p-3.5">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      Pace &amp; Dietary
                    </span>
                    <p className="mt-1 font-heading font-semibold capitalize">
                      {pace} · {dietary.join(", ") || "Standard"}
                    </p>
                  </div>
                </div>
              </div>
            ) : null}

            {/* Footer Controls */}
            <div className="mt-8 flex items-center justify-between border-t border-warm-gray-200 pt-5">
              <Button
                type="button"
                variant="outline"
                disabled={step === 0 || submitting}
                onClick={handleBack}
              >
                <ArrowLeft className="h-4 w-4" />
                Back
              </Button>
              {step < 3 ? (
                <Button type="button" onClick={handleContinue}>
                  Continue
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleLaunch()}
                >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Planning...
                    </>
                  ) : (
                    <>
                      Save &amp; Run Multi-Agent Plan
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </Button>
              )}
            </div>
          </Card>
        </div>

        {/* Sticky Live Trip Brief Rail */}
        <aside className="lg:col-span-5">
          <Card className="sticky top-24 overflow-hidden p-0">
            <div className="relative h-44 bg-forest">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={selectedPhoto}
                alt={destinationName}
                className="h-full w-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#16231F]/80 via-transparent to-transparent" />
              <div className="absolute bottom-4 left-5 text-ivory">
                <p className="font-heading text-[10.5px] font-semibold uppercase tracking-[0.12em] text-[#E7BA96]">
                  Live Trip Brief
                </p>
                <p className="font-display text-[28px] leading-none">
                  {destinationName || "Select City"}
                </p>
              </div>
            </div>
            <div className="flex flex-col gap-3 p-6 text-[13.5px]">
              <div className="flex justify-between">
                <span className="text-warm-gray-700">Origin</span>
                <span className="font-heading font-semibold">
                  {originCity || "—"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-warm-gray-700">Duration</span>
                <span className="font-heading font-semibold tabular-nums">
                  {numDays > 0 ? `${numDays} day(s)` : "Invalid dates"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-warm-gray-700">Travelers</span>
                <span className="font-heading font-semibold tabular-nums">
                  {travelerCount}
                </span>
              </div>
              <div className="flex justify-between border-t border-warm-gray-200 pt-3">
                <span className="text-warm-gray-700">Target Cap</span>
                <span className="font-heading text-[16px] font-bold text-forest tabular-nums">
                  {formatCurrency(numericBudget)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-warm-gray-700">Per Person</span>
                <span className="font-heading font-semibold tabular-nums">
                  {formatCurrency(perPerson)}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-2">
                <Badge variant="sage" className="capitalize">
                  {pace}
                </Badge>
                {dietary.map((d) => (
                  <Badge key={d} variant="forest">
                    {d}
                  </Badge>
                ))}
              </div>
            </div>
          </Card>
        </aside>
      </div>
    </div>
  );
}
