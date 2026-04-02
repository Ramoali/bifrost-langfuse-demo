"""
hr_platform/styles.py
Shared CSS injection for a consistent, professional UI.
"""
import streamlit as st

_CSS = """
<style>
/* ── Global font & background ─────────────────────── */
html, body, [class*="css"] {
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
}

/* ── Metric cards ─────────────────────────────────── */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
[data-testid="stMetricValue"] {
    font-size: 1.6rem !important;
    font-weight: 700 !important;
    color: #1e293b !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* ── Progress bars ────────────────────────────────── */
[data-testid="stProgress"] > div > div {
    border-radius: 99px;
}

/* ── Container borders ────────────────────────────── */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px !important;
    border-color: #e2e8f0 !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.05) !important;
}

/* ── Tabs ─────────────────────────────────────────── */
[data-testid="stTabs"] [role="tab"] {
    font-weight: 600;
    border-radius: 8px 8px 0 0;
}
[data-testid="stTabs"] [aria-selected="true"] {
    background: #eff6ff;
    color: #2563eb;
}

/* ── Sidebar ──────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%) !important;
}
[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] a {
    color: #93c5fd !important;
}
[data-testid="stSidebar"] hr {
    border-color: #334155 !important;
}

/* ── Primary buttons ──────────────────────────────── */
[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    border: none;
    border-radius: 8px;
    font-weight: 600;
    letter-spacing: 0.01em;
    padding: 0.45rem 1.2rem;
    box-shadow: 0 2px 6px rgba(37,99,235,0.35);
    transition: all 0.15s ease;
}
[data-testid="stButton"] > button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(37,99,235,0.45);
}

/* ── Expanders ────────────────────────────────────── */
[data-testid="stExpander"] {
    border-radius: 10px !important;
    border: 1px solid #e2e8f0 !important;
}

/* ── Code / caption ───────────────────────────────── */
[data-testid="stCaption"] {
    color: #94a3b8 !important;
}

/* ── Alert / info boxes ───────────────────────────── */
[data-testid="stAlert"] {
    border-radius: 10px !important;
}
</style>
"""


def inject_css() -> None:
    """Call at the top of each page to apply the shared stylesheet."""
    st.markdown(_CSS, unsafe_allow_html=True)


def stat_card(label: str, value: str, delta: str = "", colour: str = "#2563eb") -> str:
    """Return an HTML stat card for use in st.markdown(unsafe_allow_html=True)."""
    delta_html = f"<div style='font-size:0.75rem;color:#64748b;margin-top:2px'>{delta}</div>" if delta else ""
    return f"""
    <div style='
        background:linear-gradient(135deg,#f8fafc,#f1f5f9);
        border:1px solid #e2e8f0;
        border-left:4px solid {colour};
        border-radius:12px;
        padding:16px 20px;
        box-shadow:0 1px 3px rgba(0,0,0,0.06);
        margin-bottom:12px;
    '>
        <div style='font-size:0.72rem;font-weight:600;color:#64748b;text-transform:uppercase;letter-spacing:0.07em'>{label}</div>
        <div style='font-size:1.7rem;font-weight:800;color:#1e293b;margin-top:4px'>{value}</div>
        {delta_html}
    </div>"""
