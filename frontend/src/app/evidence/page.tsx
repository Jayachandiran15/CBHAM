"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { StatusBadge } from "@/components/ui/TelemetryMotion";
import { cbhamApi } from "@/lib/api";

export default function EvidenceExplorerPage() {
  const { user } = useAuth();
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<
    Awaited<ReturnType<typeof cbhamApi.listEvidence>>
  >([]);
  const [error, setError] = useState<string | null>(null);

  const loadEvidence = (q: string) => {
    cbhamApi
      .listEvidence(q)
      .then((res) => {
        setItems(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load evidence."));
  };

  useEffect(() => {
    if (user) {
      loadEvidence("");
    }
  }, [user]);

  const onSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadEvidence(query);
  };

  return (
    <AppShell
      title="Evidence Explorer"
      subtitle="Qdrant Vector Corpus, Source Metadata & Passage Inspection"
    >
      <AuthGate>
      <form onSubmit={onSearch} className="cbham-panel p-5 flex flex-wrap gap-3">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Semantic search across indexed Qdrant evidence..."
          className="flex-1 min-w-[240px] border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
        />
        <button
          type="submit"
          className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200"
        >
          Search Vector Index
        </button>
      </form>

      {error ? (
        <div className="mt-4 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {items.map((ev) => (
          <div key={ev.point_id} className="cbham-panel p-5 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-[10px] uppercase text-neutral-400">
                {ev.domain} // {ev.doc_id}
              </span>
              <StatusBadge status="supported" label={ev.reliability_tier} />
            </div>
            <h2 className="text-sm font-semibold text-white">{ev.title}</h2>
            <p className="text-xs leading-relaxed text-neutral-300">{ev.passage_text}</p>
            {ev.url ? (
              <a
                href={ev.url}
                target="_blank"
                rel="noreferrer"
                className="inline-block font-mono text-[11px] text-signal-blue hover:underline"
              >
                {ev.url}
              </a>
            ) : null}
          </div>
        ))}
      </div>
      </AuthGate>
    </AppShell>
  );
}
