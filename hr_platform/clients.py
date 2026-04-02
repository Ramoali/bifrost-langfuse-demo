"""
hr_platform/clients.py
Singleton client factories for Bifrost, Langfuse, and GitHub.
Use @st.cache_resource in Streamlit pages; call directly in scripts.
"""
import requests
import streamlit as st
from openai import OpenAI
from langfuse import Langfuse

from .config import (
    BIFROST_BASE_URL,
    LANGFUSE_HOST,
    LANGFUSE_PUBLIC_KEY,
    LANGFUSE_SECRET_KEY,
    GITHUB_TOKEN,
    GITHUB_API_BASE,
)


@st.cache_resource
def get_bifrost() -> OpenAI:
    """OpenAI-compatible client pointed at Bifrost gateway."""
    return OpenAI(base_url=BIFROST_BASE_URL, api_key="dummy")


@st.cache_resource
def get_langfuse() -> Langfuse:
    """Langfuse observability client."""
    return Langfuse(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST,
    )


@st.cache_resource
def get_github_session() -> requests.Session:
    """Requests session for GitHub REST API calls."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "hr-talent-platform/1.0",
        "Accept": "application/vnd.github.v3+json",
    })
    if GITHUB_TOKEN:
        session.headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    session.request = _wrap_timeout(session.request)
    return session


def _wrap_timeout(original_request):
    """Inject a default 10s timeout on every GitHub request."""
    def request_with_timeout(method, url, **kwargs):
        kwargs.setdefault("timeout", 10)
        return original_request(method, url, **kwargs)
    return request_with_timeout


def check_services() -> dict:
    """
    Ping Bifrost and Langfuse to confirm they are reachable.
    Returns {"bifrost": bool, "langfuse": bool}.
    """
    status = {"bifrost": False, "langfuse": False}
    try:
        requests.get("http://localhost:8080/", timeout=3)
        status["bifrost"] = True
    except Exception:
        pass
    try:
        requests.get(LANGFUSE_HOST, timeout=3)
        status["langfuse"] = True
    except Exception:
        pass
    return status


def get_bifrost_plain() -> OpenAI:
    """Non-cached version for use in plain scripts (not Streamlit)."""
    return OpenAI(base_url=BIFROST_BASE_URL, api_key="dummy")


def get_langfuse_plain() -> Langfuse:
    """Non-cached version for use in plain scripts (not Streamlit)."""
    return Langfuse(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST,
    )
