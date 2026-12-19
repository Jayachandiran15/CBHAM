"use client";

import React, { useState } from "react";
import Link from "next/link";
import { BrandMark } from "@/components/layout/AppShell";
import { authApi } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [tokenPreview, setTokenPreview] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const res = await authApi.forgotPassword(email);
      setMessage(res.message);
      setTokenPreview(res.reset_token_preview || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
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
        <p className="cbham-label">CREDENTIAL RECOVERY // STEP 01</p>
        <h1 className="mt-3 text-2xl font-semibold uppercase tracking-tight">
          FORGOT PASSWORD
        </h1>
        <p className="mt-2 text-xs text-neutral-400">
          Enter your account email to generate a time-limited reset token.
        </p>

        <form onSubmit={onSubmit} className="mt-6 space-y-5">
          <div>
            <label className="cbham-label block">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>

          {error ? (
            <div className="border border-signal-red/50 bg-signal-red/10 px-3.5 py-2.5 font-mono text-xs text-signal-red">
              {error}
            </div>
          ) : null}

          {message ? (
            <div className="border border-signal-blue/40 bg-signal-blue/10 px-3.5 py-3 text-xs text-neutral-200 space-y-2">
              <p>{message}</p>
              {tokenPreview ? (
                <p className="break-all font-mono text-[11px] text-signal-blue">
                  DEV TOKEN: {tokenPreview}
                </p>
              ) : null}
              <Link
                href={`/auth/reset-password${tokenPreview ? `?token=${encodeURIComponent(tokenPreview)}` : ""}`}
                className="inline-block font-mono text-[11px] uppercase tracking-[0.14em] text-white underline"
              >
                Proceed to Reset Password
              </Link>
            </div>
          ) : null}

          <button
            type="submit"
            disabled={submitting}
            className="w-full border border-white bg-white py-3 font-mono text-xs font-semibold uppercase tracking-[0.16em] text-black transition-colors hover:bg-neutral-200 disabled:opacity-50"
          >
            {submitting ? "Issuing Token..." : "Request Reset Token"}
          </button>
        </form>

        <p className="mt-6 border-t border-hairline pt-5 text-center font-mono text-[11px] text-neutral-400">
          <Link href="/auth/login" className="text-white underline">
            RETURN TO SIGN IN
          </Link>
        </p>
      </div>

      <div />
    </main>
  );
}
