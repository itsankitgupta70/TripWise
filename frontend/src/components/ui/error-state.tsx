import { AlertTriangle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  className?: string;
}

export function ErrorState({
  title = "Something interrupted this step",
  message,
  onRetry,
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col items-start gap-4 rounded-xl border border-destructive/25 bg-[#f7e4e2]/70 p-6 sm:flex-row sm:items-center sm:justify-between",
        className
      )}
    >
      <div className="flex items-start gap-3">
        <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#f7e4e2] text-destructive">
          <AlertTriangle className="h-4.5 w-4.5" strokeWidth={1.75} />
        </div>
        <div>
          <h3 className="font-heading text-[15px] font-semibold text-charcoal">
            {title}
          </h3>
          <p className="mt-1 font-sans text-[14px] leading-relaxed text-warm-gray-900">
            {message}
          </p>
        </div>
      </div>
      {onRetry ? (
        <Button variant="outline" size="sm" onClick={onRetry} className="shrink-0">
          <RotateCcw className="h-3.5 w-3.5" />
          Try Again
        </Button>
      ) : null}
    </div>
  );
}
