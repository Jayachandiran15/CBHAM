"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BrandMark } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register(email, fullName, password);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="flex min-h-screen flex-col justify-between bg-obsidian cbham-grid-bg px-6 py-10">
      <div className="mx-auto w-full max-w-[1440px]">
        <BrandMark />
      </div>

      <div className="mx-auto w-full max-w-md cbham-panel p-8">
        <p className="cbham-label">OPERATOR ONBOARDING // REGISTER</p>
        <h1 className="mt-3 text-2xl font-semibold uppercase tracking-tight">
          CREATE ACCOUNT
        </h1>
        <p className="mt-2 text-xs text-neutral-400">
          Provision a researcher workspace with RBAC audit logging.
        </p>

        <form onSubmit={onSubmit} className="mt-6 space-y-5">
          <div>
            <label className="cbham-label block">Full Name</label>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Dr. Ada Lovelace"
              className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>
          <div>
            <label className="cbham-label block">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="researcher@domain.org"
              className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>
          <div>
            <label className="cbham-label block">Password (Min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
              className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>

          {error ? (
            <div className="border border-signal-red/50 bg-signal-red/10 px-3.5 py-2.5 font-mono text-xs text-signal-red">
              {error}
            </div>
          ) : null}

          <button
            type="submit"
            disabled={submitting}
            className="w-full border border-white bg-white py-3 font-mono text-xs font-semibold uppercase tracking-[0.16em] text-black transition-colors hover:bg-neutral-200 disabled:opacity-50"
          >
            {submitting ? "Provisioning..." : "Create Account"}
          </button>
        </form>

        <p className="mt-6 border-t border-hairline pt-5 text-center font-mono text-[11px] text-neutral-400">
          ALREADY REGISTERED?{" "}
          <Link href="/auth/login" className="text-white underline">
            SIGN IN
          </Link>
        </p>
      </div>

      <div className="mx-auto w-full max-w-[1440px] font-mono text-[10px] uppercase tracking-[0.16em] text-neutral-600">
        ROLE: RESEARCHER // RBAC ENFORCED
      </div>
    </main>
  );
}
