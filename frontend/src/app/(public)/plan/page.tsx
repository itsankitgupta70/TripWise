import Link from "next/link";
import { ArrowLeft, Compass } from "lucide-react";
import { PageContainer } from "@/components/layout/page-container";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { landingDestinations } from "@/lib/landing-data";

export default async function PlanPlaceholderPage({
  searchParams,
}: {
  searchParams: Promise<{ destination?: string }>;
}) {
  const { destination } = await searchParams;
  const matched = landingDestinations.find((d) => d.slug === destination);

  return (
    <section className="py-24 lg:py-32">
      <PageContainer narrow>
        <div className="rounded-xl border border-warm-gray-200 bg-ivory-elevated p-8 lg:p-12">
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-full bg-forest-soft text-forest">
            <Compass className="h-6 w-6" strokeWidth={1.5} />
          </div>
          <Badge variant="terracotta">Not Yet Implemented · Phase 04 Boundary</Badge>
          <h1 className="mt-4 font-display text-[36px] font-normal leading-tight text-charcoal lg:text-[42px]">
            {matched
              ? `Trip planning for ${matched.name} opens soon.`
              : "The Trip Creation Wizard opens in an upcoming phase."}
          </h1>
          <p className="mt-4 max-w-xl font-sans text-[15px] leading-[1.68] text-warm-gray-700">
            TripWise AI does not simulate fake itineraries or pretend to run live
            AI agents before the FastAPI backend, PostgreSQL + pgvector
            database, and LangGraph multi-agent workflow are implemented.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button variant="outline" asChild>
              <Link href="/">
                <ArrowLeft className="h-4 w-4" />
                Return Home
              </Link>
            </Button>
            <Button variant="ghost" asChild>
              <Link href="/#how-it-works">Inspect Workflow Architecture</Link>
            </Button>
          </div>
        </div>
      </PageContainer>
    </section>
  );
}
