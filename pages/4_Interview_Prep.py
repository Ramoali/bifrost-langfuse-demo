"""
pages/4_Interview_Prep.py
Generate a tailored interview guide based on a candidate's inferred skills.
"""
import time
import streamlit as st
from hr_platform.clients import get_bifrost, get_langfuse
from hr_platform.ai import generate_interview_questions
from hr_platform.config import SAMPLE_JOBS, SAMPLE_CANDIDATES, LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(page_title="Interview Prep", page_icon="🎤", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🎤 Interview Prep")
    st.markdown("Generate a tailored interview guide for a candidate.")
    st.markdown("---")
    prompt_version = st.radio(
        "Prompt version",
        ["Latest (production)", "v1 (no coding exercise)", "v2 (+ coding exercise)"],
    )
    version_map = {
        "Latest (production)": None,
        "v1 (no coding exercise)": 1,
        "v2 (+ coding exercise)": 2,
    }
    selected_version = version_map[prompt_version]
    st.markdown("---")
    st.markdown(f"[Langfuse Traces]({LANGFUSE_HOST}/traces)")

FOCUS_OPTIONS = [
    "System Design", "Algorithms & Data Structures", "Databases",
    "APIs & Integration", "DevOps & Infrastructure",
    "Team Leadership & Collaboration", "Code Review & Quality", "Testing",
]

DIFFICULTY_COLOUR = {"easy": "green", "medium": "orange", "hard": "red"}

# ── Session state ──────────────────────────────────────────────────────────────
if "interview_result"     not in st.session_state: st.session_state.interview_result     = None
if "interview_session_id" not in st.session_state:
    st.session_state.interview_session_id = f"interview-{int(time.time())}"

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("🎤 Interview Preparation")
st.caption(
    "Generates a full interview guide: technical questions, behavioral questions, "
    "a system design scenario, and red flags — tailored to the candidate's actual skills."
)

col_left, col_right = st.columns([1, 1.8])

with col_left:
    st.subheader("Candidate")

    source = st.radio("Candidate source", ["From GitHub Analysis", "Sample Candidate"])

    if source == "From GitHub Analysis":
        candidate = st.session_state.get("current_candidate")
        if candidate:
            st.success(f"**{candidate['name']}** — {candidate['experience_level']}")
            st.caption("Skills: " + ", ".join(candidate["inferred_skills"][:6]))
        else:
            st.warning("No candidate loaded. Run GitHub Analysis first or use a sample.")
            candidate = None
    else:
        names = [c["name"] for c in SAMPLE_CANDIDATES]
        choice = st.selectbox("Select sample", names)
        candidate = next(c for c in SAMPLE_CANDIDATES if c["name"] == choice)
        st.caption(f"{candidate['experience_level']} — {candidate['primary_domain']}")

    st.subheader("Job")
    job_labels = [f"{j['title']} ({j['level']})" for j in SAMPLE_JOBS]
    job_choice = st.selectbox("Select job", job_labels)
    job = SAMPLE_JOBS[job_labels.index(job_choice)]

    st.subheader("Focus Areas")
    focus_areas = st.multiselect(
        "Select 1–3 areas to probe",
        FOCUS_OPTIONS,
        default=["System Design", "Databases"],
        max_selections=3,
    )

    generate_btn = st.button(
        "Generate Interview Guide",
        type="primary",
        disabled=(candidate is None or not focus_areas),
    )

with col_right:
    st.subheader("Interview Guide")

    if st.session_state.interview_result:
        result = st.session_state.interview_result

        if "error" in result and "technical_questions" not in result:
            st.error(result.get("error"))
            st.text(result.get("raw_response", ""))
        else:
            t1, t2, t3, t4 = st.tabs([
                "Technical Questions",
                "Behavioral Questions",
                "System Design",
                "Red Flags",
            ])

            with t1:
                for q in result.get("technical_questions", []):
                    diff = q.get("difficulty", "medium")
                    colour = DIFFICULTY_COLOUR.get(diff, "gray")
                    with st.expander(f":{colour}[{diff.upper()}] {q.get('question', '')}"):
                        st.markdown(f"*What to look for:* {q.get('what_to_look_for', '')}")
                        st.markdown("**Follow-up questions:**")
                        for fu in q.get("follow_ups", []):
                            st.markdown(f"- {fu}")

            with t2:
                for q in result.get("behavioral_questions", []):
                    with st.expander(q.get("question", "")):
                        st.markdown(f"*What to look for:* {q.get('what_to_look_for', '')}")

            with t3:
                scenario = result.get("system_design_prompt", "")
                if scenario:
                    st.markdown(scenario)
                coding = result.get("coding_exercise")
                if coding:
                    st.divider()
                    st.markdown("**Coding Exercise**")
                    st.markdown(f"*Problem:* {coding.get('problem_statement', '')}")
                    st.markdown(f"*Constraints:* {coding.get('constraints', '')}")
                    st.markdown(f"*Expected approach:* {coding.get('expected_approach', '')}")
                    st.caption(f"Time limit: {coding.get('time_limit_minutes', '?')} minutes")

            with t4:
                st.markdown("Watch for these warning signs:")
                for flag in result.get("red_flags_to_watch_for", []):
                    st.markdown(f"- {flag}")

            st.caption(
                f"Estimated duration: {result.get('estimated_interview_duration_minutes', '?')} min | "
                f"Latency: {result.get('latency_ms')} ms | "
                f"[Trace]({LANGFUSE_HOST}/traces/{result.get('trace_id', '')})"
            )
    else:
        st.info("Configure the candidate and focus areas, then click Generate.")

# ── Run generation ─────────────────────────────────────────────────────────────
if generate_btn and candidate and focus_areas:
    with st.spinner(f"Generating interview guide for {candidate['name']}..."):
        result = generate_interview_questions(
            candidate=candidate,
            job=job,
            focus_areas=focus_areas,
            session_id=st.session_state.interview_session_id,
            langfuse=get_langfuse(),
            bifrost_client=get_bifrost(),
            prompt_version=selected_version,
        )
        st.session_state.interview_result = result
        st.rerun()
