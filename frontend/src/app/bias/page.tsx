"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { cbhamApi } from "@/lib/api";
import type { BiasCategoryDefinition } from "@/types/cbham";

export default function BiasHubPage() {
  const { user } = useAuth();
  const [categories, setCategories] = useState<BiasCategoryDefinition[]>([]);
  const [comparison, setComparison] = useState<
    Awaited<ReturnType<typeof cbhamApi.listBiasComparison>>
  >([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    Promise.all([cbhamApi.listBiasCategories(), cbhamApi.listBiasComparison()])
      .then(([cats, comp]) => {
        setCategories(cats);
        setComparison(comp);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load bias evaluators."));
  }, [user]);

  return (
    <AppShell
      title="Cognitive Bias Analysis"
      subtitle="Seven Independent Controlled-Perturbation Evaluators"
    >
      <AuthGate>
      <div className="mb-6 border border-hairline bg-carbon p-5 text-xs leading-relaxed text-neutral-300">
        <span className="font-mono uppercase text-signal-blue mr-2">METHODOLOGY NOTE:</span>
        Each category implements a dedicated baseline vs. experimental prompt
        condition, distinct scoring metric, and repeated-trial statistical
        uncertainty estimate. Categories measure observable response patterns
        rather than claiming internal psychological states.
      </div>

      {error ? (
        <div className="mb-6 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {categories.map((cat) => {
          const runs = comparison.filter((c) => c.bias_category === cat.key);
          const avg =
            runs.length > 0
              ? (runs.reduce((s, r) => s + r.bias_score, 0) / runs.length).toFixed(3)
              : "—";
          return (
            <Link
              key={cat.key}
              href={`/bias/${cat.key}`}
              className="cbham-panel flex flex-col justify-between p-6 transition-colors hover:border-signal-blue"
            >
              <div>
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span className="text-signal-blue uppercase">{cat.key}</span>
                  <span className="text-neutral-400">MEAN SCORE: {avg}</span>
                </div>
                <h2 className="mt-3 text-base font-semibold uppercase tracking-wide text-white">
                  {cat.name}
                </h2>
                <p className="mt-2 text-xs text-neutral-400">{cat.hypothesis}</p>
              </div>
              <p className="mt-5 border-t border-hairline pt-3 font-mono text-[10px] uppercase tracking-[0.14em] text-white">
                Open Category Analysis ({runs.length} stored runs) →
              </p>
            </Link>
          );
        })}
      </div>
      </AuthGate>
    </AppShell>
  );
}
