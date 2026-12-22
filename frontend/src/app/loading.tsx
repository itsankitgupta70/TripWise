import { PageContainer } from "@/components/layout/page-container";
import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="min-h-screen bg-ivory py-16">
      <PageContainer>
        <Skeleton className="h-4 w-32" />
        <Skeleton className="mt-4 h-12 w-2/3 max-w-xl" />
        <Skeleton className="mt-3 h-5 w-1/2 max-w-md" />
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          <Skeleton className="h-56 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
        </div>
      </PageContainer>
    </div>
  );
}
