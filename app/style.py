"""Shared UI styling, KPI cards, Plotly layout defaults, and attribution footer."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "teal": "#0F766E",
    "slate": "#0F172A",
    "muted": "#64748B",
    "coral": "#DC2626",
    "amber": "#D97706",
    "sky": "#0284C7",
    "indigo": "#4F46E5",
    "emerald": "#059669",
    "border": "#E2E8F0",
    "bg": "#F8FAFC",
}

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1320px;
    }
    h1, h2, h3 {
        letter-spacing: -0.02em;
        color: #0F172A;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #0F766E 100%);
        color: #FFFFFF;
        padding: 1.5rem 1.8rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        margin: 0 0 0.35rem 0;
        font-size: 1.75rem;
    }
    .hero-banner p {
        color: #CBD5E1;
        margin: 0;
        font-size: 0.95rem;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.6rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.15;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #475569;
        margin-top: 0.25rem;
    }
    .note-box {
        background: #F0FDFA;
        border-left: 4px solid #0F766E;
        padding: 0.8rem 1rem;
        border-radius: 6px;
        font-size: 0.88rem;
        color: #134E4A;
        margin: 0.75rem 0;
    }
    .app-footer {
        margin-top: 2.5rem;
        padding-top: 0.9rem;
        border-top: 1px solid #E2E8F0;
        color: #64748B;
        font-size: 0.82rem;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
</style>
"""


def inject_css() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_hero(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="hero-banner">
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


def apply_plotly_theme(fig: go.Figure, height: int = 400) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=42, b=24),
        font=dict(family="sans-serif", color=PALETTE["slate"], size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="closest",
    )
    return fig


def render_footer() -> None:
    st.markdown(
        """
        <div class="app-footer">
            <span><strong>Source: Open-Meteo.com</strong> (licensed CC BY 4.0) · Data read strictly from PostgreSQL</span>
            <span>Climate & Air Quality Germany · 16 Federal State Capitals</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
