"""Lubbock Water and Data Center Simulator. Run with: streamlit run app/main.py"""
import sys
from pathlib import Path

import streamlit as st

# Lets the app run on a host that installs requirements.txt but not this package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import controls  # noqa: E402

st.set_page_config(page_title="Lubbock Water Simulator", page_icon=":material/water_drop:",
                   layout="wide")

page = st.navigation([
    st.Page("views/outlook.py", title="Water outlook", icon=":material/show_chart:", default=True),
    st.Page("views/cost.py", title="Household cost", icon=":material/payments:"),
    st.Page("views/model_check.py", title="Model check", icon=":material/fact_check:"),
    st.Page("views/assumptions.py", title="Assumptions and limits", icon=":material/menu_book:"),
], position="top")

# Drawn on every page, because Streamlit forgets the settings of controls it doesn't draw.
with st.sidebar:
    st.session_state["choice"] = controls.sidebar()
    if page.title not in ("Water outlook", "Household cost"):
        st.caption("These settings change the Water outlook and Household cost pages.")
page.run()
