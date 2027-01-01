"""High-tech industrial UI styling, KPI cards, bold Plotly defaults, and Open-Meteo footer."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "teal": "#0D9488",
    "teal_dark": "#0F766E",
    "slate": "#0F172A",
    "steel": "#1E293B",
    "muted": "#64748B",
    "coral": "#DC2626",
    "amber": "#D97706",
    "sky": "#0284C7",
    "indigo": "#4F46E5",
    "emerald": "#059669",
    "border": "#CBD5E1",
    "bg": "#F1F5F9",
}

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }

    /* Sidebar high-tech dark command rail */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1220 0%, #0F172A 60%, #111C32 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.18);
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0 !important;
    }
    section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
        background-color: #0D9488 !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
        border-radius: 8px;
        margin: 2px 6px;
        padding: 0.45rem 0.7rem;
        transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
        background: rgba(13, 148, 136, 0.22);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
        background: linear-gradient(90deg, rgba(13, 148, 136, 0.42), rgba(2, 132, 199, 0.18));
        border-left: 3px solid #2DD4BF;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {
        font-weight: 600;
        font-size: 0.9rem;
    }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: rgba(15, 23, 42, 0.65) !important;
        border-color: rgba(148, 163, 184, 0.3) !important;
        color: #F8FAFC !important;
    }

    /* Bold technical headings */
    h1 {
        font-weight: 800 !important;
        letter-spacing: -0.025em;
        color: #0F172A;
    }
    h2, h3 {
        font-weight: 700 !important;
        letter-spacing: -0.015em;
        color: #0F172A;
        margin-top: 1.1rem;
    }

    /* Industrial command hero banner */
    .hero-banner {
        position: relative;
        background:
            radial-gradient(circle at 92% 18%, rgba(45, 212, 191, 0.22), transparent 36%),
            linear-gradient(125deg, #0B1220 0%, #0F172A 52%, #0F766E 100%);
        color: #FFFFFF;
        padding: 1.45rem 1.8rem;
        border-radius: 14px;
        border: 1px solid rgba(45, 212, 191, 0.25);
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.14);
        margin-bottom: 1.25rem;
    }
    .hero-eyebrow {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #5EEAD4;
        margin-bottom: 0.35rem;
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        margin: 0 0 0.3rem 0;
        font-size: 1.7rem;
        font-weight: 800 !important;
    }
    .hero-banner p {
        color: #CBD5E1;
        margin: 0;
        font-size: 0.92rem;
    }

    /* Industrial telemetry KPI card */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 3px solid #0D9488;
        border-radius: 10px;
        padding: 0.95rem 1.1rem;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #475569;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.18;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 0.28rem;
    }

    /* Brand mark in sidebar */
    .sidebar-brand {
        padding: 0.4rem 0.6rem 0.9rem 0.6rem;
        border-bottom: 1px solid rgba(148, 163, 184, 0.2);
        margin-bottom: 0.6rem;
    }
    .sidebar-brand-title {
        font-weight: 800;
        font-size: 1.02rem;
        color: #FFFFFF !important;
        letter-spacing: -0.01em;
    }
    .sidebar-brand-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        color: #5EEAD4 !important;
        letter-spacing: 0.06em;
        margin-top: 2px;
    }

    /* Note banner */
    .note-box {
        background: #F0FDFA;
        border: 1px solid #99F6E4;
        border-left: 4px solid #0D9488;
        padding: 0.8rem 1rem;
        border-radius: 8px;
        font-size: 0.86rem;
        color: #134E4A;
        margin: 0.8rem 0;
    }

    /* Status pill */
    .status-pill {
        display: inline-block;
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.35);
        color: #34D399 !important;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.67rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        margin-top: 6px;
    }

    /* Chart frame */
    div[data-testid="stPlotlyChart"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.4rem 0.5rem 0.2rem 0.5rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
    }

    /* Footer */
    .app-footer {
        margin-top: 2.2rem;
        padding-top: 0.85rem;
        border-top: 1px solid #CBD5E1;
        color: #475569;
        font-size: 0.8rem;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
</style>
"""


def inject_css() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">🇩🇪 Climate Intel DE</div>
            <div class="sidebar-brand-sub">16 CAPITALS · 2015–2025</div>
            <span class="status-pill">● POSTGRESQL LIVE</span>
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


def render_kpi(label: str, value: str, subtitle: str = "") -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure, height: int = 400, title: str | None = None) -> go.Figure:
    layout_kwargs: dict = dict(
        template="plotly_white",
        height=height,
        margin=dict(l=24, r=20, t=54 if title else 36, b=28),
        font=dict(family="Inter, sans-serif", color=PALETTE["slate"], size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="closest",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
    )
    if title:
        layout_kwargs["title"] = dict(
            text=f"<b>{title}</b>",
            x=0.01,
            xanchor="left",
            font=dict(family="Inter, sans-serif", size=15, color="#0F172A"),
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0")
    fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0")
    return fig


def render_footer() -> None:
    st.markdown(
        """
        <div class="app-footer">
            <span><strong>Source: Open-Meteo.com</strong> (CC BY 4.0) · SQL-only PostgreSQL warehouse</span>
            <span>Climate & Air Quality Germany · 16 Federal State Capitals</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
