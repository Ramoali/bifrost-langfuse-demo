"""
Home.py — AI-Powered Tech Talent Platform
Main landing page. Run with: streamlit run Home.py
"""
import streamlit as st
from hr_platform.clients import check_services
from hr_platform.config import BIFROST_MODEL, LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(
    page_title="TalentAI Platform",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🧠 TalentAI")
    st.caption(f"Model: `{BIFROST_MODEL.split('/')[-1]}`")
    st.markdown("---")
    st.markdown("**Quick Links**")
    st.markdown(f"[🌐 Bifrost UI](http://localhost:8080)")
    st.markdown(f"[🔭 Langfuse Traces]({LANGFUSE_HOST}/traces)")
    st.markdown(f"[📋 Langfuse Prompts]({LANGFUSE_HOST}/prompts)")
    st.markdown(f"[🗄️ Adminer DB](http://localhost:8081)")
    st.markdown("---")
    st.caption("Every AI call routes through **Bifrost**.")
    st.caption("Every trace lands in **Langfuse**.")

# ── Service health ─────────────────────────────────────────────────────────────
status = check_services()
col_b, col_l, col_spacer = st.columns([1, 1, 4])
with col_b:
    if status["bifrost"]:
        st.success("✅ Bifrost: Online")
    else:
        st.error("❌ Bifrost: Offline — run `docker compose up -d`")
with col_l:
    if status["langfuse"]:
        st.success("✅ Langfuse: Online")
    else:
        st.error("❌ Langfuse: Offline — run `docker compose up -d`")

st.divider()

# ── Hero ───────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='
    background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%);
    border-radius: 16px;
    padding: 40px 48px;
    margin-bottom: 24px;
    border: 1px solid #334155;
'>
    <h1 style='color:#f8fafc;margin:0;font-size:2.4rem;font-weight:800;'>
        🧠 AI-Powered Tech Talent Platform
    </h1>
    <p style='color:#94a3b8;margin:12px 0 0;font-size:1.1rem;max-width:700px;'>
        Transform talent management. Find the right talent every time — from your existing
        workforce or a global network vetted by inferring skills directly from GitHub source code.
    </p>
    <p style='color:#60a5fa;margin:16px 0 0;font-size:0.9rem;'>
        Powered by <strong>Bifrost</strong> (AI gateway) &nbsp;·&nbsp;
        <strong>Langfuse</strong> (LLM observability) &nbsp;·&nbsp;
        <strong>OpenRouter / GPT-4o-mini</strong>
    </p>
</div>
""", unsafe_allow_html=True)

# ── Three-column overview ──────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.markdown("### 🌐 Bifrost — AI Gateway")
        st.markdown(
            "Every AI call routes through Bifrost:\n\n"
            "- **Provider routing** — OpenRouter → GPT-4o-mini\n"
            "- **Semantic cache** — similar requests served from Redis (zero cost)\n"
            "- **Request logs** — cost, latency, tokens, input/output stored\n"
            "- **Virtual keys** — scope access per team\n"
            "- **Rate limits** — cap token spend per team per day\n"
            "- **OTel plugin** — auto-forward traces to Langfuse\n\n"
            f"[Open Bifrost →](http://localhost:8080)"
        )

with col2:
    with st.container(border=True):
        st.markdown("### 🔭 Langfuse — Observability")
        st.markdown(
            "Every AI decision is traced and versioned:\n\n"
            "- **5 prompt families** with versioned variants (v1/v2/v3)\n"
            "- **Scores** per trace: match_score, risk_score, confidence\n"
            "- **Sessions** group all traces per candidate or review batch\n"
            "- **Prompt metrics** — compare token usage & latency across versions\n"
            "- **Cost tracking** — per-call USD cost (now fixed!)\n\n"
            f"[Open Langfuse →]({LANGFUSE_HOST}/traces)"
        )

with col3:
    with st.container(border=True):
        st.markdown("### 🚀 Platform Features")
        st.markdown(
            "Six AI-powered modules:\n\n"
            "0. **Dashboard** — cost, tokens, latency analytics\n"
            "1. **GitHub Analysis** — infer skills from real GitHub repos\n"
            "2. **Candidate Screening** — score fit against job descriptions\n"
            "3. **Job Matching** — rank and shortlist candidates\n"
            "4. **Interview Prep** — generate tailored question guides\n"
            "5. **Retention Risk** — identify flight risk before it's too late\n\n"
            "_Navigate using the sidebar._"
        )

st.divider()

# ── Getting started ────────────────────────────────────────────────────────────
with st.expander("Getting Started", expanded=True):
    st.markdown(
        f"""
**Step 1 — Create all Langfuse prompts** (run once):
```bash
python prompts/setup.py
```
This creates 5 prompt families in Langfuse, each with 2–3 versions.
You can then edit and publish new versions live in the Langfuse UI.

**Step 2 — Navigate to any page** in the sidebar and start the demo.

**Step 3 — After each action**, check:
- [Bifrost Logs](http://localhost:8080) — raw request, tokens, cost, latency
- [Langfuse Traces]({LANGFUSE_HOST}/traces) — prompt version used, scores, input/output
- [Dashboard](/) — session-level cost and token summary
- [Adminer DB](http://localhost:8081) — live SQL: server=`bifrost-db`, user=`bifrost`, pass=`bifrost`

**Data flow:**
```
Your action (Streamlit)
    → hr_platform/ai.py
        → Bifrost (localhost:8080/openai)   ← semantic cache check
            → OpenRouter → GPT-4o-mini
        → Bifrost OTel plugin               ← auto-trace
            → Langfuse (localhost:3001)
        → Langfuse SDK                      ← explicit trace + scores + cost
```
"""
    )

# ── Architecture table ─────────────────────────────────────────────────────────
with st.expander("Architecture & Database"):
    st.markdown(
        f"""
**Bifrost stores (PostgreSQL + Redis):**

| Table / Store | What it holds |
|---|---|
| `config_providers` | OpenRouter provider config, API key, timeout settings |
| `config_plugins` | OTel → Langfuse plugin, semantic cache plugin |
| `config_client` | Global settings: logging on, `log_retention_days=30` |
| `logs` | Every request: provider, model, latency ms, tokens, cost USD, input/output |
| `governance_*` | Virtual keys, rate limits, budgets, team structure |
| Redis | Semantic cache embeddings (TTL 300s) |

**Langfuse stores (PostgreSQL):**

| Table | What it holds |
|---|---|
| `prompts` | 5 prompt families × 2-3 versions each |
| `traces` | One trace per AI call (feature, candidate_id, session_id) |
| `observations` | LLM generation spans (tokens, latency, **cost** in USD) |
| `scores` | match_score, risk_score, confidence, latency_ms per trace |
| `trace_sessions` | Groups all traces for one candidate or review batch |

**Cost tracking fix (v2):**
The Langfuse generation now receives `model="gpt-4o-mini"` (not the full Bifrost prefix)
so Langfuse can look up pricing and auto-calculate USD cost per trace.
Pricing: $0.15/1M input tokens, $0.60/1M output tokens.

**Key config files:**
- `data/config.json` — Bifrost bootstrap: Postgres/Redis, plugins
- `.env` — All secrets (OPENROUTER_API_KEY, LANGFUSE keys)
- `hr_platform/config.py` — Application constants and sample data
"""
    )
