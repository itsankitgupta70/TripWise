export interface LandingDestination {
  slug: string;
  name: string;
  region: string;
  country: string;
  description: string;
  dailyBudgetMin: number;
  dailyBudgetMax: number;
  bestSeason: string;
  image: string;
  alt: string;
}

export interface WorkflowStage {
  id: string;
  step: string;
  title: string;
  shortLabel: string;
  mode: "Sequential" | "Parallel" | "Deterministic" | "Conditional";
  description: string;
  roles: string[];
  outputExample: string;
}

/**
 * Illustrative curated destination data for the public landing page.
 * Daily budget ranges are clearly labeled illustrative estimates — not live booking prices.
 */
export const landingDestinations: LandingDestination[] = [
  {
    slug: "jaipur-rajasthan",
    name: "Jaipur",
    region: "Rajasthan",
    country: "India",
    description:
      "Carved sandstone courtyards, morning stepwells, and artisan bazaars woven into a walkable walled city.",
    dailyBudgetMin: 3500,
    dailyBudgetMax: 6800,
    bestSeason: "Oct – Mar",
    image: "/images/dest-jaipur.webp",
    alt: "Tranquil Jaipur carved sandstone courtyard arch in soft morning light",
  },
  {
    slug: "rishikesh-uttarakhand",
    name: "Rishikesh",
    region: "Uttarakhand",
    country: "India",
    description:
      "Misty Himalayan foothills, riverside vegetarian cafes, and restorative morning pacing along the Ganga.",
    dailyBudgetMin: 2600,
    dailyBudgetMax: 5400,
    bestSeason: "Sep – Apr",
    image: "/images/dest-rishikesh.webp",
    alt: "Calm emerald Ganga river winding through misty Rishikesh foothills at sunrise",
  },
  {
    slug: "kyoto-kansai",
    name: "Kyoto",
    region: "Kansai",
    country: "Japan",
    description:
      "Moss gardens, timber machiya alleys, and seasonal markets navigated cleanly along regional rail corridors.",
    dailyBudgetMin: 9500,
    dailyBudgetMax: 16500,
    bestSeason: "Mar – May · Oct – Nov",
    image: "/images/dest-kyoto.webp",
    alt: "Quiet Kyoto cedar machiya street beside a mossy temple garden wall",
  },
];

/**
 * Illustrative explanation of the approved LangGraph multi-agent architecture.
 * Represents architecture design only — not a simulated live execution.
 */
export const workflowStages: WorkflowStage[] = [
  {
    id: "requirements",
    step: "01",
    title: "User Requirements",
    shortLabel: "Requirements",
    mode: "Sequential",
    description:
      "Trip dates, traveler counts, hard INR budget cap, dietary rules, and travel pace are validated strictly through FastAPI and Pydantic before any agent runs.",
    roles: ["Trip Requirement Agent"],
    outputExample:
      "Normalized brief: 4 days, 2 adults, vegetarian, balanced pace, ₹35,000 hard cap (5% contingency buffer).",
  },
  {
    id: "supervisor",
    step: "02",
    title: "Supervisor & Research",
    shortLabel: "Supervisor",
    mode: "Sequential",
    description:
      "The central LangGraph Supervisor coordinates the run, records persistent step history, and invokes Destination Research to ground planning in PostgreSQL pgvector guides and optional web search.",
    roles: ["Supervisor Orchestrator", "Destination Research Agent"],
    outputExample:
      "Grounded context snippets tagged by provenance (web_researched or rag_seeded).",
  },
  {
    id: "specialists",
    step: "03",
    title: "Parallel Specialist Agents",
    shortLabel: "Specialists",
    mode: "Parallel",
    description:
      "Four domain agents execute concurrently on disjoint state slices to cut total planning latency while respecting dietary, pacing, and neighborhood constraints.",
    roles: [
      "Transportation Agent",
      "Accommodation Agent",
      "Food Agent",
      "Activity Agent",
    ],
    outputExample:
      "Primary candidates plus lower-cost fallback alternatives for stays, meals, transit, and daily activities.",
  },
  {
    id: "budget",
    step: "04",
    title: "Python Budget Engine",
    shortLabel: "Budget Engine",
    mode: "Deterministic",
    description:
      "Zero LLM arithmetic. A pure Python engine using Decimal math calculates category subtotals, traveler multipliers, the default 5% contingency reserve, per-person splits, and exact variance.",
    roles: ["Budget Agent (Deterministic Python)"],
    outputExample:
      "Pass 0 check: ₹38,400 estimated vs. ₹35,000 cap → variance -₹3,400 (over_budget).",
  },
  {
    id: "optimizer",
    step: "05",
    title: "Itinerary Optimizer",
    shortLabel: "Optimizer",
    mode: "Conditional",
    description:
      "Triggered only when the Python Budget Engine flags an overrun. Swaps the highest-impact unlocked optional items for lower-cost alternatives and re-evaluates (capped at 3 iterations).",
    roles: ["Itinerary Optimizer Agent"],
    outputExample:
      "Illustrative swap: Boutique haveli → Heritage mid-range stay, saving ₹5,535 while keeping locked highlights intact.",
  },
  {
    id: "final",
    step: "06",
    title: "Final Itinerary",
    shortLabel: "Final Plan",
    mode: "Sequential",
    description:
      "The Supervisor assigns balanced day-wise time slots, attaches cached coordinates for MapLibre visualization, runs one final Python reconciliation, and persists everything to PostgreSQL.",
    roles: ["Supervisor Compiler"],
    outputExample:
      "Structured day-by-day schedule with exact INR totals (₹32,865 / ₹35,000) and explicit provenance labels.",
  },
];
