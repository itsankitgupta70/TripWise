"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { apiRequest } from "@/services/api-client";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

interface AuthStatusPayload {
  authenticated: boolean;
  user: AuthUser | null;
  is_guest: boolean;
  guest_id: string | null;
}

interface AuthContextValue {
  user: AuthUser | null;
  isAuthenticated: boolean;
  isGuest: boolean;
  guestId: string | null;
  loading: boolean;
  refreshAuth: () => Promise<AuthStatusPayload | null>;
  login: (email: string, password: string) => Promise<AuthUser>;
  register: (fullName: string, email: string, password: string) => Promise<string>;
  logout: () => Promise<void>;
  continueAsGuest: () => Promise<void>;
  migrateGuestTrips: () => Promise<{ trips_migrated: number; message: string }>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isGuest, setIsGuest] = useState(false);
  const [guestId, setGuestId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const applyStatus = useCallback((status: AuthStatusPayload) => {
    setUser(status.authenticated ? status.user : null);
    setIsGuest(Boolean(!status.authenticated && status.is_guest));
    setGuestId(status.authenticated ? null : status.guest_id);
  }, []);

  const refreshAuth = useCallback(async (): Promise<AuthStatusPayload | null> => {
    try {
      const status = await apiRequest<AuthStatusPayload>("/auth/me");
      applyStatus(status);
      return status;
    } catch {
      setUser(null);
      setIsGuest(false);
      setGuestId(null);
      return null;
    }
  }, [applyStatus]);

  useEffect(() => {
    let active = true;
    const init = async () => {
      try {
        const status = await apiRequest<AuthStatusPayload>("/auth/me");
        if (active) applyStatus(status);
      } catch {
        if (active) {
          setUser(null);
          setIsGuest(false);
          setGuestId(null);
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void init();
    return () => {
      active = false;
    };
  }, [applyStatus]);

  const login = useCallback(
    async (email: string, password: string): Promise<AuthUser> => {
      const res = await apiRequest<{ user: AuthUser; message: string }>("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      await refreshAuth();
      return res.user;
    },
    [refreshAuth]
  );

  const register = useCallback(
    async (fullName: string, email: string, password: string): Promise<string> => {
      const res = await apiRequest<{ user: AuthUser; message: string }>("/auth/register", {
        method: "POST",
        body: { full_name: fullName, email, password },
      });
      await refreshAuth();
      return res.message;
    },
    [refreshAuth]
  );

  const logout = useCallback(async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
      setIsGuest(false);
      setGuestId(null);
    }
  }, []);

  const continueAsGuest = useCallback(async () => {
    await apiRequest("/guest/session", { method: "POST" });
    await refreshAuth();
  }, [refreshAuth]);

  const migrateGuestTrips = useCallback(async () => {
    const res = await apiRequest<{ trips_migrated: number; message: string }>(
      "/auth/migrate-guest",
      { method: "POST" }
    );
    await refreshAuth();
    return res;
  }, [refreshAuth]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: user !== null,
      isGuest,
      guestId,
      loading,
      refreshAuth,
      login,
      register,
      logout,
      continueAsGuest,
      migrateGuestTrips,
    }),
    [
      user,
      isGuest,
      guestId,
      loading,
      refreshAuth,
      login,
      register,
      logout,
      continueAsGuest,
      migrateGuestTrips,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>.");
  }
  return ctx;
}
