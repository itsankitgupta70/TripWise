"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Compass, Loader2, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-context";
import { getAuthPageHref, getSafeAuthReturnPath } from "@/lib/auth-redirect";
import { getUserErrorMessage } from "@/lib/errors";
import { loginSchema } from "@/schemas/auth";

export default function LoginPage() {
  const router = useRouter();
  const { login, continueAsGuest, isGuest, migrateGuestTrips } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{ email?: string; password?: string }>({});
  const [busy, setBusy] = useState(false);
  const [guestBusy, setGuestBusy] = useState(false);
  const getReturnPath = () =>
    getSafeAuthReturnPath(new URLSearchParams(window.location.search).get("next"));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const parsed = loginSchema.safeParse({ email, password });
    if (!parsed.success) {
      const errs: { email?: string; password?: string } = {};
      for (const issue of parsed.error.issues) {
        if (issue.path[0] === "email") errs.email = issue.message;
        if (issue.path[0] === "password") errs.password = issue.message;
      }
      setFieldErrors(errs);
      return;
    }
    setFieldErrors({});
    setBusy(true);
    try {
      const hadGuest = isGuest;
      await login(parsed.data.email, parsed.data.password);
      toast.success("Signed in successfully");
      if (hadGuest) {
        const shouldImport = window.confirm(
          "You have a guest session active. Would you like to import any guest trips into your account?"
        );
        if (shouldImport) {
          const mig = await migrateGuestTrips();
          toast.success(mig.message);
        }
      }
      router.replace(getReturnPath());
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleGuest = async () => {
    setGuestBusy(true);
    try {
      await continueAsGuest();
      toast.success("Continuing as Guest");
      router.replace(getReturnPath());
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setGuestBusy(false);
    }
  };

  return (
    <div className="rounded-xl border border-warm-gray-200 bg-ivory-elevated p-8">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full bg-forest-soft text-forest">
        <ShieldCheck className="h-5 w-5" strokeWidth={1.75} />
      </div>
      <Badge variant="sage">Secure HttpOnly Session</Badge>
      <h1 className="mt-3 font-display text-[32px] font-normal leading-tight text-charcoal">
        Sign in to TripWise AI
      </h1>
      <p className="mt-2 font-sans text-[14px] text-warm-gray-700">
        Access your saved itineraries, budgets, and travel guides.
      </p>

      <form onSubmit={(e) => void handleSubmit(e)} className="mt-6 flex flex-col gap-4" noValidate>
        <FormField id="login-email" label="Email" error={fieldErrors.email}>
          <Input
            id="login-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
        </FormField>

        <FormField id="login-password" label="Password" error={fieldErrors.password}>
          <Input
            id="login-password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
          />
        </FormField>

        <Button type="submit" disabled={busy || guestBusy} className="mt-1 w-full">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Sign In
          <ArrowRight className="h-4 w-4" />
        </Button>
      </form>

      <div className="my-5 flex items-center gap-3 text-[11.5px] uppercase tracking-[0.08em] text-warm-gray-700">
        <span className="h-px flex-1 bg-warm-gray-200" />
        or
        <span className="h-px flex-1 bg-warm-gray-200" />
      </div>

      <Button
        type="button"
        variant="outline"
        disabled={busy || guestBusy}
        onClick={() => void handleGuest()}
        className="w-full"
      >
        {guestBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Compass className="h-4 w-4" />}
        Continue as Guest
      </Button>

      <p className="mt-6 text-center font-sans text-[13.5px] text-warm-gray-700">
        New to TripWise AI?{" "}
        <Link
          href="/register"
          onClick={(event) => {
            const href = getAuthPageHref("/register", window.location.search);
            if (href !== "/register") {
              event.preventDefault();
              router.push(href);
            }
          }}
          className="font-semibold text-forest underline underline-offset-2"
        >
          Create an account
        </Link>
      </p>
    </div>
  );
}
