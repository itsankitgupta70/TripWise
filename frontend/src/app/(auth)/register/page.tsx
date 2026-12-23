"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Compass, Loader2, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/features/auth/auth-context";
import { getAuthPageHref, getSafeAuthReturnPath } from "@/lib/auth-redirect";
import { getUserErrorMessage } from "@/lib/errors";
import { registerSchema } from "@/schemas/auth";

export default function RegisterPage() {
  const router = useRouter();
  const { register, continueAsGuest, isGuest } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{
    full_name?: string;
    email?: string;
    password?: string;
    confirm?: string;
  }>({});
  const [busy, setBusy] = useState(false);
  const [guestBusy, setGuestBusy] = useState(false);
  const getReturnPath = () =>
    getSafeAuthReturnPath(new URLSearchParams(window.location.search).get("next"));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const parsed = registerSchema.safeParse({ full_name: fullName, email, password });
    const errs: { full_name?: string; email?: string; password?: string; confirm?: string } = {};
    if (!parsed.success) {
      for (const issue of parsed.error.issues) {
        const key = issue.path[0] as "full_name" | "email" | "password";
        errs[key] = issue.message;
      }
    }
    if (password !== confirmPassword) {
      errs.confirm = "Passwords do not match.";
    }
    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }
    setFieldErrors({});
    setBusy(true);
    try {
      const message = await register(fullName.trim(), email.trim(), password);
      toast.success(message);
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
        <UserPlus className="h-5 w-5" strokeWidth={1.75} />
      </div>
      <Badge variant="sage">Argon2id + HttpOnly Sessions</Badge>
      <h1 className="mt-3 font-display text-[32px] font-normal leading-tight text-charcoal">
        Create your account
      </h1>
      <p className="mt-2 font-sans text-[14px] text-warm-gray-700">
        {isGuest
          ? "Any trips created during your Guest session will be transferred to your new account automatically."
          : "Save itineraries across devices and export travel guides anytime."}
      </p>

      <form onSubmit={(e) => void handleSubmit(e)} className="mt-6 flex flex-col gap-4" noValidate>
        <FormField id="reg-name" label="Full Name" error={fieldErrors.full_name}>
          <Input
            id="reg-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Your name"
          />
        </FormField>

        <FormField id="reg-email" label="Email" error={fieldErrors.email}>
          <Input
            id="reg-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
        </FormField>

        <FormField id="reg-password" label="Password" error={fieldErrors.password}>
          <Input
            id="reg-password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 8 characters"
            aria-describedby="reg-password-requirements"
          />
          <p
            id="reg-password-requirements"
            className="font-sans text-[13px] text-warm-gray-700"
          >
            Use 8-128 characters, including at least one uppercase letter, one lowercase letter,
            and one number.
          </p>
        </FormField>

        <FormField id="reg-confirm" label="Confirm Password" error={fieldErrors.confirm}>
          <Input
            id="reg-confirm"
            type="password"
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Re-enter password"
          />
        </FormField>

        <Button type="submit" disabled={busy || guestBusy} className="mt-1 w-full">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Create Account
          <ArrowRight className="h-4 w-4" />
        </Button>
      </form>

      {!isGuest ? (
        <>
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
            {guestBusy ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Compass className="h-4 w-4" />
            )}
            Continue as Guest
          </Button>
        </>
      ) : null}

      <p className="mt-6 text-center font-sans text-[13.5px] text-warm-gray-700">
        Already have an account?{" "}
        <Link
          href="/login"
          onClick={(event) => {
            const href = getAuthPageHref("/login", window.location.search);
            if (href !== "/login") {
              event.preventDefault();
              router.push(href);
            }
          }}
          className="font-semibold text-forest underline underline-offset-2"
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}
