import { env } from "@/lib/env";

export interface NavItem {
  label: string;
  href: string;
}

/**
 * Centralized application configuration — single source for branding,
 * locked architecture defaults, and navigation structures.
 */
export const appConfig = {
  name: "TripWise",
  suffix: "AI",
  fullName: env.appName,
  tagline: "Journeys planned with quiet intelligence.",
  description:
    "A multi-agentic AI travel planning web application powered by LangGraph, PostgreSQL with pgvector RAG, and deterministic Python budget calculations.",
  institution: "MPDREC Gonda · B.Tech CSE 4th Year (2026–2027)",
  defaultCurrency: "INR",
  defaultContingencyPercent: 5,
  logoVariant: env.logoVariant,
  publicNav: [
    { label: "Destinations", href: "/#destinations" },
    { label: "How It Works", href: "/#how-it-works" },
    { label: "Architecture", href: "/#architecture" },
  ] satisfies NavItem[],
  workspaceNav: [
    { label: "Dashboard", href: "/dashboard" },
    { label: "My Trips", href: "/trips" },
    { label: "Destinations", href: "/destinations" },
  ] satisfies NavItem[],
} as const;

export const editorialEasing = [0.22, 1, 0.36, 1] as const;

export const brandSwatches = [
  { name: "Warm Ivory", token: "--ivory-canvas", hex: "#F5F2EB", role: "Primary page canvas" },
  { name: "Elevated Ivory", token: "--ivory-elevated", hex: "#FBF9F5", role: "Cards & form surfaces" },
  { name: "Forest Green", token: "--forest-primary", hex: "#203C34", role: "Primary brand & actions" },
  { name: "Terracotta", token: "--terracotta", hex: "#D98C58", role: "Editorial accent & dots" },
  { name: "Terracotta Deep", token: "--terracotta-deep", hex: "#B86A36", role: "AA-safe text on ivory" },
  { name: "Charcoal Ink", token: "--charcoal-ink", hex: "#252A28", role: "Primary typography" },
  { name: "Muted Sage", token: "--sage-muted", hex: "#7A8F86", role: "Secondary markers & tags" },
  { name: "Warm Gray", token: "--warm-gray-200", hex: "#DED8CB", role: "Hairline borders" },
] as const;
