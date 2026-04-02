"""
hr_platform/ai.py
All LLM-powered HR functions.
Every call routes through Bifrost; every trace lands in Langfuse.
"""
from __future__ import annotations

import json
import re
import time

from langfuse import Langfuse
from openai import OpenAI

from .config import BIFROST_MODEL
from .github import format_profile_for_llm


# ── Internal helper ────────────────────────────────────────────────────────────

def _call_bifrost(
    client: OpenAI,
    messages: list[dict],
    trace,
    prompt_obj,
    model: str = BIFROST_MODEL,
) -> tuple[str, float, object]:
    """
    Start a Langfuse generation, call Bifrost, end the generation.
    Returns (answer_text, latency_ms, usage).
    """
    # Strip provider prefix so Langfuse can look up pricing:
    # "openrouter/openai/gpt-4o-mini" → "gpt-4o-mini"
    langfuse_model = model.split("/")[-1]

    generation = trace.generation(
        name="completion",
        model=langfuse_model,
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
            "unit":   "TOKENS",
        },
    )
    return answer, latency_ms, response.usage


def _parse_json_response(text: str) -> dict:
    """
    Extract JSON from a markdown-fenced LLM response.
    Falls back to raw text search if fence is missing.
    Never raises — returns {"error": ..., "raw_response": ...} on failure.
    """
    # Try ```json ... ``` first
    match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try bare {...}
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return {"error": "Could not parse LLM response as JSON", "raw_response": text}


def _get_prompt(langfuse: Langfuse, name: str, fallback: str, version: int | None = None):
    """Fetch a prompt from Langfuse. Return (prompt_obj, system_text)."""
    try:
        kwargs = {"name": name}
        if version is not None:
            kwargs["version"] = version
        obj = langfuse.get_prompt(**kwargs)
        return obj, obj.prompt
    except Exception:
        return None, fallback


# ── Fallback prompt strings (used when Langfuse is unreachable) ────────────────
_FALLBACK_GITHUB = (
    "You are a technical recruiter. Analyze the GitHub profile and return a JSON object "
    "in a ```json block with: inferred_skills (list), experience_level (str), "
    "years_estimate (str), primary_domain (str), strengths (list), gaps (list), "
    "confidence (float 0-1), summary (str)."
)

_FALLBACK_SCREENING = (
    "You are a hiring manager. Screen the candidate against the job. Return JSON in a "
    "```json block with: match_score (int 0-100), recommendation (strong_yes/yes/maybe/no), "
    "skills_matched (list), skills_missing (list), experience_fit (str), "
    "strengths (list), concerns (list), suggested_interview_focus (list), reasoning (str)."
)

_FALLBACK_MATCHING = (
    "You are a talent lead. Rank the candidates for the role. Return JSON in a ```json block "
    "with: ranked_candidates (list of {rank, name, composite_score, hire_recommendation, rationale}), "
    "hiring_panel_summary (str), suggested_next_steps (list)."
)

_FALLBACK_INTERVIEW = (
    "You are a senior interviewer. Generate interview questions. Return JSON in a ```json block "
    "with: technical_questions (list of 3 with question/what_to_look_for/follow_ups/difficulty), "
    "behavioral_questions (list of 2 with question/what_to_look_for), "
    "system_design_prompt (str), red_flags_to_watch_for (list), "
    "estimated_interview_duration_minutes (int)."
)

_FALLBACK_RETENTION = (
    "You are an HR analyst. Assess retention risk. Return JSON in a ```json block "
    "with: risk_level (low/medium/high), risk_score (int 0-100), "
    "primary_risk_factors (list), protective_factors (list), "
    "recommended_actions (list of {action, urgency, owner}), "
    "predicted_flight_window (str), confidence (float), summary (str)."
)


# ── Public AI Functions ────────────────────────────────────────────────────────

def analyze_github_profile(
    profile_summary: dict,
    candidate_id: str,
    langfuse: Langfuse,
    bifrost_client: OpenAI,
    prompt_version: int | None = None,
) -> dict:
    """
    Infer skills and experience level from a GitHub profile summary.
    Traces to Langfuse under feature='github_analysis'.
    """
    prompt_obj, system_text = _get_prompt(
        langfuse, "hr_github_analysis", _FALLBACK_GITHUB, prompt_version
    )

    trace = langfuse.trace(
        name="github-analysis",
        session_id=f"github-{candidate_id}",
        input={"github_username": profile_summary["user"]["login"]},
        metadata={
            "feature":          "github_analysis",
            "candidate_id":     candidate_id,
            "github_username":  profile_summary["user"]["login"],
            "repo_count":       profile_summary["repo_count_non_fork"],
            "top_languages":    profile_summary["top_languages"],
        },
        tags=["hr-platform", "github-analysis"],
    )

    user_text = format_profile_for_llm(profile_summary)
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user",   "content": user_text},
    ]

    answer, latency_ms, usage = _call_bifrost(bifrost_client, messages, trace, prompt_obj)

    result = _parse_json_response(answer)
    result["raw_response"] = answer
    result["latency_ms"]   = round(latency_ms)
    result["tokens_in"]    = usage.prompt_tokens
    result["tokens_out"]   = usage.completion_tokens
    result["trace_id"]     = trace.id

    trace.score(name="skill_confidence",      value=result.get("confidence", 0))
    trace.score(name="inferred_skill_count",  value=len(result.get("inferred_skills", [])))
    trace.score(name="latency_ms",            value=round(latency_ms))
    trace.update(output={"experience_level": result.get("experience_level"),
                         "primary_domain":   result.get("primary_domain")})
    langfuse.flush()
    return result


def screen_candidate(
    candidate: dict,
    job: dict,
    session_id: str,
    langfuse: Langfuse,
    bifrost_client: OpenAI,
    prompt_version: int | None = None,
) -> dict:
    """
    Score a candidate (0-100) against a job description.
    Traces to Langfuse under feature='candidate_screening'.
    """
    prompt_obj, system_text = _get_prompt(
        langfuse, "hr_candidate_screening", _FALLBACK_SCREENING, prompt_version
    )

    trace = langfuse.trace(
        name="candidate-screening",
        session_id=session_id,
        input={"candidate": candidate.get("name"), "job": job["title"]},
        metadata={
            "feature":       "candidate_screening",
            "candidate_id":  candidate.get("github_username", "manual"),
            "job_id":        job["id"],
            "job_title":     job["title"],
            "session_id":    session_id,
        },
        tags=["hr-platform", "screening"],
    )

    user_text = _fmt_screening_input(candidate, job)
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user",   "content": user_text},
    ]

    answer, latency_ms, usage = _call_bifrost(bifrost_client, messages, trace, prompt_obj)

    result = _parse_json_response(answer)
    result["raw_response"] = answer
    result["latency_ms"]   = round(latency_ms)
    result["tokens_in"]    = usage.prompt_tokens
    result["tokens_out"]   = usage.completion_tokens
    result["trace_id"]     = trace.id

    trace.score(name="match_score", value=result.get("match_score", 0))
    trace.score(name="latency_ms",  value=round(latency_ms))
    trace.update(output={"match_score":    result.get("match_score"),
                         "recommendation": result.get("recommendation")})
    langfuse.flush()
    return result


def rank_candidates(
    candidates: list[dict],
    job: dict,
    session_id: str,
    langfuse: Langfuse,
    bifrost_client: OpenAI,
    prompt_version: int | None = None,
) -> dict:
    """
    Rank pre-screened candidates and produce a hiring panel recommendation.
    Traces to Langfuse under feature='job_matching'.
    """
    prompt_obj, system_text = _get_prompt(
        langfuse, "hr_job_matching", _FALLBACK_MATCHING, prompt_version
    )

    trace = langfuse.trace(
        name="job-matching",
        session_id=session_id,
        input={"job": job["title"], "candidate_count": len(candidates)},
        metadata={
            "feature":          "job_matching",
            "job_id":           job["id"],
            "job_title":        job["title"],
            "candidate_count":  len(candidates),
            "session_id":       session_id,
        },
        tags=["hr-platform", "matching"],
    )

    user_text = _fmt_matching_input(candidates, job)
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user",   "content": user_text},
    ]

    answer, latency_ms, usage = _call_bifrost(bifrost_client, messages, trace, prompt_obj)

    result = _parse_json_response(answer)
    result["raw_response"] = answer
    result["latency_ms"]   = round(latency_ms)
    result["tokens_in"]    = usage.prompt_tokens
    result["tokens_out"]   = usage.completion_tokens
    result["trace_id"]     = trace.id

    ranked = result.get("ranked_candidates", [])
    if ranked:
        trace.score(name="top_candidate_score", value=ranked[0].get("composite_score", 0))
    trace.score(name="candidate_count", value=len(candidates))
    trace.score(name="latency_ms",      value=round(latency_ms))
    langfuse.flush()
    return result


def generate_interview_questions(
    candidate: dict,
    job: dict,
    focus_areas: list[str],
    session_id: str,
    langfuse: Langfuse,
    bifrost_client: OpenAI,
    prompt_version: int | None = None,
) -> dict:
    """
    Generate a tailored interview guide for a candidate/job combination.
    Traces to Langfuse under feature='interview_questions'.
    """
    prompt_obj, system_text = _get_prompt(
        langfuse, "hr_interview_questions", _FALLBACK_INTERVIEW, prompt_version
    )

    trace = langfuse.trace(
        name="interview-questions",
        session_id=session_id,
        input={"candidate": candidate.get("name"), "job": job["title"],
               "focus_areas": focus_areas},
        metadata={
            "feature":       "interview_questions",
            "candidate_id":  candidate.get("github_username", "manual"),
            "job_id":        job["id"],
            "focus_areas":   focus_areas,
            "session_id":    session_id,
        },
        tags=["hr-platform", "interview"],
    )

    user_text = _fmt_interview_input(candidate, job, focus_areas)
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user",   "content": user_text},
    ]

    answer, latency_ms, usage = _call_bifrost(bifrost_client, messages, trace, prompt_obj)

    result = _parse_json_response(answer)
    result["raw_response"] = answer
    result["latency_ms"]   = round(latency_ms)
    result["tokens_in"]    = usage.prompt_tokens
    result["tokens_out"]   = usage.completion_tokens
    result["trace_id"]     = trace.id

    q_count = (
        len(result.get("technical_questions", [])) +
        len(result.get("behavioral_questions", []))
    )
    trace.score(name="question_count", value=q_count)
    trace.score(name="latency_ms",     value=round(latency_ms))
    langfuse.flush()
    return result


def analyze_retention_risk(
    employee: dict,
    session_id: str,
    langfuse: Langfuse,
    bifrost_client: OpenAI,
    prompt_version: int | None = None,
) -> dict:
    """
    Assess retention flight risk for an existing employee.
    Traces to Langfuse under feature='retention_risk'.
    """
    prompt_obj, system_text = _get_prompt(
        langfuse, "hr_retention_risk", _FALLBACK_RETENTION, prompt_version
    )

    trace = langfuse.trace(
        name="retention-risk",
        session_id=session_id,
        input={"employee": employee["name"], "role": employee["role"]},
        metadata={
            "feature":       "retention_risk",
            "employee_id":   employee["id"],
            "employee_name": employee["name"],
            "role":          employee["role"],
            "session_id":    session_id,
        },
        tags=["hr-platform", "retention"],
    )

    user_text = _fmt_retention_input(employee)
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user",   "content": user_text},
    ]

    answer, latency_ms, usage = _call_bifrost(bifrost_client, messages, trace, prompt_obj)

    result = _parse_json_response(answer)
    result["raw_response"] = answer
    result["latency_ms"]   = round(latency_ms)
    result["tokens_in"]    = usage.prompt_tokens
    result["tokens_out"]   = usage.completion_tokens
    result["trace_id"]     = trace.id

    risk_map = {"high": 3, "medium": 2, "low": 1}
    trace.score(name="risk_score",         value=result.get("risk_score", 0))
    trace.score(name="risk_level_numeric", value=risk_map.get(result.get("risk_level", "low"), 1))
    trace.score(name="latency_ms",         value=round(latency_ms))
    trace.update(output={"risk_level": result.get("risk_level"),
                         "risk_score": result.get("risk_score")})
    langfuse.flush()
    return result


# ── Input formatters ───────────────────────────────────────────────────────────

def _fmt_screening_input(candidate: dict, job: dict) -> str:
    skills = ", ".join(candidate.get("inferred_skills", candidate.get("skills", [])))
    required = "\n".join(f"  - {s}" for s in job["required_skills"])
    nice = "\n".join(f"  - {s}" for s in job.get("nice_to_have", []))
    return (
        f"=== CANDIDATE ===\n"
        f"Name: {candidate.get('name', 'Unknown')}\n"
        f"Experience Level: {candidate.get('experience_level', 'Unknown')}\n"
        f"Years of Experience: {candidate.get('years_estimate', 'Unknown')}\n"
        f"Primary Domain: {candidate.get('primary_domain', 'Unknown')}\n"
        f"Skills: {skills}\n"
        f"Summary: {candidate.get('summary', 'N/A')}\n\n"
        f"=== JOB ===\n"
        f"Title: {job['title']} ({job.get('level', '')})\n"
        f"Department: {job.get('department', '')}\n"
        f"Min Experience: {job.get('min_years_experience', '?')} years\n"
        f"Description: {job.get('description', '')}\n"
        f"Required Skills:\n{required}\n"
        f"Nice to Have:\n{nice}"
    )


def _fmt_matching_input(candidates: list[dict], job: dict) -> str:
    required = ", ".join(job["required_skills"])
    lines = [
        f"Job: {job['title']} ({job.get('level', '')}) — {job.get('department', '')}",
        f"Required Skills: {required}",
        f"Min Experience: {job.get('min_years_experience', '?')} years",
        "",
    ]
    for i, c in enumerate(candidates, 1):
        sr = c.get("screening_result", {})
        lines += [
            f"--- Candidate {i}: {c.get('name', 'Unknown')} ---",
            f"  Match Score: {sr.get('match_score', 'N/A')}/100",
            f"  Recommendation: {sr.get('recommendation', 'N/A')}",
            f"  Experience Level: {c.get('experience_level', 'N/A')}",
            f"  Skills Matched: {', '.join(sr.get('skills_matched', []))}",
            f"  Skills Missing: {', '.join(sr.get('skills_missing', []))}",
            f"  Strengths: {', '.join(sr.get('strengths', []))}",
            f"  Concerns: {', '.join(sr.get('concerns', []))}",
            f"  Reasoning: {sr.get('reasoning', 'N/A')}",
            "",
        ]
    return "\n".join(lines)


def _fmt_interview_input(candidate: dict, job: dict, focus_areas: list[str]) -> str:
    skills = ", ".join(candidate.get("inferred_skills", candidate.get("skills", [])))
    strengths = ", ".join(candidate.get("strengths", []))
    gaps = ", ".join(candidate.get("gaps", []))
    return (
        f"=== CANDIDATE ===\n"
        f"Name: {candidate.get('name', 'Unknown')}\n"
        f"Experience Level: {candidate.get('experience_level', 'Unknown')}\n"
        f"Primary Domain: {candidate.get('primary_domain', 'Unknown')}\n"
        f"Inferred Skills: {skills}\n"
        f"Strengths: {strengths or 'N/A'}\n"
        f"Gaps: {gaps or 'N/A'}\n\n"
        f"=== JOB ===\n"
        f"Title: {job['title']} ({job.get('level', '')})\n"
        f"Required Skills: {', '.join(job['required_skills'])}\n\n"
        f"=== FOCUS AREAS ===\n"
        + "\n".join(f"  - {f}" for f in focus_areas)
    )


def _fmt_retention_input(employee: dict) -> str:
    skills = ", ".join(employee.get("skills", []))
    overdue = employee.get("promotion_months_overdue", 0)
    return (
        f"Employee: {employee['name']}\n"
        f"Role: {employee['role']}\n"
        f"Tenure: {employee['tenure_years']} years\n"
        f"Recent Performance: {employee['recent_performance']}\n"
        f"Salary Band: {employee['salary_band']}\n"
        f"Promotion Overdue By: {overdue} months\n"
        f"Manager Changes (last 12 months): {employee['manager_changes_12mo']}\n"
        f"Current Skills: {skills}\n"
        f"Recent Activity Signals:\n{employee['recent_activity']}"
    )
