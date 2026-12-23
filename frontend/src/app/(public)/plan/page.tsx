import { redirect } from "next/navigation";

export default async function PlanPlaceholderPage({
  searchParams,
}: {
  searchParams: Promise<{ destination?: string }>;
}) {
  const { destination } = await searchParams;
  const query = destination
    ? `?destination=${encodeURIComponent(destination)}`
    : "";
  redirect(`/trips/new${query}`);
}
