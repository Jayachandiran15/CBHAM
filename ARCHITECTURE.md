# CBHAM – System Architecture & Implementation Plan

## 1. System Overview
**CBHAM (Cognitive Bias & Hallucination Mapping System)** is an end-to-end AI reliability auditing platform that evaluates Large Language Models (GPT, Gemini, Llama) across factual hallucination detection and seven measurable cognitive bias patterns.

```
+-------------------------------------------------------------------------+
|                        FRONTEND (Next.js / React / TS)                  |
|  Landing | Auth | Dashboard | Lab | Compare | Hallucinations | 7 Biases |
|  Knowledge Graph (React Flow) | Evidence | Reports (PDF/CSV) | Settings |
+-----------------------------------+-------------------------------------+
                                    | REST (/api/v1) + WebSocket (/ws)
+-----------------------------------v-------------------------------------+
|                        BACKEND (FastAPI / Python 3.13)                  |
|  Auth/RBAC | Experiment Mgr | Prompt Engine | Multi-LLM Orchestrator    |
|  Claim Extractor | Hallucination NLI | 7 Bias Evaluators | Reliability  |
|  Knowledge Graph Sync | Analytics & Report Generator (PDF/CSV)          |
+-------+-------------------+--------------------+----------------+-------+
        |                   |                    |                |
+-------v-------+   +-------v-------+    +-------v------+  +------v-------+
|  PostgreSQL   |   |    Qdrant     |    |    Neo4j     |  | Redis/Celery |
| (18 Tables +  |   | (Embeddings & |    | (Knowledge   |  | (Async Tasks |
|  JSONB/UUID)  |   |  Semantic RAG)|    |  Graph)      |  |  & Pub/Sub)  |
+---------------+   +---------------+    +--------------+  +--------------+
```

## 2. Directory Layout
```
chbm/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── api/v1/              # Versioned REST & WebSocket routers
│   │   ├── core/                # Config, security, logging, rate limiting
│   │   ├── db/                  # SQLAlchemy engine, session, base
│   │   ├── models/              # 18 relational ORM models (UUID + JSONB)
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   ├── llm/                 # Common BaseLLMAdapter + GPT, Gemini, Llama
│   │   ├── engines/
│   │   │   ├── prompt/          # Normalization, leading detection, variants
│   │   │   ├── claims/          # Atomic claim extraction & classification
│   │   │   ├── hallucination/   # Qdrant retrieval, rerank, NLI verification
│   │   │   ├── bias/            # 7 independent bias evaluators
│   │   │   └── reliability/     # Explainable scoring & CI estimation
│   │   ├── graph/               # Neo4j driver, Cypher schema, graph sync
│   │   ├── reports/             # PDF & CSV report builders
│   │   ├── workers/             # Celery app & async experiment tasks
│   │   └── main.py              # FastAPI application entrypoint
│   ├── tests/                   # Pytest unit, API, DB, security, E2E tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router pages (A–K)
│   │   ├── components/          # UI primitives, charts, graph, layout
│   │   ├── lib/                 # API client, WebSocket hook, auth store
│   │   └── types/               # Shared TypeScript interfaces
│   ├── package.json
│   └── Dockerfile
├── infra/
│   ├── nginx/                   # Reverse proxy & TLS config
│   └── aws/                     # ECS task defs & deployment templates
├── .github/workflows/           # CI/CD pipeline
├── docker-compose.yml           # Full local stack (Postgres, Qdrant, Neo4j, Redis, API, Worker, Web)
├── .env.example
├── ARCHITECTURE.md
├── DEVELOPMENT_TRACKER.md
└── README.md
```

## 3. Core Database Schema (18 Tables)
1. `roles` — RBAC roles (`admin`, `researcher`, `viewer`)
2. `users` — Account credentials, Argon2 hashes, role FK, profile prefs
3. `experiments` — Experiment metadata, status, parameters (JSONB), owner FK
4. `models` — Registered LLM providers & model identifiers (no secrets stored in plain text)
5. `experiment_models` — M2M join linking experiments to evaluated models
6. `prompts` — Normalized base prompts & classification metadata
7. `prompt_variants` — Controlled prompt variations for bias conditions
8. `responses` — Raw model outputs, latency_ms, token counts, cost, status
9. `claims` — Extracted atomic claims, claim_type, entities/dates/numbers (JSONB)
10. `evidence_sources` — Curated & external source documents, URLs, trust metadata
11. `evidence` — Retrieved passages, vector scores, chunk metadata
12. `hallucination_results` — NLI scores, verdicts (`supported`, `contradicted`, `insufficient_evidence`, `unverifiable`), explanations
13. `bias_results` — Category-specific baseline vs test measurements, effect size, uncertainty, trial details
14. `experiment_metrics` — Factual reliability, hallucination rate, evidence coverage, bias sensitivity, calibration
15. `human_annotations` — Researcher validation overrides & notes
16. `evaluation_runs` — Individual execution runs/trials & timing
17. `reports` — Generated report metadata & artifact paths
18. `audit_logs` — Security & action audit trail

## 4. Sequential Implementation Checklist
- **Phase 1**: Initialize `backend/` (venv + FastAPI health check) and `frontend/` (Next.js + Tailwind), `.env.example`, `.gitignore`, `docker-compose.yml`; verify both start.
- **Phase 2**: Configure PostgreSQL, SQLAlchemy 2.0, all 18 models, Alembic initial migration, verify DB connection & tables.
- **Phase 3**: Auth module (Argon2 hashing, JWT access + refresh tokens, RBAC, password reset flow, user profile, rate limiting, audit logging) + tests.
- **Phase 4**: Frontend SpaceX-inspired design system (`#050505` aesthetic), navigation, landing page (12 sections), auth pages, dashboard shell, responsiveness check.
- **Phase 5**: Multi-LLM adapter architecture (`BaseLLMAdapter`, `OpenAIAdapter`, `GeminiAdapter`, `LlamaAdapter`, explicit `TestSandboxAdapter`), `/models` & `/llm/*` APIs + tests.
- **Phase 6**: Prompt Intelligence Engine + Claim Extraction module (atomic claims, types, entities, dates, numbers, opinions/predictions) + tests.
- **Phase 7**: Hallucination Detection Engine (Qdrant embeddings, curated corpus + retrieval, reranking, NLI verification, 4 verdicts) + benchmark tests.
- **Phase 8**: Seven Cognitive Bias Evaluators (Anchoring, Framing, Confirmation, Availability, Overconfidence, False-Premise Acceptance, Social Stereotyping) with repeated trials & statistics + tests.
- **Phase 9**: Explainable Reliability Metrics module with documented formulas, confidence intervals, limitations + tests.
- **Phase 10**: Neo4j Knowledge Graph module + `/graph/*` endpoints + interactive React Flow explorer.
- **Phase 11**: Full-stack integration across all pages (Dashboard, Lab, Compare, Hallucinations, 7 Bias pages, Graph, Evidence, Reports, Settings) + WebSocket live progress.
- **Phase 12**: Analytics & Reporting (aggregations, PDF + CSV exports) + tests.
- **Phase 13**: Comprehensive test suite (unit, integration, API, DB, security, frontend build/tests, E2E).
- **Phase 14**: Production Dockerfiles, Nginx, GitHub Actions CI/CD, AWS deployment configs.
- **Phase 15**: Full end-to-end verification, `README.md`, OpenAPI docs review, final audit.
