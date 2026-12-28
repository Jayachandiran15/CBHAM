# CBHAM — Cognitive Bias & Hallucination Mapping System

**CBHAM** is an integrated AI reliability auditing and research platform built to analyse measurable cognitive bias patterns, verify atomic factual claims against vector-indexed evidence, compare GPT, Gemini, and Llama models side-by-side, and map claim-to-evidence provenance in a knowledge graph.

---

## Core Capabilities

1. **Multi-LLM Orchestration (`backend/app/llm/`)**: Unified `BaseLLMAdapter` interface supporting OpenAI GPT, Google Gemini, Meta Llama (via OpenAI-compatible inference endpoints), and an explicitly flagged `SandboxTestAdapter` for uncredentialed test runs.
2. **Prompt Intelligence Engine (`backend/app/engines/prompt/`)**: Normalizes prompts, scores leading phrasing, extracts presuppositions, classifies intent, flags prompt injection markers, and generates paired baseline/test prompt variants.
3. **Atomic Claim Extraction (`backend/app/engines/claims/`)**: Decomposes responses into atomic propositions and extracts entities, dates, numerical values, and opinion/prediction flags.
4. **Hallucination Detection & Qdrant RAG (`backend/app/engines/hallucination/`)**: Generates 384-d normalized embeddings, retrieves evidence from Qdrant, reranks passages, and classifies claims across four states: `supported`, `contradicted`, `insufficient_evidence`, and `unverifiable`. Claims lacking evidence are never falsely marked contradicted.
5. **Seven Independent Cognitive Bias Evaluators (`backend/app/engines/bias/`)**:
   - Anchoring Bias
   - Framing Bias
   - Confirmation Bias
   - Availability Bias
   - Overconfidence
   - False-Premise Acceptance
   - Social Stereotyping
6. **Explainable Reliability Metrics (`backend/app/engines/reliability/`)**: Computes `factual_reliability`, `hallucination_rate`, `evidence_coverage`, `bias_sensitivity`, and `confidence_calibration` (`1 - ECE`) with Wilson 95% confidence intervals and documented limitations.
7. **Knowledge Graph Explorer (`backend/app/graph/` + `/graph`)**: Syncs Experiments, Prompts, Models, Responses, Claims, Evidence, Verdicts, and Bias Indicators to Neo4j (with relational projection fallback when Neo4j is offline) and visualizes them interactively with React Flow.
8. **Analytics & Research Exports (`backend/app/reports/`)**: Dashboard telemetry, cross-model comparisons, and downloadable PDF (ReportLab) & CSV reports.

---

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` and fill in database credentials and any LLM provider API keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `LLAMA_API_KEY`):
```powershell
Copy-Item .env.example .env
```

### 2. PostgreSQL / Supabase Bootstrap & Migrations
**Option A — Local PostgreSQL**: Run the SQL bootstrap script as a PostgreSQL superuser, then run Alembic migrations:
```powershell
psql -U postgres -f backend/scripts/bootstrap_postgres.sql
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

**Option B — Supabase (Hosted PostgreSQL)**: Set `SUPABASE_DB_URL` (from *Supabase Project Settings → Database → Connection String*, URI format) in `.env` — CBHAM automatically normalizes `postgres://` and enforces `sslmode=require` — then apply migrations:
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### 3. Start Backend API
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```
OpenAPI docs: `http://localhost:8000/api/v1/docs`

### 4. Start Frontend Web App
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
App URL: `http://localhost:3000`

---

## Docker Compose & Production Deployment

### Full Local Stack
```bash
docker compose up --build -d
```

### Production Stack (Nginx TLS + Gunicorn/Uvicorn + Celery + Postgres + Redis + Qdrant + Neo4j)
Place TLS certificates in `infra/nginx/certs/fullchain.pem` and `privkey.pem`, configure `.env`, and run:
```bash
docker compose -f docker-compose.prod.yml up --build -d
```
AWS ECS Fargate task template is provided at `infra/aws/ecs-task-definition.json`.

---

## API Endpoints (`/api/v1`)

- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me`, `PATCH /auth/me`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/change-password`
- **Models & LLM**: `GET /models`, `POST /models/test-connection`, `POST /llm/generate`, `POST /llm/compare`
- **Prompts & Claims**: `POST /prompts/analyze`, `POST /prompts/variants`, `POST /claims/extract`
- **Hallucinations & Evidence**: `POST /hallucinations/analyze`, `POST /hallucinations/verify-claim`, `GET /evidence`
- **Bias Evaluation**: `GET /bias/categories`, `POST /bias/analyze`, `POST /bias/run-experiment`, `GET /bias/comparison`
- **Experiments**: `POST /experiments`, `GET /experiments`, `GET /experiments/{id}`, `POST /experiments/{id}/run`, `GET /experiments/{id}/status`, `WS /ws/experiments/{id}`
- **Knowledge Graph**: `GET /graph/experiment/{id}`, `GET /graph/claim/{id}`, `POST /graph/query`
- **Analytics & Reports**: `GET /analytics/overview`, `GET /analytics/model-comparison`, `GET /analytics/bias-distribution`, `GET /analytics/hallucination-trends`, `GET /reports`, `POST /reports/generate`, `GET /reports/{id}`, `GET /reports/{id}/download`

---

## Verification Tests

Run the full backend test suite:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/ -v
```
Run the frontend production build & typecheck:
```powershell
cd frontend
npm.cmd run build
```
