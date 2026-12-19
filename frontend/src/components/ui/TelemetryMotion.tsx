"use client";

import React from "react";
import { motion } from "framer-motion";

export function SectionReveal({
  children,
  className = "",
  delay = 0,
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function StatusBadge({
  status,
  label,
}: {
  status: "supported" | "contradicted" | "insufficient_evidence" | "unverifiable" | "active" | "neutral";
  label?: string;
}) {
  const styles: Record<string, string> = {
    supported: "border-signal-green/40 bg-signal-green/10 text-signal-green",
    contradicted: "border-signal-red/40 bg-signal-red/10 text-signal-red",
    insufficient_evidence: "border-signal-amber/40 bg-signal-amber/10 text-signal-amber",
    unverifiable: "border-neutral-600 bg-neutral-900 text-neutral-300",
    active: "border-signal-blue/50 bg-signal-blue/10 text-signal-blue",
    neutral: "border-hairline bg-carbon text-neutral-300",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2 py-0.5 font-mono text-[10px] uppercase tracking-[0.14em] ${
        styles[status] || styles.neutral
      }`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label || status.replaceAll("_", " ")}
    </span>
  );
}

export function TelemetryPanel({
  label,
  value,
  sublabel,
  accent,
}: {
  label: string;
  value: string | number;
  sublabel?: string;
  accent?: "green" | "red" | "amber" | "blue";
}) {
  const accentMap: Record<string, string> = {
    green: "text-signal-green",
    red: "text-signal-red",
    amber: "text-signal-amber",
    blue: "text-signal-blue",
  };
  return (
    <div className="cbham-panel p-5 transition-colors hover:border-neutral-600">
      <p className="cbham-label">{label}</p>
      <p
        className={`mt-3 font-mono text-2xl font-semibold tracking-tight sm:text-3xl ${
          accent ? accentMap[accent] : "text-white"
        }`}
      >
        {value}
      </p>
      {sublabel ? (
        <p className="mt-2 font-mono text-[11px] text-neutral-400">{sublabel}</p>
      ) : null}
    </div>
  );
}
