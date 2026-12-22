import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { PageContainer } from "@/components/layout/page-container";
import { SectionReveal } from "@/components/landing/section-reveal";
import { Badge } from "@/components/ui/badge";
import { landingDestinations } from "@/lib/landing-data";
import { formatCurrency } from "@/lib/utils";

export function DestinationShowcase() {
  const [featured, ...secondary] = landingDestinations;

  return (
    <section
      id="destinations"
      aria-labelledby="destinations-heading"
      className="scroll-mt-16 border-b border-warm-gray-200 bg-ivory-elevated py-20 lg:py-28"
    >
      <PageContainer>
        <SectionReveal>
          <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
            <div className="max-w-2xl">
              <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-terracotta-ink">
                Curated Destination Guides
              </p>
              <h2
                id="destinations-heading"
                className="mt-3 font-display text-[34px] font-normal leading-[1.1] tracking-[-0.015em] text-charcoal lg:text-[46px]"
              >
                Places shaped by pacing, season, and craft.
              </h2>
            </div>
            <div className="flex flex-col items-start gap-1.5 lg:items-end">
              <Badge variant="terracotta">Illustrative daily estimates</Badge>
              <p className="font-sans text-[12.5px] text-warm-gray-700">
                Sample INR ranges—not live booking quotes.
              </p>
            </div>
          </div>
        </SectionReveal>

        {/* Asymmetric editorial grid matching Phase 02 mockup */}
        <div className="mt-12 grid gap-6 lg:grid-cols-12">
          {/* Left tall feature: Jaipur */}
          <SectionReveal className="lg:col-span-6">
            <Link
              href={`/trips/new?destination=${featured.slug}`}
              className="group relative flex min-h-[460px] h-full w-full flex-col justify-end overflow-hidden rounded-xl border border-warm-gray-200 bg-forest focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest lg:min-h-[580px]"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={featured.image}
                alt={featured.alt}
                className="absolute inset-0 h-full w-full object-cover object-center transition-transform duration-700 ease-out group-hover:scale-[1.03]"
              />
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-t from-[#16231F]/86 via-[#16231F]/28 to-transparent"
              />
              <div className="relative z-10 p-8 lg:p-10 text-ivory">
                <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-[#E7BA96]">
                  {featured.region}, {featured.country} · Best {featured.bestSeason}
                </p>
                <h3 className="mt-2 font-display text-[38px] font-normal leading-none lg:text-[46px]">
                  {featured.name}
                </h3>
                <p className="mt-3 max-w-md font-sans text-[14.5px] leading-relaxed text-ivory/85">
                  {featured.description}
                </p>
                <div className="mt-6 flex items-end justify-between border-t border-ivory/20 pt-4">
                  <div>
                    <p className="font-heading text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ivory/70">
                      Illustrative Daily Estimate
                    </p>
                    <p className="mt-0.5 font-heading text-[16px] font-semibold text-ivory tabular-nums">
                      {formatCurrency(featured.dailyBudgetMin, "INR")} –{" "}
                      {formatCurrency(featured.dailyBudgetMax, "INR")}
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1.5 font-heading text-[13px] font-semibold text-ivory">
                    Explore
                    <ArrowUpRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                  </span>
                </div>
              </div>
            </Link>
          </SectionReveal>

          {/* Right stacked pair: Rishikesh & Kyoto */}
          <div className="grid gap-6 lg:col-span-6">
            {secondary.map((dest, idx) => (
              <SectionReveal key={dest.slug} delay={(idx + 1) * 0.08}>
                <Link
                  href={`/trips/new?destination=${dest.slug}`}
                  className="group relative flex min-h-[278px] h-full w-full flex-col justify-end overflow-hidden rounded-xl border border-warm-gray-200 bg-forest focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={dest.image}
                    alt={dest.alt}
                    className="absolute inset-0 h-full w-full object-cover object-center transition-transform duration-700 ease-out group-hover:scale-[1.03]"
                  />
                  <div
                    aria-hidden="true"
                    className="absolute inset-0 bg-gradient-to-t from-[#16231F]/88 via-[#16231F]/30 to-transparent"
                  />
                  <div className="relative z-10 p-7 lg:p-8 text-ivory">
                    <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.14em] text-[#E7BA96]">
                      {dest.region}, {dest.country} · Best {dest.bestSeason}
                    </p>
                    <h3 className="mt-1.5 font-display text-[32px] font-normal leading-none">
                      {dest.name}
                    </h3>
                    <p className="mt-2 max-w-lg font-sans text-[14px] leading-relaxed text-ivory/85">
                      {dest.description}
                    </p>
                    <div className="mt-5 flex items-end justify-between border-t border-ivory/20 pt-3.5">
                      <div>
                        <p className="font-heading text-[10px] font-semibold uppercase tracking-[0.1em] text-ivory/70">
                          Illustrative Daily Estimate
                        </p>
                        <p className="mt-0.5 font-heading text-[15px] font-semibold text-ivory tabular-nums">
                          {formatCurrency(dest.dailyBudgetMin, "INR")} –{" "}
                          {formatCurrency(dest.dailyBudgetMax, "INR")}
                        </p>
                      </div>
                      <span className="inline-flex items-center gap-1.5 font-heading text-[13px] font-semibold text-ivory">
                        Explore
                        <ArrowUpRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                      </span>
                    </div>
                  </div>
                </Link>
              </SectionReveal>
            ))}
          </div>
        </div>
      </PageContainer>
    </section>
  );
}
