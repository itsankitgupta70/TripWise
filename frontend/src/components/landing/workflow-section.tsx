"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { PageContainer } from "@/components/layout/page-container";
import { editorialEasing } from "@/constants/site";
import { workflowStages } from "@/lib/landing-data";
import { cn } from "@/lib/utils";

const modeStyles = {
  Sequential: "border-ivory/20 bg-ivory/10 text-ivory",
  Parallel: "border-terracotta/50 bg-terracotta/20 text-[#F7EADF]",
  Deterministic: "border-[#9EC1B1]/50 bg-[#2C5247] text-[#E3EBE7]",
  Conditional: "border-terracotta/70 bg-terracotta text-[#1D1B18]",
} as const;

export function WorkflowSection() {
  const [activeId, setActiveId] = useState<string>(workflowStages[0].id);
  const activeStage =
    workflowStages.find((stage) => stage.id === activeId) ?? workflowStages[0];

  return (
    <section
      id="how-it-works"
      aria-labelledby="workflow-heading"
      className="scroll-mt-16 bg-forest py-20 text-ivory lg:py-28"
    >
      <PageContainer>
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="max-w-2xl">
            <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-[#E7BA96]">
              How TripWise Works · Illustrative Workflow
            </p>
            <h2
              id="workflow-heading"
              className="mt-3 font-display text-[34px] font-normal leading-[1.1] tracking-[-0.015em] text-ivory lg:text-[46px]"
            >
              A disciplined multi-agent pipeline, not a black-box prompt.
            </h2>
          </div>
          <p className="max-w-sm font-sans text-[13.5px] leading-relaxed text-ivory/72">
            Select any stage below to inspect the planned LangGraph architecture.
            This walkthrough is illustrative—no live AI execution runs on this
            page.
          </p>
        </div>

        {/* Horizontal Interactive Stage Selector */}
        <div
          role="tablist"
          aria-label="Multi-agent workflow stages"
          className="mt-12 grid grid-cols-2 gap-2 border-b border-ivory/15 pb-0 sm:grid-cols-3 lg:grid-cols-6"
        >
          {workflowStages.map((stage) => {
            const isActive = stage.id === activeId;
            return (
              <button
                key={stage.id}
                role="tab"
                type="button"
                aria-selected={isActive}
                onClick={() => setActiveId(stage.id)}
                className={cn(
                  "relative flex flex-col items-start gap-1 px-3 pb-4 pt-3 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-terracotta cursor-pointer",
                  isActive ? "text-ivory" : "text-ivory/60 hover:text-ivory/90"
                )}
              >
                <span className="font-heading text-[10.5px] font-semibold uppercase tracking-[0.12em] tabular-nums">
                  {stage.step}
                </span>
                <span className="font-heading text-[14px] font-semibold leading-snug">
                  {stage.shortLabel}
                </span>
                {isActive ? (
                  <motion.span
                    layoutId="workflow-active-rule"
                    transition={{ duration: 0.28, ease: editorialEasing }}
                    className="absolute inset-x-0 bottom-0 h-[2px] bg-terracotta"
                  />
                ) : null}
              </button>
            );
          })}
        </div>

        {/* Selected Stage Detail Panel */}
        <div className="mt-10 min-h-[230px]">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={activeStage.id}
              role="tabpanel"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.28, ease: editorialEasing }}
              className="grid gap-10 lg:grid-cols-12 lg:items-start"
            >
              <div className="lg:col-span-7">
                <div className="flex flex-wrap items-center gap-3">
                  <span
                    className={cn(
                      "rounded-full border px-2.5 py-1 font-heading text-[11px] font-semibold tracking-[0.04em]",
                      modeStyles[activeStage.mode]
                    )}
                  >
                    {activeStage.mode}
                  </span>
                  <span className="font-heading text-[12px] text-ivory/60 tabular-nums">
                    Stage {activeStage.step} of 06
                  </span>
                </div>

                <h3 className="mt-4 font-display text-[32px] font-normal leading-tight text-ivory">
                  {activeStage.title}
                </h3>
                <p className="mt-3 max-w-2xl font-sans text-[15.5px] leading-[1.68] text-ivory/82">
                  {activeStage.description}
                </p>

                <div className="mt-6 flex flex-wrap items-center gap-2.5">
                  {activeStage.roles.map((role) => (
                    <span
                      key={role}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-ivory/15 bg-ivory/8 px-3 py-1.5 font-heading text-[12.5px] font-medium text-ivory/95"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5 text-terracotta" />
                      {role}
                    </span>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-ivory/15 bg-[#182E28] p-6 lg:col-span-5 lg:p-7">
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-[#E7BA96]">
                  Illustrative Stage Output
                </p>
                <p className="mt-3 font-sans text-[14.5px] leading-[1.65] text-ivory/90 tabular-nums">
                  {activeStage.outputExample}
                </p>
                <div className="mt-6 flex items-center gap-2 border-t border-ivory/12 pt-4 font-heading text-[12px] text-ivory/65">
                  <span>Next in pipeline</span>
                  <ArrowRight className="h-3.5 w-3.5 text-terracotta" />
                  <span className="text-ivory/90">
                    {workflowStages.find(
                      (s) =>
                        Number(s.step) === Number(activeStage.step) + 1
                    )?.shortLabel ?? "Persisted to PostgreSQL"}
                  </span>
                </div>
              </div>
            </motion.div>
          </AnimatePresence>
        </div>

        {/* All 7 Core Agent Roles Overview Line */}
        <div className="mt-14 border-t border-ivory/15 pt-8">
          <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-ivory/60">
            Full Specialist Roster
          </p>
          <p className="mt-2 font-sans text-[14px] leading-relaxed text-ivory/82">
            Destination Research &nbsp;·&nbsp; Transportation &nbsp;·&nbsp;
            Accommodation &nbsp;·&nbsp; Food &nbsp;·&nbsp; Activities
            &nbsp;·&nbsp; Budget (Deterministic Python) &nbsp;·&nbsp; Itinerary
            Optimizer
          </p>
        </div>
      </PageContainer>
    </section>
  );
}
