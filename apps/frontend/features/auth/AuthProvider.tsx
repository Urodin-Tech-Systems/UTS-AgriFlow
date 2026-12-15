"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { authService } from "@/services/auth";
import { ApiError } from "@/lib/api";
import { resolveAccess } from "@/lib/guards";
import { LoadingState } from "@/components/ui/LoadingState";
import type { CurrentUser } from "@/lib/types";

interface AuthContextValue {
  user: CurrentUser | null;
  loading: boolean;
  refresh: () => Promise<void>;
  setUser: (user: CurrentUser | null) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      setUser(await authService.me());
    } catch (err) {
      // 401 (wrong-session) or 403 (DRF anonymous) both mean signed out.
      if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 0)) {
        setUser(null);
      } else {
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const logout = useCallback(async () => {
    try { await authService.logout(); } catch { /* session may already be gone */ }
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, refresh, setUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

/** Client-side navigation guard. Not a security boundary; the backend authorizes every request. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const pathname = usePathname() ?? "/app";
  const router = useRouter();
  const decision = resolveAccess(pathname, { loading, authenticated: Boolean(user) });

  useEffect(() => {
    if (decision.action === "redirect") router.replace(decision.to);
  }, [decision, router]);

  if (decision.action === "loading") return <LoadingState label="Checking your session..." />;
  if (decision.action === "redirect") return <LoadingState label="Redirecting..." />;
  return <>{children}</>;
}
