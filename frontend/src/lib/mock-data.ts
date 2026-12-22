import type { DestinationCard } from "@/types/trip";

/**
 * Isolated placeholder data used strictly during Phase 03 foundation verification.
 * Will be replaced by live FastAPI responses in Phase 08.
 */
export const foundationSampleDestinations: DestinationCard[] = [
  {
    id: "sample-udaipur",
    slug: "udaipur-rajasthan",
    name: "Udaipur",
    state_or_region: "Rajasthan",
    country: "India",
    summary:
      "Lakefront havelis, quiet morning ghats, and courtyard dining framed by the Aravalli hills.",
    best_season: "Oct – Mar",
    avg_daily_budget_min: "3800",
    avg_daily_budget_max: "7200",
    currency: "INR",
    provenance: "rag_seeded",
  },
  {
    id: "sample-rishikesh",
    slug: "rishikesh-uttarakhand",
    name: "Rishikesh",
    state_or_region: "Uttarakhand",
    country: "India",
    summary:
      "Foothill trails along the Ganga with vegetarian cafes, heritage ashrams, and restorative pacing.",
    best_season: "Sep – Apr",
    avg_daily_budget_min: "2600",
    avg_daily_budget_max: "5400",
    currency: "INR",
    provenance: "estimated",
  },
  {
    id: "sample-kyoto",
    slug: "kyoto-kansai",
    name: "Kyoto",
    state_or_region: "Kansai",
    country: "Japan",
    summary:
      "Moss gardens, timber machiya neighborhoods, and seasonal markets navigated cleanly by rail.",
    best_season: "Mar – May · Oct – Nov",
    avg_daily_budget_min: "9500",
    avg_daily_budget_max: "16500",
    currency: "INR",
    provenance: "web_researched",
  },
];
