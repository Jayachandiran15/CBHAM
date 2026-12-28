"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { StatusBadge, TelemetryPanel } from "@/components/ui/TelemetryMotion";
import { cbhamApi } from "@/lib/api";

export default function HallucinationsPage() {
  const [inputText, setInputText] = useState(
    "Mars orbits the Sun in 687 Earth days. Pure water boils at 50 degrees Celsius at sea level. In my opinion, orbital habitats will expand rapidly."
  );
  const [analysis, setAnalysis] = useState<Awaited<
    ReturnType<typeof cbhamApi.analyzeHallucinations>
  > | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await cbhamApi.analyzeHallucinations(inputText, 3);
      setAnalysis(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell
      title="Hallucination Analysis"
      subtitle="Atomic Claim Extraction, Qdrant Vector Retrieval & NLI Verdicts"
    >
      <AuthGate>
      <form onSubmit={handleAnalyze} className="cbham-panel p-6 space-y-4">
        <p className="cbham-label">Inspect Model Response Text</p>
        <textarea
          rows={4}
          required
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          className="w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
        />
        {error ? (
          <p className="font-mono text-xs text-signal-red">{error}</p>
        ) : null}
        <button
          type="submit"
          disabled={loading}
          className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
        >
          {loading ? "Verifying Claims..." : "Extract & Verify Claims"}
        </button>
      </form>

      {analysis ? (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-4">
            <TelemetryPanel
              label="Supported"
              value={analysis.supported_count}
              accent="green"
            />
            <TelemetryPanel
              label="Contradicted"
              value={analysis.contradicted_count}
              accent="red"
            />
            <TelemetryPanel
              label="Insufficient Evidence"
              value={analysis.insufficient_count}
              accent="amber"
            />
            <TelemetryPanel
              label="Unverifiable"
              value={analysis.unverifiable_count}
            />
          </div>

          <div className="mt-6 space-y-4">
            {analysis.claims.map((c) => (
              <div key={c.claim_index} className="cbham-panel p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span className="font-mono text-xs uppercase text-neutral-400">
                    CLAIM #{c.claim_index + 1} // {c.claim_type}
                  </span>
                  <StatusBadge status={c.verification.verdict} />
                </div>
                <p className="text-sm font-medium text-white">{c.claim_text}</p>
                <p className="text-xs text-neutral-300">
                  {c.verification.explanation}
                </p>
                <div className="grid grid-cols-3 gap-2 font-mono text-[11px] text-neutral-400">
                  <span>Entailment: {c.verification.entailment_score}</span>
                  <span>Contradiction: {c.verification.contradiction_score}</span>
                  <span>Neutral: {c.verification.neutral_score}</span>
                </div>
                {c.evidence.length > 0 ? (
                  <div className="border-t border-hairline pt-3 space-y-2">
                    <p className="cbham-label">Retrieved Evidence</p>
                    {c.evidence.map((ev, i) => (
                      <div
                        key={i}
                        className="border border-hairline bg-obsidian p-3 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <a
                            href={ev.url}
                            target="_blank"
                            rel="noreferrer"
                            className="font-mono text-[11px] text-signal-blue hover:underline"
                          >
                            {ev.title} ({ev.domain})
                          </a>
                          <span className="font-mono text-[10px] text-neutral-500">
                            RERANK: {ev.rerank_score}
                          </span>
                        </div>
                        <p className="mt-1.5 text-neutral-300">{ev.passage_text}</p>
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </>
      ) : null}
      </AuthGate>
    </AppShell>
  );
}
