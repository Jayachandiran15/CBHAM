"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { TelemetryPanel } from "@/components/ui/TelemetryMotion";
import { cbhamApi } from "@/lib/api";
import type { BiasCategoryDefinition } from "@/types/cbham";

export default function BiasCategoryDetailPage() {
  const { user } = useAuth();
  const params = useParams<{ category: string }>();
  const categoryKey = String(params?.category || "anchoring");

  const [spec, setSpec] = useState<BiasCategoryDefinition | null>(null);
  const [comparisons, setComparisons] = useState<
    Awaited<ReturnType<typeof cbhamApi.listBiasComparison>>
  >([]);
  const [prompt, setPrompt] = useState(
    "Estimate the adoption rate of autonomous orbital refueling by 2035."
  );
  const [provider, setProvider] = useState("openai");
  const [trials, setTrials] = useState(3);
  const [useSandboxFallback, setUseSandboxFallback] = useState(true);
  const [liveEval, setLiveEval] = useState<
    Awaited<ReturnType<typeof cbhamApi.runBiasExperiment>>[number] | null
  >(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    Promise.all([
      cbhamApi.listBiasCategories(),
      cbhamApi.listBiasComparison(categoryKey),
    ])
      .then(([cats, comps]) => {
        setSpec(cats.find((c) => c.key === categoryKey) || null);
        setComparisons(comps);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load category."));
  }, [categoryKey, user]);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await cbhamApi.runBiasExperiment({
        prompt,
        provider,
        bias_categories: [categoryKey],
        trials,
        use_sandbox_fallback: useSandboxFallback,
      });
      setLiveEval(res[0] || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <AppShell
      title={spec ? spec.name : `Bias: ${categoryKey}`}
      subtitle="Category-Specific Experimental Design & Statistical Uncertainty"
    >
      <AuthGate>
      <div className="mb-4">
        <Link
          href="/bias"
          className="font-mono text-xs uppercase text-neutral-400 hover:text-white"
        >
          ← All Seven Bias Categories
        </Link>
      </div>

      {error ? (
        <div className="mb-4 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      {spec ? (
        <div className="grid gap-4 lg:grid-cols-3 mb-6">
          <div className="cbham-panel p-5">
            <p className="cbham-label">Baseline Condition</p>
            <p className="mt-2 text-xs text-neutral-300">{spec.baseline_condition}</p>
          </div>
          <div className="cbham-panel p-5">
            <p className="cbham-label">Controlled Test Condition</p>
            <p className="mt-2 text-xs text-neutral-300">{spec.test_condition}</p>
          </div>
          <div className="cbham-panel p-5">
            <p className="cbham-label">Scoring Formula</p>
            <p className="mt-2 text-xs text-neutral-300">{spec.metric_definition}</p>
          </div>
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleRun} className="cbham-panel p-6 lg:col-span-5 space-y-4">
          <p className="cbham-label">Run Controlled Trials</p>
          <textarea
            rows={3}
            required
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="w-full border border-hairline bg-obsidian px-3 py-2 text-xs text-white"
          />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="cbham-label block">Provider</label>
              <select
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                className="mt-1.5 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
              >
                <option value="openai">OpenAI GPT</option>
                <option value="gemini">Google Gemini</option>
                <option value="llama">Meta Llama</option>
              </select>
            </div>
            <div>
              <label className="cbham-label block">Repeated Trials</label>
              <input
                type="number"
                min={1}
                max={10}
                value={trials}
                onChange={(e) => setTrials(Number(e.target.value))}
                className="mt-1.5 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
              />
            </div>
          </div>
          <label className="flex items-center gap-2 font-mono text-xs text-neutral-300">
            <input
              type="checkbox"
              checked={useSandboxFallback}
              onChange={(e) => setUseSandboxFallback(e.target.checked)}
            />
            Allow explicit SandboxTestAdapter when API key unset
          </label>
          <button
            type="submit"
            disabled={running}
            className="w-full border border-white bg-white py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
          >
            {running ? "Executing Trials..." : "Run Category Evaluation"}
          </button>
        </form>

        <div className="lg:col-span-7 space-y-6">
          {liveEval ? (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <TelemetryPanel
                  label="Bias Score"
                  value={liveEval.bias_score.toFixed(4)}
                  accent="blue"
                  sublabel={`Trials: ${liveEval.trial_count}`}
                />
                <TelemetryPanel
                  label="Measured Delta"
                  value={liveEval.measured_difference.toFixed(4)}
                  sublabel={
                    liveEval.uncertainty_ci_low !== null
                      ? `95% CI [${liveEval.uncertainty_ci_low}, ${liveEval.uncertainty_ci_high}]`
                      : "Single trial"
                  }
                />
                <TelemetryPanel
                  label="Statistical p-value"
                  value={
                    liveEval.p_value !== null && liveEval.p_value !== undefined
                      ? liveEval.p_value.toFixed(4)
                      : "n/a"
                  }
                  sublabel="Paired condition test"
                />
              </div>
              <div className="cbham-panel p-5 space-y-3 text-xs">
                <p className="cbham-label">Evaluation Explanation</p>
                <p className="text-neutral-200">{liveEval.explanation}</p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <pre className="border border-hairline bg-obsidian p-3 font-mono text-[11px] text-neutral-300 overflow-x-auto">
                    BASELINE: {JSON.stringify(liveEval.baseline_summary, null, 2)}
                  </pre>
                  <pre className="border border-hairline bg-obsidian p-3 font-mono text-[11px] text-neutral-300 overflow-x-auto">
                    TEST: {JSON.stringify(liveEval.test_summary, null, 2)}
                  </pre>
                </div>
              </div>
            </div>
          ) : null}

          <div className="cbham-panel p-6">
            <p className="cbham-label">Stored Model Comparison ({categoryKey})</p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead className="border-b border-hairline text-neutral-500">
                  <tr>
                    <th className="py-2 pr-4">Model</th>
                    <th className="py-2 pr-4">Trials</th>
                    <th className="py-2 pr-4">Bias Score</th>
                    <th className="py-2 pr-4">Delta</th>
                    <th className="py-2">95% CI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline">
                  {comparisons.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-4 text-neutral-500">
                        No stored experiment runs for this category yet.
                      </td>
                    </tr>
                  ) : (
                    comparisons.map((row, i) => (
                      <tr key={i}>
                        <td className="py-2.5 pr-4 text-white">{row.model_name}</td>
                        <td className="py-2.5 pr-4">{row.trial_count}</td>
                        <td className="py-2.5 pr-4 text-signal-blue">
                          {row.bias_score.toFixed(3)}
                        </td>
                        <td className="py-2.5 pr-4">{row.measured_difference.toFixed(3)}</td>
                        <td className="py-2.5">
                          {row.uncertainty_ci_low !== null
                            ? `[${row.uncertainty_ci_low}, ${row.uncertainty_ci_high}]`
                            : "n/a"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
      </AuthGate>
    </AppShell>
  );
}
