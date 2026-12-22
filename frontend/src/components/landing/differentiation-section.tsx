import { PageContainer } from "@/components/layout/page-container";
import { SectionReveal } from "@/components/landing/section-reveal";

const strengths = [
  {
    number: "01",
    heading: "Personalized multi-constraint trip planning",
    body: "Capture trip dates, traveler counts, hard INR budgets, pace preferences, and dietary requirements once. FastAPI and Pydantic validate every constraint before planning begins, and one primary destination keeps MVP itineraries focused and coherent.",
    detail: "Single primary destination MVP · Extensible architecture",
  },
  {
    number: "02",
    heading: "Source-grounded recommendations with provenance",
    body: "Every venue and guide snippet tracks where it came from—separating live web research, seeded PostgreSQL pgvector guides, modeled cost estimates, and items you add yourself. Nothing is disguised as a live booking price.",
    detail: "web_researched · rag_seeded · estimated · user_added",
  },
  {
    number: "03",
    heading: "Transparent budget allocation and optimization",
    body: "Category totals, per-person splits, and the default 5% contingency reserve are calculated exclusively in Python Decimal math. When an itinerary exceeds your cap, the Optimizer swaps unlocked high-cost items and logs every change.",
    detail: "Bounded loop (max 3 iterations) · Zero LLM arithmetic",
  },
] as const;

export function DifferentiationSection() {
  return (
    <section
      id="architecture"
      aria-labelledby="architecture-heading"
      className="scroll-mt-16 border-b border-warm-gray-200 bg-ivory py-20 lg:py-28"
    >
      <PageContainer>
        <SectionReveal>
          <div className="max-w-2xl">
            <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta-ink">
              Why TripWise AI
            </p>
            <h2
              id="architecture-heading"
              className="mt-3 font-display text-[34px] font-normal leading-[1.1] tracking-[-0.015em] text-charcoal lg:text-[46px]"
            >
              Built for clarity, verifiability, and calm planning.
            </h2>
          </div>
        </SectionReveal>

        <div className="mt-14 divide-y divide-warm-gray-200 border-y border-warm-gray-200">
          {strengths.map((item, idx) => (
            <SectionReveal key={item.number} delay={idx * 0.06}>
              <div className="grid gap-4 py-9 lg:grid-cols-12 lg:items-baseline lg:gap-8">
                <p className="font-heading text-[12px] font-semibold tracking-[0.12em] text-sage tabular-nums lg:col-span-1">
                  {item.number}
                </p>
                <h3 className="font-display text-[26px] font-normal leading-snug text-charcoal lg:col-span-4 lg:text-[28px]">
                  {item.heading}
                </h3>
                <div className="lg:col-span-7">
                  <p className="font-sans text-[15px] leading-[1.68] text-warm-gray-700">
                    {item.body}
                  </p>
                  <p className="mt-3 font-heading text-[12px] font-semibold tracking-[0.04em] text-forest">
                    {item.detail}
                  </p>
                </div>
              </div>
            </SectionReveal>
          ))}
        </div>
      </PageContainer>
    </section>
  );
}
