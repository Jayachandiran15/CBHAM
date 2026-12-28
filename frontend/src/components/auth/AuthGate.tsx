"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth/AuthProvider";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="cbham-panel p-8 font-mono text-xs uppercase tracking-[0.16em] text-neutral-400">
        VERIFYING SESSION TELEMETRY...
      </div>
    );
  }

  if (!user) {
    return (
      <div className="cbham-panel p-8">
        <p className="cbham-label">Authentication Required</p>
        <h2 className="mt-2 text-lg font-semibold uppercase tracking-wide text-white">
          Sign In to Access CBHAM Telemetry
        </h2>
        <p className="mt-2 max-w-xl text-xs leading-relaxed text-neutral-400">
          Authenticate with your researcher account to run multi-LLM audits,
          inspect claim verification, explore the knowledge graph, and export
          reports.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            href="/auth/login"
            className="border border-white bg-white px-5 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black transition-colors hover:bg-neutral-200"
          >
            Sign In
          </Link>
          <Link
            href="/auth/register"
            className="border border-hairline bg-carbon px-5 py-2.5 font-mono text-xs uppercase tracking-[0.14em] text-white transition-colors hover:border-neutral-400"
          >
            Register Account
          </Link>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
