"use client";

import { useState } from "react";
import { motion } from "motion/react";
import {
  ArrowRight,
  Bell,
  ChevronDown,
  Compass,
  Copy,
  MapPin,
  Settings,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { Badge, ProvenanceBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { CardSkeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  BodyText,
  DisplayHeading,
  Eyebrow,
  SectionHeading,
} from "@/components/ui/typography";
import { PageContainer } from "@/components/layout/page-container";
import { brandSwatches, editorialEasing } from "@/constants/site";
import { foundationSampleDestinations } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/utils";

export function FoundationShowcase() {
  const [destination, setDestination] = useState("Udaipur, Rajasthan");
  const [budget, setBudget] = useState("35000");
  const [showError, setShowError] = useState(false);

  const numericBudget = Number.parseFloat(budget);
  const budgetError =
    budget.trim() === "" || Number.isNaN(numericBudget) || numericBudget <= 0
      ? "Enter a positive target budget so the Python engine can validate constraints."
      : undefined;

  return (
    <div className="flex flex-col">
      {/* Editorial Hero */}
      <section className="border-b border-warm-gray-200 bg-ivory py-20 lg:py-28">
        <PageContainer>
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: editorialEasing }}
            className="max-w-3xl"
          >
            <Eyebrow>Phase 03 · Frontend Foundation</Eyebrow>
            <DisplayHeading as="h1" size="xl" className="mt-4">
              Journeys planned with{" "}
              <span className="italic text-forest">quiet intelligence.</span>
            </DisplayHeading>
            <BodyText size="lg" muted className="mt-6 max-w-2xl">
              This is the verified design-system foundation for TripWise AI —
              warm ivory paper tones, deep forest green actions, restrained
              terracotta accents, editorial typography, and reusable shadcn/ui
              primitives ready for the multi-agent workspace.
            </BodyText>
            <div className="mt-9 flex flex-wrap items-center gap-3">
              <Button
                size="lg"
                onClick={() =>
                  toast.success("Notification system ready", {
                    description:
                      "Sonner toasts are styled to match TripWise AI's warm ivory tokens.",
                  })
                }
              >
                Trigger Toast Notification
                <ArrowRight className="h-4 w-4" />
              </Button>
              <Button variant="outline" size="lg" asChild>
                <a href="#components">Explore Primitives</a>
              </Button>
            </div>
          </motion.div>

          {/* Editorial Promise Strip — hairline dividers, no icon-box clutter */}
          <div className="mt-16 grid gap-8 border-t border-warm-gray-200 pt-10 md:grid-cols-3 md:gap-0">
            {[
              {
                label: "01 · Multi-Agent",
                title: "LangGraph Orchestration",
                copy: "Supervisor + 8 specialized agents wired with bounded budget-optimization loops.",
              },
              {
                label: "02 · Deterministic",
                title: "Exact Python Budgets",
                copy: "All totals, splits, and variance checks use Decimal arithmetic — zero LLM math.",
              },
              {
                label: "03 · Grounded",
                title: "Transparent Provenance",
                copy: "Every suggestion clearly separates live web research, seeded guides, and estimates.",
              },
            ].map((item, idx) => (
              <div
                key={item.label}
                className={
                  idx > 0
                    ? "md:border-l md:border-warm-gray-200 md:pl-8"
                    : "md:pr-8"
                }
              >
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-sage">
                  {item.label}
                </p>
                <SectionHeading size="md" className="mt-2">
                  {item.title}
                </SectionHeading>
                <BodyText size="sm" muted className="mt-1.5">
                  {item.copy}
                </BodyText>
              </div>
            ))}
          </div>
        </PageContainer>
      </section>

      {/* Color Tokens & Sample Editorial Cards */}
      <section id="foundation" className="border-b border-warm-gray-200 py-20">
        <PageContainer>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <Eyebrow>Design Tokens</Eyebrow>
              <DisplayHeading as="h2" size="md" className="mt-2">
                Palette & Destination Card Language
              </DisplayHeading>
            </div>
            <Badge variant="sage">Sample Placeholder Data</Badge>
          </div>

          {/* Swatches */}
          <div className="mt-10 grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-8">
            {brandSwatches.map((swatch) => (
              <div key={swatch.token} className="flex flex-col gap-2">
                <div
                  className="h-16 w-full rounded-xl border border-warm-gray-200"
                  style={{ backgroundColor: swatch.hex }}
                />
                <div>
                  <p className="font-heading text-[12px] font-semibold text-charcoal">
                    {swatch.name}
                  </p>
                  <p className="font-sans text-[11px] text-warm-gray-700 tabular-nums">
                    {swatch.hex}
                  </p>
                </div>
              </div>
            ))}
          </div>

          {/* Editorial Destination Cards (Mock Data clearly isolated in lib/mock-data.ts) */}
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {foundationSampleDestinations.map((dest) => (
              <Card
                key={dest.id}
                className="flex flex-col overflow-hidden hover:shadow-editorial-sm"
              >
                <div className="flex aspect-[16/9] items-end justify-between bg-forest p-5 text-ivory">
                  <div className="flex items-center gap-1.5 text-ivory/75">
                    <MapPin className="h-3.5 w-3.5" />
                    <span className="font-heading text-[11px] font-semibold uppercase tracking-[0.1em]">
                      {dest.state_or_region}, {dest.country}
                    </span>
                  </div>
                  <Compass className="h-5 w-5 text-terracotta/90" strokeWidth={1.5} />
                </div>
                <CardHeader>
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-display text-[28px] font-normal leading-none text-charcoal">
                      {dest.name}
                    </h3>
                    <ProvenanceBadge type={dest.provenance} />
                  </div>
                  <CardDescription className="mt-2">{dest.summary}</CardDescription>
                </CardHeader>
                <CardFooter className="mt-auto">
                  <div>
                    <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.08em] text-warm-gray-700">
                      Est. Daily Spend
                    </p>
                    <p className="mt-0.5 font-heading text-[15px] font-semibold text-charcoal tabular-nums">
                      {formatCurrency(dest.avg_daily_budget_min, dest.currency)} –{" "}
                      {formatCurrency(dest.avg_daily_budget_max, dest.currency)}
                    </p>
                  </div>
                  <span className="font-sans text-[12px] text-warm-gray-700">
                    {dest.best_season}
                  </span>
                </CardFooter>
              </Card>
            ))}
          </div>
        </PageContainer>
      </section>

      {/* Interactive Primitives */}
      <section id="components" className="border-b border-warm-gray-200 py-20">
        <PageContainer>
          <Eyebrow>Reusable Primitives</Eyebrow>
          <DisplayHeading as="h2" size="md" className="mt-2">
            Buttons, Forms, Tabs, Dialogs & Dropdowns
          </DisplayHeading>

          <Tabs defaultValue="controls" className="mt-10">
            <TabsList>
              <TabsTrigger value="controls">Buttons & Badges</TabsTrigger>
              <TabsTrigger value="forms">Inputs & Validation</TabsTrigger>
              <TabsTrigger value="overlays">Dialogs & Menus</TabsTrigger>
            </TabsList>

            <TabsContent value="controls">
              <Card>
                <CardHeader>
                  <CardTitle>Button Variants & Provenance Badges</CardTitle>
                  <CardDescription>
                    Built on class-variance-authority and Radix Slot with accessible focus rings.
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex flex-col gap-6">
                  <div className="flex flex-wrap items-center gap-3">
                    <Button>Primary (Forest)</Button>
                    <Button variant="accent">Accent (Terracotta)</Button>
                    <Button variant="outline">Outline</Button>
                    <Button variant="secondary">Secondary</Button>
                    <Button variant="ghost">Ghost</Button>
                    <Button variant="destructive">Destructive</Button>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 border-t border-warm-gray-200 pt-5">
                    <ProvenanceBadge type="web_researched" />
                    <ProvenanceBadge type="rag_seeded" />
                    <ProvenanceBadge type="estimated" />
                    <ProvenanceBadge type="user_added" />
                    <Badge variant="forest">Within Budget</Badge>
                    <Badge variant="terracotta">Over Budget</Badge>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="forms">
              <Card>
                <CardHeader>
                  <CardTitle>Validated Trip Constraint Inputs</CardTitle>
                  <CardDescription>
                    Labels always stay visible above fields; inline errors pair icons with clear copy.
                  </CardDescription>
                </CardHeader>
                <CardContent className="grid gap-6 md:grid-cols-2">
                  <FormField
                    id="demo-destination"
                    label="Primary Destination"
                    helperText="Will connect to cached Photon geocoding in Phase 07."
                  >
                    <Input
                      id="demo-destination"
                      value={destination}
                      onChange={(e) => setDestination(e.target.value)}
                      placeholder="e.g. Jaipur, Rajasthan"
                    />
                  </FormField>

                  <FormField
                    id="demo-budget"
                    label="Total Trip Budget (INR)"
                    error={budgetError}
                    helperText={
                      !budgetError
                        ? `Formatted preview: ${formatCurrency(budget, "INR")}`
                        : undefined
                    }
                  >
                    <Input
                      id="demo-budget"
                      type="number"
                      className="tabular-nums"
                      aria-invalid={Boolean(budgetError)}
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      placeholder="35000"
                    />
                  </FormField>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="overlays">
              <Card>
                <CardHeader>
                  <CardTitle>Accessible Overlays</CardTitle>
                  <CardDescription>
                    Radix Dialog and DropdownMenu primitives themed to TripWise AI tokens.
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex flex-wrap items-center gap-3">
                  <Dialog>
                    <DialogTrigger asChild>
                      <Button variant="outline">
                        <SlidersHorizontal className="h-4 w-4" />
                        Open Sample Dialog
                      </Button>
                    </DialogTrigger>
                    <DialogContent>
                      <DialogHeader>
                        <DialogTitle>Confirm Budget Optimization</DialogTitle>
                        <DialogDescription>
                          The Itinerary Optimizer replaces unlocked high-cost items
                          and re-runs deterministic Python math (capped at 3 loops).
                        </DialogDescription>
                      </DialogHeader>
                      <DialogFooter>
                        <Button
                          variant="outline"
                          onClick={() => toast("Action cancelled")}
                        >
                          Cancel
                        </Button>
                        <Button
                          onClick={() =>
                            toast.success("Dialog interaction verified")
                          }
                        >
                          Run Optimizer
                        </Button>
                      </DialogFooter>
                    </DialogContent>
                  </Dialog>

                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="secondary">
                        Trip Actions
                        <ChevronDown className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start">
                      <DropdownMenuLabel>Manage Draft</DropdownMenuLabel>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem
                        onClick={() => toast("Trip duplicated (demo feedback)")}
                      >
                        <Copy className="h-4 w-4 text-warm-gray-700" />
                        Duplicate Trip
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        onClick={() => toast("Preferences open in Phase 08")}
                      >
                        <Settings className="h-4 w-4 text-warm-gray-700" />
                        Default Preferences
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem
                        className="text-destructive focus:bg-[#f7e4e2]"
                        onClick={() => toast.error("Delete requires confirmation modal")}
                      >
                        <Trash2 className="h-4 w-4" />
                        Delete Trip
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>

                  <Button
                    variant="ghost"
                    onClick={() =>
                      toast.info("Toast notification preview", {
                        description: "All API errors and saves surface through Sonner.",
                      })
                    }
                  >
                    <Bell className="h-4 w-4" />
                    Preview Toast
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </PageContainer>
      </section>

      {/* Loading, Empty & Error States */}
      <section id="states" className="py-20">
        <PageContainer>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <Eyebrow>System Resilience</Eyebrow>
              <DisplayHeading as="h2" size="md" className="mt-2">
                Loading Skeletons, Empty & Error States
              </DisplayHeading>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowError((prev) => !prev)}
            >
              {showError ? "Hide Error Preview" : "Show Error Preview"}
            </Button>
          </div>

          {showError ? (
            <ErrorState
              className="mt-8"
              title="Web research temporarily unavailable"
              message="Live search returned a rate limit (429). TripWise AI safely fell back to the seeded pgvector knowledge base for this draft."
              onRetry={() => toast("Retrying research adapter...")}
            />
          ) : null}

          <div className="mt-8 grid gap-6 lg:grid-cols-2">
            <CardSkeleton />
            <EmptyState
              title="No saved trips yet"
              description="When you create your first itinerary, day-wise schedules, interactive maps, and deterministic budget audits will appear here."
              actionLabel="Preview Wizard Toast"
              onAction={() =>
                toast.message("Trip Creation Wizard arrives in the next build phase")
              }
            />
          </div>
        </PageContainer>
      </section>
    </div>
  );
}
