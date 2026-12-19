"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/ui/TelemetryMotion";
import { useAuth } from "@/components/auth/AuthProvider";
import { authApi, cbhamApi } from "@/lib/api";
import type { LLMModelInfo } from "@/types/cbham";

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [models, setModels] = useState<LLMModelInfo[]>([]);
  const [testResults, setTestResults] = useState<Record<string, string>>({});
  const [defaultTrials, setDefaultTrials] = useState(3);
  const [defaultTemp, setDefaultTemp] = useState(0.2);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setDefaultTrials(Number(user.preferences?.default_trials ?? 3));
      setDefaultTemp(Number(user.preferences?.default_temperature ?? 0.2));
    }
    cbhamApi.listModels().then(setModels).catch(() => {});
  }, [user]);

  const handleTest = async (provider: string, modelName: string) => {
    setTestResults((prev) => ({ ...prev, [provider]: "Testing..." }));
    try {
      const res = await cbhamApi.testModelConnection(provider, modelName);
      setTestResults((prev) => ({
        ...prev,
        [provider]: `${res.reachable ? "REACHABLE" : "UNREACHABLE"}: ${res.detail}`,
      }));
    } catch (err) {
      setTestResults((prev) => ({
        ...prev,
        [provider]: err instanceof Error ? err.message : "Test failed.",
      }));
    }
  };

  const saveDefaults = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    await authApi.updateMe({
      preferences: {
        default_trials: defaultTrials,
        default_temperature: defaultTemp,
      },
    });
    await refreshUser();
    setSavedMsg("Experiment defaults saved to your account profile.");
  };

  return (
    <AppShell
      title="Platform Settings"
      subtitle="Provider Configuration Status & Experiment Defaults"
    >
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="cbham-panel p-6 lg:col-span-7 space-y-4">
          <p className="cbham-label">LLM Provider Adapters (Backend-Managed Secrets)</p>
          <p className="text-xs text-neutral-400">
            API credentials are read strictly from backend environment variables
            and are never transmitted to the browser.
          </p>
          <div className="space-y-3">
            {models.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-3 border border-hairline bg-carbon p-4"
              >
                <div>
                  <p className="text-sm font-medium text-white">{m.display_name}</p>
                  <p className="font-mono text-[10px] text-neutral-500">
                    {m.provider.toUpperCase()} // {m.model_name}
                  </p>
                  {testResults[m.provider] ? (
                    <p className="mt-1.5 font-mono text-[11px] text-signal-blue">
                      {testResults[m.provider]}
                    </p>
                  ) : null}
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge
                    status={m.configured ? "supported" : "insufficient_evidence"}
                    label={m.configured ? "CONFIGURED" : "KEY UNSET"}
                  />
                  <button
                    onClick={() => handleTest(m.provider, m.model_name)}
                    className="border border-hairline bg-obsidian px-3 py-1.5 font-mono text-[10px] uppercase text-white hover:border-white"
                  >
                    Test Connection
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={saveDefaults} className="cbham-panel p-6 lg:col-span-5 space-y-5">
          <p className="cbham-label">Experiment Defaults</p>
          <div>
            <label className="cbham-label block">Default Trials</label>
            <input
              type="number"
              min={1}
              max={20}
              value={defaultTrials}
              onChange={(e) => setDefaultTrials(Number(e.target.value))}
              className="mt-2 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
            />
          </div>
          <div>
            <label className="cbham-label block">Default Temperature</label>
            <input
              type="number"
              step="0.1"
              min={0}
              max={2}
              value={defaultTemp}
              onChange={(e) => setDefaultTemp(Number(e.target.value))}
              className="mt-2 w-full border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white"
            />
          </div>
          {savedMsg ? (
            <p className="font-mono text-xs text-signal-green">{savedMsg}</p>
          ) : null}
          <button
            type="submit"
            disabled={!user}
            className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
          >
            Save Defaults
          </button>
        </form>
      </div>
    </AppShell>
  );
}
