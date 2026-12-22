import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { TripWizard } from "@/features/trips/trip-wizard";

export default function NewTripPage() {
  return (
    <Suspense fallback={<Skeleton className="h-[520px] w-full rounded-xl" />}>
      <TripWizard />
    </Suspense>
  );
}
