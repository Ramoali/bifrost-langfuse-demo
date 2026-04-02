# AI-Powered Tech Talent Platform

A fully self-hosted demo platform built on **Bifrost** (LLM gateway) + **Langfuse** (LLM observability) + **OpenRouter** (model provider).

The use case: an AI-powered HR / talent management system that infers skills from GitHub, screens candidates, ranks applicants, prepares interview guides, and assesses employee retention risk — all while routing every LLM call through Bifrost and tracing every decision in Langfuse.

---

## What This Demonstrates

| Component | What you see |
|---|---|
| **Bifrost gateway** | All 5 AI features route through a single LLM gateway — provider routing, semantic cache, request logs, virtual keys, OTel auto-tracing |
| **Langfuse observability** | Every AI decision is traced with prompt version, input/output, token count, USD cost, latency, and custom scores |
| **Prompt versioning** | Each feature has 2–3 prompt variants; switch versions live in the UI and compare in Langfuse Prompt Metrics |
| **Session grouping** | All traces for a candidate or review batch are grouped into a single Langfuse session |
| **Semantic cache** | Identical or near-identical screening requests are served from Redis — zero LLM cost |
| **Cost tracking** | Per-call USD cost appears in Langfuse; aggregated view in the Dashboard page |

---

## Platform Features

| Page | Feature |
|---|---|
| **Dashboard** | Session analytics — cost, tokens, latency breakdown by feature, Langfuse trace links |
| **GitHub Analysis** | Enter any GitHub username → Bifrost → GPT-4o-mini infers skills, experience level, domain |
| **Candidate Screening** | Score a candidate 0–100 against a job description; compare 3 prompt versions |
| **Job Matching** | Add 2–5 screened candidates → AI produces ranked shortlist with hiring panel summary |
| **Interview Prep** | Generates technical questions, behavioral questions, system design scenario, red flags |
| **Retention Risk** | Assess flight risk per employee; batch review entire team with colour-coded risk matrix |

---

## Prerequisites

| Requirement | Notes |
|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Engine + Compose v2 included |
| Python 3.9+ | Tested on 3.11 and 3.13 |
| [OpenRouter API key](https://openrouter.ai/keys) | Free tier available; used for GPT-4o-mini |

---

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/Ramoali/bifrost-langfuse-demo.git
cd bifrost-langfuse-demo
cp .env.example .env
```

Edit `.env` with your credentials:

```env
OPENROUTER_API_KEY=sk-or-v1-...

# From Langfuse UI → Settings → API Keys
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...

# base64("pk-lf-xxx:sk-lf-xxx") — used by Bifrost OTel plugin
# Generate: echo -n "pk-lf-xxx:sk-lf-xxx" | base64
LANGFUSE_AUTH=Basic <base64-value>
```

> **Important:** use `echo -n` (no trailing newline) when generating the base64 value — a trailing newline produces an invalid token and Langfuse will silently reject OTel traces.

### 2. Start infrastructure

```bash
docker compose up -d
```

Wait ~60 seconds for Langfuse to complete its first-boot database migration.

### 3. One-time setup

**a. Create your Langfuse account**
Open http://localhost:3001/auth/sign-up and register.

**b. Configure Bifrost** (http://localhost:8080):

Add an OpenRouter provider:
- Name: `openrouter`
- Base URL: `https://openrouter.ai/api/v1`
- API Key: your `OPENROUTER_API_KEY`

Enable the OTel plugin:
```json
{
  "enabled": true,
  "name": "otel",
  "config": {
    "service_name": "bifrost-demo",
    "collector_url": "http://langfuse-web:3000/api/public/otel",
    "trace_type": "genai_extension",
    "protocol": "http",
    "headers": {
      "Authorization": "env.LANGFUSE_AUTH"
    }
  }
}
```

> Note: `collector_url` uses the Docker service name `langfuse-web`, not `localhost`. This is how Bifrost (inside Docker) reaches Langfuse.

**c. Seed Langfuse prompts** (run once):
```bash
pip install -r requirements.txt
python prompts/setup.py
```

This creates 5 prompt families in Langfuse, each with 2–3 versioned variants.

### 4. Launch the app

```bash
streamlit run Home.py
```

Open http://localhost:8501

---

## Service URLs

| Service | URL | Purpose |
|---|---|---|
| Streamlit app | http://localhost:8501 | The platform UI |
| Bifrost | http://localhost:8080 | LLM gateway — provider config, logs, cache |
| Langfuse | http://localhost:3001 | Traces, prompts, sessions, cost |
| Adminer | http://localhost:8081 | Direct DB access (Bifrost + Langfuse tables) |

**Adminer credentials:**
- Bifrost DB: server `bifrost-db`, user `bifrost`, password `bifrost`, database `bifrost`
- Langfuse DB: server `langfuse-db`, user `langfuse`, password `langfuse`, database `langfuse`

---

## Project Structure

```
bifrost-langfuse-demo/
│
├── Home.py                          # Streamlit entry point + architecture docs
├── pages/
│   ├── 0_Dashboard.py               # Cost / token / latency analytics
│   ├── 1_GitHub_Analysis.py         # GitHub profile → skill inference
│   ├── 2_Candidate_Screening.py     # Candidate vs job scoring
│   ├── 3_Job_Matching.py            # Multi-candidate ranking
│   ├── 4_Interview_Prep.py          # Interview guide generation
│   └── 5_Retention_Risk.py          # Employee flight risk assessment
│
├── hr_platform/                     # Business logic package (no Streamlit imports)
│   ├── __init__.py
│   ├── ai.py                        # All LLM-powered functions
│   ├── clients.py                   # Bifrost, Langfuse, GitHub client factories
│   ├── config.py                    # Constants, sample data, prompt definitions
│   ├── github.py                    # GitHub REST API helpers
│   └── styles.py                    # Shared CSS injection
│
├── prompts/
│   └── setup.py                     # Seeds all Langfuse prompts (run once)
│
├── scripts/                         # Standalone CLI demos
│   ├── app.py                       # Original CLI demo
│   ├── db_demo.py                   # Interactive DB walkthrough
│   ├── demo_use_case.py             # End-to-end CLI demo
│   └── test_suite.py                # Manual test runner
│
├── data/
│   └── config.json                  # Bifrost bootstrap configuration
│
├── docker-compose.yml               # Full stack: Langfuse, Bifrost, Redis, Ollama
├── requirements.txt
├── .env.example                     # Environment variable template
├── CONTRIBUTING.md                  # Branching, commit, and code conventions
└── CLAUDE.md                        # Context file for AI coding assistants
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Streamlit App                        │
│  Home · Dashboard · GitHub · Screening · Matching ·     │
│  Interview · Retention                                   │
└──────────────────────┬──────────────────────────────────┘
                       │ hr_platform/ai.py
                       ▼
┌─────────────────────────────────────────────────────────┐
│                   Bifrost Gateway                        │
│  localhost:8080/openai (OpenAI-compatible API)           │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │  Semantic   │  │  Request     │  │  OTel Plugin  │  │
│  │  Cache      │  │  Logs (PG)   │  │  → Langfuse   │  │
│  │  (Redis)    │  │              │  │               │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
└──────────┬──────────────────────────────────────────────┘
           │ if cache miss
           ▼
┌─────────────────────────────────────────────────────────┐
│                OpenRouter → GPT-4o-mini                  │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                     Langfuse v2                          │
│  Receives:                                               │
│  1. OTel spans from Bifrost (automatic)                  │
│  2. Explicit traces from Langfuse SDK (detailed)         │
│                                                          │
│  Stores: traces · generations · scores · sessions        │
│  Shows:  cost · tokens · latency · prompt versions       │
└─────────────────────────────────────────────────────────┘
```

---

## Configuration Reference

### `.env` variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API key for model access |
| `LANGFUSE_PUBLIC_KEY` | Yes | Langfuse public key (starts with `pk-lf-`) |
| `LANGFUSE_SECRET_KEY` | Yes | Langfuse secret key (starts with `sk-lf-`) |
| `LANGFUSE_AUTH` | Yes | `Basic <base64(pk:sk)>` — for Bifrost OTel auth |
| `GITHUB_TOKEN` | No | GitHub PAT — raises rate limit 60 → 5000 req/hour |

### `hr_platform/config.py` constants

| Constant | Default | Description |
|---|---|---|
| `BIFROST_BASE_URL` | `http://localhost:8080/openai` | Bifrost OpenAI-compatible endpoint |
| `BIFROST_MODEL` | `openrouter/openai/gpt-4o-mini` | Full model path for Bifrost routing |
| `LANGFUSE_HOST` | `http://localhost:3001` | Langfuse server URL |
| `GITHUB_API_BASE` | `https://api.github.com` | GitHub REST API base |

### `data/config.json` (Bifrost bootstrap)

The bootstrap config tells Bifrost where its Postgres and Redis stores are, and which plugins to load on startup. Key sections:

- `config_store` → Bifrost PostgreSQL
- `vector_store` → Redis Stack (for semantic cache embeddings)
- `logs_store` → Bifrost PostgreSQL (request logs)
- `semantic_cache` plugin → Ollama (embedding model) + Redis
- `otel` plugin → Langfuse endpoint

---

## Langfuse Prompts

Five prompt families, each with 2–3 versions:

| Prompt name | Feature | Versions |
|---|---|---|
| `hr_github_analysis` | GitHub Analysis | production, staging |
| `hr_candidate_screening` | Candidate Screening | production, staging, development |
| `hr_job_matching` | Job Matching | production, staging |
| `hr_interview_questions` | Interview Prep | production, staging |
| `hr_retention_risk` | Retention Risk | production, staging |

Switch between versions in the page sidebar. Compare token usage and latency in Langfuse → Prompts → `<prompt-name>` → Metrics.

---

## Cost Tracking

Every Langfuse generation records:
- `model: "gpt-4o-mini"` (stripped of Bifrost provider prefix so Langfuse can look up pricing)
- `usage.input` / `usage.output` token counts
- `unit: "TOKENS"`

Langfuse auto-calculates USD cost at $0.15/1M input + $0.60/1M output tokens.
The **Dashboard** page aggregates this into a per-feature cost table.

---

## Troubleshooting

**Bifrost can't connect to Langfuse (OTel traces not appearing)**
The OTel `collector_url` must use the Docker service name: `http://langfuse-web:3000/api/public/otel`.
Using `localhost` from inside a Docker container points to the container itself, not the host.

**Invalid `LANGFUSE_AUTH` / 401 on OTel endpoint**
Regenerate the base64 value:
```bash
echo -n "pk-lf-xxx:sk-lf-xxx" | base64
```
Set it as `Basic <that-value>` in `.env`, then restart Bifrost: `docker compose restart bifrost`.

**`'Langfuse' object has no attribute 'trace'`**
The Langfuse v3/v4 SDK removed the `.trace()` API. Pin to v2:
```bash
pip install "langfuse>=2.0.0,<3.0.0"
```

**`failed to get config for provider: not found`**
The OpenRouter provider hasn't been added in the Bifrost UI. Go to http://localhost:8080 → Providers → Add.

**Cost showing as $0.00 in Langfuse**
Ensure the model name passed to `trace.generation()` is `"gpt-4o-mini"`, not `"openrouter/openai/gpt-4o-mini"`. The fix is in `hr_platform/ai.py: _call_bifrost()`.

**GitHub rate limit (60 requests/hour)**
Add `GITHUB_TOKEN=ghp_...` to `.env` to raise the limit to 5000/hour.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch strategy, commit message conventions, and PR checklist.

---

## Stack Versions

| Component | Version |
|---|---|
| Bifrost | `maximhq/bifrost:latest` |
| Langfuse | `langfuse/langfuse:2` (v2 — no ClickHouse or S3 required) |
| PostgreSQL | 16-alpine (×2: one for Bifrost, one for Langfuse) |
| Redis Stack | latest (semantic cache) |
| Ollama | latest (embedding model for semantic cache) |
| Langfuse Python SDK | `>=2.0.0,<3.0.0` |
| Python | 3.9+ |
