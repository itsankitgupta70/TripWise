import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { Database, Globe, Sparkles, User } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ProvenanceType } from "@/types/trip";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-heading text-[11px] font-semibold tracking-[0.04em] whitespace-nowrap",
  {
    variants: {
      variant: {
        forest: "bg-forest-soft text-[#1f4a3b]",
        terracotta: "bg-terracotta-soft text-terracotta-ink",
        sage: "bg-[#ecece7] text-[#4a5d55]",
        neutral: "bg-ivory-muted text-charcoal",
        destructive: "bg-[#f7e4e2] text-destructive",
        outline: "border border-warm-gray-200 bg-transparent text-warm-gray-700",
      },
    },
    defaultVariants: {
      variant: "neutral",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}

const provenanceMap: Record<
  ProvenanceType,
  { label: string; variant: BadgeProps["variant"]; Icon: typeof Globe }
> = {
  web_researched: {
    label: "Web Researched",
    variant: "forest",
    Icon: Globe,
  },
  rag_seeded: {
    label: "Seeded Guide",
    variant: "sage",
    Icon: Database,
  },
  estimated: {
    label: "Estimated",
    variant: "terracotta",
    Icon: Sparkles,
  },
  user_added: {
    label: "User Added",
    variant: "neutral",
    Icon: User,
  },
};

export function ProvenanceBadge({ type }: { type: ProvenanceType }) {
  const config = provenanceMap[type];
  const Icon = config.Icon;
  return (
    <Badge variant={config.variant}>
      <Icon className="h-3 w-3" />
      <span>{config.label}</span>
    </Badge>
  );
}
