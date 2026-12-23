import Link from "next/link";
import { BrandLogo } from "@/components/layout/logo";
import { appConfig } from "@/constants/site";

export function Footer() {
  return (
    <footer className="border-t border-warm-gray-200 bg-forest text-ivory">
      <div className="mx-auto grid max-w-7xl gap-10 px-6 py-16 md:grid-cols-12 lg:px-12">
        <div className="md:col-span-5">
          <BrandLogo inverted variant="B" />
          <p className="mt-4 max-w-sm font-sans text-[14px] leading-relaxed text-ivory/75">
            {appConfig.description}
          </p>
        </div>

        <div className="md:col-span-3">
          <h4 className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta">
            Explore
          </h4>
          <ul className="mt-4 flex flex-col gap-2.5 font-sans text-[14px] text-ivory/80">
            <li>
              <Link href="/#destinations" className="transition-colors hover:text-ivory">
                Destinations
              </Link>
            </li>
            <li>
              <Link href="/#how-it-works" className="transition-colors hover:text-ivory">
                How It Works
              </Link>
            </li>
            <li>
              <Link href="/#architecture" className="transition-colors hover:text-ivory">
                Why TripWise
              </Link>
            </li>
            <li>
              <Link href="/trips/new" className="transition-colors hover:text-ivory">
                Plan a Trip
              </Link>
            </li>
          </ul>
        </div>

        <div className="md:col-span-4">
          <h4 className="font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta">
            Academic Project Attribution
          </h4>
          <p className="mt-4 font-sans text-[14px] leading-relaxed text-ivory/85">
            {appConfig.institution}
          </p>
          <p className="mt-1 font-sans text-[13px] text-ivory/70">
            Dept. of Computer Science &amp; Engineering · Dr. A.P.J. Abdul Kalam
            Technical University, Lucknow
          </p>
          <p className="mt-3 font-sans text-[12.5px] leading-relaxed text-ivory/60">
            Planning tool only: direct airline/hotel ticket payments, merchant
            bookings, and live physical GPS tracking are explicitly out of scope
            per the project synopsis.
          </p>
        </div>
      </div>

      <div className="border-t border-ivory/10">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-6 py-5 font-sans text-[13px] text-ivory/60 sm:flex-row sm:items-center sm:justify-between lg:px-12">
          <span>© 2026 {appConfig.fullName}. All sample budgets are illustrative estimates.</span>
          <span>Default currency: INR · 5% contingency reserve</span>
        </div>
      </div>
    </footer>
  );
}
