"""
demo_use_case.py — "AI Product Support Bot" demo

Use case: a support bot for a SaaS product with 3 prompt versions.
Demonstrates clearly what Bifrost shows vs what Langfuse shows,
and why prompt versioning only lives in Langfuse.

Run:
    streamlit run demo_use_case.py
"""

import os
import time
import statistics

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from langfuse import Langfuse

load_dotenv()

# ── Config ──────────────────────────────────────────────────────────────────
LANGFUSE_HOST    = "http://localhost:3001"
BIFROST_BASE_URL = "http://localhost:8080/openai"
BIFROST_MODEL    = "openrouter/openai/gpt-4o-mini"
PROMPT_NAME      = "support-bot"

# The 3 prompt versions we will create / compare
PROMPT_VERSIONS = {
    1: {
        "label": "v1 — Generic",
        "content": "You are a helpful assistant. Answer the user's question.",
        "description": "Bare minimum. No persona, no structure.",
    },
    2: {
        "label": "v2 — Structured",
        "content": (
            "You are a support agent for a SaaS product. "
            "Always reply in three parts:\n"
            "1. Direct answer (1-2 sentences)\n"
            "2. Why it matters\n"
            "3. Next step for the user"
        ),
        "description": "Adds persona + forced structure.",
    },
    3: {
        "label": "v3 — Expert + Empathy",
        "content": (
            "You are a senior support specialist for a SaaS platform. "
            "Acknowledge the user's situation briefly, then provide a precise and actionable answer. "
            "Use bullet points for any steps. End with a one-line encouragement."
        ),
        "description": "Adds empathy, bullets, and positive closing.",
    },
}

TEST_QUESTIONS = [
    "How do I reset my API key?",
    "Why is my usage dashboard showing 0 calls even though I made requests?",
    "What's the difference between the free and pro plan?",
    "My integration stopped working after I rotated credentials — what should I check?",
]

# ── Page ─────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Support Bot Demo — Bifrost vs Langfuse",
    page_icon="🤖",
    layout="wide",
)

# ── Clients ───────────────────────────────────────────────────────────────────
@st.cache_resource
def get_langfuse():
    return Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=LANGFUSE_HOST,
    )

@st.cache_resource
def get_bifrost():
    return OpenAI(base_url=BIFROST_BASE_URL, api_key="dummy")

# ── Helpers ───────────────────────────────────────────────────────────────────
def ensure_prompts_exist(langfuse: Langfuse) -> dict:
    """
    Create any missing prompt versions in Langfuse and return
    {version_number: langfuse_prompt_object}.
    """
    existing = {}
    for v in range(1, len(PROMPT_VERSIONS) + 1):
        try:
            obj = langfuse.get_prompt(PROMPT_NAME, version=v)
            existing[v] = obj
        except Exception:
            pass

    created = {}
    for v, meta in PROMPT_VERSIONS.items():
        if v not in existing:
            obj = langfuse.create_prompt(
                name=PROMPT_NAME,
                prompt=meta["content"],
                labels=["production"] if v == 1 else [],
            )
            created[v] = obj
            existing[v] = obj

    return existing, list(created.keys())


def call_bifrost(client, model, messages, langfuse, session_id, prompt_version, question_idx):
    """One LLM call through Bifrost, fully traced in Langfuse."""
    trace = langfuse.trace(
        name=f"support-bot-v{prompt_version}-q{question_idx}",
        session_id=session_id,
        input={"question": messages[-1]["content"]},
        metadata={
            "prompt_name":    PROMPT_NAME,
            "prompt_version": prompt_version,
            "gateway":        "bifrost",
        },
        tags=["demo", "support-bot", f"v{prompt_version}"],
    )

    prompt_obj = langfuse.get_prompt(PROMPT_NAME, version=prompt_version)
    generation = trace.generation(
        name="completion",
        model=model,
        prompt=prompt_obj,
        input=messages,
    )

    t0 = time.time()
    response = client.chat.completions.create(model=model, messages=messages)
    latency_ms = (time.time() - t0) * 1000
    answer = response.choices[0].message.content

    generation.end(
        output=answer,
        usage={
            "input":  response.usage.prompt_tokens,
            "output": response.usage.completion_tokens,
        },
    )

    word_count = len(answer.split())
    trace.score(name="latency_ms",    value=round(latency_ms))
    trace.score(name="output_tokens", value=response.usage.completion_tokens)
    trace.score(name="word_count",    value=word_count)
    trace.update(output={"answer": answer})

    return {
        "answer":     answer,
        "latency_ms": latency_ms,
        "in_tokens":  response.usage.prompt_tokens,
        "out_tokens": response.usage.completion_tokens,
        "words":      word_count,
    }


# ── Session state ─────────────────────────────────────────────────────────────
if "session_id"  not in st.session_state: st.session_state.session_id  = f"demo-{int(time.time())}"
if "run_results" not in st.session_state: st.session_state.run_results  = {}   # {question: {v: result}}
if "prompts_ok"  not in st.session_state: st.session_state.prompts_ok   = False

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🤖 Support Bot Demo")
    st.markdown(f"**Session:** `{st.session_state.session_id}`")
    st.markdown("---")

    st.markdown("### 🌐 Bifrost shows")
    st.markdown("""
- Total requests & error rate
- Latency per provider
- Which model/provider was called
- Request/response logs (raw)
- Provider health & routing rules

> **No prompt awareness** — it sees tokens, not versions.
    """)

    st.markdown("---")
    st.markdown("### 🔭 Langfuse shows")
    st.markdown("""
- Full input/output per trace
- **Prompt version** used per call
- Token cost & latency **per version**
- Scores (word count, latency, quality)
- Session grouping for A/B comparison
- Prompt Metrics tab: version analytics

> **Prompt versioning lives here**, not in Bifrost.
    """)

    st.markdown("---")
    st.markdown("### Quick links")
    st.markdown(f"[Langfuse Traces]({LANGFUSE_HOST}/traces)")
    st.markdown(f"[Langfuse → Prompt Metrics]({LANGFUSE_HOST}/prompts/{PROMPT_NAME})")
    st.markdown(f"[Langfuse Sessions]({LANGFUSE_HOST}/sessions)")
    st.markdown(f"[Bifrost UI](http://localhost:8080)")

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("🤖 AI Support Bot — Prompt Versioning Demo")
st.caption(
    "Use case: a SaaS support bot. Same questions, 3 prompt versions. "
    "Bifrost handles routing; Langfuse tracks which version answered best."
)

tab_setup, tab_run, tab_compare, tab_guide = st.tabs([
    "1️⃣  Setup",
    "2️⃣  Run Tests",
    "3️⃣  Compare Versions",
    "📖  What to look at",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Setup
# ══════════════════════════════════════════════════════════════════════════════
with tab_setup:
    st.header("Prompt setup in Langfuse")
    st.markdown(
        "The three prompt versions below will be created automatically in Langfuse "
        "when you click the button. You can also edit them in the Langfuse UI afterwards."
    )

    # Preview the 3 versions
    for v, meta in PROMPT_VERSIONS.items():
        with st.expander(f"**{meta['label']}** — {meta['description']}", expanded=(v == 1)):
            st.code(meta["content"], language=None)

    st.markdown("---")

    if st.button("🚀 Create prompts in Langfuse", type="primary"):
        with st.spinner("Connecting to Langfuse…"):
            try:
                lf = get_langfuse()
                existing, created = ensure_prompts_exist(lf)
                st.session_state.prompts_ok = True
                if created:
                    st.success(f"Created versions: {created}  |  Total versions: {len(existing)}")
                else:
                    st.info(f"All {len(existing)} versions already exist in Langfuse — nothing to create.")
                lf.flush()
            except Exception as e:
                st.error(f"Failed: {e}")

    if st.session_state.prompts_ok:
        st.success("Prompts are ready. Go to tab **2️⃣ Run Tests**.")
        st.markdown(
            f"You can also inspect them now: "
            f"[Langfuse → Prompts]({LANGFUSE_HOST}/prompts/{PROMPT_NAME})"
        )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Run Tests
# ══════════════════════════════════════════════════════════════════════════════
with tab_run:
    st.header("Run the benchmark")

    if not st.session_state.prompts_ok:
        st.warning("Complete the **1️⃣ Setup** tab first.")
    else:
        col_q, col_v = st.columns([2, 1])

        with col_q:
            st.subheader("Questions")
            selected_questions = []
            for q in TEST_QUESTIONS:
                if st.checkbox(q, value=True, key=f"q_{q[:20]}"):
                    selected_questions.append(q)

            custom_q = st.text_input("Add a custom question (optional)")
            if custom_q:
                selected_questions.append(custom_q)

        with col_v:
            st.subheader("Prompt versions")
            selected_versions = []
            for v, meta in PROMPT_VERSIONS.items():
                if st.checkbox(meta["label"], value=True, key=f"v_{v}"):
                    selected_versions.append(v)

        st.markdown("---")

        total_calls = len(selected_questions) * len(selected_versions)
        st.info(
            f"**{total_calls} calls** will be made: "
            f"{len(selected_questions)} questions × {len(selected_versions)} versions — "
            f"all routed through **Bifrost**, all traced in **Langfuse**."
        )

        run_btn = st.button(
            f"▶ Run {total_calls} calls",
            type="primary",
            disabled=(not selected_questions or not selected_versions),
        )

        if run_btn:
            lf     = get_langfuse()
            client = get_bifrost()
            results = {}

            progress = st.progress(0)
            status   = st.empty()
            done     = 0

            for q_idx, question in enumerate(selected_questions):
                results[question] = {}
                for version in selected_versions:
                    status.markdown(
                        f"Calling **v{version}** — *{question[:60]}…*"
                    )
                    messages = [
                        {"role": "system", "content": PROMPT_VERSIONS[version]["content"]},
                        {"role": "user",   "content": question},
                    ]
                    try:
                        result = call_bifrost(
                            client, BIFROST_MODEL, messages, lf,
                            session_id=st.session_state.session_id,
                            prompt_version=version,
                            question_idx=q_idx,
                        )
                        results[question][version] = result
                    except Exception as e:
                        results[question][version] = {"error": str(e)}

                    done += 1
                    progress.progress(done / total_calls)

            lf.flush()
            st.session_state.run_results = results
            status.empty()
            progress.empty()
            st.success(f"Done! {total_calls} calls completed and traced.")
            st.markdown(
                f"→ **Bifrost**: check [http://localhost:8080](http://localhost:8080) "
                f"for gateway traffic\n\n"
                f"→ **Langfuse**: [Sessions]({LANGFUSE_HOST}/sessions) — filter by `{st.session_state.session_id}`"
            )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Compare Versions
# ══════════════════════════════════════════════════════════════════════════════
with tab_compare:
    st.header("Version comparison")

    results = st.session_state.run_results
    if not results:
        st.info("Run the tests in tab **2️⃣** first.")
    else:
        import pandas as pd

        # ── Aggregate metrics table ────────────────────────────────────────────
        st.subheader("Aggregate metrics by prompt version")

        agg = {}
        for question, vers in results.items():
            for v, r in vers.items():
                if "error" in r:
                    continue
                if v not in agg:
                    agg[v] = {"latencies": [], "out_tokens": [], "words": []}
                agg[v]["latencies"].append(r["latency_ms"])
                agg[v]["out_tokens"].append(r["out_tokens"])
                agg[v]["words"].append(r["words"])

        if agg:
            rows = []
            for v, data in sorted(agg.items()):
                rows.append({
                    "Version":         PROMPT_VERSIONS[v]["label"],
                    "Calls":           len(data["latencies"]),
                    "Avg latency ms":  round(statistics.mean(data["latencies"])),
                    "Avg tokens out":  round(statistics.mean(data["out_tokens"])),
                    "Avg word count":  round(statistics.mean(data["words"])),
                    "Total tokens":    sum(data["out_tokens"]),
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Avg latency per version**")
                st.bar_chart(df.set_index("Version")["Avg latency ms"])
            with col2:
                st.markdown("**Avg output tokens per version**")
                st.bar_chart(df.set_index("Version")["Avg tokens out"])

        st.markdown("---")

        # ── Per-question side-by-side ──────────────────────────────────────────
        st.subheader("Answers side-by-side per question")

        for question, vers in results.items():
            with st.expander(f"❓ {question}", expanded=False):
                cols = st.columns(len(vers))
                for col, (v, r) in zip(cols, sorted(vers.items())):
                    with col:
                        st.markdown(f"**{PROMPT_VERSIONS[v]['label']}**")
                        if "error" in r:
                            st.error(r["error"])
                        else:
                            st.caption(
                                f"⏱ {r['latency_ms']:.0f} ms | "
                                f"🔢 {r['out_tokens']} tok | "
                                f"📝 {r['words']} words"
                            )
                            st.markdown(r["answer"])

        st.markdown("---")
        st.info(
            f"For deeper analysis, open Langfuse and go to:\n\n"
            f"**Prompts → {PROMPT_NAME} → Metrics tab** — per-version token/latency stats\n\n"
            f"**Sessions → `{st.session_state.session_id}`** — every trace grouped together\n\n"
            f"**Traces → filter tag `support-bot`** — drill into any single call"
        )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — What to look at
# ══════════════════════════════════════════════════════════════════════════════
with tab_guide:
    st.header("📖 Where to look for what")

    col_b, col_l = st.columns(2)

    with col_b:
        st.subheader("🌐 Bifrost — http://localhost:8080")
        st.markdown("**Best for: infrastructure-level visibility**")

        st.markdown("#### What you'll see after running the tests")
        st.markdown("""
| Section | What it shows |
|---|---|
| **Dashboard** | Total requests, error rate, p50/p95 latency |
| **Logs / Requests** | Raw HTTP in/out for every call |
| **Providers** | Health of the OpenRouter provider |
| **Models** | Which models were called and how often |
""")

        st.markdown("#### What Bifrost does NOT show")
        st.markdown("""
- ❌ Which prompt version was used
- ❌ Comparison between prompt v1 / v2 / v3
- ❌ Response quality or scores
- ❌ Session grouping by user intent
- ❌ Prompt editing or versioning

> Bifrost sees **tokens and HTTP** — it has no concept of what a "prompt version" is.
        """)

        st.markdown("#### When to use Bifrost")
        st.markdown("""
- Rotate/manage API keys centrally
- Add fallback providers (if OpenRouter fails → Anthropic)
- Rate-limit by team or project
- Audit raw traffic for compliance
- Add retries, caching, load balancing
        """)

    with col_l:
        st.subheader(f"🔭 Langfuse — {LANGFUSE_HOST}")
        st.markdown("**Best for: LLM-level observability and experimentation**")

        st.markdown("#### What you'll see after running the tests")
        st.markdown(f"""
| Where | What to look for |
|---|---|
| **Traces** | Every call with input, output, latency, tokens |
| **Sessions → `{st.session_state.session_id}`** | All calls from this demo grouped |
| **Prompts → {PROMPT_NAME}** | The 3 versions you created |
| **Prompts → Metrics tab** | Avg tokens, latency, cost **per version** |
| **Traces → filter tag `support-bot`** | Compare v1 vs v2 vs v3 responses |
""")

        st.markdown("#### The prompt versioning flow")
        st.markdown("""
```
You edit prompt in Langfuse UI
        ↓
New version is published (v1 → v2 → v3)
        ↓
app.py calls: langfuse.get_prompt("support-bot", version=2)
        ↓
Langfuse links that trace to version 2
        ↓
Metrics tab shows: "v2 uses 30% more tokens than v1"
```
        """)

        st.markdown("#### How to compare versions in Langfuse")
        st.markdown(f"""
1. Go to **[Prompts → {PROMPT_NAME}]({LANGFUSE_HOST}/prompts/{PROMPT_NAME})**
2. Click the **Metrics** tab
3. You'll see per-version: avg latency, token usage, call count
4. Go to **Traces**, filter by tag `v1` vs `v2` vs `v3`
5. Click any trace → see the exact prompt + response that was used
        """)

    st.markdown("---")
    st.subheader("Summary: Bifrost vs Langfuse")
    st.markdown("""
| Capability | Bifrost | Langfuse |
|---|:---:|:---:|
| Route requests to providers | ✅ | ❌ |
| Centralised API key management | ✅ | ❌ |
| Fallback / retry / load balance | ✅ | ❌ |
| Raw request/response logs | ✅ | ✅ |
| Token usage per call | ✅ (basic) | ✅ (detailed) |
| Latency tracking | ✅ | ✅ |
| **Prompt versioning** | ❌ | ✅ |
| **Prompt A/B comparison** | ❌ | ✅ |
| **Scores / evals** | ❌ | ✅ |
| **Session / user grouping** | ❌ | ✅ |
| **Cost by prompt version** | ❌ | ✅ |
| **Trace drill-down** | ❌ | ✅ |

> **They are complementary, not competing.**
> Bifrost sits at the network layer; Langfuse sits at the application layer.
> You need both for a production AI system.
    """)
