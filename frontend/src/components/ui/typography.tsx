import * as React from "react";
import { cn } from "@/lib/utils";

interface TypographyProps extends React.HTMLAttributes<HTMLElement> {
  children: React.ReactNode;
}

export function Eyebrow({ className, children, ...props }: TypographyProps) {
  return (
    <p
      className={cn(
        "font-heading text-[11px] font-semibold uppercase tracking-[0.12em] text-terracotta-ink",
        className
      )}
      {...props}
    >
      {children}
    </p>
  );
}

interface DisplayHeadingProps extends React.HTMLAttributes<HTMLHeadingElement> {
  as?: "h1" | "h2" | "h3";
  size?: "xl" | "lg" | "md";
}

export function DisplayHeading({
  as: Tag = "h1",
  size = "lg",
  className,
  children,
  ...props
}: DisplayHeadingProps) {
  const sizes = {
    xl: "text-[40px] leading-[1.06] tracking-[-0.02em] sm:text-[56px] lg:text-[64px]",
    lg: "text-[32px] leading-[1.12] tracking-[-0.015em] lg:text-[44px]",
    md: "text-[26px] leading-[1.18] tracking-[-0.01em] lg:text-[32px]",
  };

  return (
    <Tag
      className={cn("font-display font-normal text-charcoal", sizes[size], className)}
      {...props}
    >
      {children}
    </Tag>
  );
}

interface SectionHeadingProps extends React.HTMLAttributes<HTMLHeadingElement> {
  as?: "h2" | "h3" | "h4";
  size?: "lg" | "md" | "sm";
}

export function SectionHeading({
  as: Tag = "h3",
  size = "md",
  className,
  children,
  ...props
}: SectionHeadingProps) {
  const sizes = {
    lg: "text-[20px] leading-[1.28] tracking-[-0.015em] lg:text-[24px]",
    md: "text-[17px] leading-[1.35] tracking-[-0.01em] lg:text-[18px]",
    sm: "text-[15px] leading-[1.4]",
  };

  return (
    <Tag
      className={cn("font-heading font-semibold text-charcoal", sizes[size], className)}
      {...props}
    >
      {children}
    </Tag>
  );
}

interface BodyTextProps extends React.HTMLAttributes<HTMLParagraphElement> {
  size?: "lg" | "md" | "sm";
  muted?: boolean;
}

export function BodyText({
  size = "md",
  muted = false,
  className,
  children,
  ...props
}: BodyTextProps) {
  const sizes = {
    lg: "text-[16px] leading-[1.65] lg:text-[17px]",
    md: "text-[14px] leading-[1.6] lg:text-[15px]",
    sm: "text-[13px] leading-[1.5]",
  };

  return (
    <p
      className={cn(
        "font-sans",
        sizes[size],
        muted ? "text-warm-gray-700" : "text-charcoal",
        className
      )}
      {...props}
    >
      {children}
    </p>
  );
}
