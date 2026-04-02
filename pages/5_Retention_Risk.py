"""
pages/5_Retention_Risk.py
Assess employee retention flight risk using AI-powered signal analysis.
"""
import time
import streamlit as st
import pandas as pd
from hr_platform.clients import get_bifrost, get_langfuse
from hr_platform.ai import analyze_retention_risk
from hr_platform.config import SAMPLE_EMPLOYEES, LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(page_title="Retention Risk", page_icon="⚠️", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚠️ Retention Risk")
    st.markdown("Identify flight risk before it's too late.")
    st.markdown("---")
    prompt_version = st.radio(
        "Prompt version",
        ["Latest (production)", "v1 (descriptive)", "v2 (scoring rubric)"],
    )
    version_map = {
        "Latest (production)": None,
        "v1 (descriptive)": 1,
        "v2 (scoring rubric)": 2,
    }
    selected_version = version_map[prompt_version]
    st.markdown("---")
    st.markdown(f"[Langfuse Sessions]({LANGFUSE_HOST}/sessions)")

RISK_COLOUR  = {"high": "red", "medium": "orange", "low": "green"}
RISK_EMOJI   = {"high": "🔴", "medium": "🟡", "low": "🟢"}
URGENCY_COLOUR = {"critical": "red", "high": "orange", "medium": "blue", "low": "gray"}

# ── Session state ──────────────────────────────────────────────────────────────
if "retention_results"    not in st.session_state: st.session_state.retention_results    = {}
if "retention_session_id" not in st.session_state:
    st.session_state.retention_session_id = f"retention-{int(time.time())}"

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("⚠️ Retention Risk Analysis")
st.caption(
    "AI-powered flight risk assessment based on compensation, tenure, manager changes, "
    "and behavioural signals. All 5 traces grouped in one Langfuse session."
)

tab_single, tab_batch = st.tabs(["Individual Analysis", "Full Team Review"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Individual
# ══════════════════════════════════════════════════════════════════════════════
with tab_single:
    col_left, col_right = st.columns([1, 1.8])

    with col_left:
        st.subheader("Employee")
        emp_names = [f"{e['name']} — {e['role']}" for e in SAMPLE_EMPLOYEES]
        choice = st.selectbox("Select employee", emp_names)
        employee = SAMPLE_EMPLOYEES[emp_names.index(choice)]

        with st.container(border=True):
            st.markdown(f"**{employee['name']}** — {employee['role']}")
            m1, m2 = st.columns(2)
            m1.metric("Tenure", f"{employee['tenure_years']} yrs")
            m2.metric("Performance", employee["recent_performance"].title())
            m3, m4 = st.columns(2)
            m3.metric("Salary", employee["salary_band"].replace("_", " ").title())
            m4.metric("Promo Overdue", f"{employee['promotion_months_overdue']} mo")
            st.metric("Manager Changes (12mo)", employee["manager_changes_12mo"])

        st.markdown("**Recent Activity Signals:**")
        st.info(employee["recent_activity"])

        analyze_btn = st.button("Analyze Risk", type="primary")

    with col_right:
        st.subheader("Risk Assessment")
        emp_id = employee["id"]
        result = st.session_state.retention_results.get(emp_id)

        if result:
            if "error" in result and "risk_level" not in result:
                st.error(result.get("error"))
            else:
                level  = result.get("risk_level", "low")
                score  = result.get("risk_score", 0)
                colour = RISK_COLOUR.get(level, "gray")
                emoji  = RISK_EMOJI.get(level, "")

                st.markdown(f"## {emoji} :{colour}[{level.upper()} RISK]")
                st.progress(score / 100, text=f"Risk Score: {score}/100")
                st.caption(f"Confidence: {result.get('confidence', 0):.0%} | Predicted window: {result.get('predicted_flight_window', 'N/A')}")
                st.markdown(f"*{result.get('summary', '')}*")

                rf_col, pf_col = st.columns(2)
                with rf_col:
                    st.markdown("**Risk Factors**")
                    for f in result.get("primary_risk_factors", []):
                        st.markdown(f"🔴 {f}")
                with pf_col:
                    st.markdown("**Protective Factors**")
                    for f in result.get("protective_factors", []):
                        st.markdown(f"🟢 {f}")

                st.divider()
                st.markdown("**Recommended Actions**")
                for action in result.get("recommended_actions", []):
                    urgency = action.get("urgency", "medium")
                    urg_col = URGENCY_COLOUR.get(urgency, "gray")
                    st.markdown(
                        f"- :{urg_col}[**{urgency.upper()}**] {action.get('action', '')} "
                        f"_(owner: {action.get('owner', 'TBD')})_"
                    )

                st.caption(
                    f"Latency: {result.get('latency_ms')} ms | "
                    f"[Trace]({LANGFUSE_HOST}/traces/{result.get('trace_id', '')})"
                )
        else:
            st.info("Click Analyze Risk to assess this employee.")

    if analyze_btn:
        with st.spinner(f"Analyzing retention risk for {employee['name']}..."):
            result = analyze_retention_risk(
                employee=employee,
                session_id=st.session_state.retention_session_id,
                langfuse=get_langfuse(),
                bifrost_client=get_bifrost(),
                prompt_version=selected_version,
            )
            st.session_state.retention_results[emp_id] = result
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Full Team Review
# ══════════════════════════════════════════════════════════════════════════════
with tab_batch:
    st.subheader("Full Team Retention Review")
    st.caption(
        "Analyze all employees in one batch. All traces grouped under one Langfuse session "
        "— perfect for a quarterly HR review demo."
    )

    analyzed_ids = set(st.session_state.retention_results.keys())
    total = len(SAMPLE_EMPLOYEES)
    done  = len(analyzed_ids)

    if done > 0:
        st.info(f"{done}/{total} employees analyzed in this session.")

    run_batch_btn = st.button(
        f"Run Full Review ({total} employees)",
        type="primary",
        disabled=(done == total),
    )

    if run_batch_btn:
        progress_bar = st.progress(0, text="Starting batch review...")
        for i, emp in enumerate(SAMPLE_EMPLOYEES):
            if emp["id"] not in analyzed_ids:
                progress_bar.progress(i / total, text=f"Analyzing {emp['name']}...")
                result = analyze_retention_risk(
                    employee=emp,
                    session_id=st.session_state.retention_session_id,
                    langfuse=get_langfuse(),
                    bifrost_client=get_bifrost(),
                    prompt_version=selected_version,
                )
                st.session_state.retention_results[emp["id"]] = result
        progress_bar.progress(1.0, text="Batch complete!")
        st.rerun()

    # Results table
    results = st.session_state.retention_results
    if results:
        rows = []
        for emp in SAMPLE_EMPLOYEES:
            r = results.get(emp["id"], {})
            if r:
                rows.append({
                    "Name":           emp["name"],
                    "Role":           emp["role"],
                    "Risk Level":     r.get("risk_level", "N/A").upper(),
                    "Risk Score":     r.get("risk_score", 0),
                    "Flight Window":  r.get("predicted_flight_window", "N/A"),
                    "Top Risk Factor": (r.get("primary_risk_factors") or ["N/A"])[0],
                    "Confidence":     f"{r.get('confidence', 0):.0%}",
                })

        if rows:
            df = pd.DataFrame(rows)

            def colour_risk(val):
                c = {"HIGH": "background-color: #ffcccc", "MEDIUM": "background-color: #fff3cc",
                     "LOW":  "background-color: #ccffcc"}.get(val, "")
                return c

            styled = df.style.applymap(colour_risk, subset=["Risk Level"])
            st.dataframe(styled, use_container_width=True, hide_index=True)

            # Bar chart
            chart_df = pd.DataFrame({
                "Employee": [r["Name"] for r in rows],
                "Risk Score": [r["Risk Score"] for r in rows],
            }).set_index("Employee")
            st.bar_chart(chart_df)

            st.caption(
                f"Session: `{st.session_state.retention_session_id}` — "
                f"[View all traces in Langfuse]({LANGFUSE_HOST}/sessions)"
            )
