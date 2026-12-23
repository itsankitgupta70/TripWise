import type { Metadata } from "next";
import "@fontsource/dm-serif-display/400.css";
import "@fontsource/dm-serif-display/400-italic.css";
import "@fontsource/manrope/400.css";
import "@fontsource/manrope/500.css";
import "@fontsource/manrope/600.css";
import "@fontsource/manrope/700.css";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import { MotionConfig } from "motion/react";
import { Toaster } from "sonner";
import { appConfig } from "@/constants/site";
import { AuthProvider } from "@/features/auth/auth-context";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: `${appConfig.fullName} — ${appConfig.tagline}`,
    template: `%s | ${appConfig.fullName}`,
  },
  description: appConfig.description,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-ivory font-sans text-charcoal antialiased">
        <MotionConfig reducedMotion="user">
          <AuthProvider>{children}</AuthProvider>
          <Toaster
            position="bottom-right"
            toastOptions={{
              style: {
                background: "var(--ivory-elevated)",
                color: "var(--charcoal-ink)",
                border: "1px solid var(--warm-gray-200)",
                fontFamily: "var(--font-inter), system-ui, sans-serif",
                fontSize: "14px",
                boxShadow: "0 12px 32px -8px rgba(32, 60, 52, 0.14)",
              },
            }}
          />
        </MotionConfig>
      </body>
    </html>
  );
}
