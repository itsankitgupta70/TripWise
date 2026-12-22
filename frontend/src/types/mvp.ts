export interface MvpDestination {
  id: string | null;
  slug: string;
  name: string;
  state_or_region: string;
  country: string;
  summary: string;
  best_season: string | null;
  avg_daily_budget_min: string | null;
  avg_daily_budget_max: string | null;
  currency: string;
  image_url: string | null;
  latitude: number | null;
  longitude: number | null;
}

export interface MvpBudgetEstimate {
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
  status: "within_budget" | "over_budget";
  version: number;
  calculated_at: string;
}

export interface MvpItineraryItem {
  id: string;
  day_id: string;
  sort_order: number;
  category: "transport" | "accommodation" | "food" | "activity";
  title: string;
  description: string | null;
  start_time: string | null;
  duration_minutes: number | null;
  location_name: string | null;
  latitude: number | null;
  longitude: number | null;
  unit_cost: string;
  quantity: number;
  total_cost: string;
  cost_tier: string | null;
  provenance: "web_researched" | "rag_seeded" | "estimated" | "user_added";
  source_url?: string | null;
  is_locked: boolean;
  allocation_scope: "daily" | "trip";
  is_selected: boolean;
  check_in_date: string | null;
  check_out_date: string | null;
  stay_nights: number | null;
}

export interface MvpItineraryDay {
  id: string;
  day_number: number;
  calendar_date: string | null;
  theme_title: string | null;
  notes: string | null;
  items: MvpItineraryItem[];
}

export interface MvpAgentRecord {
  id: string;
  event_seq: number;
  agent_name: string;
  attempt_number: number;
  status: string;
  duration_ms: number | null;
  input_summary: Record<string, unknown> | null;
  output_summary: Record<string, unknown> | null;
  error_detail: string | null;
  created_at: string;
}

export interface MvpSwapItem {
  iteration: number;
  category: string;
  before: string;
  after: string;
  saved_amount: string;
  reason: string;
}

export interface MvpAgentRun {
  id: string;
  trip_id: string;
  status: string;
  optimization_iterations: number;
  swap_history: MvpSwapItem[];
  warnings: string[];
  error_message: string | null;
  started_at: string;
  completed_at: string | null;
  records: MvpAgentRecord[];
}

export interface MvpTripSummary {
  id: string;
  title: string;
  origin_city: string;
  destination_name: string;
  start_date: string;
  end_date: string;
  traveler_count: number;
  total_budget: string;
  currency: string;
  pace: "relaxed" | "balanced" | "packed";
  dietary_preferences: string[];
  interests: string[];
  status: "draft" | "planning" | "planned" | "archived";
  created_at: string;
  updated_at: string;
  image_url: string | null;
  latest_budget: MvpBudgetEstimate | null;
}

export interface MvpTripDetail extends MvpTripSummary {
  days: MvpItineraryDay[];
  latest_agent_run: MvpAgentRun | null;
}

export interface MvpBudgetBreakdown {
  trip_id: string;
  traveler_count: number;
  latest: MvpBudgetEstimate;
  daily_total: string;
  trip_level_total: string;
  by_day: {
    day_number: number;
    theme_title: string;
    total: string;
    item_count: number;
  }[];
  by_category: {
    category: string;
    label: string;
    amount: string;
    share: number;
  }[];
  swap_history: MvpSwapItem[];
  warnings: string[];
}

export interface CreateTripPayload {
  title?: string;
  origin_city: string;
  destination_name: string;
  start_date: string;
  end_date: string;
  traveler_count: number;
  total_budget: number;
  currency: string;
  pace: "relaxed" | "balanced" | "packed";
  dietary_preferences: string[];
  interests: string[];
}
