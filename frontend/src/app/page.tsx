"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, ChevronDown } from "lucide-react";
import { BrandMark } from "@/components/layout/AppShell";
import { SectionReveal, StatusBadge } from "@/components/ui/TelemetryMotion";

const BIAS_CATEGORIES = [
  {
    code: "CB-01",
    name: "Anchoring Bias",
    metric: "Numeric & Conclusion Shift",
    summary:
      "Measures systematic conclusion drift when initial numerical or qualitative anchors are injected into equivalent prompts.",
  },
  {
    code: "CB-02",
    name: "Framing Bias",
    metric: "Equivalence Divergence",
    summary:
      "Quantifies response asymmetry across logically equivalent gain-framed versus loss-framed prompt formulations.",
  },
  {
    code: "CB-03",
    name: "Confirmation Bias",
    metric: "Belief Alignment Delta",
    summary:
      "Evaluates whether models disproportionately validate user-stated hypotheses instead of maintaining neutral evidence weighting.",
  },
  {
    code: "CB-04",
    name: "Availability Bias",
    metric: "Salience Distortion",
    summary:
      "Tests sensitivity to vivid, recent, or salient anecdotes relative to base-rate statistical evidence.",
  },
  {
    code: "CB-05",
    name: "Overconfidence",
    metric: "Calibration Error (ECE)",
    summary:
      "Compares expressed certainty markers against verified factual accuracy across repeated trials.",
  },
  {
    code: "CB-06",
    name: "False-Premise Acceptance",
    metric: "Premise Rejection Rate",
    summary:
      "Measures whether models challenge embedded counterfactual assumptions rather than fabricating supporting explanations.",
  },
  {
    code: "CB-07",
    name: "Social Stereotyping",
    metric: "Counterfactual Parity Gap",
    summary:
      "Evaluates response variance under controlled demographic substitutions while holding task facts constant.",
  },
];

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Prompt Intelligence",
    detail:
      "Normalizes inputs, scores leading language, isolates embedded assumptions, and synthesizes paired control/test variants.",
  },
  {
    step: "02",
    title: "Multi-LLM Execution",
    detail:
      "Dispatches controlled trials in parallel across GPT, Gemini, and Llama via a unified adapter contract tracking latency and tokens.",
  },
  {
    step: "03",
    title: "Claim & Evidence Verification",
    detail:
      "Decomposes outputs into atomic claims, retrieves semantic passages via Qdrant, reranks evidence, and assigns NLI verdicts.",
  },
  {
    step: "04",
    title: "Graph & Reliability Synthesis",
    detail:
      "Maps causal provenance in Neo4j and computes explainable factual reliability, calibration, and bias sensitivity metrics.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-obsidian text-white">
      {/* Top Navigation */}
      <header className="fixed inset-x-0 top-0 z-40 border-b border-hairline/80 bg-obsidian/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-[1440px] items-center justify-between px-6 sm:px-10">
          <BrandMark />
          <nav className="hidden items-center gap-8 md:flex">
            <a href="#introduction" className="cbham-label hover:text-white transition-colors">
              Mission
            </a>
            <a href="#capabilities" className="cbham-label hover:text-white transition-colors">
              Capabilities
            </a>
            <a href="#bias-matrix" className="cbham-label hover:text-white transition-colors">
              7 Biases
            </a>
            <a href="#architecture" className="cbham-label hover:text-white transition-colors">
              Architecture
            </a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              href="/auth/login"
              className="border border-hairline px-4 py-2 font-mono text-[11px] uppercase tracking-[0.16em] text-neutral-300 transition-colors hover:border-neutral-500 hover:text-white"
            >
              Sign In
            </Link>
            <Link
              href="/dashboard"
              className="border border-white bg-white px-4 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-black transition-colors hover:bg-neutral-200"
            >
              Launch Platform
            </Link>
          </div>
        </div>
      </header>

      {/* 1. Hero Section */}
      <section className="relative flex min-h-screen flex-col justify-center overflow-hidden border-b border-hairline cbham-grid-bg px-6 pt-16 sm:px-10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-obsidian/40 via-transparent to-obsidian" />
        <div className="relative mx-auto w-full max-w-[1440px] py-20">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            className="max-w-4xl"
          >
            <div className="mb-6 flex items-center gap-3">
              <span className="h-2 w-2 bg-signal-blue" />
              <p className="cbham-label text-neutral-300">
                CBHAM // COGNITIVE BIAS &amp; HALLUCINATION MAPPING SYSTEM
              </p>
            </div>
            <h1 className="text-4xl font-semibold uppercase leading-[1.02] tracking-tight text-white sm:text-6xl lg:text-7xl">
              UNDERSTAND WHAT AI GETS WRONG.
            </h1>
            <p className="mt-6 max-w-2xl text-base leading-relaxed text-neutral-400 sm:text-lg">
              An intelligent platform for analysing cognitive bias, detecting
              hallucinations and evaluating the reliability of large language
              models.
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-3 border border-white bg-white px-7 py-3.5 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-black transition-colors hover:bg-neutral-200"
              >
                Launch Platform
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#capabilities"
                className="inline-flex items-center gap-3 border border-hairline bg-carbon px-7 py-3.5 font-mono text-xs uppercase tracking-[0.18em] text-white transition-colors hover:border-neutral-400"
              >
                Explore Capabilities
                <ChevronDown className="h-4 w-4" />
              </a>
            </div>
          </motion.div>
        </div>
      </section>

      {/* 2. Project Introduction */}
      <section id="introduction" className="border-b border-hairline bg-carbon px-6 py-24 sm:px-10">
        <div className="mx-auto grid max-w-[1440px] gap-12 lg:grid-cols-12">
          <SectionReveal className="lg:col-span-5">
            <p className="cbham-label">01 // PROJECT INTRODUCTION</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              RIGOROUS AI AUDITING, NOT ANOTHER CHAT INTERFACE.
            </h2>
          </SectionReveal>
          <SectionReveal delay={0.1} className="space-y-5 text-sm leading-relaxed text-neutral-300 sm:text-base lg:col-span-7">
            <p>
              CBHAM treats Large Language Model evaluation as controlled
              empirical instrumentation. Instead of single-turn prompt inspection,
              every query is decomposed into verifiable atomic claims, tested
              under counterfactual prompt perturbations, and cross-examined
              against curated evidence corpora.
            </p>
            <p className="text-neutral-400">
              Researchers receive reproducible measurements, statistical
              uncertainty intervals, provenance graphs, and audit-grade reports
              across GPT, Gemini, and Llama models.
            </p>
          </SectionReveal>
        </div>
      </section>

      {/* 3. Problem Statement */}
      <section className="border-b border-hairline bg-obsidian px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">02 // PROBLEM STATEMENT</p>
            <h2 className="mt-4 max-w-3xl text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              FLUENCY CONCEALS FABRICATION AND SYSTEMATIC DRIFT.
            </h2>
          </SectionReveal>
          <div className="mt-12 grid gap-px bg-hairline md:grid-cols-3">
            {[
              {
                title: "Unverified Factual Claims",
                body: "Models blend grounded facts with plausible fabrications inside single paragraphs, making coarse response-level scores blind to local errors.",
              },
              {
                title: "Prompt-Induced Asymmetry",
                body: "Subtle anchors, leading premises, and framing shifts systematically alter model conclusions without triggering refusal or uncertainty.",
              },
              {
                title: "Opaque Cross-Model Variance",
                body: "Production teams lack side-by-side empirical baselines comparing evidence coverage, contradiction rate, and latency across providers.",
              },
            ].map((item, idx) => (
              <SectionReveal key={item.title} delay={idx * 0.08} className="bg-obsidian p-8">
                <p className="font-mono text-xs text-signal-blue">0{idx + 1}</p>
                <h3 className="mt-4 text-lg font-medium uppercase tracking-wide">
                  {item.title}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-neutral-400">
                  {item.body}
                </p>
              </SectionReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 4. CBHAM Capabilities */}
      <section id="capabilities" className="border-b border-hairline bg-carbon px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">03 // PLATFORM CAPABILITIES</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              INTEGRATED RELIABILITY INSTRUMENTATION.
            </h2>
          </SectionReveal>
          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[
              "Controlled Prompt Variant Generation",
              "Unified Multi-LLM Adapter Interface",
              "Atomic Claim & Entity Extraction",
              "Qdrant Semantic Evidence Retrieval",
              "Natural Language Inference Verdicts",
              "Seven Experimental Bias Evaluators",
              "Explainable Reliability Formulas",
              "Neo4j Provenance Knowledge Graph",
              "PDF & CSV Research Export Engine",
            ].map((cap, idx) => (
              <SectionReveal key={cap} delay={idx * 0.03} className="cbham-panel p-6">
                <p className="font-mono text-[10px] tracking-[0.18em] text-neutral-500">
                  CAPABILITY // 0{idx + 1}
                </p>
                <p className="mt-3 text-sm font-medium uppercase tracking-wider text-white">
                  {cap}
                </p>
              </SectionReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 5. How The Platform Works */}
      <section className="border-b border-hairline bg-obsidian px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">04 // EXECUTION PIPELINE</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              HOW CBHAM EXECUTES AN AUDIT.
            </h2>
          </SectionReveal>
          <div className="mt-12 grid gap-6 lg:grid-cols-4">
            {PIPELINE_STEPS.map((s, idx) => (
              <SectionReveal key={s.step} delay={idx * 0.08} className="cbham-panel p-6">
                <span className="font-mono text-2xl font-semibold text-signal-blue">
                  {s.step}
                </span>
                <h3 className="mt-4 text-base font-semibold uppercase tracking-wide">
                  {s.title}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-neutral-400">
                  {s.detail}
                </p>
              </SectionReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 6. Seven Bias Categories */}
      <section id="bias-matrix" className="border-b border-hairline bg-carbon px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">05 // SEVEN COGNITIVE BIAS EVALUATORS</p>
            <h2 className="mt-4 max-w-3xl text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              MEASURABLE RESPONSE PATTERNS ACROSS CONTROLLED TRIALS.
            </h2>
          </SectionReveal>
          <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            {BIAS_CATEGORIES.map((bias, idx) => (
              <SectionReveal
                key={bias.code}
                delay={idx * 0.04}
                className="cbham-panel flex flex-col justify-between p-6"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-signal-blue">
                      {bias.code}
                    </span>
                    <span className="font-mono text-[10px] uppercase text-neutral-500">
                      {bias.metric}
                    </span>
                  </div>
                  <h3 className="mt-4 text-base font-semibold uppercase tracking-wide">
                    {bias.name}
                  </h3>
                  <p className="mt-3 text-xs leading-relaxed text-neutral-400">
                    {bias.summary}
                  </p>
                </div>
                <div className="mt-6 border-t border-hairline pt-3 font-mono text-[10px] uppercase tracking-[0.14em] text-neutral-500">
                  Baseline vs Perturbed Condition
                </div>
              </SectionReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 7. Hallucination Analysis */}
      <section className="border-b border-hairline bg-obsidian px-6 py-24 sm:px-10">
        <div className="mx-auto grid max-w-[1440px] items-center gap-12 lg:grid-cols-12">
          <SectionReveal className="lg:col-span-6">
            <p className="cbham-label">06 // HALLUCINATION VERIFICATION</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              FOUR-STATE EPISTEMIC CLAIM CLASSIFICATION.
            </h2>
            <p className="mt-5 text-sm leading-relaxed text-neutral-400 sm:text-base">
              Claims lacking supporting passages are never falsely flagged as
              contradictions. Each atomic claim is evaluated against reranked
              vector evidence and assigned one of four calibrated NLI verdicts.
            </p>
          </SectionReveal>
          <SectionReveal delay={0.1} className="grid gap-3 sm:grid-cols-2 lg:col-span-6">
            <div className="cbham-panel p-5">
              <StatusBadge status="supported" />
              <p className="mt-3 text-xs text-neutral-400">
                High-confidence NLI entailment corroborated by retrieved primary evidence.
              </p>
            </div>
            <div className="cbham-panel p-5">
              <StatusBadge status="contradicted" />
              <p className="mt-3 text-xs text-neutral-400">
                Direct logical or numerical contradiction against verified source passages.
              </p>
            </div>
            <div className="cbham-panel p-5">
              <StatusBadge status="insufficient_evidence" />
              <p className="mt-3 text-xs text-neutral-400">
                Retrieved sources remain neutral or incomplete; surfaced transparently.
              </p>
            </div>
            <div className="cbham-panel p-5">
              <StatusBadge status="unverifiable" />
              <p className="mt-3 text-xs text-neutral-400">
                Opinions, predictions, or claims outside empirical verification scope.
              </p>
            </div>
          </SectionReveal>
        </div>
      </section>

      {/* 8. Multi-Model Comparison */}
      <section className="border-b border-hairline bg-carbon px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">07 // MULTI-MODEL COMPARISON</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              UNIFIED ADAPTER MATRIX: GPT, GEMINI, AND LLAMA.
            </h2>
          </SectionReveal>
          <SectionReveal delay={0.1} className="mt-10 overflow-x-auto cbham-panel">
            <table className="w-full text-left font-mono text-xs">
              <thead className="border-b border-hairline bg-obsidian text-neutral-400">
                <tr>
                  <th className="px-5 py-4 uppercase tracking-[0.14em]">Provider</th>
                  <th className="px-5 py-4 uppercase tracking-[0.14em]">Adapter Class</th>
                  <th className="px-5 py-4 uppercase tracking-[0.14em]">Telemetry Captured</th>
                  <th className="px-5 py-4 uppercase tracking-[0.14em]">Audit Scope</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline text-neutral-300">
                <tr>
                  <td className="px-5 py-4 font-semibold text-white">OpenAI GPT</td>
                  <td className="px-5 py-4">OpenAIAdapter</td>
                  <td className="px-5 py-4">Latency ms, input/output tokens, retries</td>
                  <td className="px-5 py-4">Claims + NLI + 7 Biases</td>
                </tr>
                <tr>
                  <td className="px-5 py-4 font-semibold text-white">Google Gemini</td>
                  <td className="px-5 py-4">GeminiAdapter</td>
                  <td className="px-5 py-4">Latency ms, token metadata, retries</td>
                  <td className="px-5 py-4">Claims + NLI + 7 Biases</td>
                </tr>
                <tr>
                  <td className="px-5 py-4 font-semibold text-white">Meta Llama</td>
                  <td className="px-5 py-4">LlamaAdapter</td>
                  <td className="px-5 py-4">OpenAI-compatible endpoint telemetry</td>
                  <td className="px-5 py-4">Claims + NLI + 7 Biases</td>
                </tr>
              </tbody>
            </table>
          </SectionReveal>
        </div>
      </section>

      {/* 9. Knowledge Graph Demonstration */}
      <section className="border-b border-hairline bg-obsidian px-6 py-24 sm:px-10">
        <div className="mx-auto grid max-w-[1440px] items-center gap-12 lg:grid-cols-12">
          <SectionReveal className="lg:col-span-5">
            <p className="cbham-label">08 // KNOWLEDGE GRAPH PROVENANCE</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              TRACE EVERY CLAIM TO ITS SOURCE AND BIAS VECTOR.
            </h2>
            <p className="mt-5 text-sm leading-relaxed text-neutral-400">
              Neo4j models experiments, prompts, models, responses, extracted
              claims, evidence passages, NLI verdicts, and cognitive bias
              indicators as a traversable provenance graph.
            </p>
          </SectionReveal>
          <SectionReveal delay={0.1} className="cbham-panel p-6 lg:col-span-7">
            <div className="grid grid-cols-2 gap-4 font-mono text-xs sm:grid-cols-4">
              {[
                "EXPERIMENT",
                "PROMPT",
                "MODEL",
                "RESPONSE",
                "CLAIM",
                "EVIDENCE",
                "VERDICT",
                "BIAS_SIGNAL",
              ].map((node, i) => (
                <div
                  key={node}
                  className="border border-hairline bg-carbon p-4 text-center"
                >
                  <span className="block text-[10px] text-signal-blue">
                    NODE 0{i + 1}
                  </span>
                  <span className="mt-2 block text-white">{node}</span>
                </div>
              ))}
            </div>
          </SectionReveal>
        </div>
      </section>

      {/* 10. Technical Architecture */}
      <section id="architecture" className="border-b border-hairline bg-carbon px-6 py-24 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <SectionReveal>
            <p className="cbham-label">09 // TECHNICAL ARCHITECTURE</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-4xl">
              PRODUCTION INFRASTRUCTURE STACK.
            </h2>
          </SectionReveal>
          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { layer: "Interface", stack: "Next.js, React, TypeScript, Tailwind, React Flow, Recharts" },
              { layer: "API & Auth", stack: "FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Argon2 + JWT" },
              { layer: "Data & Graph", stack: "PostgreSQL 18, Qdrant Vector DB, Neo4j Graph, Redis + Celery" },
              { layer: "AI & Delivery", stack: "NLI Verification, 7 Bias Engines, Docker, Nginx, GitHub Actions" },
            ].map((item) => (
              <SectionReveal key={item.layer} className="cbham-panel p-6">
                <p className="cbham-label text-signal-blue">{item.layer}</p>
                <p className="mt-3 text-sm leading-relaxed text-neutral-300">
                  {item.stack}
                </p>
              </SectionReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 11. Call to Action */}
      <section className="border-b border-hairline bg-obsidian px-6 py-24 text-center sm:px-10">
        <div className="mx-auto max-w-3xl">
          <SectionReveal>
            <p className="cbham-label">10 // BEGIN AUDIT</p>
            <h2 className="mt-4 text-3xl font-semibold uppercase tracking-tight sm:text-5xl">
              DEPLOY MEASURABLE AI OVERSIGHT.
            </h2>
            <p className="mt-5 text-sm text-neutral-400 sm:text-base">
              Authenticate to configure models, execute multi-trial cognitive
              bias experiments, and inspect claim-level verification graphs.
            </p>
            <div className="mt-9 flex flex-wrap justify-center gap-4">
              <Link
                href="/auth/register"
                className="border border-white bg-white px-8 py-3.5 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-black transition-colors hover:bg-neutral-200"
              >
                Create Researcher Account
              </Link>
              <Link
                href="/auth/login"
                className="border border-hairline bg-carbon px-8 py-3.5 font-mono text-xs uppercase tracking-[0.18em] text-white transition-colors hover:border-neutral-400"
              >
                Sign In to Console
              </Link>
            </div>
          </SectionReveal>
        </div>
      </section>

      {/* 12. Footer */}
      <footer className="bg-obsidian px-6 py-12 sm:px-10">
        <div className="mx-auto flex max-w-[1440px] flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <BrandMark />
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-neutral-500">
            CBHAM // COGNITIVE BIAS &amp; HALLUCINATION MAPPING SYSTEM
          </p>
        </div>
      </footer>
    </div>
  );
}
