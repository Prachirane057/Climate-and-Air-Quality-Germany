"""Ultra-premium dark command-center UI system for Climate Intel DE."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "cyan": "#22D3EE",
    "teal": "#2DD4BF",
    "emerald": "#34D399",
    "amber": "#FBBF24",
    "orange": "#FB923C",
    "coral": "#F87171",
    "rose": "#FB7185",
    "indigo": "#818CF8",
    "sky": "#38BDF8",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "grid": "rgba(148, 163, 184, 0.14)",
    "panel": "rgba(13, 21, 38, 0.85)",
}

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700;800&display=swap');

    @keyframes pulseDot {
        0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.7); }
        50% { opacity: 0.75; box-shadow: 0 0 0 6px rgba(52, 211, 153, 0); }
    }

    @keyframes shimmerBorder {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #F1F5F9;
    }

    /* Atmospheric deep-space command background */
    .stApp {
        background:
            radial-gradient(circle at 12% 8%, rgba(45, 212, 191, 0.13), transparent 34%),
            radial-gradient(circle at 88% 12%, rgba(56, 189, 248, 0.12), transparent 36%),
            radial-gradient(circle at 75% 88%, rgba(129, 140, 248, 0.10), transparent 35%),
            linear-gradient(180deg, #050A14 0%, #070E1C 50%, #050912 100%);
    }

    /* Clean top header chrome */
    header[data-testid="stHeader"] {
        background: rgba(5, 10, 20, 0.72) !important;
        backdrop-filter: blur(12px);
        border-bottom: 1px solid rgba(148, 163, 184, 0.10);
    }

    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.8rem;
        max-width: 1420px;
    }

    /* Glassmorphic obsidian sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(7, 13, 27, 0.98) 0%, rgba(10, 18, 34, 0.98) 100%);
        border-right: 1px solid rgba(45, 212, 191, 0.18);
        box-shadow: 4px 0 28px rgba(0, 0, 0, 0.35);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavSectionHeader"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.66rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.14em !important;
        text-transform: uppercase !important;
        color: #64748B !important;
        padding-top: 0.65rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
        border-radius: 10px;
        margin: 3px 8px;
        padding: 0.5rem 0.75rem;
        border: 1px solid transparent;
        transition: all 0.18s ease;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
        background: rgba(45, 212, 191, 0.10);
        border-color: rgba(45, 212, 191, 0.25);
        transform: translateX(2px);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
        background: linear-gradient(90deg, rgba(45, 212, 191, 0.24) 0%, rgba(56, 189, 248, 0.10) 100%);
        border: 1px solid rgba(45, 212, 191, 0.45);
        box-shadow: 0 0 18px rgba(45, 212, 191, 0.14);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {
        font-weight: 600 !important;
        font-size: 0.89rem !important;
        color: #E2E8F0 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {
        color: #5EEAD4 !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
        background: linear-gradient(135deg, #0D9488, #0284C7) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 600 !important;
    }

    /* Sidebar brand mark */
    .sidebar-brand {
        padding: 0.55rem 0.7rem 1rem 0.7rem;
        border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        margin-bottom: 0.75rem;
    }
    .sidebar-brand-row {
        display: flex;
        align-items: center;
        gap: 0.55rem;
    }
    .brand-badge {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background: linear-gradient(135deg, #2DD4BF, #0284C7);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 0.9rem;
        color: #04101B;
        box-shadow: 0 0 16px rgba(45, 212, 191, 0.45);
    }
    .sidebar-brand-title {
        font-weight: 800;
        font-size: 1.02rem;
        color: #F8FAFC !important;
        letter-spacing: -0.02em;
        line-height: 1.1;
    }
    .sidebar-brand-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.63rem;
        color: #38BDF8 !important;
        letter-spacing: 0.1em;
        margin-top: 2px;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.35);
        color: #6EE7B7 !important;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.64rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
        margin-top: 0.6rem;
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #34D399;
        animation: pulseDot 2s infinite;
    }

    /* Bold typographic hierarchy */
    h1 {
        font-weight: 800 !important;
        letter-spacing: -0.03em !important;
        color: #F8FAFC !important;
    }
    h2, h3 {
        font-weight: 800 !important;
        letter-spacing: -0.02em !important;
        color: #F1F5F9 !important;
    }

    /* Luminous aurora hero banner */
    .hero-banner {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(circle at 88% 20%, rgba(45, 212, 191, 0.28), transparent 40%),
            radial-gradient(circle at 18% 120%, rgba(56, 189, 248, 0.20), transparent 45%),
            linear-gradient(135deg, rgba(13, 21, 38, 0.96) 0%, rgba(15, 29, 53, 0.94) 55%, rgba(11, 56, 62, 0.92) 100%);
        padding: 1.55rem 1.9rem;
        border-radius: 16px;
        border: 1px solid rgba(45, 212, 191, 0.32);
        box-shadow:
            0 16px 40px rgba(0, 0, 0, 0.42),
            inset 0 1px 0 rgba(255, 255, 255, 0.08);
        margin-bottom: 1.35rem;
    }
    .hero-banner::after {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: linear-gradient(90deg, transparent, #2DD4BF, #38BDF8, #818CF8, transparent);
        background-size: 200% 100%;
        animation: shimmerBorder 6s ease infinite;
    }
    .hero-eyebrow {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #5EEAD4;
        margin-bottom: 0.4rem;
    }
    .hero-banner h1 {
        background: linear-gradient(90deg, #FFFFFF 0%, #BAE6FD 55%, #5EEAD4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 0.35rem 0;
        font-size: 1.95rem;
        font-weight: 800 !important;
    }
    .hero-banner p {
        color: #CBD5E1;
        margin: 0;
        font-size: 0.94rem;
        max-width: 900px;
    }

    /* Glassmorphic telemetry KPI cards */
    .kpi-card {
        position: relative;
        background: linear-gradient(160deg, rgba(15, 25, 46, 0.88) 0%, rgba(10, 17, 32, 0.92) 100%);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
        backdrop-filter: blur(10px);
        transition: all 0.2s ease;
        height: 100%;
        overflow: hidden;
    }
    .kpi-card::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: var(--accent, linear-gradient(90deg, #2DD4BF, #38BDF8));
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: rgba(45, 212, 191, 0.45);
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.42), 0 0 20px rgba(45, 212, 191, 0.12);
    }
    .kpi-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: #94A3B8;
        margin-bottom: 0.45rem;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.72rem;
        font-weight: 800;
        color: #F8FAFC;
        line-height: 1.12;
        letter-spacing: -0.02em;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #94A3B8;
        margin-top: 0.35rem;
    }

    /* Callout note */
    .note-box {
        background: linear-gradient(90deg, rgba(13, 148, 136, 0.14), rgba(2, 132, 199, 0.08));
        border: 1px solid rgba(45, 212, 191, 0.30);
        border-left: 4px solid #2DD4BF;
        padding: 0.85rem 1.1rem;
        border-radius: 10px;
        font-size: 0.87rem;
        color: #CCFBF1;
        margin: 0.85rem 0;
    }

    /* Elevated dark chart frames */
    div[data-testid="stPlotlyChart"] {
        background: linear-gradient(180deg, rgba(13, 21, 38, 0.90) 0%, rgba(10, 16, 30, 0.94) 100%);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 0.55rem 0.65rem 0.3rem 0.65rem;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.30);
        transition: border-color 0.2s ease;
    }
    div[data-testid="stPlotlyChart"]:hover {
        border-color: rgba(45, 212, 191, 0.35);
    }

    /* Styled dataframes */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    }

    /* Premium buttons & downloads */
    .stDownloadButton > button,
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0D9488 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(94, 234, 212, 0.35) !important;
        border-radius: 9px !important;
        font-weight: 700 !important;
        letter-spacing: 0.01em !important;
        box-shadow: 0 4px 16px rgba(13, 148, 136, 0.28) !important;
        transition: all 0.18s ease !important;
    }
    .stDownloadButton > button:hover,
    .stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 22px rgba(45, 212, 191, 0.42) !important;
    }

    /* Polished selects & controls */
    [data-baseweb="select"] > div {
        background-color: rgba(13, 21, 38, 0.88) !important;
        border-color: rgba(148, 163, 184, 0.25) !important;
        border-radius: 9px !important;
    }

    /* Footer */
    .app-footer {
        margin-top: 2.5rem;
        padding: 0.95rem 0.2rem 0 0.2rem;
        border-top: 1px solid rgba(148, 163, 184, 0.16);
        color: #94A3B8;
        font-size: 0.78rem;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .app-footer strong {
        color: #5EEAD4;
    }
</style>
"""

ACCENTS = {
    "teal": "linear-gradient(90deg, #2DD4BF, #38BDF8)",
    "coral": "linear-gradient(90deg, #FB7185, #F97316)",
    "amber": "linear-gradient(90deg, #FBBF24, #F97316)",
    "emerald": "linear-gradient(90deg, #34D399, #2DD4BF)",
    "indigo": "linear-gradient(90deg, #818CF8, #38BDF8)",
}


def inject_css() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-row">
                <div class="brand-badge">DE</div>
                <div>
                    <div class="sidebar-brand-title">Climate Intel DE</div>
                    <div class="sidebar-brand-sub">16 CAPITALS · 2015–2025</div>
                </div>
            </div>
            <div class="status-pill"><span class="status-dot"></span>POSTGRESQL LIVE</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str, eyebrow: str = "ENVIRONMENTAL TELEMETRY · GERMANY") -> None:
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-eyebrow">{eyebrow}</div>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi(label: str, value: str, subtitle: str = "", accent: str = "teal") -> None:
    grad = ACCENTS.get(accent, ACCENTS["teal"])
    st.markdown(
        f"""
        <div class="kpi-card" style="--accent: {grad};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure, height: int = 410, title: str | None = None) -> go.Figure:
    layout_kwargs: dict = dict(
        template="plotly_dark",
        height=height,
        margin=dict(l=24, r=20, t=58 if title else 34, b=28),
        font=dict(family="Inter, sans-serif", color="#E2E8F0", size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#CBD5E1", size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#2DD4BF",
            font=dict(family="Inter, sans-serif", color="#F8FAFC", size=12),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15, 23, 42, 0.42)",
    )
    if title:
        layout_kwargs["title"] = dict(
            text=f"<b>{title}</b>",
            x=0.01,
            xanchor="left",
            font=dict(family="Inter, sans-serif", size=15.5, color="#F8FAFC"),
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(showgrid=True, gridcolor=PALETTE["grid"], zerolinecolor="rgba(148,163,184,0.28)")
    fig.update_yaxes(showgrid=True, gridcolor=PALETTE["grid"], zerolinecolor="rgba(148,163,184,0.28)")
    return fig


def render_footer() -> None:
    st.markdown(
        """
        <div class="app-footer">
            <span><strong>Source: Open-Meteo.com</strong> (CC BY 4.0) · SQL-only PostgreSQL warehouse</span>
            <span>Climate Intel DE · 16 German Federal State Capitals · 2015–2025</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
