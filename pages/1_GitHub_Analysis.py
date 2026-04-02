"""
pages/1_GitHub_Analysis.py
Analyze a real GitHub profile and infer candidate skills via Bifrost + LLM.
"""
import time
import streamlit as st
from hr_platform.clients import get_bifrost, get_langfuse, get_github_session
from hr_platform.github import build_profile_summary
from hr_platform.ai import analyze_github_profile
from hr_platform.config import LANGFUSE_HOST
from hr_platform.styles import inject_css

st.set_page_config(page_title="GitHub Analysis", page_icon="🐙", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🐙 GitHub Analysis")
    st.markdown("Infer skills and experience from a real GitHub profile.")
    st.markdown("---")
    prompt_version = st.radio(
        "Prompt version",
        ["Latest (production)", "v1", "v2"],
        help="Pick which Langfuse prompt version to use. Check Langfuse after running to see the linked trace.",
    )
    version_map = {"Latest (production)": None, "v1": 1, "v2": 2}
    selected_version = version_map[prompt_version]
    st.markdown("---")
    st.markdown(f"[Langfuse Prompts]({LANGFUSE_HOST}/prompts/hr_github_analysis)")
    st.markdown("[Bifrost Logs](http://localhost:8080)")

# ── Session state defaults ─────────────────────────────────────────────────────
if "github_call_count"     not in st.session_state: st.session_state.github_call_count     = 0
if "github_analysis_result" not in st.session_state: st.session_state.github_analysis_result = None
if "github_profile_summary" not in st.session_state: st.session_state.github_profile_summary = None
if "current_candidate"      not in st.session_state: st.session_state.current_candidate      = None

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("🐙 GitHub Skill Analysis")
st.caption(
    "Fetches real GitHub data (repos, languages, activity) then uses Bifrost → GPT-4o-mini "
    "to infer skills, experience level, and suitability signals. Every call is traced in Langfuse."
)

col_left, col_right = st.columns([1, 1.5])

with col_left:
    st.subheader("GitHub Username")

    username = st.text_input(
        "Enter a GitHub username",
        placeholder="e.g. gvanrossum",
        label_visibility="collapsed",
    )

    st.caption("Try these public profiles:")
    ex_col1, ex_col2, ex_col3 = st.columns(3)
    if ex_col1.button("gvanrossum"):
        username = "gvanrossum"
    if ex_col2.button("mitsuhiko"):
        username = "mitsuhiko"
    if ex_col3.button("antirez"):
        username = "antirez"

    if st.session_state.github_call_count >= 15:
        st.warning("15+ GitHub profiles analyzed this session — GitHub rate limit may apply (60 req/h unauthenticated). Add GITHUB_TOKEN to .env for 5000/h.")

    analyze_btn = st.button("Analyze Profile", type="primary", disabled=not username)

with col_right:
    if st.session_state.github_analysis_result:
        result = st.session_state.github_analysis_result
        if "error" in result and "inferred_skills" not in result:
            st.error(f"Parse error: {result.get('error')}")
            with st.expander("Raw LLM response"):
                st.text(result.get("raw_response", ""))
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("Experience Level", result.get("experience_level", "N/A"))
            m2.metric("Years Estimate",   result.get("years_estimate", "N/A"))
            m3.metric("Confidence",       f"{result.get('confidence', 0):.0%}")

            st.markdown(f"**Domain:** {result.get('primary_domain', 'N/A')}")
            st.markdown(f"**Summary:** {result.get('summary', 'N/A')}")

            skill_col, gap_col = st.columns(2)
            with skill_col:
                with st.expander("Inferred Skills", expanded=True):
                    for s in result.get("inferred_skills", []):
                        st.markdown(f"- {s}")
            with gap_col:
                with st.expander("Strengths & Gaps"):
                    st.markdown("**Strengths**")
                    for s in result.get("strengths", []):
                        st.markdown(f"- {s}")
                    st.markdown("**Gaps**")
                    for g in result.get("gaps", []):
                        st.markdown(f"- {g}")

            st.caption(
                f"Latency: {result.get('latency_ms')} ms | "
                f"Tokens: {result.get('tokens_in')} in / {result.get('tokens_out')} out | "
                f"[Langfuse trace]({LANGFUSE_HOST}/traces/{result.get('trace_id', '')})"
            )
    else:
        st.info("Enter a GitHub username on the left and click Analyze.")

# ── Run analysis ───────────────────────────────────────────────────────────────
if analyze_btn and username:
    with st.status(f"Analyzing {username}...", expanded=True) as status_box:
        try:
            st.write("Fetching GitHub profile...")
            session = get_github_session()
            profile = build_profile_summary(username.strip(), session)
            st.session_state.github_call_count += 1

            st.write(f"Found {profile['repo_count_non_fork']} repos — top languages: {', '.join(profile['top_languages'])}")
            st.write("Sending to Bifrost → GPT-4o-mini for skill inference...")

            result = analyze_github_profile(
                profile_summary=profile,
                candidate_id=username.strip(),
                langfuse=get_langfuse(),
                bifrost_client=get_bifrost(),
                prompt_version=selected_version,
            )

            st.session_state.github_analysis_result = result
            st.session_state.github_profile_summary = profile
            st.session_state.github_result = result  # for Dashboard

            # Build candidate dict for downstream pages
            st.session_state.current_candidate = {
                "name":            profile["user"].get("name") or username,
                "github_username": username.strip(),
                "inferred_skills": result.get("inferred_skills", []),
                "experience_level": result.get("experience_level", "Unknown"),
                "years_estimate":  result.get("years_estimate", "Unknown"),
                "primary_domain":  result.get("primary_domain", "Unknown"),
                "strengths":       result.get("strengths", []),
                "gaps":            result.get("gaps", []),
                "summary":         result.get("summary", ""),
            }

            status_box.update(label="Analysis complete!", state="complete")
            st.rerun()

        except ValueError as e:
            status_box.update(label="Error", state="error")
            st.error(str(e))
        except RuntimeError as e:
            status_box.update(label="GitHub rate limit", state="error")
            st.error(str(e))
        except Exception as e:
            status_box.update(label="Error", state="error")
            st.error(f"Unexpected error: {e}")

# ── Raw data & forward button ──────────────────────────────────────────────────
if st.session_state.github_profile_summary:
    with st.expander("Raw GitHub data (as sent to LLM)"):
        profile = st.session_state.github_profile_summary
        st.markdown(f"**User:** {profile['user']}")
        st.markdown(f"**Language breakdown:** {profile['language_breakdown']}")
        st.markdown(f"**Most starred repos:** {profile['most_starred_repos']}")
        st.markdown(f"**Recent activity events:** {len(profile['recent_activity'])}")

if st.session_state.current_candidate:
    st.divider()
    st.success(
        f"Candidate **{st.session_state.current_candidate['name']}** saved to session. "
        "Head to **Candidate Screening** or **Interview Prep** in the sidebar."
    )
