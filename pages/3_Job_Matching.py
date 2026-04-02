"""
pages/3_Job_Matching.py
Rank multiple pre-screened candidates and produce a hiring panel recommendation.
"""
import time
import streamlit as st
from hr_platform.clients import get_bifrost, get_langfuse
from hr_platform.ai import rank_candidates, screen_candidate
from hr_platform.config import SAMPLE_JOBS, SAMPLE_CANDIDATES, LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(page_title="Job Matching", page_icon="🏆", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🏆 Job Matching")
    st.markdown("Rank 2–5 candidates and get a hiring panel recommendation.")
    st.markdown("---")
    prompt_version = st.radio(
        "Prompt version",
        ["Latest (production)", "v1", "v2"],
    )
    version_map = {"Latest (production)": None, "v1": 1, "v2": 2}
    selected_version = version_map[prompt_version]
    st.markdown("---")
    st.markdown(f"[Langfuse Sessions]({LANGFUSE_HOST}/sessions)")

# ── Session state ──────────────────────────────────────────────────────────────
if "matching_candidates" not in st.session_state: st.session_state.matching_candidates = []
if "matching_result"     not in st.session_state: st.session_state.matching_result     = None
if "matching_session_id" not in st.session_state:
    st.session_state.matching_session_id = f"matching-{int(time.time())}"

RANK_BADGE = {1: "🥇", 2: "🥈", 3: "🥉"}
REC_COLOUR = {"strong_yes": "green", "yes": "blue", "maybe": "orange", "no": "red"}

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("🏆 Job Matching")
st.caption(
    "Combines multiple screening results into a ranked shortlist. "
    "All traces grouped under one Langfuse session for full comparison."
)

col_pool, col_result = st.columns([1, 1.8])

with col_pool:
    st.subheader("Candidate Pool")

    # Job selector (matching is per-job)
    job_labels = [f"{j['title']} ({j['level']})" for j in SAMPLE_JOBS]
    job_choice = st.selectbox("Job to fill", job_labels)
    job = SAMPLE_JOBS[job_labels.index(job_choice)]

    # Show candidates already in pool (from Screening page)
    pool = st.session_state.matching_candidates
    if pool:
        st.markdown(f"**{len(pool)} candidate(s) in pool:**")
        for i, c in enumerate(pool):
            col_name, col_remove = st.columns([3, 1])
            col_name.markdown(f"**{c['name']}** — {c.get('experience_level', '')} — score {c['screening_result'].get('match_score', '?')}/100")
            if col_remove.button("✕", key=f"remove_{i}"):
                st.session_state.matching_candidates.pop(i)
                st.rerun()
    else:
        st.info("No candidates yet. Add candidates from the Screening page, or load samples below.")

    # Add sample candidates directly (bypass screening page for fast demo)
    with st.expander("Add sample candidates (fast demo)"):
        for sc in SAMPLE_CANDIDATES:
            already = any(m["name"] == sc["name"] for m in pool)
            label = f"{sc['name']} ({sc['experience_level']})"
            if st.button(label, disabled=already, key=f"add_sample_{sc['github_username']}"):
                with st.spinner(f"Screening {sc['name']}..."):
                    r = screen_candidate(
                        candidate=sc,
                        job=job,
                        session_id=st.session_state.matching_session_id,
                        langfuse=get_langfuse(),
                        bifrost_client=get_bifrost(),
                    )
                    st.session_state.matching_candidates.append({
                        "name":             sc["name"],
                        "github_username":  sc["github_username"],
                        "experience_level": sc["experience_level"],
                        "inferred_skills":  sc["inferred_skills"],
                        "primary_domain":   sc["primary_domain"],
                        "summary":          sc["summary"],
                        "job_id":           job["id"],
                        "screening_result": r,
                    })
                    st.rerun()

    st.divider()
    rank_btn = st.button(
        "Rank Candidates",
        type="primary",
        disabled=len(pool) < 2,
        help="Need at least 2 candidates in pool",
    )

    if len(pool) < 2:
        st.caption("Add at least 2 candidates to enable ranking.")

with col_result:
    st.subheader("Ranking Result")

    if st.session_state.matching_result:
        r = st.session_state.matching_result
        ranked = r.get("ranked_candidates", [])

        if ranked:
            st.markdown(f"**{r.get('hiring_panel_summary', '')}**")
            st.divider()

            for candidate in ranked:
                rank  = candidate.get("rank", "?")
                badge = RANK_BADGE.get(rank, f"#{rank}")
                score = candidate.get("composite_score", 0)
                rec   = candidate.get("hire_recommendation", "")
                colour = REC_COLOUR.get(rec, "gray")

                with st.container(border=True):
                    r_col, name_col = st.columns([1, 5])
                    r_col.markdown(f"## {badge}")
                    name_col.markdown(f"### {candidate.get('name', 'Unknown')}")
                    name_col.markdown(f":{colour}[{rec.replace('_',' ').title()}]")

                    st.progress(score / 100, text=f"Composite score: {score}/100")
                    st.markdown(candidate.get("rationale", ""))

        with st.expander("Next Steps"):
            for step in r.get("suggested_next_steps", []):
                st.markdown(f"- {step}")

        st.caption(
            f"Latency: {r.get('latency_ms')} ms | "
            f"Session: `{st.session_state.matching_session_id}` | "
            f"[Langfuse session]({LANGFUSE_HOST}/sessions)"
        )
    else:
        st.info("Add candidates and click Rank Candidates.")

# ── Run ranking ────────────────────────────────────────────────────────────────
if rank_btn:
    # Only pass candidates screened for this job; fall back to all in pool
    relevant = [c for c in pool if c.get("job_id") == job["id"]] or pool
    with st.spinner(f"Ranking {len(relevant)} candidates for {job['title']}..."):
        result = rank_candidates(
            candidates=relevant,
            job=job,
            session_id=st.session_state.matching_session_id,
            langfuse=get_langfuse(),
            bifrost_client=get_bifrost(),
            prompt_version=selected_version,
        )
        st.session_state.matching_result = result
        st.rerun()
