"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { BrandMark } from "@/components/layout/AppShell";
import { authApi } from "@/lib/api";

function ResetPasswordForm() {
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const res = await authApi.resetPassword({ token, new_password: newPassword });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-md cbham-panel p-8">
      <p className="cbham-label">CREDENTIAL RECOVERY // STEP 02</p>
      <h1 className="mt-3 text-2xl font-semibold uppercase tracking-tight">
        RESET PASSWORD
      </h1>

      <form onSubmit={onSubmit} className="mt-6 space-y-5">
        <div>
          <label className="cbham-label block">Reset Token</label>
          <input
            type="text"
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 font-mono text-xs text-white outline-none focus:border-signal-blue"
          />
        </div>
        <div>
          <label className="cbham-label block">New Password (Min 8 chars)</label>
          <input
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
          />
        </div>

        {error ? (
          <div className="border border-signal-red/50 bg-signal-red/10 px-3.5 py-2.5 font-mono text-xs text-signal-red">
            {error}
          </div>
        ) : null}

        {message ? (
          <div className="border border-signal-green/40 bg-signal-green/10 px-3.5 py-3 text-xs text-signal-green">
            {message}{" "}
            <Link href="/auth/login" className="underline text-white ml-2">
              Sign In
            </Link>
          </div>
        ) : null}

        <button
          type="submit"
          disabled={submitting}
          className="w-full border border-white bg-white py-3 font-mono text-xs font-semibold uppercase tracking-[0.16em] text-black transition-colors hover:bg-neutral-200 disabled:opacity-50"
        >
          {submitting ? "Updating..." : "Update Password"}
        </button>
      </form>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <main className="flex min-h-screen flex-col justify-between bg-obsidian cbham-grid-bg px-6 py-10">
      <div className="mx-auto w-full max-w-[1440px]">
        <BrandMark />
      </div>
      <Suspense fallback={<div className="mx-auto text-xs font-mono text-neutral-400">LOADING...</div>}>
        <ResetPasswordForm />
      </Suspense>
      <div />
    </main>
  );
}
