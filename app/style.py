"""Enterprise high-tech UI system for Climate Intel DE.

Uses IBM Plex Sans / IBM Plex Mono typography, a refined dark command sidebar
with Material icons, airy light gray / soft translucent navy chart panels, and
collision-free chart legends placed cleanly below every plot.
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "navy": "#0F172A",
    "navy_mid": "#1E3A5F",
    "blue": "#0284C7",
    "teal": "#0D9488",
    "emerald": "#059669",
    "amber": "#D97706",
    "coral": "#DC2626",
    "indigo": "#4F46E5",
    "muted": "#64748B",
    "border": "rgba(15, 23, 42, 0.10)",
    "grid": "rgba(30, 58, 95, 0.10)",
    # Light gray / soft light navy with subtle transparency for charts
    "chart_paper": "rgba(241, 245, 249, 0.65)",
    "chart_plot": "rgba(226, 234, 246, 0.42)",
}

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

    @keyframes pulseDot {
        0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.65); }
        50% { opacity: 0.78; box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
    }

    html, body, [class*="css"], .stApp {
        font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp input, .stApp select, .stApp textarea, .stApp button {
        font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    /* Preserve Streamlit's Material Symbols icon font (prevents raw ligature text!) */
    [data-testid="stIconMaterial"],
    span[data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-symbols-outlined,
    span[translate="no"] {
        font-family: 'Material Symbols Rounded', 'Material Symbols Outlined' !important;
        font-weight: normal !important;
        font-style: normal !important;
        letter-spacing: normal !important;
        text-transform: none !important;
        -webkit-font-smoothing: antialiased;
    }

    /* Airy enterprise canvas with subtle cool navy-blue radial tint */
    .stApp {
        background:
            radial-gradient(circle at 8% 4%, rgba(14, 165, 233, 0.08), transparent 34%),
            radial-gradient(circle at 92% 6%, rgba(13, 148, 136, 0.07), transparent 32%),
            linear-gradient(180deg, #F8FAFC 0%, #F1F5FA 100%);
        color: #0F172A;
    }

    /* Sleek translucent header bar */
    header[data-testid="stHeader"] {
        background: rgba(248, 250, 252, 0.85) !important;
        backdrop-filter: blur(12px);
        border-bottom: 1px solid rgba(15, 23, 42, 0.07);
        height: 3.2rem;
    }

    .block-container {
        /* Generous top clearance so the hero banner's top corners are never clipped by stHeader */
        padding-top: 4.5rem !important;
        padding-bottom: 2.8rem;
        max-width: 1420px;
    }

    /* Deep slate navigation rail for crisp contrast & executive structure */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1526 0%, #102038 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.16);
        box-shadow: 3px 0 22px rgba(15, 23, 42, 0.12);
    }
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #E2E8F0 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavSectionHeader"] {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.65rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.13em !important;
        text-transform: uppercase !important;
        color: #7C92B0 !important;
        padding-top: 0.7rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
        border-radius: 9px;
        margin: 3px 8px;
        padding: 0.48rem 0.72rem;
        border: 1px solid transparent;
        display: flex;
        align-items: center;
        gap: 0.55rem;
        transition: all 0.16s ease;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
        background: rgba(56, 189, 248, 0.12);
        border-color: rgba(56, 189, 248, 0.24);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
        background: linear-gradient(90deg, rgba(2, 132, 199, 0.30) 0%, rgba(13, 148, 136, 0.18) 100%);
        border: 1px solid rgba(56, 189, 248, 0.45);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span:not([data-testid="stIconMaterial"]):not([translate="no"]) {
        font-family: 'IBM Plex Sans', sans-serif !important;
        font-weight: 500 !important;
        font-size: 0.86rem !important;
        color: #E2E8F0 !important;
        white-space: nowrap !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"],
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span[translate="no"] {
        font-size: 1.12rem !important;
        color: #94A3B8 !important;
        flex-shrink: 0;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span:not([data-testid="stIconMaterial"]):not([translate="no"]) {
        color: #7DD3FC !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"],
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span[translate="no"] {
        color: #38BDF8 !important;
    }
    section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
        background: #0284C7 !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 500 !important;
    }
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: rgba(15, 23, 42, 0.62) !important;
        border-color: rgba(148, 163, 184, 0.28) !important;
        color: #F8FAFC !important;
    }

    /* Sidebar brand block */
    .sidebar-brand {
        padding: 0.55rem 0.7rem 1rem 0.7rem;
        border-bottom: 1px solid rgba(148, 163, 184, 0.18);
        margin-bottom: 0.7rem;
    }
    .sidebar-brand-row {
        display: flex;
        align-items: center;
        gap: 0.6rem;
    }
    .brand-badge {
        width: 34px;
        height: 34px;
        border-radius: 9px;
        background: linear-gradient(135deg, #7DD3FC 0%, #2DD4BF 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'IBM Plex Mono', monospace !important;
        font-weight: 700;
        font-size: 0.86rem;
        color: #061325;
        box-shadow: 0 0 18px rgba(125, 211, 252, 0.55);
    }
    .sidebar-brand-title {
        font-weight: 700;
        font-size: 1rem;
        color: #F0F9FF !important;
        text-shadow: 0 0 12px rgba(125, 211, 252, 0.35);
        letter-spacing: -0.01em;
        line-height: 1.15;
    }
    .sidebar-brand-sub {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.62rem;
        color: #7DD3FC !important;
        letter-spacing: 0.09em;
        margin-top: 2px;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(52, 211, 153, 0.38);
        color: #6EE7B7 !important;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.63rem;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
        margin-top: 0.65rem;
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #34D399;
        animation: pulseDot 2s infinite;
    }

    /* Refined steel-blue headings & table titles (softer, theme-matched) */
    h1 {
        font-weight: 700 !important;
        letter-spacing: -0.025em !important;
        color: #1E4976 !important;
    }
    h2, h3 {
        font-weight: 700 !important;
        letter-spacing: -0.015em !important;
        color: #2B5B8C !important;
    }

    /* Executive light-navy gradient hero banner — uniform 14px radius on all four corners */
    .hero-banner {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(circle at 92% 20%, rgba(56, 189, 248, 0.22), transparent 38%),
            linear-gradient(125deg, #0F1F38 0%, #163256 60%, #0F5E6B 100%);
        color: #FFFFFF;
        padding: 1.55rem 1.85rem;
        border-radius: 14px !important;
        border: 1px solid rgba(56, 189, 248, 0.25);
        box-shadow: 0 10px 26px rgba(15, 23, 42, 0.11);
        margin: 0.25rem 0 1.35rem 0;
    }
    .hero-eyebrow {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.68rem;
        font-weight: 600;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #7DD3FC;
        margin-bottom: 0.35rem;
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        margin: 0 0 0.3rem 0;
        font-size: 1.82rem;
        font-weight: 700 !important;
    }
    .hero-banner p {
        color: #DBEAFE;
        margin: 0;
        font-size: 0.93rem;
        max-width: 920px;
    }

    /* Crisp elevated KPI cards */
    .kpi-card {
        position: relative;
        background: rgba(255, 255, 255, 0.92);
        border: 1px solid rgba(30, 58, 95, 0.11);
        border-radius: 12px;
        padding: 1.05rem 1.2rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.045);
        backdrop-filter: blur(8px);
        transition: all 0.18s ease;
        height: 100%;
        overflow: hidden;
    }
    .kpi-card::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: var(--accent, linear-gradient(90deg, #0284C7, #0D9488));
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: rgba(2, 132, 199, 0.35);
        box-shadow: 0 8px 22px rgba(15, 23, 42, 0.08);
    }
    .kpi-label {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.68rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #475569;
        margin-bottom: 0.42rem;
    }
    .kpi-value {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 1.65rem;
        font-weight: 700;
        color: #1E3A5F;
        line-height: 1.15;
        letter-spacing: -0.02em;
    }
    .kpi-sub {
        font-size: 0.79rem;
        color: #64748B;
        margin-top: 0.3rem;
    }

    /* Callout note */
    .note-box {
        background: rgba(236, 244, 253, 0.85);
        border: 1px solid rgba(2, 132, 199, 0.22);
        border-left: 4px solid #0284C7;
        padding: 0.85rem 1.1rem;
        border-radius: 9px;
        font-size: 0.87rem;
        color: #1E3A5F;
        margin: 0.85rem 0;
    }

    /* High-contrast single-line chart description strip */
    .chart-desc {
        background: rgba(226, 238, 252, 0.72);
        border-left: 3px solid #0284C7;
        border-radius: 6px;
        padding: 0.45rem 0.85rem;
        margin: 0.1rem 0 0.7rem 0;
        font-size: 0.89rem;
        font-weight: 500;
        color: #234870;
        line-height: 1.4;
    }

    /* Soft translucent light gray / light navy chart container */
    div[data-testid="stPlotlyChart"] {
        background: rgba(241, 245, 252, 0.72);
        border: 1px solid rgba(30, 58, 95, 0.12);
        border-radius: 13px;
        padding: 0.55rem 0.65rem 0.45rem 0.65rem;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
        backdrop-filter: blur(6px);
        transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }
    div[data-testid="stPlotlyChart"]:hover {
        border-color: rgba(2, 132, 199, 0.30);
        box-shadow: 0 6px 20px rgba(15, 23, 42, 0.075);
    }

    /* Clean dataframe frame */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(30, 58, 95, 0.12);
        border-radius: 11px;
        overflow: hidden;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    }

    /* Primary & download buttons */
    .stDownloadButton > button,
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0F1F38 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        box-shadow: 0 3px 10px rgba(2, 132, 199, 0.22) !important;
        transition: all 0.16s ease !important;
    }
    .stDownloadButton > button:hover,
    .stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(2, 132, 199, 0.32) !important;
    }

    /* Footer */
    .app-footer {
        margin-top: 2.4rem;
        padding: 0.9rem 0.2rem 0 0.2rem;
        border-top: 1px solid rgba(30, 58, 95, 0.12);
        color: #475569;
        font-size: 0.79rem;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .app-footer strong {
        color: #0F1F38;
    }
</style>
"""

ACCENTS = {
    "teal": "linear-gradient(90deg, #0D9488, #0284C7)",
    "coral": "linear-gradient(90deg, #DC2626, #F97316)",
    "amber": "linear-gradient(90deg, #D97706, #F59E0B)",
    "emerald": "linear-gradient(90deg, #059669, #10B981)",
    "indigo": "linear-gradient(90deg, #4F46E5, #0284C7)",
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


def apply_plotly_theme(fig: go.Figure, height: int = 420, title: str | None = None) -> go.Figure:
    """Apply soft light-gray/navy translucent chart styling with collision-free legends below."""
    layout_kwargs: dict = dict(
        template="plotly_white",
        height=height,
        # Generous top padding for bold title & generous bottom padding for centered legend
        margin=dict(l=46, r=24, t=64 if title else 34, b=82),
        font=dict(family="IBM Plex Sans, -apple-system, sans-serif", color=PALETTE["navy"], size=12),
        # Legend placed cleanly BELOW the plot area so it NEVER overlaps the chart title
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.20,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(255, 255, 255, 0.72)",
            bordercolor="rgba(30, 58, 95, 0.14)",
            borderwidth=1,
            font=dict(family="IBM Plex Sans, sans-serif", size=11, color="#1E293B"),
            tracegroupgap=8,
            title_text="",
        ),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor="#0F1F38",
            bordercolor="#38BDF8",
            font=dict(family="IBM Plex Sans, sans-serif", color="#F8FAFC", size=12),
        ),
        paper_bgcolor=PALETTE["chart_paper"],
        plot_bgcolor=PALETTE["chart_plot"],
    )
    if title:
        layout_kwargs["title"] = dict(
            text=f"<b>{title}</b>",
            x=0.01,
            y=0.96,
            xanchor="left",
            yanchor="top",
            pad=dict(b=12),
            font=dict(family="IBM Plex Sans, sans-serif", size=15.5, color="#2B5B8C"),
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        showgrid=True,
        gridcolor=PALETTE["grid"],
        linecolor="rgba(30, 58, 95, 0.18)",
        zerolinecolor="rgba(30, 58, 95, 0.25)",
        title_font=dict(weight=600, color="#1E3A5F"),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=PALETTE["grid"],
        linecolor="rgba(30, 58, 95, 0.18)",
        zerolinecolor="rgba(30, 58, 95, 0.25)",
        title_font=dict(weight=600, color="#1E3A5F"),
    )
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
