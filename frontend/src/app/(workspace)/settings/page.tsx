"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  KeyRound,
  Plus,
  RefreshCw,
  ShieldMinus,
  ShieldPlus,
  Trash2,
  Zap,
} from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { DisplayHeading, Eyebrow } from "@/components/ui/typography";
import { useAuth } from "@/features/auth/auth-context";
import { getUserErrorMessage } from "@/lib/errors";
import { apiRequest } from "@/services/api-client";

interface MaskedKeyInfo {
  index: number;
  label: string;
  masked_id: string;
  source?: string;
  status: "active" | "rate_limited" | "invalid" | "temporarily_unavailable";
  consecutive_failures: number;
  last_used_at: string | null;
  last_success_at: string | null;
  cooldown_until: string | null;
  last_error: string | null;
  last_error_category?: string | null;
}

interface ProviderPoolSnapshot {
  provider: string;
  display_name: string;
  enabled?: boolean;
  total_keys: number;
  active_keys: number;
  rate_limited_keys: number;
  invalid_keys: number;
  temporarily_unavailable_keys: number;
  current_key: string | null;
  last_success_at: string | null;
  keys: MaskedKeyInfo[];
}

interface ProviderStatusItem {
  provider: string;
  display_name: string;
  enabled?: boolean;
  configured: boolean;
  model: string;
  key_pool: ProviderPoolSnapshot;
}

interface KeyTestResult {
  index: number;
  label: string;
  masked_id: string;
  success: boolean;
  status: string;
  latency_ms: number | null;
  error: string | null;
}

interface ActivityEvent {
  timestamp: string;
  agent_name: string;
  provider: string;
  key_label: string;
  attempt: number;
  outcome: string;
  status_or_error: string;
  latency_ms: number | null;
  message: string;
}

interface ProvidersStatusResponse {
  priority_order: string[];
  state_scope: string;
  providers: ProviderStatusItem[];
  activity_log: ActivityEvent[];
}

const statusVariant = (status: MaskedKeyInfo["status"]) => {
  if (status === "active") return "forest" as const;
  if (status === "rate_limited") return "terracotta" as const;
  if (status === "invalid") return "destructive" as const;
  return "sage" as const;
};

export default function SettingsPage() {
  const router = useRouter();
  const { user, isAuthenticated, loading: authLoading } = useAuth();
  const isAdmin = isAuthenticated && user?.role === "admin";
  const [data, setData] = useState<ProvidersStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, KeyTestResult[]>>({});
  const [newKeyInput, setNewKeyInput] = useState<Record<string, string>>({});
  const [addingProvider, setAddingProvider] = useState<string | null>(null);
  const [promotionEmail, setPromotionEmail] = useState("");
  const [changingUserRole, setChangingUserRole] = useState<"promote" | "demote" | null>(null);

  const load = useCallback(async () => {
    try {
      setError(null);
      setData(await apiRequest<ProvidersStatusResponse>("/providers/status"));
    } catch (err) {
      setError(getUserErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (authLoading) return;
    if (!isAdmin) {
      router.replace("/dashboard");
      return;
    }

    let active = true;
    const init = async () => {
      try {
        const res = await apiRequest<ProvidersStatusResponse>("/providers/status");
        if (active) setData(res);
      } catch (err) {
        if (active) setError(getUserErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void init();
    return () => {
      active = false;
    };
  }, [authLoading, isAdmin, router]);

  const handleUserRoleChange = async (action: "promote" | "demote") => {
    if (
      action === "demote" &&
      !window.confirm(
        "Remove administrator access from this account? The last active administrator cannot be demoted."
      )
    ) {
      return;
    }

    setChangingUserRole(action);
    try {
      const { csrf_token } = await apiRequest<{ csrf_token: string }>("/auth/csrf");
      const result = await apiRequest<{ email: string; role: string; message: string }>(
        `/admin/users/${action}`,
        {
          method: "POST",
          headers: { "X-CSRF-Token": csrf_token },
          body: { email: promotionEmail.trim() },
        }
      );
      setPromotionEmail("");
      toast.success(result.message);
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setChangingUserRole(null);
    }
  };

  const handleTest = async (provider: string) => {
    setTesting(provider);
    try {
      const json = await apiRequest<{
        results?: Array<{
          success: boolean;
          model?: string;
          latency_ms?: number;
          key_label?: string;
          error?: string;
          keys?: KeyTestResult[];
        }>;
      }>("/providers/test", { method: "POST", body: { provider } });
      const first = json.results?.[0];
      if (first?.keys) {
        setTestResults((prev) => ({ ...prev, [provider]: first.keys ?? [] }));
      }
      if (first?.success) {
        toast.success(`${provider}: ${first.keys?.filter((k) => k.success).length ?? 1} key(s) healthy`);
      } else {
        toast.error(first?.error ?? `Connection test failed for ${provider}`);
      }
      await load();
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setTesting(null);
    }
  };

  const handleToggleProvider = async (provider: string, enabled: boolean) => {
    try {
      await apiRequest(`/providers/${provider}/toggle`, {
        method: "POST",
        body: { enabled },
      });
      toast.success(`${provider} ${enabled ? "enabled" : "disabled"}`);
      await load();
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    }
  };

  const handleAddKey = async (provider: string) => {
    const raw = (newKeyInput[provider] ?? "").trim();
    if (raw.length < 6) {
      toast.error("Please enter a valid API key.");
      return;
    }
    setAddingProvider(provider);
    try {
      const json = await apiRequest<{ key?: { masked_id: string } }>("/providers/keys", {
        method: "POST",
        body: { provider, api_key: raw },
      });
      setNewKeyInput((prev) => ({ ...prev, [provider]: "" }));
      toast.success(`Added ${json.key?.masked_id ?? "key"} to pool`);
      await load();
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    } finally {
      setAddingProvider(null);
    }
  };

  const handleRemoveKey = async (provider: string, index: number, label: string) => {
    try {
      await apiRequest(`/providers/keys/${provider}/${index}`, { method: "DELETE" });
      toast.success(`Removed ${label}`);
      await load();
    } catch (err) {
      toast.error(getUserErrorMessage(err));
    }
  };

  if (authLoading || !isAdmin || loading) {
    return (
      <div className="flex flex-col gap-5">
        <Skeleton className="h-14 w-1/2" />
        <Skeleton className="h-56 w-full rounded-xl" />
      </div>
    );
  }

  if (error || !data) {
    return <ErrorState message={error ?? "Unable to load provider settings."} />;
  }

  return (
    <div className="flex flex-col gap-7">
      <div className="flex flex-col justify-between gap-4 border-b border-warm-gray-200 pb-6 sm:flex-row sm:items-end">
        <div>
          <Eyebrow>LLM Provider Key Rotation</Eyebrow>
          <DisplayHeading as="h1" size="md" className="mt-2">
            Provider Settings
          </DisplayHeading>
          <p className="mt-1.5 font-sans text-[14px] text-warm-gray-700">
            Priority order:{" "}
            <strong className="text-charcoal">{data.priority_order.join(" → ")}</strong>. Raw API
            keys are never returned by the backend. In-memory pools apply to this single backend
            instance only.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => void load()}>
          <RefreshCw className="h-4 w-4" />
          Refresh Status
        </Button>
      </div>

      <Card className="flex flex-col gap-4 p-6">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 rounded-full bg-forest-soft p-2 text-forest">
            <ShieldPlus className="h-4 w-4" />
          </div>
          <div>
            <h2 className="font-heading text-[17px] font-semibold text-charcoal">
              User Administration
            </h2>
            <p className="mt-1 font-sans text-[13px] text-warm-gray-700">
              Promote an active account or remove administrator access. The last active
              administrator cannot be demoted.
            </p>
          </div>
        </div>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void handleUserRoleChange("promote");
          }}
          className="flex flex-col items-end gap-3 sm:flex-row"
        >
          <FormField id="admin-user-email" label="Account email" className="w-full">
            <Input
              id="admin-user-email"
              type="email"
              autoComplete="off"
              required
              value={promotionEmail}
              onChange={(event) => setPromotionEmail(event.target.value)}
              placeholder="user@example.com"
            />
          </FormField>
          <Button
            type="submit"
            disabled={changingUserRole !== null}
            className="w-full sm:w-auto"
          >
            <ShieldPlus className="h-4 w-4" />
            {changingUserRole === "promote" ? "Promoting..." : "Promote to admin"}
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={changingUserRole !== null}
            onClick={(event) => {
              if (event.currentTarget.form?.reportValidity()) {
                void handleUserRoleChange("demote");
              }
            }}
            className="w-full sm:w-auto"
          >
            <ShieldMinus className="h-4 w-4" />
            {changingUserRole === "demote" ? "Demoting..." : "Demote to user"}
          </Button>
        </form>
      </Card>

      {/* Provider Cards */}
      <div className="grid gap-5 lg:grid-cols-2">
        {data.providers.map((item, pIdx) => {
          const pool = item.key_pool;
          const isEnabled = item.enabled !== false && pool.enabled !== false;
          const latestKeyTests = testResults[item.provider] ?? [];
          return (
            <Card key={item.provider} className="flex flex-col gap-4 p-6">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="sage" className="tabular-nums">
                      #{pIdx + 1}
                    </Badge>
                    <KeyRound className="h-4 w-4 text-forest" />
                    <h2 className="font-heading text-[18px] font-semibold text-charcoal">
                      {item.display_name}
                    </h2>
                  </div>
                  <p className="mt-0.5 font-mono text-[12px] text-warm-gray-700">{item.model}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant={isEnabled ? "ghost" : "outline"}
                    onClick={() => void handleToggleProvider(item.provider, !isEnabled)}
                  >
                    {isEnabled ? "Enabled" : "Disabled"}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={!item.configured || testing === item.provider}
                    onClick={() => void handleTest(item.provider)}
                  >
                    <Zap className="h-3.5 w-3.5" />
                    {testing === item.provider ? "Testing..." : "Test All"}
                  </Button>
                </div>
              </div>

              {/* Counts */}
              <div className="flex flex-wrap gap-2">
                <Badge variant="sage" className="tabular-nums">
                  {pool.total_keys} key(s)
                </Badge>
                <Badge variant="forest" className="tabular-nums">
                  {pool.active_keys} active
                </Badge>
                <Badge variant="terracotta" className="tabular-nums">
                  {pool.rate_limited_keys} rate-limited
                </Badge>
                {pool.invalid_keys > 0 ? (
                  <Badge variant="destructive" className="tabular-nums">
                    {pool.invalid_keys} invalid
                  </Badge>
                ) : null}
              </div>

              <div className="text-[12.5px] font-sans text-warm-gray-700">
                <p>
                  Current key:{" "}
                  <strong className="font-mono text-charcoal">
                    {pool.current_key ?? "None available"}
                  </strong>
                </p>
                <p className="mt-0.5">
                  Last success:{" "}
                  <span className="tabular-nums">
                    {pool.last_success_at ? new Date(pool.last_success_at).toLocaleString() : "—"}
                  </span>
                </p>
              </div>

              {/* Masked Keys List */}
              {pool.keys.length > 0 ? (
                <ul className="flex flex-col gap-2 border-t border-warm-gray-200 pt-3">
                  {pool.keys.map((k) => (
                    <li
                      key={k.index}
                      className="flex items-center justify-between gap-2 rounded-lg bg-ivory-muted px-3 py-2 text-[12.5px]"
                    >
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono font-medium text-charcoal">{k.masked_id}</span>
                          {k.source ? (
                            <span className="rounded bg-warm-gray-200/70 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-warm-gray-700">
                              {k.source}
                            </span>
                          ) : null}
                        </div>
                        {k.last_error_category ? (
                          <p className="truncate text-[11px] text-terracotta-ink">
                            {k.last_error_category}: {k.last_error}
                          </p>
                        ) : k.last_error ? (
                          <p className="truncate text-[11px] text-terracotta-ink">{k.last_error}</p>
                        ) : null}
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <Badge variant={statusVariant(k.status)}>{k.status.replace("_", " ")}</Badge>
                        <button
                          type="button"
                          aria-label={`Remove ${k.label}`}
                          onClick={() => void handleRemoveKey(item.provider, k.index, k.label)}
                          className="rounded p-1 text-warm-gray-700 hover:bg-warm-gray-200/70 hover:text-charcoal cursor-pointer"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="border-t border-warm-gray-200 pt-3 font-sans text-[12.5px] text-warm-gray-700">
                  No keys configured for {item.display_name}.
                </p>
              )}

              {latestKeyTests.length > 0 ? (
                <div className="rounded-lg border border-warm-gray-200 bg-ivory px-3 py-2 text-[12px]">
                  <p className="font-heading text-[11px] font-semibold uppercase tracking-[0.06em] text-warm-gray-700">
                    Individual Key Test Results
                  </p>
                  <ul className="mt-1 flex flex-col gap-1">
                    {latestKeyTests.map((kt) => (
                      <li key={kt.index} className="flex items-center justify-between gap-2">
                        <span className="font-mono text-charcoal">{kt.label}</span>
                        <span
                          className={
                            kt.success
                              ? "font-semibold text-forest"
                              : "font-semibold text-terracotta-ink"
                          }
                        >
                          {kt.status}
                          {kt.latency_ms !== null ? ` (${kt.latency_ms}ms)` : ""}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {/* Add Runtime Key */}
              <div className="flex gap-2 border-t border-warm-gray-200 pt-3">
                <input
                  type="password"
                  value={newKeyInput[item.provider] ?? ""}
                  onChange={(e) =>
                    setNewKeyInput((prev) => ({ ...prev, [item.provider]: e.target.value }))
                  }
                  placeholder={`Add ${item.display_name} API key (runtime only)`}
                  className="h-9 flex-1 rounded-lg border border-warm-gray-200 bg-ivory-elevated px-3 font-sans text-[13px] text-charcoal placeholder:text-warm-gray-700/60 focus-visible:outline-2 focus-visible:outline-forest"
                />
                <Button
                  size="sm"
                  disabled={addingProvider === item.provider}
                  onClick={() => void handleAddKey(item.provider)}
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add
                </Button>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Key Rotation Activity Log */}
      <Card className="overflow-hidden p-0">
        <div className="border-b border-warm-gray-200 bg-ivory-muted px-6 py-3.5 font-heading text-[12px] font-semibold uppercase tracking-[0.1em] text-warm-gray-700">
          Key Rotation Activity Log ({data.activity_log.length})
        </div>
        <div className="max-h-72 overflow-y-auto bg-[#1C2723] p-5 font-mono text-[12px] leading-relaxed text-[#E8EDE9]">
          {data.activity_log.length === 0 ? (
            <p className="text-white/60">No LLM requests recorded yet in this server session.</p>
          ) : (
            data.activity_log.map((ev, idx) => (
              <div key={idx} className="border-b border-white/5 py-1 last:border-0">
                <span className="text-[#E7BA96]">{ev.message}</span>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
