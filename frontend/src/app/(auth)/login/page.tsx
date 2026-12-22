import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export default function LoginPlaceholderPage() {
  return (
    <div className="rounded-xl border border-warm-gray-200 bg-ivory-elevated p-8">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full bg-forest-soft text-forest">
        <ShieldCheck className="h-5 w-5" strokeWidth={1.75} />
      </div>
      <Badge variant="sage">Phase 04 Boundary</Badge>
      <h1 className="mt-3 font-display text-[32px] font-normal leading-tight text-charcoal">
        Sign in arrives with backend auth.
      </h1>
      <p className="mt-3 font-sans text-[14.5px] leading-relaxed text-warm-gray-700">
        Authentication is intentionally not mocked in Phase 04. Real JWT +
        HttpOnly refresh-cookie login will connect once the FastAPI backend and
        PostgreSQL database are implemented.
      </p>
      <Button variant="outline" asChild className="mt-6">
        <Link href="/">
          <ArrowLeft className="h-4 w-4" />
          Back to Landing Page
        </Link>
      </Button>
    </div>
  );
}
