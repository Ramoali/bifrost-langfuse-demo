"""
pages/0_Dashboard.py
Session-level analytics dashboard — cost, tokens, latency, call breakdown.
"""
import time
import streamlit as st
import pandas as pd
from hr_platform.config import LANGFUSE_HOST, BIFROST_MODEL
from hr_platform.clients import check_services
from hr_platform.styles import inject_css, stat_card

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
inject_css()

# gpt-4o-mini pricing (OpenRouter)
COST_PER_INPUT_TOKEN  = 0.150 / 1_000_000   # $0.15 / 1M input tokens
COST_PER_OUTPUT_TOKEN = 0.600 / 1_000_000   # $0.60 / 1M output tokens

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 Dashboard")
    st.markdown("Real-time session analytics.")
    st.markdown("---")
    st.markdown(f"[Langfuse Traces]({LANGFUSE_HOST}/traces)")
    st.markdown(f"[Langfuse Sessions]({LANGFUSE_HOST}/sessions)")
    st.markdown(f"[Bifrost UI](http://localhost:8080)")
    st.markdown("---")
    if st.button("Refresh", use_container_width=True):
        st.rerun()

# ── Service health ─────────────────────────────────────────────────────────────
st.title("📊 Analytics Dashboard")

status = check_services()
h1, h2, h3 = st.columns(3)
with h1:
    if status["bifrost"]:
        st.success("Bifrost Online")
    else:
        st.error("Bifrost Offline")
with h2:
    if status["langfuse"]:
        st.success("Langfuse Online")
    else:
        st.error("Langfuse Offline")
with h3:
    st.info(f"Model: `{BIFROST_MODEL.split('/')[-1]}`")

st.divider()

# ── Collect all results from session state ─────────────────────────────────────
all_calls: list[dict] = []

# GitHub Analysis
gh = st.session_state.get("github_result")
if gh and "latency_ms" in gh:
    all_calls.append({
        "feature": "GitHub Analysis",
        "tokens_in":  gh.get("tokens_in", 0),
        "tokens_out": gh.get("tokens_out", 0),
        "latency_ms": gh.get("latency_ms", 0),
        "trace_id":   gh.get("trace_id", ""),
    })

# Screening results
for entry in st.session_state.get("screening_results", []):
    r = entry.get("result", {})
    if "latency_ms" in r:
        cand = entry.get("candidate", {})
        job  = entry.get("job", {})
        all_calls.append({
            "feature":    "Candidate Screening",
            "candidate":  cand.get("name", ""),
            "job":        job.get("title", ""),
            "score":      r.get("match_score", 0),
            "tokens_in":  r.get("tokens_in", 0),
            "tokens_out": r.get("tokens_out", 0),
            "latency_ms": r.get("latency_ms", 0),
            "trace_id":   r.get("trace_id", ""),
        })

# Matching result
mr = st.session_state.get("matching_result")
if mr and "latency_ms" in mr:
    all_calls.append({
        "feature":    "Job Matching",
        "tokens_in":  mr.get("tokens_in", 0),
        "tokens_out": mr.get("tokens_out", 0),
        "latency_ms": mr.get("latency_ms", 0),
        "trace_id":   mr.get("trace_id", ""),
    })

# Interview result
ir = st.session_state.get("interview_result")
if ir and "latency_ms" in ir:
    all_calls.append({
        "feature":    "Interview Prep",
        "tokens_in":  ir.get("tokens_in", 0),
        "tokens_out": ir.get("tokens_out", 0),
        "latency_ms": ir.get("latency_ms", 0),
        "trace_id":   ir.get("trace_id", ""),
    })

# Retention results
for emp_id, r in st.session_state.get("retention_results", {}).items():
    if "latency_ms" in r:
        all_calls.append({
            "feature":     "Retention Risk",
            "risk_level":  r.get("risk_level", ""),
            "risk_score":  r.get("risk_score", 0),
            "tokens_in":   r.get("tokens_in", 0),
            "tokens_out":  r.get("tokens_out", 0),
            "latency_ms":  r.get("latency_ms", 0),
            "trace_id":    r.get("trace_id", ""),
        })

# ── Summary KPIs ───────────────────────────────────────────────────────────────
total_calls     = len(all_calls)
total_in        = sum(c["tokens_in"]  for c in all_calls)
total_out       = sum(c["tokens_out"] for c in all_calls)
total_tokens    = total_in + total_out
total_cost      = total_in * COST_PER_INPUT_TOKEN + total_out * COST_PER_OUTPUT_TOKEN
avg_latency     = (sum(c["latency_ms"] for c in all_calls) / total_calls) if all_calls else 0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("API Calls", total_calls)
k2.metric("Total Tokens", f"{total_tokens:,}")
k3.metric("Input Tokens", f"{total_in:,}")
k4.metric("Output Tokens", f"{total_out:,}")
k5.metric("Est. Cost", f"${total_cost:.5f}")

st.divider()

if not all_calls:
    st.info(
        "No API calls recorded yet in this session. "
        "Navigate to any feature page and run an analysis — results will appear here."
    )
    st.stop()

# ── Build DataFrame ────────────────────────────────────────────────────────────
df = pd.DataFrame(all_calls)
df["total_tokens"] = df["tokens_in"] + df["tokens_out"]
df["cost_usd"] = (
    df["tokens_in"]  * COST_PER_INPUT_TOKEN +
    df["tokens_out"] * COST_PER_OUTPUT_TOKEN
)

# ── Charts row ─────────────────────────────────────────────────────────────────
ch1, ch2 = st.columns(2)

with ch1:
    st.subheader("Tokens by Feature")
    feat_tokens = df.groupby("feature")[["tokens_in", "tokens_out"]].sum().reset_index()
    feat_tokens = feat_tokens.rename(columns={"tokens_in": "Input", "tokens_out": "Output"})
    feat_tokens = feat_tokens.set_index("feature")
    st.bar_chart(feat_tokens)

with ch2:
    st.subheader("Latency per Call (ms)")
    lat_df = df[["feature", "latency_ms"]].copy()
    lat_df.index = [f"{r['feature']} #{i+1}" for i, r in lat_df.iterrows()]
    st.bar_chart(lat_df["latency_ms"])

# ── Cost breakdown ─────────────────────────────────────────────────────────────
st.subheader("Cost Breakdown by Feature")
cost_df = df.groupby("feature").agg(
    Calls=("cost_usd", "count"),
    Total_Tokens=("total_tokens", "sum"),
    Input_Tokens=("tokens_in", "sum"),
    Output_Tokens=("tokens_out", "sum"),
    Cost_USD=("cost_usd", "sum"),
    Avg_Latency_ms=("latency_ms", "mean"),
).reset_index()
cost_df["Cost_USD"] = cost_df["Cost_USD"].map("${:.6f}".format)
cost_df["Avg_Latency_ms"] = cost_df["Avg_Latency_ms"].map("{:.0f} ms".format)
cost_df = cost_df.rename(columns={
    "feature": "Feature",
    "Total_Tokens": "Total Tokens",
    "Input_Tokens": "Input Tokens",
    "Output_Tokens": "Output Tokens",
    "Cost_USD": "Est. Cost",
    "Avg_Latency_ms": "Avg Latency",
})
st.dataframe(cost_df, use_container_width=True, hide_index=True)

# ── All calls table ────────────────────────────────────────────────────────────
with st.expander("All Calls Detail"):
    display_cols = ["feature", "tokens_in", "tokens_out", "total_tokens", "latency_ms", "cost_usd"]
    disp = df[display_cols].copy()
    disp["cost_usd"] = disp["cost_usd"].map("${:.6f}".format)
    disp["latency_ms"] = disp["latency_ms"].map("{:.0f} ms".format)
    disp = disp.rename(columns={
        "feature": "Feature",
        "tokens_in": "In",
        "tokens_out": "Out",
        "total_tokens": "Total",
        "latency_ms": "Latency",
        "cost_usd": "Cost",
    })
    st.dataframe(disp, use_container_width=True, hide_index=True)

# ── Langfuse links ─────────────────────────────────────────────────────────────
st.divider()
st.subheader("Langfuse Trace Links")
st.caption("Click any trace ID to open the full input/output and cost breakdown in Langfuse.")

cols = st.columns(3)
for i, call in enumerate(all_calls):
    tid = call.get("trace_id", "")
    feat = call.get("feature", "")
    if tid:
        url = f"{LANGFUSE_HOST}/traces/{tid}"
        cols[i % 3].markdown(f"**{feat}** — [{tid[:16]}...]({url})")

st.markdown(
    f"[View all traces]({LANGFUSE_HOST}/traces) | "
    f"[View all sessions]({LANGFUSE_HOST}/sessions) | "
    f"[Prompt metrics]({LANGFUSE_HOST}/prompts)"
)
