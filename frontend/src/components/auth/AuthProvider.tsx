"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi, clearStoredTokens, getStoredTokens, setStoredTokens } from "@/lib/api";
import type { UserProfile } from "@/types/cbham";

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<UserProfile>;
  register: (email: string, fullName: string, password: string) => Promise<UserProfile>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const { accessToken } = getStoredTokens();
    if (!accessToken) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await authApi.me();
      setUser(profile);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const tokens = await authApi.login({ email, password });
    setStoredTokens(tokens.access_token, tokens.refresh_token);
    setUser(tokens.user);
    return tokens.user;
  };

  const register = async (email: string, fullName: string, password: string) => {
    const tokens = await authApi.register({
      email,
      full_name: fullName,
      password,
    });
    setStoredTokens(tokens.access_token, tokens.refresh_token);
    setUser(tokens.user);
    return tokens.user;
  };

  const logout = () => {
    clearStoredTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
