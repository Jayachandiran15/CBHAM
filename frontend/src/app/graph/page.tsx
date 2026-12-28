"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

import { AppShell } from "@/components/layout/AppShell";
import { AuthGate } from "@/components/auth/AuthGate";
import { useAuth } from "@/components/auth/AuthProvider";
import { StatusBadge } from "@/components/ui/TelemetryMotion";
import { cbhamApi } from "@/lib/api";
import type { ExperimentSummary } from "@/types/cbham";

const NODE_COLORS: Record<string, string> = {
  Experiment: "#FFFFFF",
  Prompt: "#3B82F6",
  Model: "#A3A3A3",
  Response: "#525252",
  Claim: "#E5E5E5",
  Evidence: "#22C55E",
  HallucinationVerdict: "#F59E0B",
  BiasIndicator: "#EF4444",
};

const ALL_NODE_TYPES = Object.keys(NODE_COLORS);

export default function KnowledgeGraphPage() {
  const { user } = useAuth();
  const [experiments, setExperiments] = useState<ExperimentSummary[]>([]);
  const [selectedExpId, setSelectedExpId] = useState<string>("");
  const [rawNodes, setRawNodes] = useState<
    Array<{ id: string; node_type: string; label: string; data: Record<string, unknown> }>
  >([]);
  const [rawEdges, setRawEdges] = useState<
    Array<{ id: string; source: string; target: string; relation: string }>
  >([]);
  const [graphSource, setGraphSource] = useState<string>("");
  const [neo4jConnected, setNeo4jConnected] = useState<boolean>(false);
  const [search, setSearch] = useState<string>("");
  const [activeTypes, setActiveTypes] = useState<string[]>(ALL_NODE_TYPES);
  const [selectedNode, setSelectedNode] = useState<{
    id: string;
    node_type: string;
    label: string;
    data: Record<string, unknown>;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    cbhamApi
      .listExperiments()
      .then((exps) => {
        setExperiments(exps);
        if (exps.length > 0) {
          setSelectedExpId(exps[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load experiments."));
  }, [user]);

  const loadGraph = useCallback(async (expId: string, queryText: string, types: string[]) => {
    if (!expId) return;
    setError(null);
    try {
      const res =
        queryText.trim() || types.length !== ALL_NODE_TYPES.length
          ? await cbhamApi.queryGraph({
              experiment_id: expId,
              search: queryText.trim() || undefined,
              node_types: types,
            })
          : await cbhamApi.getExperimentGraph(expId);

      setRawNodes(res.nodes);
      setRawEdges(res.edges);
      setGraphSource(res.source);
      setNeo4jConnected(res.neo4j_connected);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load graph.");
    }
  }, []);

  useEffect(() => {
    if (selectedExpId) {
      loadGraph(selectedExpId, search, activeTypes);
    }
  }, [selectedExpId, search, activeTypes, loadGraph]);

  const { flowNodes, flowEdges } = useMemo(() => {
    const laneOrder = ALL_NODE_TYPES;
    const laneCounts: Record<string, number> = {};

    const nodes: Node[] = rawNodes.map((n) => {
      const laneIdx = Math.max(0, laneOrder.indexOf(n.node_type));
      const row = laneCounts[n.node_type] || 0;
      laneCounts[n.node_type] = row + 1;
      const border = NODE_COLORS[n.node_type] || "#292929";

      return {
        id: n.id,
        position: { x: laneIdx * 240, y: row * 110 },
        data: { label: `${n.node_type.toUpperCase()}\n${n.label.slice(0, 48)}` },
        style: {
          background: "#111111",
          color: "#FFFFFF",
          border: `1px solid ${border}`,
          borderRadius: "2px",
          fontSize: "10px",
          fontFamily: "monospace",
          padding: "8px 10px",
          width: 200,
          whiteSpace: "pre-wrap",
        },
      };
    });

    const edges: Edge[] = rawEdges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.relation,
      style: { stroke: "#404040" },
      labelStyle: { fill: "#737373", fontSize: 9, fontFamily: "monospace" },
    }));

    return { flowNodes: nodes, flowEdges: edges };
  }, [rawNodes, rawEdges]);

  const toggleType = (t: string) => {
    setActiveTypes((prev) =>
      prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]
    );
  };

  return (
    <AppShell
      title="Knowledge Graph Explorer"
      subtitle="Neo4j Provenance & Claim-Evidence-Bias Topology"
    >
      <AuthGate>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-4 cbham-panel p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedExpId}
            onChange={(e) => setSelectedExpId(e.target.value)}
            className="border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white outline-none focus:border-signal-blue"
          >
            {experiments.length === 0 ? (
              <option value="">No experiments found</option>
            ) : (
              experiments.map((exp) => (
                <option key={exp.id} value={exp.id}>
                  {exp.title} ({exp.status})
                </option>
              ))
            )}
          </select>

          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search entities, claims, verdicts..."
            className="w-64 border border-hairline bg-obsidian px-3 py-2 font-mono text-xs text-white outline-none focus:border-signal-blue"
          />
        </div>

        <div className="flex items-center gap-3">
          <StatusBadge
            status={neo4jConnected ? "supported" : "active"}
            label={neo4jConnected ? "NEO4J BOLT CONNECTED" : `SOURCE: ${graphSource || "READY"}`}
          />
        </div>
      </div>

      <div className="mb-4 flex flex-wrap gap-2">
        {ALL_NODE_TYPES.map((t) => {
          const active = activeTypes.includes(t);
          return (
            <button
              key={t}
              onClick={() => toggleType(t)}
              className={`border px-2.5 py-1 font-mono text-[10px] uppercase tracking-[0.12em] transition-colors ${
                active
                  ? "border-signal-blue bg-signal-blue/15 text-white"
                  : "border-hairline bg-carbon text-neutral-500"
              }`}
            >
              {t}
            </button>
          );
        })}
      </div>

      {error ? (
        <div className="mb-4 border border-signal-red/40 bg-signal-red/10 px-4 py-3 font-mono text-xs text-signal-red">
          {error}
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="cbham-panel h-[560px] lg:col-span-8">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            fitView
            onNodeClick={(_, node) => {
              const found = rawNodes.find((r) => r.id === node.id) || null;
              setSelectedNode(found);
            }}
          >
            <Background color="#1f1f1f" gap={24} />
            <Controls />
            <MiniMap
              nodeColor={() => "#3B82F6"}
              maskColor="rgba(5, 5, 5, 0.8)"
              style={{ background: "#0B0B0B", border: "1px solid #292929" }}
            />
          </ReactFlow>
        </div>

        <div className="cbham-panel p-5 lg:col-span-4 overflow-y-auto max-h-[560px]">
          <p className="cbham-label">Node Telemetry Inspector</p>
          {selectedNode ? (
            <div className="mt-4 space-y-4">
              <div>
                <p className="font-mono text-[10px] text-signal-blue uppercase">
                  {selectedNode.node_type}
                </p>
                <p className="mt-1 text-sm font-medium text-white">
                  {selectedNode.label}
                </p>
              </div>
              <pre className="overflow-x-auto border border-hairline bg-obsidian p-3 font-mono text-[11px] text-neutral-300">
                {JSON.stringify(selectedNode.data, null, 2)}
              </pre>
            </div>
          ) : (
            <p className="mt-4 text-xs text-neutral-400">
              Select any node in the provenance graph to inspect claims,
              verification verdicts, bias indicators, and evidence metadata.
            </p>
          )}
        </div>
      </div>
      </AuthGate>
    </AppShell>
  );
}
