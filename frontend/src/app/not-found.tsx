import Link from "next/link";
import { Compass } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-ivory px-6 text-center">
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-full bg-forest-soft text-forest">
        <Compass className="h-7 w-7" strokeWidth={1.5} />
      </div>
      <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta-ink">
        Error 404
      </p>
      <h1 className="mt-2 font-display text-[36px] font-normal leading-tight text-charcoal sm:text-[44px]">
        This route isn’t on our map.
      </h1>
      <p className="mt-3 max-w-md font-sans text-[15px] leading-relaxed text-warm-gray-700">
        The page you requested does not exist or has not been built yet in the
        current implementation phase.
      </p>
      <Button asChild className="mt-7">
        <Link href="/">Return Home</Link>
      </Button>
    </div>
  );
}
