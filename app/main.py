"""Lubbock Water and Data Center Simulator. Run with: streamlit run app/main.py"""
import sys
from pathlib import Path

import streamlit as st

# Lets the app run on a host that installs requirements.txt but not this package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import controls  # noqa: E402
import proposals  # noqa: E402
import state  # noqa: E402

st.set_page_config(page_title="Lubbock Water Simulator", page_icon=":material/water_drop:",
                   layout="wide")
# Only what the theme settings in .streamlit/config.toml can't do.
st.html("""<style>
[data-testid="stMainBlockContainer"] { max-width: 68rem; padding-top: 5rem; }
h1 { letter-spacing: -0.02em; line-height: 1.15 !important; max-width: 24em; }
h1, h2, h3 { text-wrap: balance; }
[data-testid="stMarkdown"] p, [data-testid="stMarkdown"] li { max-width: 44rem; text-wrap: pretty; }
[data-testid="stCaptionContainer"] p { max-width: 44rem; }
@media (max-width: 640px) { h1 { font-size: 1.75rem !important; } }
</style>""")

state.restore()
page = st.navigation([
    st.Page("views/outlook.py", title="Water outlook", icon=":material/show_chart:", default=True),
    st.Page("views/cost.py", title="Household cost", icon=":material/payments:"),
    st.Page("views/model_check.py", title="Model check", icon=":material/fact_check:"),
    st.Page("views/assumptions.py", title="Assumptions and limits", icon=":material/menu_book:"),
], position="top")

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.markdown("**Lubbock Water and Data Center Simulator**  \n:small[:gray[This tool takes no side on "
                "whether data centers should be built.]]", width="content")
    proposals.button()
if page.title in ("Water outlook", "Household cost"):
    st.session_state["choice"] = controls.scenario_controls()
page.run()
