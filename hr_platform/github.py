"""
hr_platform/github.py
GitHub REST API integration for skill inference.
No LLM calls here — pure HTTP I/O and data normalisation.
Unauthenticated: 60 req/h. Set GITHUB_TOKEN in .env for 5000 req/h.
"""
from __future__ import annotations

from datetime import datetime, timezone

import requests

from .config import GITHUB_API_BASE


# ── Public API ─────────────────────────────────────────────────────────────────

def build_profile_summary(username: str, session: requests.Session) -> dict:
    """
    Fetch all GitHub data for a username and return a single enriched dict
    ready to be passed to ai.analyze_github_profile().
    """
    warnings = []

    user = fetch_user_profile(username, session)

    try:
        repos = fetch_repos(username, session)
    except Exception as exc:
        repos = []
        warnings.append(f"Could not fetch repos: {exc}")

    try:
        activity = fetch_recent_activity(username, session)
    except Exception as exc:
        activity = []
        warnings.append(f"Could not fetch activity: {exc}")

    language_breakdown = _aggregate_languages(repos)
    top_languages = sorted(language_breakdown, key=language_breakdown.get, reverse=True)[:5]
    non_fork_repos = [r for r in repos if not r["is_fork"]]
    most_starred = sorted(non_fork_repos, key=lambda r: r["stargazers_count"], reverse=True)[:3]

    return {
        "user": user,
        "repos": repos,
        "language_breakdown": language_breakdown,
        "recent_activity": activity,
        "repo_count_non_fork": len(non_fork_repos),
        "top_languages": top_languages,
        "most_starred_repos": [r["name"] for r in most_starred],
        "warnings": warnings,
    }


def fetch_user_profile(username: str, session: requests.Session) -> dict:
    """GET /users/{username}"""
    resp = session.get(f"{GITHUB_API_BASE}/users/{username}")
    if resp.status_code == 404:
        raise ValueError(f"GitHub user '{username}' not found.")
    if resp.status_code in (403, 429):
        raise RuntimeError("GitHub API rate limit reached — wait a minute and retry.")
    resp.raise_for_status()
    data = resp.json()
    return {
        "login":        data.get("login", username),
        "name":         data.get("name"),
        "bio":          data.get("bio"),
        "location":     data.get("location"),
        "company":      data.get("company"),
        "public_repos": data.get("public_repos", 0),
        "followers":    data.get("followers", 0),
        "following":    data.get("following", 0),
        "created_at":   data.get("created_at", ""),
        "hireable":     data.get("hireable"),
        "blog":         data.get("blog"),
        "account_age_years": _years_since(data.get("created_at", "")),
    }


def fetch_repos(username: str, session: requests.Session, max_repos: int = 30) -> list[dict]:
    """GET /users/{username}/repos — sorted by most recently pushed."""
    resp = session.get(
        f"{GITHUB_API_BASE}/users/{username}/repos",
        params={"sort": "pushed", "direction": "desc", "per_page": max_repos},
    )
    resp.raise_for_status()
    repos = []
    for r in resp.json():
        # Skip empty forks with zero size
        if r.get("fork") and r.get("size", 0) == 0:
            continue
        repos.append({
            "name":             r.get("name", ""),
            "description":      (r.get("description") or "")[:120],
            "language":         r.get("language"),
            "stargazers_count": r.get("stargazers_count", 0),
            "forks_count":      r.get("forks_count", 0),
            "pushed_at":        r.get("pushed_at", ""),
            "topics":           r.get("topics", []),
            "is_fork":          r.get("fork", False),
            "size_kb":          r.get("size", 0),
        })
    return repos


def fetch_recent_activity(username: str, session: requests.Session, max_events: int = 20) -> list[dict]:
    """GET /users/{username}/events/public — simplified event list."""
    resp = session.get(
        f"{GITHUB_API_BASE}/users/{username}/events/public",
        params={"per_page": max_events},
    )
    if resp.status_code == 404:
        return []
    resp.raise_for_status()
    events = []
    for e in resp.json():
        events.append({
            "type":       e.get("type", ""),
            "repo":       e.get("repo", {}).get("name", ""),
            "created_at": e.get("created_at", ""),
        })
    return events


# ── Internal helpers ───────────────────────────────────────────────────────────

def _aggregate_languages(repos: list[dict]) -> dict[str, int]:
    """Count how many repos use each language (frequency, not byte count)."""
    counts: dict[str, int] = {}
    for repo in repos:
        lang = repo.get("language")
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))


def _years_since(iso_date: str) -> float:
    """Return years elapsed since an ISO8601 date string."""
    if not iso_date:
        return 0.0
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        return round(delta.days / 365.25, 1)
    except Exception:
        return 0.0


def format_profile_for_llm(summary: dict) -> str:
    """
    Render profile_summary as a structured text block for the LLM user message.
    Keeps token usage lean — no full repo payloads.
    """
    u = summary["user"]
    lines = [
        f"GitHub Username: {u['login']}",
        f"Display Name: {u.get('name') or 'N/A'}",
        f"Bio: {u.get('bio') or 'N/A'}",
        f"Account Age: {u['account_age_years']} years",
        f"Public Repos (non-fork): {summary['repo_count_non_fork']}",
        f"Followers: {u['followers']}",
        f"Top Languages: {', '.join(summary['top_languages']) or 'N/A'}",
        f"Language Breakdown: {_fmt_breakdown(summary['language_breakdown'])}",
        f"Most Starred Repos: {', '.join(summary['most_starred_repos']) or 'N/A'}",
        "",
        "Recent Activity (last 20 events):",
    ]
    for event in summary["recent_activity"][:20]:
        lines.append(f"  {event['type']} on {event['repo']}")

    lines += ["", "Repository Overview (up to 15 repos):"]
    for repo in summary["repos"][:15]:
        desc = repo["description"] or "no description"
        topics = ", ".join(repo["topics"][:5]) if repo["topics"] else ""
        fork_flag = " [fork]" if repo["is_fork"] else ""
        lang = repo["language"] or "?"
        lines.append(
            f"  {repo['name']}{fork_flag} | lang={lang} | "
            f"stars={repo['stargazers_count']} | {desc}"
            + (f" | topics: {topics}" if topics else "")
        )

    if summary.get("warnings"):
        lines += ["", "Data warnings: " + "; ".join(summary["warnings"])]

    return "\n".join(lines)


def _fmt_breakdown(breakdown: dict) -> str:
    return ", ".join(f"{lang}: {count}" for lang, count in list(breakdown.items())[:10])
