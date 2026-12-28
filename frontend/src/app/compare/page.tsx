"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { StatusBadge } from "@/components/ui/TelemetryMotion";
import { cbhamApi } from "@/lib/api";
import type { LLMModelInfo } from "@/types/cbham";

export default function CompareModelsPage() {
  const { user } = useAuth();
  const [models, setModels] = useState<LLMModelInfo[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [prompt, setPrompt] = useState("What is the orbital period of Mars?");
  const [useSandboxFallback, setUseSandboxFallback] = useState(true);
  const [liveResults, setLiveResults] = useState<
    Awaited<ReturnType<typeof cbhamApi.compareModels>>["results"]
  >([]);
  const [aggregate, setAggregate] = useState<
    Awaited<ReturnType<typeof cbhamApi.getModelComparisonAnalytics>>
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    Promise.all([cbhamApi.listModels(), cbhamApi.getModelComparisonAnalytics()])
      .then(([m, agg]) => {
        setModels(m);
        setSelectedIds(m.map((x) => x.id));
        setAggregate(agg);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load models."));
  }, [user]);

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await cbhamApi.compareModels({
        prompt,
        model_ids: selectedIds,
        use_sandbox_fallback: useSandboxFallback,
      });
      setLiveResults(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell
      title="Multi-Model Comparison"
      subtitle="Side-by-Side GPT, Gemini & Llama Output, Latency & Token Telemetry"
    >
      <AuthGate>
      {error ? (
        <div className="mb-6 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <form onSubmit={handleCompare} className="cbham-panel p-6 space-y-4">
        <p className="cbham-label">Live Prompt Dispatch</p>
        <textarea
          rows={2}
          required
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          className="w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
        />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap gap-3">
            {models.map((m) => (
              <label key={m.id} className="flex items-center gap-2 font-mono text-xs">
                <input
                  type="checkbox"
                  checked={selectedIds.includes(m.id)}
                  onChange={() =>
                    setSelectedIds((prev) =>
                      prev.includes(m.id) ? prev.filter((x) => x !== m.id) : [...prev, m.id]
                    )
                  }
                />
                {m.display_name}
              </label>
            ))}
          </div>
          <label className="flex items-center gap-2 font-mono text-xs text-neutral-300">
            <input
              type="checkbox"
              checked={useSandboxFallback}
              onChange={(e) => setUseSandboxFallback(e.target.checked)}
            />
            Sandbox fallback when uncredentialed
          </label>
        </div>
        <button
          type="submit"
          disabled={loading || selectedIds.length === 0}
          className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
        >
          {loading ? "Comparing..." : "Run Multi-Model Comparison"}
        </button>
      </form>

      {liveResults.length > 0 ? (
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {liveResults.map((item) => (
            <div key={item.model_id} className="cbham-panel p-5 space-y-3">
              <div className="flex items-center justify-between">
                <p className="font-semibold text-sm uppercase">{item.display_name}</p>
                <StatusBadge
                  status={item.status === "completed" ? "supported" : "contradicted"}
                  label={item.result?.is_sandbox ? "SANDBOX" : item.status}
                />
              </div>
              <p className="font-mono text-[10px] text-neutral-500">
                {item.provider} // {item.model_name}
              </p>
              {item.result ? (
                <>
                  <p className="border border-hairline bg-obsidian p-3 text-xs leading-relaxed text-neutral-200">
                    {item.result.text}
                  </p>
                  <div className="grid grid-cols-3 gap-2 font-mono text-[10px] text-neutral-400">
                    <div>LAT: {item.result.latency_ms}ms</div>
                    <div>IN: {item.result.input_tokens}t</div>
                    <div>OUT: {item.result.output_tokens}t</div>
                  </div>
                </>
              ) : (
                <p className="font-mono text-xs text-signal-red">{item.error}</p>
              )}
            </div>
          ))}
        </div>
      ) : null}

      <div className="mt-6 cbham-panel p-6">
        <p className="cbham-label">Persisted Experiment Model Benchmarks</p>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="border-b border-hairline text-neutral-400">
              <tr>
                <th className="py-2 pr-4">Model</th>
                <th className="py-2 pr-4">Reliability</th>
                <th className="py-2 pr-4">Hallucination</th>
                <th className="py-2 pr-4">Coverage</th>
                <th className="py-2 pr-4">Bias Sens.</th>
                <th className="py-2 pr-4">Avg Latency</th>
                <th className="py-2">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {aggregate.map((row) => (
                <tr key={row.model_id}>
                  <td className="py-3 pr-4 text-white">{row.display_name}</td>
                  <td className="py-3 pr-4 text-signal-green">
                    {row.avg_factual_reliability.toFixed(3)}
                  </td>
                  <td className="py-3 pr-4 text-signal-red">
                    {row.avg_hallucination_rate.toFixed(3)}
                  </td>
                  <td className="py-3 pr-4">{row.avg_evidence_coverage.toFixed(3)}</td>
                  <td className="py-3 pr-4 text-signal-blue">
                    {row.avg_bias_sensitivity.toFixed(3)}
                  </td>
                  <td className="py-3 pr-4">{row.avg_latency_ms} ms</td>
                  <td className="py-3">{row.total_tokens}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      </AuthGate>
    </AppShell>
  );
}
