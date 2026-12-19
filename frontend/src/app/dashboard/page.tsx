"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge, TelemetryPanel } from "@/components/ui/TelemetryMotion";
import { useAuth } from "@/components/auth/AuthProvider";
import { cbhamApi } from "@/lib/api";

export default function DashboardPage() {
  const { user, loading } = useAuth();
  const [overview, setOverview] = useState<Awaited<
    ReturnType<typeof cbhamApi.getAnalyticsOverview>
  > | null>(null);
  const [modelComp, setModelComp] = useState<
    Awaited<ReturnType<typeof cbhamApi.getModelComparisonAnalytics>>
  >([]);
  const [biasDist, setBiasDist] = useState<
    Awaited<ReturnType<typeof cbhamApi.getBiasDistribution>>
  >([]);
  const [trends, setTrends] = useState<
    Awaited<ReturnType<typeof cbhamApi.getHallucinationTrends>>
  >([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (loading || !user) return;
    Promise.all([
      cbhamApi.getAnalyticsOverview(),
      cbhamApi.getModelComparisonAnalytics(),
      cbhamApi.getBiasDistribution(),
      cbhamApi.getHallucinationTrends(),
    ])
      .then(([ov, mc, bd, tr]) => {
        setOverview(ov);
        setModelComp(mc);
        setBiasDist(bd);
        setTrends(tr);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load dashboard telemetry.")
      );
  }, [loading, user]);

  return (
    <AppShell
      title="Mission Control"
      subtitle="Live AI Reliability & Cognitive Bias Telemetry"
    >
      {!loading && !user ? (
        <div className="cbham-panel p-8">
          <p className="cbham-label">Authentication Required</p>
          <p className="mt-3 text-sm text-neutral-300">
            Sign in to view live experiment telemetry, model benchmarks, and
            reliability trends from PostgreSQL.
          </p>
          <div className="mt-5 flex gap-3">
            <Link
              href="/auth/login"
              className="border border-white bg-white px-5 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black"
            >
              Sign In
            </Link>
            <Link
              href="/auth/register"
              className="border border-hairline px-5 py-2.5 font-mono text-xs uppercase tracking-[0.14em] text-white"
            >
              Register
            </Link>
          </div>
        </div>
      ) : (
        <>
          {error ? (
            <div className="mb-6 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
              {error}
            </div>
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6">
            <TelemetryPanel
              label="Total Experiments"
              value={overview?.total_experiments ?? 0}
              sublabel={`${overview?.completed_experiments ?? 0} completed`}
            />
            <TelemetryPanel
              label="Models Registered"
              value={overview?.models_evaluated ?? 0}
              sublabel="GPT / Gemini / Llama"
            />
            <TelemetryPanel
              label="Claims Analysed"
              value={overview?.claims_analysed ?? 0}
              sublabel="Atomic NLI pipeline"
            />
            <TelemetryPanel
              label="Supported Claims"
              value={overview?.supported_claims ?? 0}
              accent="green"
              sublabel="Verified by evidence"
            />
            <TelemetryPanel
              label="Contradicted"
              value={overview?.contradicted_claims ?? 0}
              accent="red"
              sublabel="Detected contradictions"
            />
            <TelemetryPanel
              label="Evidence Coverage"
              value={
                overview ? `${Math.round(overview.evidence_coverage * 100)}%` : "0%"
              }
              accent="blue"
              sublabel={`Bias index: ${overview?.mean_bias_sensitivity ?? 0}`}
            />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-12">
            <div className="cbham-panel p-6 lg:col-span-6">
              <p className="cbham-label">Model Reliability Comparison</p>
              <h2 className="mt-1 text-base font-semibold uppercase tracking-wide">
                Factual Reliability vs Hallucination Rate
              </h2>
              <div className="mt-5 h-64">
                {modelComp.length === 0 ? (
                  <p className="font-mono text-xs text-neutral-500">
                    No model evaluations recorded yet. Run an experiment in the Lab.
                  </p>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={modelComp}>
                      <CartesianGrid stroke="#292929" strokeDasharray="3 3" />
                      <XAxis dataKey="display_name" stroke="#A3A3A3" fontSize={11} />
                      <YAxis stroke="#A3A3A3" fontSize={11} domain={[0, 1]} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#111111",
                          border: "1px solid #292929",
                          fontSize: "12px",
                        }}
                      />
                      <Bar dataKey="avg_factual_reliability" name="Reliability" fill="#22C55E" />
                      <Bar dataKey="avg_hallucination_rate" name="Hallucination" fill="#EF4444" />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="cbham-panel p-6 lg:col-span-6">
              <p className="cbham-label">Reliability Trends</p>
              <h2 className="mt-1 text-base font-semibold uppercase tracking-wide">
                Across Completed Experiments
              </h2>
              <div className="mt-5 h-64">
                {trends.length === 0 ? (
                  <p className="font-mono text-xs text-neutral-500">
                    Complete at least one experiment to view longitudinal trends.
                  </p>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trends}>
                      <CartesianGrid stroke="#292929" strokeDasharray="3 3" />
                      <XAxis dataKey="title" stroke="#A3A3A3" fontSize={11} />
                      <YAxis stroke="#A3A3A3" fontSize={11} domain={[0, 1]} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#111111",
                          border: "1px solid #292929",
                          fontSize: "12px",
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="factual_reliability"
                        name="Reliability"
                        stroke="#22C55E"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="bias_sensitivity"
                        name="Bias Sensitivity"
                        stroke="#3B82F6"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-12">
            <div className="cbham-panel p-6 lg:col-span-5">
              <p className="cbham-label">Bias Experiment Statistics</p>
              <div className="mt-4 space-y-3">
                {biasDist.length === 0 ? (
                  <p className="font-mono text-xs text-neutral-500">
                    No bias category measurements stored yet.
                  </p>
                ) : (
                  biasDist.map((b) => (
                    <div
                      key={b.bias_category}
                      className="flex items-center justify-between border border-hairline bg-carbon px-3.5 py-2.5"
                    >
                      <span className="font-mono text-xs uppercase text-white">
                        {b.bias_category.replaceAll("_", " ")}
                      </span>
                      <span className="font-mono text-xs text-signal-blue">
                        SCORE {b.avg_bias_score.toFixed(3)} ({b.sample_count} runs)
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="cbham-panel p-6 lg:col-span-7">
              <div className="flex items-center justify-between">
                <p className="cbham-label">Recent Experiments</p>
                <Link
                  href="/experiments"
                  className="font-mono text-[11px] uppercase text-signal-blue hover:underline"
                >
                  Open Laboratory →
                </Link>
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead className="border-b border-hairline text-neutral-500">
                    <tr>
                      <th className="py-2 pr-4">Title</th>
                      <th className="py-2 pr-4">Type</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2">Progress</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hairline">
                    {(overview?.recent_experiments || []).map((e) => (
                      <tr key={e.id}>
                        <td className="py-3 pr-4 text-white">{e.title}</td>
                        <td className="py-3 pr-4 text-neutral-400">{e.experiment_type}</td>
                        <td className="py-3 pr-4">
                          <StatusBadge
                            status={
                              e.status === "completed"
                                ? "supported"
                                : e.status === "failed"
                                  ? "contradicted"
                                  : "active"
                            }
                            label={e.status}
                          />
                        </td>
                        <td className="py-3 text-neutral-300">
                          {Math.round(e.progress * 100)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </AppShell>
  );
}
