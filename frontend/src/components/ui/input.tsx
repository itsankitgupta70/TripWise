import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, type, ...props }, ref) => {
  return (
    <input
      ref={ref}
      type={type}
      className={cn(
        "flex h-11 w-full rounded-lg border border-warm-gray-200 bg-ivory-elevated px-3.5 py-2 font-sans text-[15px] text-charcoal placeholder:text-warm-gray-400 transition-colors focus-visible:border-forest focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-forest/12 disabled:cursor-not-allowed disabled:opacity-50 aria-[invalid=true]:border-destructive aria-[invalid=true]:focus-visible:ring-destructive/15",
        className
      )}
      {...props}
    />
  );
});
Input.displayName = "Input";
