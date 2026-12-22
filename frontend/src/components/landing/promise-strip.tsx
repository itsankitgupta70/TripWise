import { PageContainer } from "@/components/layout/page-container";
import { SectionReveal } from "@/components/landing/section-reveal";

const promises = [
  {
    index: "01",
    title: "Multi-Agent Intelligence",
    description:
      "A central LangGraph Supervisor coordinates specialized agents for destination research, transit, stays, dining, activities, and iterative cost optimization.",
  },
  {
    index: "02",
    title: "Grounded Travel Research",
    description:
      "Recommendations draw from a PostgreSQL pgvector knowledge base and optional live web search—carrying clear provenance labels so nothing pretends to be live data.",
  },
  {
    index: "03",
    title: "Deterministic Budget Planning",
    description:
      "Every subtotal, traveler split, 5% contingency reserve, and budget variance check runs inside pure Python Decimal math—never LLM-generated arithmetic.",
  },
] as const;

export function PromiseStrip() {
  return (
    <section
      aria-label="Core principles"
      className="border-b border-warm-gray-200 bg-ivory py-16 lg:py-20"
    >
      <PageContainer>
        <SectionReveal>
          <div className="grid gap-10 md:grid-cols-3 md:gap-0">
            {promises.map((item, idx) => (
              <div
                key={item.index}
                className={
                  idx > 0
                    ? "md:border-l md:border-warm-gray-200 md:pl-10 lg:pl-12"
                    : "md:pr-10 lg:pr-12"
                }
              >
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta-ink tabular-nums">
                  {item.index}
                </p>
                <h2 className="mt-3 font-heading text-[19px] font-semibold leading-snug tracking-[-0.015em] text-charcoal">
                  {item.title}
                </h2>
                <p className="mt-2.5 font-sans text-[14.5px] leading-[1.65] text-warm-gray-700">
                  {item.description}
                </p>
              </div>
            ))}
          </div>
        </SectionReveal>
      </PageContainer>
    </section>
  );
}
