"""
streamlit_app.py — Interactive UI for Bifrost + Langfuse demo

Tabs:
  💬 Chat       — talk to an LLM via Bifrost, every message traced in Langfuse
  🧪 Prompt Lab — pick a Langfuse prompt + version, test it, compare versions
  📊 Metrics    — latency / token usage charts from this session

Run:
  streamlit run streamlit_app.py
"""

import os
import time
import statistics

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from langfuse import Langfuse

load_dotenv()

# ── Config ─────────────────────────────────────────────────────────────────────
LANGFUSE_HOST    = "http://localhost:3000"
BIFROST_BASE_URL = "http://localhost:8080/openai"
BIFROST_MODEL    = "openrouter/openai/gpt-4o-mini"
LITELLM_MODEL    = "openai/gpt-4o-mini"

# ── Page setup ─────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bifrost + Langfuse Demo",
    page_icon="🔭",
    layout="wide",
)

# ── Cached clients ──────────────────────────────────────────────────────────────
@st.cache_resource
def get_langfuse():
    return Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=LANGFUSE_HOST,
    )

@st.cache_resource
def get_bifrost_client():
    return OpenAI(base_url=BIFROST_BASE_URL, api_key="dummy")

@st.cache_resource
def get_direct_client():
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.getenv("OPENROUTER_API_KEY"),
    )

# ── Helpers ────────────────────────────────────────────────────────────────────
def fetch_prompt_names(langfuse: Langfuse) -> list[str]:
    """List all prompt names available in Langfuse."""
    try:
        result = langfuse.client.prompts.list()
        return [p.name for p in result.data] if result.data else []
    except Exception:
        return []

def fetch_prompt_versions(langfuse: Langfuse, name: str) -> list[dict]:
    """Return [{version, prompt, config}] for all versions of a prompt."""
    versions = []
    v = 1
    while True:
        try:
            obj = langfuse.get_prompt(name, version=v)
            versions.append({"version": v, "prompt": obj.prompt, "obj": obj})
            v += 1
        except Exception:
            break
    return versions

def call_llm(client, model, messages, langfuse, trace_name, session_id, metadata=None):
    """Call LLM, record a Langfuse trace, return (answer, latency_ms, usage)."""
    trace = langfuse.trace(
        name=trace_name,
        session_id=session_id,
        input={"messages": messages},
        metadata=metadata or {},
        tags=["streamlit"],
    )
    generation = trace.generation(
        name="completion",
        model=model,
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
    trace.score(name="latency_ms",    value=round(latency_ms))
    trace.score(name="output_tokens", value=response.usage.completion_tokens)
    trace.update(output={"answer": answer})
    langfuse.flush()

    return answer, latency_ms, response.usage

# ── Session state defaults ─────────────────────────────────────────────────────
if "chat_history"    not in st.session_state: st.session_state.chat_history    = []
if "chat_metrics"    not in st.session_state: st.session_state.chat_metrics    = []
if "lab_results"     not in st.session_state: st.session_state.lab_results     = []
if "chat_session_id" not in st.session_state: st.session_state.chat_session_id = f"chat-{int(time.time())}"
if "lab_session_id"  not in st.session_state: st.session_state.lab_session_id  = f"lab-{int(time.time())}"
if "last_gateway"    not in st.session_state: st.session_state.last_gateway    = "bifrost"

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔭 Bifrost + Langfuse")
    st.markdown("---")

    # Gateway selector
    gateway = st.radio(
        "Gateway",
        ["Bifrost (localhost:8080)", "Direct (OpenRouter)"],
        help="Bifrost routes through your local gateway; Direct calls OpenRouter without it.",
    )
    use_bifrost = gateway.startswith("Bifrost")

    # Reset model name automatically when gateway changes so the format stays correct
    current_gateway_key = "bifrost" if use_bifrost else "direct"
    if st.session_state.last_gateway != current_gateway_key:
        st.session_state.last_gateway = current_gateway_key

    st.markdown("---")

    # Always derive the default model from the current gateway — never carry over across switches
    default_model = BIFROST_MODEL if use_bifrost else LITELLM_MODEL
    model_override = st.text_input(
        "Model",
        value=default_model,
        key=f"model_{current_gateway_key}",   # separate widget per gateway → no stale value
        help=(
            "Bifrost format: openrouter/openai/gpt-4o-mini  (provider-name/model)\n"
            "Direct format:  openai/gpt-4o-mini"
        ),
    )

    # Warn if the user typed a Bifrost-style model but switched to Direct (or vice-versa)
    if use_bifrost and not model_override.startswith("openrouter/"):
        st.warning("Bifrost model should start with `openrouter/` — e.g. `openrouter/openai/gpt-4o-mini`")
    if not use_bifrost and model_override.startswith("openrouter/"):
        st.warning("Direct mode: remove the `openrouter/` prefix — e.g. `openai/gpt-4o-mini`")

    # Bifrost provider setup reminder
    if use_bifrost:
        with st.expander("Bifrost not set up yet?"):
            st.markdown("""
1. Open [http://localhost:8080](http://localhost:8080)
2. **Add provider:**
   - Type: OpenAI-compatible
   - Base URL: `https://openrouter.ai/api/v1`
   - API Key: your `OPENROUTER_API_KEY`
   - **Name: `openrouter`** ← must match the prefix in the model field
3. Enable the OTel plugin (see README)
            """)


    st.markdown("---")
    st.markdown("**Quick links**")
    st.markdown(f"[Langfuse Traces]({LANGFUSE_HOST}/traces)")
    st.markdown(f"[Langfuse Prompts]({LANGFUSE_HOST}/prompts)")
    st.markdown(f"[Langfuse Sessions]({LANGFUSE_HOST}/sessions)")
    st.markdown(f"[Bifrost UI](http://localhost:8080)")

    st.markdown("---")
    st.caption(f"Chat session: `{st.session_state.chat_session_id}`")
    st.caption(f"Lab session:  `{st.session_state.lab_session_id}`")

# ── Main tabs ──────────────────────────────────────────────────────────────────
tab_chat, tab_lab, tab_metrics = st.tabs(["💬 Chat", "🧪 Prompt Lab", "📊 Session Metrics"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Chat
# ══════════════════════════════════════════════════════════════════════════════
with tab_chat:
    st.header("💬 Chat with LLM via " + ("Bifrost" if use_bifrost else "OpenRouter direct"))
    st.caption("Every message is traced in Langfuse automatically.")

    # System prompt box
    system_prompt = st.text_area(
        "System prompt",
        value="You are a helpful AI assistant. Be concise and clear.",
        height=80,
    )

    # Display history
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg["role"] == "assistant" and "metrics" in msg:
                m = msg["metrics"]
                st.caption(
                    f"⏱ {m['latency_ms']:.0f} ms · "
                    f"🔢 {m['prompt_tokens']} in / {m['completion_tokens']} out tokens · "
                    f"🌐 {m['gateway']}"
                )

    # Input
    user_input = st.chat_input("Ask anything…")
    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                client = get_bifrost_client() if use_bifrost else get_direct_client()
                model  = model_override

                messages = [{"role": "system", "content": system_prompt}]
                messages += [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.chat_history
                ]

                try:
                    answer, latency_ms, usage = call_llm(
                        client, model, messages,
                        langfuse=get_langfuse(),
                        trace_name="streamlit-chat",
                        session_id=st.session_state.chat_session_id,
                        metadata={"gateway": "bifrost" if use_bifrost else "direct"},
                    )
                    metrics = {
                        "latency_ms":        latency_ms,
                        "prompt_tokens":     usage.prompt_tokens,
                        "completion_tokens": usage.completion_tokens,
                        "gateway":           "bifrost" if use_bifrost else "direct",
                    }
                    st.write(answer)
                    st.caption(
                        f"⏱ {latency_ms:.0f} ms · "
                        f"🔢 {usage.prompt_tokens} in / {usage.completion_tokens} out tokens · "
                        f"🌐 {'Bifrost' if use_bifrost else 'Direct'}"
                    )
                except Exception as e:
                    answer  = f"❌ Error: {e}"
                    metrics = {}
                    st.error(answer)

        st.session_state.chat_history.append({
            "role": "assistant", "content": answer, "metrics": metrics
        })
        if metrics:
            st.session_state.chat_metrics.append(metrics)

    if st.session_state.chat_history:
        if st.button("🗑 Clear chat", key="clear_chat"):
            st.session_state.chat_history    = []
            st.session_state.chat_metrics    = []
            st.session_state.chat_session_id = f"chat-{int(time.time())}"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Prompt Lab
# ══════════════════════════════════════════════════════════════════════════════
with tab_lab:
    st.header("🧪 Prompt Lab")
    st.caption("Test and compare prompt versions from Langfuse side-by-side.")

    langfuse = get_langfuse()

    col_left, col_right = st.columns([1, 2])

    with col_left:
        # ── Prompt selector ────────────────────────────────────────────────────
        st.subheader("Select prompt")
        prompt_names = fetch_prompt_names(langfuse)

        if not prompt_names:
            st.warning("No prompts found in Langfuse.")
            st.info(
                f"Create one at [{LANGFUSE_HOST}/prompts]({LANGFUSE_HOST}/prompts)\n\n"
                "Name: `demo-assistant`\n\nContent: `You are a helpful assistant.`"
            )
        else:
            selected_prompt = st.selectbox("Prompt name", prompt_names)
            versions        = fetch_prompt_versions(langfuse, selected_prompt)

            if not versions:
                st.warning("No versions found.")
            else:
                st.success(f"{len(versions)} version(s) available")

                mode = st.radio(
                    "Test mode",
                    ["Single version", "Compare all versions"],
                )

                if mode == "Single version":
                    version_nums = [v["version"] for v in versions]
                    selected_ver = st.selectbox("Version", version_nums, index=len(version_nums) - 1)
                    ver_data     = next(v for v in versions if v["version"] == selected_ver)
                    st.text_area("Prompt content (read-only)", ver_data["prompt"], height=120, disabled=True)

                st.subheader("Test input")
                test_question = st.text_area(
                    "User message",
                    value="What is an LLM gateway and why would I use one?",
                    height=80,
                )

                run_btn = st.button("▶ Run test", type="primary")

    with col_right:
        st.subheader("Results")

        if not prompt_names or not versions:
            st.info("Configure a prompt on the left to get started.")
        elif run_btn:
            client = get_bifrost_client() if use_bifrost else get_direct_client()
            model  = model_override

            to_test = versions if mode == "Compare all versions" else [ver_data]
            results = []

            progress = st.progress(0, text="Running…")

            for i, v in enumerate(to_test):
                messages = [
                    {"role": "system", "content": v["prompt"]},
                    {"role": "user",   "content": test_question},
                ]
                with st.spinner(f"Version {v['version']}…"):
                    try:
                        answer, latency_ms, usage = call_llm(
                            client, model, messages,
                            langfuse=langfuse,
                            trace_name=f"lab-{selected_prompt}-v{v['version']}",
                            session_id=st.session_state.lab_session_id,
                            metadata={
                                "prompt_name":    selected_prompt,
                                "prompt_version": v["version"],
                                "gateway": "bifrost" if use_bifrost else "direct",
                            },
                        )
                        results.append({
                            "version":   v["version"],
                            "prompt":    v["prompt"],
                            "answer":    answer,
                            "latency":   latency_ms,
                            "in_tok":    usage.prompt_tokens,
                            "out_tok":   usage.completion_tokens,
                            "error":     None,
                        })
                    except Exception as e:
                        results.append({
                            "version": v["version"],
                            "prompt":  v["prompt"],
                            "answer":  None,
                            "error":   str(e),
                        })
                progress.progress((i + 1) / len(to_test), text=f"Done {i+1}/{len(to_test)}")

            # Save for metrics tab
            st.session_state.lab_results = results

            # Render results
            for r in results:
                with st.expander(
                    f"Version {r['version']} — "
                    + (f"⏱ {r['latency']:.0f} ms | 🔢 {r['out_tok']} tokens out"
                       if not r["error"] else "❌ Error"),
                    expanded=True,
                ):
                    if r["error"]:
                        st.error(r["error"])
                    else:
                        col_a, col_b, col_c = st.columns(3)
                        col_a.metric("Latency",   f"{r['latency']:.0f} ms")
                        col_b.metric("Tokens in",  r["in_tok"])
                        col_c.metric("Tokens out", r["out_tok"])

                        st.markdown("**System prompt used:**")
                        st.code(r["prompt"], language=None)
                        st.markdown("**Response:**")
                        st.markdown(r["answer"])

            if len(results) > 1:
                st.divider()
                st.markdown("**Comparison summary**")

                ok = [r for r in results if not r["error"]]
                if ok:
                    import pandas as pd
                    df = pd.DataFrame([{
                        "Version":    r["version"],
                        "Latency ms": round(r["latency"]),
                        "Tokens in":  r["in_tok"],
                        "Tokens out": r["out_tok"],
                        "Words":      len(r["answer"].split()),
                    } for r in ok])
                    st.dataframe(df, use_container_width=True, hide_index=True)

            st.success(
                f"All runs recorded in Langfuse session `{st.session_state.lab_session_id}`\n\n"
                f"[View in Langfuse → Sessions]({LANGFUSE_HOST}/sessions)"
            )

        elif st.session_state.lab_results:
            # Re-display last run without re-running
            for r in st.session_state.lab_results:
                with st.expander(f"Version {r['version']} (last run)", expanded=False):
                    if r.get("error"):
                        st.error(r["error"])
                    else:
                        st.markdown(r["answer"])
        else:
            st.info("Press **▶ Run test** to see results here.")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Session Metrics
# ══════════════════════════════════════════════════════════════════════════════
with tab_metrics:
    st.header("📊 Session Metrics")
    st.caption("Live stats from this Streamlit session — full history is in Langfuse.")

    chat_m = st.session_state.chat_metrics
    lab_m  = [r for r in st.session_state.lab_results if not r.get("error")]

    if not chat_m and not lab_m:
        st.info("No calls made yet. Use the Chat or Prompt Lab tabs first.")
    else:
        import pandas as pd

        # ── Chat metrics ───────────────────────────────────────────────────────
        if chat_m:
            st.subheader("Chat calls")
            chat_df = pd.DataFrame([{
                "Gateway":    m["gateway"],
                "Latency ms": round(m["latency_ms"]),
                "Tokens in":  m["prompt_tokens"],
                "Tokens out": m["completion_tokens"],
            } for m in chat_m])

            col1, col2, col3 = st.columns(3)
            col1.metric("Calls",       len(chat_m))
            col2.metric("Avg latency", f"{statistics.mean(m['latency_ms'] for m in chat_m):.0f} ms")
            col3.metric("Total tokens out", sum(m["completion_tokens"] for m in chat_m))

            st.dataframe(chat_df, use_container_width=True, hide_index=True)
            st.bar_chart(chat_df["Latency ms"])

        # ── Lab metrics ────────────────────────────────────────────────────────
        if lab_m:
            st.subheader("Prompt Lab runs")
            lab_df = pd.DataFrame([{
                "Version":    r["version"],
                "Latency ms": round(r["latency"]),
                "Tokens in":  r["in_tok"],
                "Tokens out": r["out_tok"],
                "Words":      len(r["answer"].split()),
            } for r in lab_m])

            st.dataframe(lab_df, use_container_width=True, hide_index=True)

            if len(lab_m) > 1:
                st.markdown("**Latency by prompt version**")
                chart_df = lab_df.set_index("Version")[["Latency ms"]]
                st.bar_chart(chart_df)

                st.markdown("**Output tokens by prompt version**")
                chart_df2 = lab_df.set_index("Version")[["Tokens out"]]
                st.bar_chart(chart_df2)

        st.divider()
        st.markdown(f"For full history, open **[Langfuse Sessions]({LANGFUSE_HOST}/sessions)**")
        st.markdown(f"and filter by session IDs shown in the sidebar.")
