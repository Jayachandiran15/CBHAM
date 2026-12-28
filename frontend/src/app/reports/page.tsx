"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { cbhamApi, downloadBlob } from "@/lib/api";
import type { ExperimentSummary } from "@/types/cbham";

export default function ReportsPage() {
  const { user } = useAuth();
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [reports, setReports] = useState<
    Awaited<ReturnType<typeof cbhamApi.listReports>>
  >([]);
  const [selectedExpId, setSelectedExpId] = useState("");
  const [format, setFormat] = useState<"pdf" | "csv">("pdf");
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    if (!user) return;
    try {
      const [exps, reps] = await Promise.all([
        cbhamApi.listExperiments(),
        cbhamApi.listReports(),
      ]);
      setExperiments(exps);
      setReports(reps);
      if (!selectedExpId && exps.length > 0) {
        setSelectedExpId(exps[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reports.");
    }
  };

  useEffect(() => {
    if (user) {
      loadAll();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedExpId) return;
    setGenerating(true);
    setError(null);
    try {
      await cbhamApi.generateReport(selectedExpId, format);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Report generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppShell
      title="Research Reports"
      subtitle="Export Audit-Grade PDF & CSV Reliability Documentation"
    >
      <AuthGate>
      {error ? (
        <div className="mb-6 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <form onSubmit={handleGenerate} className="cbham-panel p-6 flex flex-wrap items-end gap-4">
        <div className="flex-1 min-w-[240px]">
          <label className="cbham-label block">Experiment</label>
          <select
            value={selectedExpId}
            onChange={(e) => setSelectedExpId(e.target.value)}
            className="mt-2 w-full border border-hairline bg-obsidian px-3 py-2.5 font-mono text-xs text-white"
          >
            {experiments.length === 0 ? (
              <option value="">No experiments available</option>
            ) : (
              experiments.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.title} ({e.status})
                </option>
              ))
            )}
          </select>
        </div>

        <div>
          <label className="cbham-label block">Export Format</label>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value as "pdf" | "csv")}
            className="mt-2 border border-hairline bg-obsidian px-4 py-2.5 font-mono text-xs text-white"
          >
            <option value="pdf">PDF Research Report</option>
            <option value="csv">CSV Data Export</option>
          </select>
        </div>

        <button
          type="submit"
          disabled={generating || !selectedExpId}
          className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
        >
          {generating ? "Building Artifact..." : "Generate Report"}
        </button>
      </form>

      <div className="mt-6 cbham-panel p-6">
        <p className="cbham-label">Generated Artifacts</p>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="border-b border-hairline text-neutral-500">
              <tr>
                <th className="py-2 pr-4">Title</th>
                <th className="py-2 pr-4">Format</th>
                <th className="py-2 pr-4">Size</th>
                <th className="py-2 pr-4">Created</th>
                <th className="py-2">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {reports.map((r) => (
                <tr key={r.id}>
                  <td className="py-3 pr-4 text-white">{r.title}</td>
                  <td className="py-3 pr-4 uppercase text-signal-blue">{r.report_format}</td>
                  <td className="py-3 pr-4">{r.file_size_bytes} bytes</td>
                  <td className="py-3 pr-4 text-neutral-400">{r.created_at.slice(0, 19)}</td>
                  <td className="py-3">
                    <button
                      onClick={() =>
                        downloadBlob(
                          `/reports/${r.id}/download`,
                          `cbham_report_${r.id}.${r.report_format}`
                        )
                      }
                      className="border border-hairline bg-carbon px-3 py-1.5 text-[11px] uppercase text-white hover:border-white"
                    >
                      Download {r.report_format.toUpperCase()}
                    </button>
                  </td>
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
