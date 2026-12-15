"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ApiError, get, post, tokenStore } from "./api";
import { nativeReady } from "./native";
import type { User } from "./types";

interface AuthState {
  user: User | null;
  loading: boolean;
  reload: () => Promise<void>;
  setUser: (u: User | null) => void;
  logout: () => Promise<void>;
}

const AuthCtx = createContext<AuthState>({ user: null, loading: true, reload: async () => {}, setUser: () => {}, logout: async () => {} });

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const reload = useCallback(async () => {
    try {
      await nativeReady;   // phone apps: load the saved session from the Keychain / Keystore first
      setUser(await get<User>("/auth/me"));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        try {
          setUser(await post<User>("/auth/refresh", tokenStore.get().refresh ? { refresh_token: tokenStore.get().refresh } : {}));
        } catch {
          setUser(null);
        }
      } else setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    reload();
  }, [reload]);
  const logout = useCallback(async () => {
    try {
      await post("/auth/logout", { refresh_token: tokenStore.get().refresh });
    } finally {
      tokenStore.clear();
      setUser(null);
    }
  }, []);
  return <AuthCtx.Provider value={{ user, loading, reload, setUser, logout }}>{children}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx);

/** Client-side guard. The API enforces auth on every request; this only handles navigation. */
export function useRequireAuth(opts: { allowOnboarding?: boolean; roles?: User["role"][] } = {}) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const path = usePathname();
  useEffect(() => {
    if (loading) return;
    if (!user) router.replace(`/login?next=${encodeURIComponent(path)}`);
    else if (!user.onboarding_completed && !opts.allowOnboarding) router.replace("/onboarding");
    else if (opts.roles && !opts.roles.includes(user.role)) router.replace("/dashboard");
  }, [user, loading, router, path, opts.allowOnboarding, opts.roles]);
  return { user, ready: !loading && !!user };
}
