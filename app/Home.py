"""Climate & Air Quality Germany — Streamlit multipage entrypoint with Material icon nav."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure repository root is always importable regardless of launch working directory
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.style import inject_css, render_sidebar_brand

st.set_page_config(
    page_title="Climate Intel DE · Germany Climate & Air Quality",
    page_icon=":material/thermostat:",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()
render_sidebar_brand()

pages = {
    "Climate & Weather": [
        st.Page("views/0_Overview.py", title="Executive Overview", icon=":material/dashboard:", default=True),
        st.Page("views/1_Heatwave_Calendar.py", title="Heatwave Calendar", icon=":material/local_fire_department:"),
        st.Page("views/2_Warming_Stripes.py", title="Warming Trends", icon=":material/thermostat:"),
        st.Page("views/3_City_Comparison.py", title="City Comparison", icon=":material/compare_arrows:"),
    ],
    "Air Quality Analysis": [
        st.Page("views/4_Air_Quality.py", title="Pollution & Alerts", icon=":material/air:"),
        st.Page("views/5_Weather_vs_Pollution.py", title="Weather vs Pollution", icon=":material/scatter_plot:"),
    ],
    "Data & SQL": [
        st.Page("views/6_Data_Health.py", title="Data Quality & Logs", icon=":material/verified_user:"),
        st.Page("views/7_SQL_Explorer.py", title="SQL Query Lab", icon=":material/terminal:"),
    ],
}

pg = st.navigation(pages)
pg.run()
