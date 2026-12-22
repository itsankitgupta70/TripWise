import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PageContainer } from "@/components/layout/page-container";
import { SectionReveal } from "@/components/landing/section-reveal";
import { Button } from "@/components/ui/button";

export function ClosingCta() {
  return (
    <section
      aria-labelledby="closing-cta-heading"
      className="bg-ivory-elevated py-24 lg:py-32"
    >
      <PageContainer narrow>
        <SectionReveal className="text-center">
          <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta-ink">
            Begin Planning
          </p>
          <h2
            id="closing-cta-heading"
            className="mt-4 font-display text-[36px] font-normal leading-[1.08] tracking-[-0.015em] text-charcoal sm:text-[46px] lg:text-[52px]"
          >
            Travel more thoughtfully.{" "}
            <span className="italic text-forest">Plan with precision.</span>
          </h2>
          <p className="mx-auto mt-5 max-w-xl font-sans text-[15.5px] leading-[1.68] text-warm-gray-700">
            TripWise AI is built as an academic major project demonstrating
            collaborative multi-agent orchestration, vector retrieval, and
            exact financial tracking—without direct booking or payment flows.
          </p>
          <div className="mt-9 flex flex-wrap items-center justify-center gap-3.5">
            <Button size="lg" asChild>
              <Link href="/trips/new">
                Plan a Trip
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button variant="outline" size="lg" asChild>
              <Link href="/#destinations">Revisit Destinations</Link>
            </Button>
          </div>
        </SectionReveal>
      </PageContainer>
    </section>
  );
}
