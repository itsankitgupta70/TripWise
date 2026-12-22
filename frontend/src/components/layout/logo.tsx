import Link from "next/link";
import { appConfig } from "@/constants/site";
import type { LogoVariant } from "@/lib/env";
import { cn } from "@/lib/utils";

interface BrandLogoProps {
  inverted?: boolean;
  compact?: boolean;
  variant?: LogoVariant;
  className?: string;
}

function LogoMark({
  variant,
  inverted,
}: {
  variant: LogoVariant;
  inverted: boolean;
}) {
  const primary = inverted ? "#F5F2EB" : "#203C34";
  const cutout = inverted ? "#203C34" : "#F5F2EB";
  const accent = "#D98C58";

  if (variant === "A") {
    return (
      <svg width="28" height="28" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path
          d="M16 3C10.5 3 6 7.4 6 12.8C6 20 16 29 16 29C16 29 26 20 26 12.8C26 7.4 21.5 3 16 3Z"
          fill={primary}
        />
        <path
          d="M16 7L17.6 11.2L21.8 12.8L17.6 14.4L16 18.6L14.4 14.4L10.2 12.8L14.4 11.2L16 7Z"
          fill={cutout}
        />
        <circle cx="16" cy="12.8" r="1.5" fill={accent} />
      </svg>
    );
  }

  if (variant === "C") {
    return (
      <svg width="28" height="28" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path d="M4 8.5L11 5.5V23.5L4 26.5V8.5Z" fill={primary} />
        <path d="M12.5 5.8L19.5 8.8V26.5L12.5 23.5V5.8Z" fill="#7A8F86" />
        <path d="M21 8.5L28 5.5V23.5L21 26.5V8.5Z" fill={primary} />
        <circle cx="24.5" cy="11.5" r="2.1" fill={accent} />
      </svg>
    );
  }

  // Direction B — Meridian Arc (current owner preference; configurable via NEXT_PUBLIC_LOGO_VARIANT)
  return (
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="16" cy="16" r="11.5" stroke={primary} strokeWidth="2.1" />
      <ellipse cx="16" cy="16" rx="5.2" ry="11.5" stroke="#7A8F86" strokeWidth="1.25" />
      <path
        d="M6.2 21.2C10.5 12.8 18 9.4 24.4 9.8"
        stroke={primary}
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      <circle cx="24.4" cy="9.8" r="3.1" fill={accent} stroke={cutout} strokeWidth="1" />
    </svg>
  );
}

export function BrandLogo({
  inverted = false,
  compact = false,
  variant = appConfig.logoVariant,
  className,
}: BrandLogoProps) {
  return (
    <Link
      href="/"
      aria-label={`${appConfig.fullName} home`}
      className={cn(
        "inline-flex items-center gap-2.5 rounded-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest",
        className
      )}
    >
      <LogoMark variant={variant} inverted={inverted} />
      {compact ? null : (
        <span className="inline-flex items-baseline gap-1.5">
          <span
            className={cn(
              "font-display text-[22px] font-normal leading-none tracking-[-0.015em]",
              inverted ? "text-ivory" : "text-forest"
            )}
          >
            {appConfig.name}
          </span>
          <span
            className={cn(
              "rounded-full px-1.5 py-0.5 font-heading text-[10px] font-semibold uppercase tracking-[0.14em]",
              inverted
                ? "bg-terracotta text-[#1d1b18]"
                : "bg-terracotta-soft text-terracotta-ink"
            )}
          >
            {appConfig.suffix}
          </span>
        </span>
      )}
    </Link>
  );
}
