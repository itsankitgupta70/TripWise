import { z } from "zod";

const publicEnvSchema = z.object({
  NEXT_PUBLIC_API_URL: z
    .string()
    .url()
    .default("http://localhost:8000/api/v1"),
  NEXT_PUBLIC_APP_NAME: z.string().min(1).default("TripWise AI"),
  NEXT_PUBLIC_LOGO_VARIANT: z.enum(["A", "B", "C"]).default("B"),
});

const parsed = publicEnvSchema.safeParse({
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
  NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
  NEXT_PUBLIC_LOGO_VARIANT: process.env.NEXT_PUBLIC_LOGO_VARIANT,
});

if (!parsed.success) {
  console.warn(
    "[TripWise AI] Invalid public env configuration; falling back to safe defaults:",
    parsed.error.flatten().fieldErrors
  );
}

export const env = {
  apiUrl: (
    parsed.success
      ? parsed.data.NEXT_PUBLIC_API_URL
      : "http://localhost:8000/api/v1"
  ).replace(/\/$/, ""),
  appName: parsed.success ? parsed.data.NEXT_PUBLIC_APP_NAME : "TripWise AI",
  logoVariant: parsed.success ? parsed.data.NEXT_PUBLIC_LOGO_VARIANT : "B",
} as const;

export type LogoVariant = typeof env.logoVariant;
