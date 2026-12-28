"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { StatusBadge } from "@/components/ui/TelemetryMotion";
import { WS_BASE_URL, cbhamApi } from "@/lib/api";
import type { BiasCategoryDefinition, ExperimentSummary, LLMModelInfo } from "@/types/cbham";

export default function ExperimentLabPage() {
  const { user } = useAuth();
  const [models, setModels] = useState<LLMModelInfo[]>([]);
  const [categories, setCategories] = useState<BiasCategoryDefinition[]>([]);
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<Record<string, unknown> | null>(null);

  const [title, setTitle] = useState("Multi-Model Reliability & Bias Audit");
  const [promptText, setPromptText] = useState(
    "What is the orbital period of Mars and why do planetary orbits remain stable?"
  );
  const [selectedModels, setSelectedModels] = useState<string[]>([]);
  const [selectedBiases, setSelectedBiases] = useState<string[]>([
    "anchoring",
    "framing",
    "false_premise",
  ]);
  const [trials, setTrials] = useState(2);
  const [temperature, setTemperature] = useState(0.2);
  const [maxTokens, setMaxTokens] = useState(512);
  const [useSandboxFallback, setUseSandboxFallback] = useState(true);
  const [isRunning, setIsRunning] = useState(false);
  const [runningStatus, setRunningStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    if (!user) return;
    try {
      const [m, c, exps] = await Promise.all([
        cbhamApi.listModels(),
        cbhamApi.listBiasCategories(),
        cbhamApi.listExperiments(),
      ]);
      setModels(m);
      setCategories(c);
      setExperiments(exps);
      if (selectedModels.length === 0 && m.length > 0) {
        setSelectedModels(m.map((x) => x.id));
      }
      if (exps.length > 0 && !selectedDetail) {
        const det = await cbhamApi.getExperimentDetail(exps[0].id);
        setSelectedDetail(det);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load experiment data.");
    }
  };

  useEffect(() => {
    if (user) {
      loadData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const toggleItem = (list: string[], val: string, setter: (v: string[]) => void) => {
    setter(list.includes(val) ? list.filter((x) => x !== val) : [...list, val]);
  };

  const handleLaunch = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsRunning(true);
    setRunningStatus("Creating experiment...");
    let ws: WebSocket | null = null;
    try {
      const created = await cbhamApi.createExperiment({
        title,
        prompts: promptText
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        model_ids: selectedModels,
        bias_categories: selectedBiases,
        trials,
        temperature,
        max_tokens: maxTokens,
      });

      try {
        ws = new WebSocket(`${WS_BASE_URL}/ws/experiments/${created.id}`);
        ws.onmessage = (msg) => {
          try {
            const data = JSON.parse(msg.data);
            setRunningStatus(`WS: ${data.status} (${Math.round((data.progress || 0) * 100)}%)`);
          } catch {
            // ignore malformed frames
          }
        };
        ws.onerror = () => {};
      } catch {
        ws = null;
      }

      setRunningStatus("Executing multi-LLM evaluation pipeline...");
      await cbhamApi.runExperiment(created.id, useSandboxFallback);

      setRunningStatus("Completed.");
      await loadData();
      const det = await cbhamApi.getExperimentDetail(created.id);
      setSelectedDetail(det);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Execution failed.");
      setRunningStatus(null);
    } finally {
      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
        ws.close();
      }
      setIsRunning(false);
    }
  };

  const inspectExperiment = async (id: string) => {
    try {
      const det = await cbhamApi.getExperimentDetail(id);
      setSelectedDetail(det);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load details.");
    }
  };

  return (
    <AppShell
      title="Experiment Laboratory"
      subtitle="Controlled Multi-LLM Prompt, Claim & Bias Execution"
    >
      <AuthGate>
      {error ? (
        <div className="mb-6 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleLaunch} className="cbham-panel p-6 lg:col-span-5 space-y-5">
          <p className="cbham-label">Configure Experiment</p>
          <div>
            <label className="cbham-label block">Experiment Title</label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-2 w-full border border-hairline bg-obsidian px-3 py-2 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>

          <div>
            <label className="cbham-label block">Prompt(s) — one per line</label>
            <textarea
              rows={3}
              required
              value={promptText}
              onChange={(e) => setPromptText(e.target.value)}
              className="mt-2 w-full border border-hairline bg-obsidian px-3 py-2 text-sm text-white outline-none focus:border-signal-blue"
            />
          </div>

          <div>
            <label className="cbham-label block">Target Models</label>
            <div className="mt-2 space-y-2">
              {models.map((m) => (
                <label
                  key={m.id}
                  className="flex items-center justify-between border border-hairline bg-carbon px-3 py-2 text-xs cursor-pointer"
                >
                  <span className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={selectedModels.includes(m.id)}
                      onChange={() =>
                        toggleItem(selectedModels, m.id, setSelectedModels)
                      }
                    />
                    {m.display_name} ({m.provider})
                  </span>
                  <StatusBadge
                    status={m.configured ? "supported" : "insufficient_evidence"}
                    label={m.configured ? "KEY SET" : "NO KEY"}
                  />
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="cbham-label block">Cognitive Bias Evaluators</label>
            <div className="mt-2 flex flex-wrap gap-2">
              {categories.map((cat) => {
                const active = selectedBiases.includes(cat.key);
                return (
                  <button
                    type="button"
                    key={cat.key}
                    onClick={() =>
                      toggleItem(selectedBiases, cat.key, setSelectedBiases)
                    }
                    className={`border px-2.5 py-1 font-mono text-[10px] uppercase ${
                      active
                        ? "border-signal-blue bg-signal-blue/20 text-white"
                        : "border-hairline bg-carbon text-neutral-400"
                    }`}
                  >
                    {cat.name}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="cbham-label block">Trials</label>
              <input
                type="number"
                min={1}
                max={10}
                value={trials}
                onChange={(e) => setTrials(Number(e.target.value))}
                className="mt-1.5 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
              />
            </div>
            <div>
              <label className="cbham-label block">Temp</label>
              <input
                type="number"
                step="0.1"
                min={0}
                max={2}
                value={temperature}
                onChange={(e) => setTemperature(Number(e.target.value))}
                className="mt-1.5 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
              />
            </div>
            <div>
              <label className="cbham-label block">Max Tokens</label>
              <input
                type="number"
                min={32}
                max={4096}
                value={maxTokens}
                onChange={(e) => setMaxTokens(Number(e.target.value))}
                className="mt-1.5 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 border border-hairline bg-carbon px-3 py-2 text-xs text-neutral-300">
            <input
              type="checkbox"
              checked={useSandboxFallback}
              onChange={(e) => setUseSandboxFallback(e.target.checked)}
            />
            Allow explicit SandboxTestAdapter when provider API keys are unset
          </label>

          {runningStatus ? (
            <p className="font-mono text-xs text-signal-blue">{runningStatus}</p>
          ) : null}

          <button
            type="submit"
            disabled={isRunning || selectedModels.length === 0}
            className="w-full border border-white bg-white py-3 font-mono text-xs font-semibold uppercase tracking-[0.16em] text-black hover:bg-neutral-200 disabled:opacity-50"
          >
            {isRunning ? "Running Experiment..." : "Create & Execute Experiment"}
          </button>
        </form>

        <div className="space-y-6 lg:col-span-7">
          <div className="cbham-panel p-6">
            <p className="cbham-label">Executed Experiments</p>
            <div className="mt-4 space-y-2 max-h-56 overflow-y-auto">
              {experiments.map((exp) => (
                <button
                  key={exp.id}
                  onClick={() => inspectExperiment(exp.id)}
                  className="flex w-full items-center justify-between border border-hairline bg-carbon px-4 py-3 text-left hover:border-neutral-500"
                >
                  <div>
                    <p className="text-xs font-medium text-white">{exp.title}</p>
                    <p className="font-mono text-[10px] text-neutral-500">{exp.id}</p>
                  </div>
                  <StatusBadge
                    status={exp.status === "completed" ? "supported" : "active"}
                    label={exp.status}
                  />
                </button>
              ))}
            </div>
          </div>

          {selectedDetail ? (
            <div className="cbham-panel p-6 space-y-5">
              <div>
                <p className="cbham-label">Experiment Results Telemetry</p>
                <h2 className="mt-1 text-base font-semibold uppercase">
                  {String(selectedDetail.title || "")}
                </h2>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                {((selectedDetail.metrics as Array<Record<string, unknown>>) || []).map(
                  (m, idx) => (
                    <div key={idx} className="border border-hairline bg-carbon p-4 font-mono text-xs">
                      <p className="text-signal-blue uppercase">
                        {String(m.model_name || "ALL")}
                      </p>
                      <p className="mt-2">
                        Reliability: {Number(m.factual_reliability || 0).toFixed(3)}
                      </p>
                      <p>
                        Hallucination: {Number(m.hallucination_rate || 0).toFixed(3)}
                      </p>
                      <p>
                        Bias Sens.: {Number(m.bias_sensitivity || 0).toFixed(3)}
                      </p>
                    </div>
                  )
                )}
              </div>

              <div>
                <p className="cbham-label mb-2">Verified Claims</p>
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {((selectedDetail.claims as Array<Record<string, unknown>>) || []).map(
                    (c, idx) => (
                      <div key={idx} className="border border-hairline bg-obsidian p-3 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[10px] uppercase text-neutral-400">
                            {String(c.claim_type)}
                          </span>
                          <StatusBadge
                            status={
                              (c.verdict as
                                | "supported"
                                | "contradicted"
                                | "insufficient_evidence"
                                | "unverifiable") || "neutral"
                            }
                          />
                        </div>
                        <p className="mt-2 text-white">{String(c.claim_text)}</p>
                        <p className="mt-1 text-[11px] text-neutral-400">
                          {String(c.explanation || "")}
                        </p>
                      </div>
                    )
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
      </AuthGate>
    </AppShell>
  );
}
