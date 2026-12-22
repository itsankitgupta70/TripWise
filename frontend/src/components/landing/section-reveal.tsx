"use client";

import { motion, useReducedMotion } from "motion/react";
import { editorialEasing } from "@/constants/site";

interface SectionRevealProps {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}

/**
 * Safe editorial reveal that can NEVER leave a section blank.
 * - Starts at `opacity: 1` (subtle vertical lift only) so SSR HTML, direct hash
 *   navigation (e.g. `/#destinations`), slow hydration, or IntersectionObserver
 *   edge cases never render invisible content.
 * - Uses `viewport={{ once: true, amount: "some" }}` with no negative margin so
 *   tall asymmetric cards always trigger reliably.
 * - Respects `prefers-reduced-motion`.
 */
export function SectionReveal({
  children,
  className,
  delay = 0,
}: SectionRevealProps) {
  const shouldReduceMotion = useReducedMotion();

  if (shouldReduceMotion) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      initial={{ opacity: 1, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: "some" }}
      transition={{ duration: 0.55, delay, ease: editorialEasing }}
      className={className}
    >
      {children}
    </motion.div>
  );
}
