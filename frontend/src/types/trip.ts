export type TripStatus = "draft" | "planning" | "planned" | "archived";
export type TripPace = "relaxed" | "balanced" | "packed";
export type ItemCategory = "transport" | "accommodation" | "food" | "activity";
export type CostTier = "economy" | "mid_range" | "premium";
export type ProvenanceType =
  | "web_researched"
  | "rag_seeded"
  | "estimated"
  | "user_added";
export type BudgetStatus = "within_budget" | "over_budget";

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  role: string;
  created_at: string;
}

export interface DestinationCard {
  id: string;
  slug: string;
  name: string;
  state_or_region: string;
  country: string;
  summary: string;
  best_season: string;
  avg_daily_budget_min: string;
  avg_daily_budget_max: string;
  currency: string;
  provenance: ProvenanceType;
}

export interface BudgetEstimate {
  id: string;
  trip_id: string;
  currency: string;
  target_budget: string;
  transport_total: string;
  accommodation_total: string;
  food_total: string;
  activities_total: string;
  contingency_total: string;
  grand_total: string;
  variance: string;
  per_person_total: string;
  status: BudgetStatus;
  version: number;
  calculated_at: string;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: unknown[];
  };
}
