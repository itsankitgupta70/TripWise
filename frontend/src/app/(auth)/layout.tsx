import { BrandLogo } from "@/components/layout/logo";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="grid min-h-screen bg-ivory lg:grid-cols-2">
      <aside className="hidden flex-col justify-between bg-forest p-12 text-ivory lg:flex">
        <BrandLogo inverted />
        <div className="max-w-md">
          <p className="font-display text-[34px] italic leading-tight text-ivory">
            “Good travel planning feels calm before the journey even begins.”
          </p>
          <p className="mt-4 font-sans text-[14px] text-ivory/75">
            Multi-agent orchestration · Deterministic INR budgets · Grounded RAG research
          </p>
        </div>
        <p className="font-sans text-[12px] text-ivory/55">
          TripWise AI · Auth Shell Foundation
        </p>
      </aside>
      <main className="flex flex-col items-center justify-center p-6 sm:p-10">
        <div className="mb-8 lg:hidden">
          <BrandLogo />
        </div>
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  );
}
