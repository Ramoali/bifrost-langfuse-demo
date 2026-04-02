"""
pages/2_Candidate_Screening.py
Score a candidate against a job description using Bifrost + Langfuse.
"""
import time
import streamlit as st
from hr_platform.clients import get_bifrost, get_langfuse
from hr_platform.ai import screen_candidate
from hr_platform.config import SAMPLE_JOBS, SAMPLE_CANDIDATES, LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(page_title="Candidate Screening", page_icon="📋", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📋 Candidate Screening")
    st.markdown("Score candidate fit against a job description (0–100).")
    st.markdown("---")
    prompt_version = st.radio(
        "Prompt version",
        ["Latest (production)", "v1", "v2", "v3"],
        help="v3 uses an explicit scoring rubric. Compare results in Langfuse Prompt Metrics.",
    )
    version_map = {"Latest (production)": None, "v1": 1, "v2": 2, "v3": 3}
    selected_version = version_map[prompt_version]
    st.markdown("---")
    st.markdown(f"[Langfuse Prompts]({LANGFUSE_HOST}/prompts/hr_candidate_screening)")

# ── Session state ──────────────────────────────────────────────────────────────
if "screening_session_id"  not in st.session_state:
    st.session_state.screening_session_id = f"screening-{int(time.time())}"
if "screening_results"     not in st.session_state: st.session_state.screening_results     = []
if "matching_candidates"   not in st.session_state: st.session_state.matching_candidates   = []

# ── Helpers ────────────────────────────────────────────────────────────────────
REC_COLOUR = {"strong_yes": "green", "yes": "blue", "maybe": "orange", "no": "red"}
REC_EMOJI  = {"strong_yes": "✅", "yes": "👍", "maybe": "🤔", "no": "❌"}

def _rec_badge(rec: str) -> str:
    colour = REC_COLOUR.get(rec, "gray")
    emoji  = REC_EMOJI.get(rec, "")
    return f":{colour}[{emoji} {rec.replace('_', ' ').title()}]"

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("📋 Candidate Screening")
st.caption(
    "Every screening call routes through Bifrost (logged + cost-tracked) and "
    "is traced in Langfuse with the prompt version and match_score attached."
)

col_left, col_right = st.columns([1, 1.5])

with col_left:
    st.subheader("Candidate")
    source_tab, manual_tab = st.tabs(["From GitHub Analysis", "Sample / Manual"])

    with source_tab:
        saved = st.session_state.get("current_candidate")
        if saved:
            st.success(f"**{saved['name']}** ({saved['experience_level']}, {saved['years_estimate']} yrs)")
            st.markdown(f"Domain: {saved['primary_domain']}")
            st.markdown("Skills: " + ", ".join(saved["inferred_skills"][:8]))
            candidate = saved
        else:
            st.warning("Run GitHub Analysis first to load a candidate here.")
            candidate = None

    with manual_tab:
        sample_names = [c["name"] for c in SAMPLE_CANDIDATES]
        choice = st.selectbox("Pick a sample candidate", ["— Select —"] + sample_names)
        if choice != "— Select —":
            candidate = next(c for c in SAMPLE_CANDIDATES if c["name"] == choice)
            st.markdown(f"**{candidate['name']}** — {candidate['experience_level']}, {candidate['years_estimate']} yrs")
            st.markdown(f"Domain: {candidate['primary_domain']}")
            st.markdown("Skills: " + ", ".join(candidate["inferred_skills"][:8]))

    st.subheader("Job")
    job_labels = [f"{j['title']} ({j['level']})" for j in SAMPLE_JOBS]
    job_choice = st.selectbox("Select a job", job_labels)
    job = SAMPLE_JOBS[job_labels.index(job_choice)]
    st.caption(f"Required: {', '.join(job['required_skills'])}")

    screen_btn = st.button(
        "Screen Candidate", type="primary",
        disabled=(candidate is None),
    )

    # Add to matching pool
    if st.session_state.screening_results:
        st.divider()
        st.subheader("Matching Pool")
        st.caption(f"{len(st.session_state.matching_candidates)} candidate(s) added")
        if st.button("Add last result to Matching Pool"):
            last = st.session_state.screening_results[-1]
            already = any(
                m["name"] == last["candidate"]["name"] and m["job_id"] == last["job"]["id"]
                for m in st.session_state.matching_candidates
            )
            if not already and len(st.session_state.matching_candidates) < 5:
                st.session_state.matching_candidates.append({
                    "name":             last["candidate"]["name"],
                    "github_username":  last["candidate"].get("github_username", ""),
                    "experience_level": last["candidate"].get("experience_level", ""),
                    "inferred_skills":  last["candidate"].get("inferred_skills", []),
                    "primary_domain":   last["candidate"].get("primary_domain", ""),
                    "summary":          last["candidate"].get("summary", ""),
                    "job_id":           last["job"]["id"],
                    "screening_result": last["result"],
                })
                st.success("Added to Matching Pool. Go to Job Matching.")
            elif already:
                st.info("Already in pool.")
            else:
                st.warning("Pool is full (max 5 candidates).")

with col_right:
    st.subheader("Screening Result")

    if st.session_state.screening_results:
        last = st.session_state.screening_results[-1]
        r   = last["result"]
        c   = last["candidate"]
        j   = last["job"]

        st.markdown(f"**{c['name']}** vs **{j['title']}**")

        m1, m2, m3 = st.columns(3)
        score = r.get("match_score", 0)
        m1.metric("Match Score", f"{score}/100")
        m2.metric("Recommendation", REC_EMOJI.get(r.get("recommendation", ""), ""))
        m3.metric("Latency", f"{r.get('latency_ms')} ms")

        st.markdown(_rec_badge(r.get("recommendation", "")))
        st.progress(score / 100)
        st.markdown(f"*{r.get('experience_fit', '')}*")

        sk_col, miss_col = st.columns(2)
        with sk_col:
            st.markdown("**Skills Matched**")
            for s in r.get("skills_matched", []):
                st.markdown(f"✅ {s}")
        with miss_col:
            st.markdown("**Skills Missing**")
            for s in r.get("skills_missing", []):
                st.markdown(f"❌ {s}")

        with st.expander("Strengths & Concerns"):
            s_col, c_col = st.columns(2)
            with s_col:
                st.markdown("**Strengths**")
                for s in r.get("strengths", []): st.markdown(f"- {s}")
            with c_col:
                st.markdown("**Concerns**")
                for c_ in r.get("concerns", []): st.markdown(f"- {c_}")

        with st.expander("Interview Focus"):
            for f in r.get("suggested_interview_focus", []):
                st.markdown(f"- {f}")

        with st.expander("Full Reasoning"):
            st.markdown(r.get("reasoning", ""))

        st.caption(
            f"Tokens: {r.get('tokens_in')} in / {r.get('tokens_out')} out | "
            f"Session: `{st.session_state.screening_session_id}` | "
            f"[Trace]({LANGFUSE_HOST}/traces/{r.get('trace_id', '')})"
        )
    else:
        st.info("Select a candidate and job, then click Screen Candidate.")

# ── Run screening ──────────────────────────────────────────────────────────────
if screen_btn and candidate:
    with st.spinner(f"Screening {candidate['name']} for {job['title']}..."):
        result = screen_candidate(
            candidate=candidate,
            job=job,
            session_id=st.session_state.screening_session_id,
            langfuse=get_langfuse(),
            bifrost_client=get_bifrost(),
            prompt_version=selected_version,
        )
        st.session_state.screening_results.append({
            "candidate": candidate,
            "job":       job,
            "result":    result,
        })
        st.rerun()

# ── History ────────────────────────────────────────────────────────────────────
if len(st.session_state.screening_results) > 1:
    st.divider()
    st.subheader("Session History")
    st.caption(
        f"Session `{st.session_state.screening_session_id}` — "
        f"[View all in Langfuse]({LANGFUSE_HOST}/sessions)"
    )
    for entry in reversed(st.session_state.screening_results[:-1]):
        r = entry["result"]
        score = r.get("match_score", 0)
        rec   = r.get("recommendation", "")
        st.markdown(
            f"**{entry['candidate']['name']}** vs **{entry['job']['title']}** — "
            f"Score: {score}/100 {REC_EMOJI.get(rec, '')} {rec}"
        )
