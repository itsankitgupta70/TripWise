import Link from "next/link";
import { ArrowDownRight, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";

export function HeroSection() {
  return (
    <section
      aria-label="TripWise AI introduction"
      className="relative flex min-h-[82vh] w-full items-end overflow-hidden bg-forest"
    >
      {/* Full-bleed approved Udaipur editorial photograph */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/images/hero-udaipur.webp"
        alt="Udaipur Lake Pichola lakeside havelis reflecting calm water at golden hour"
        className="absolute inset-0 h-full w-full object-cover object-center saturate-[0.95] contrast-[1.03]"
      />

      {/* Restrained warm-charcoal editorial scrim for effortless headline contrast */}
      <div
        aria-hidden="true"
        className="absolute inset-0 bg-gradient-to-t from-[#16231F]/88 via-[#16231F]/38 to-[#16231F]/18"
      />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-6 pb-16 pt-32 lg:px-12 lg:pb-24">
        <div className="max-w-3xl">
          <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.16em] text-[#E7BA96]">
            Multi-Agent AI Travel Planning
          </p>
          <h1 className="mt-4 font-display text-[44px] font-normal leading-[1.05] tracking-[-0.02em] text-ivory sm:text-[58px] lg:text-[68px]">
            Journeys planned with{" "}
            <span className="italic text-[#E7BA96]">quiet intelligence.</span>
          </h1>
          <p className="mt-6 max-w-xl font-sans text-[16px] leading-[1.68] text-ivory/88 lg:text-[17px]">
            TripWise AI crafts personalized multi-day itineraries through
            specialized AI agents, source-grounded travel research, and
            deterministic Python budget optimization—without guesswork or
            hidden arithmetic errors.
          </p>

          <div className="mt-9 flex flex-wrap items-center gap-3.5">
            <Button variant="accent" size="lg" asChild>
              <Link href="/trips/new">
                Plan a Trip
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button
              variant="outline"
              size="lg"
              asChild
              className="border-ivory/40 bg-transparent text-ivory hover:bg-ivory/12 hover:text-ivory"
            >
              <Link href="/#destinations">
                Explore Destinations
                <ArrowDownRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
