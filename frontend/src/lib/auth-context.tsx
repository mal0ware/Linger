"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { auth, bootstrapAuth, clearTokens, setTokens, type User } from "@/lib/api";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, display_name: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    bootstrapAuth()
      .then((u) => setUser(u))
      .finally(() => setLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const r = await auth.login(email, password);
    setTokens(r.access_token, r.refresh_token);
    setUser(r.user);
  }

  async function register(email: string, password: string, display_name: string) {
    const r = await auth.register(email, password, display_name);
    setTokens(r.access_token, r.refresh_token);
    setUser(r.user);
  }

  function logout() {
    clearTokens();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
