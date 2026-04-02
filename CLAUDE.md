# CLAUDE.md — Project Context for AI Assistance

This file gives AI assistants (Claude Code, Copilot, etc.) the context they need to work effectively in this codebase.

---

## What This Project Is

A **Streamlit demo platform** that showcases Bifrost (LLM gateway) + Langfuse (LLM observability) via a realistic HR / talent management use case. Five AI-powered modules: GitHub skill inference, candidate screening, job matching, interview prep, and employee retention risk.

---

## Architecture in One Line

```
Streamlit page → hr_platform/ai.py → Bifrost (localhost:8080) → OpenRouter → GPT-4o-mini
                                    ↓
                              Langfuse SDK (localhost:3001) ← OTel plugin (auto)
```

---

## Key Files

| File | Role |
|---|---|
| `hr_platform/ai.py` | **All LLM calls live here.** One public function per feature. Uses `_call_bifrost()` helper. |
| `hr_platform/config.py` | All constants, sample data (`SAMPLE_JOBS`, `SAMPLE_CANDIDATES`, `SAMPLE_EMPLOYEES`), and `PROMPT_DEFINITIONS`. |
| `hr_platform/clients.py` | Singleton factories: `get_bifrost()`, `get_langfuse()`, `get_github_session()`, `check_services()`. |
| `hr_platform/styles.py` | `inject_css()` — call at the top of every page for consistent styling. |
| `hr_platform/github.py` | GitHub REST API helpers for profile/repo/activity fetching. |
| `prompts/setup.py` | Seeds all 5 prompt families in Langfuse. Run once after first `docker compose up`. |
| `data/config.json` | Bifrost bootstrap: Postgres/Redis stores, semantic cache plugin, OTel plugin. |

---

## Critical Rules (Do Not Violate)

1. **`hr_platform/` must not import `streamlit`** — it must be usable outside Streamlit.
2. **Model name for Langfuse ≠ model name for Bifrost** — strip the provider prefix:
   - Bifrost call: `"openrouter/openai/gpt-4o-mini"`
   - Langfuse generation model: `"gpt-4o-mini"` (so cost lookup works)
3. **Langfuse SDK version is pinned to v2.x** (`langfuse>=2.0.0,<3.0.0`). The v3/v4 SDK broke the `.trace()` / `.generation()` API. Do not upgrade.
4. **Never commit `.env`** — it contains live API keys.
5. **All AI calls go through `hr_platform/ai.py`** — pages call the public functions, never `client.chat.completions.create()` directly.

---

## Service URLs (local)

| Service | URL | Credentials |
|---|---|---|
| Streamlit app | http://localhost:8501 | — |
| Bifrost gateway | http://localhost:8080 | — |
| Langfuse UI | http://localhost:3001 | email + password (set on first signup) |
| Adminer (DB UI) | http://localhost:8081 | server=`bifrost-db`, user=`bifrost`, pass=`bifrost` |
| Bifrost DB | postgres://bifrost:bifrost@localhost:5433/bifrost | — |
| Langfuse DB | postgres://langfuse:langfuse@localhost:5432/langfuse | — |

---

## Bifrost Model Format

```
openrouter/openai/gpt-4o-mini
│          │      └─ actual model name (OpenRouter catalog)
│          └─ sub-provider
└─ Bifrost provider name (must match the name set in Bifrost UI)
```

---

## Langfuse Trace Pattern

Every AI function in `ai.py` follows this pattern:

```python
trace = langfuse.trace(name="...", session_id=..., input=..., metadata=..., tags=[...])
answer, latency_ms, usage = _call_bifrost(client, messages, trace, prompt_obj)
result = _parse_json_response(answer)
trace.score(name="...", value=...)
trace.update(output={...})
langfuse.flush()
```

---

## Adding a New AI Feature

1. Add a public function to `hr_platform/ai.py` following the pattern above.
2. Add fallback prompt string `_FALLBACK_<NAME>`.
3. Add prompt definition to `PROMPT_DEFINITIONS` in `hr_platform/config.py`.
4. Run `python prompts/setup.py` to seed the prompt in Langfuse.
5. Create `pages/<N>_<Name>.py`, import the new function, call `inject_css()`.

---

## Known Constraints

- GitHub API: 60 requests/hour unauthenticated; set `GITHUB_TOKEN` in `.env` for 5000/hour.
- Semantic cache (Bifrost): requires Ollama + Redis Stack. Already configured in `docker-compose.yml`.
- Langfuse v2 only (no ClickHouse, no S3, no Worker service needed).
- Windows compatibility: all file paths use forward slashes in code; use `encoding='utf-8'` when reading files.
