import * as React from "react";
import { Compass } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  title: string;
  description: string;
  icon?: React.ReactNode;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export function EmptyState({
  title,
  description,
  icon,
  actionLabel,
  onAction,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-xl border border-dashed border-warm-gray-200 bg-ivory-elevated px-6 py-14 text-center",
        className
      )}
    >
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-forest-soft text-forest">
        {icon ?? <Compass className="h-6 w-6" strokeWidth={1.5} />}
      </div>
      <h3 className="font-display text-[24px] font-normal text-charcoal">
        {title}
      </h3>
      <p className="mt-2 max-w-md font-sans text-[14px] leading-relaxed text-warm-gray-700">
        {description}
      </p>
      {actionLabel && onAction ? (
        <Button onClick={onAction} className="mt-6">
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
}
