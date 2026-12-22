import { z } from "zod";

/**
 * Zod validation schemas aligned with `docs/architecture/API_SPECIFICATION.md`.
 * MVP models ONE primary destination per trip.
 * Default currency: INR · Default contingency buffer: 5%.
 */
export const createTripSchema = z
  .object({
    title: z.string().trim().max(120).optional(),
    origin_city: z.string().trim().min(2, "Origin city is required.").max(100),
    destination_id: z.string().uuid().optional(),
    destination_name: z
      .string()
      .trim()
      .min(2, "Primary destination is required.")
      .max(120),
    start_date: z.string().min(1, "Start date is required."),
    end_date: z.string().min(1, "End date is required."),
    traveler_count: z.number().int().min(1, "At least 1 traveler required.").max(20),
    total_budget: z
      .number()
      .positive("Target budget must be greater than zero."),
    currency: z.string().length(3).default("INR"),
    pace: z.enum(["relaxed", "balanced", "packed"]).default("balanced"),
    dietary_preferences: z.array(z.string().trim().min(1)).default([]),
    interests: z.array(z.string().trim().min(1)).default([]),
  })
  .refine((data) => data.end_date >= data.start_date, {
    message: "End date must be on or after the start date.",
    path: ["end_date"],
  });

export type CreateTripInput = z.infer<typeof createTripSchema>;
