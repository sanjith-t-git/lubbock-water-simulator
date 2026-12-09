"""The scenario controls in the sidebar, shared by the outlook and cost pages."""
from dataclasses import dataclass

import streamlit as st

from lubbock_water import scenarios, simulate
from lubbock_water.presets import COOLING, PRESETS

TODAY, RULE = "Today's rules", "If the cooling rule passes"
NONE = "No new data centers"
LEVELS = {"low": "Low estimate", "typical": "Typical", "high": "High estimate"}


@dataclass
class Choice:
    name: str
    scenario: scenarios.Scenario
    cooling: str
    megawatts: float
    rule: bool


@st.cache_data
def simulations():
    return scenarios.load_simulations()


def sidebar():
    st.header("Your scenario")
    rule = st.radio(
        "City rules", [TODAY, RULE], key="rule",
        help="The draft cooling rule would stop large data centers from continuously drawing city "
             "water for cooling. The council vote is set for January 26, 2027.") == RULE
    allowed = [p for p in PRESETS if not rule or COOLING[p.cooling].meets_draft_rule != "no"]
    names = [NONE] + [p.name for p in allowed]
    picked = st.selectbox(
        "Start from a preset", names, index=names.index("Large, sealed loop" if rule
                                                        else "Large, evaporative cooling"),
        key=f"preset_{rule}",
        help="Only Project Infrared is an actual Lubbock proposal. The others are what-if cases.")
    if rule:
        st.caption("Evaporative presets are hidden: the draft rule wouldn't allow them at 100,000+ "
                   "gallons a day.")
    preset = next((p for p in PRESETS if p.name == picked), None)

    centers, cooling, mw = scenarios.DataCenters(), "sealed", 0
    if preset:
        centers, cooling, mw = center_controls(preset, rule)

    with st.expander("City growth and weather"):
        growth = st.slider(
            "Population growth per year", 0.0, 2.5, 1.1, 0.1, format="%.1f%%", key="growth",
            help="1.1% is the average for 2015-2025. The regional plan implies 1.9% through 2030.")
        weather = st.selectbox(
            "Weather", list(simulate.WEATHER), format_func=simulate.WEATHER.get, key="weather",
            help="Drier years raise demand. This does not reduce supply; use the slider below.")
        trend = st.selectbox(
            "Water use per person", ["range", "flat", "continues"], key="trend",
            format_func={"range": "Uncertain: between the two below", "flat": "Stays at today's level",
                         "continues": "Keeps falling about 8% a decade"}.get)
    with st.expander("Water supply"):
        projects = {}
        lake7_yield = 8_300
        if st.checkbox("Lake 7", key="lake7", help="A planned reservoir that reuses treated "
                       "wastewater and stormwater. The city hopes to have it in service by 2034."):
            projects["lake7"] = st.slider("Lake 7 first year", 2030, 2050, 2034, key="lake7_year")
            lake7_yield = st.radio(
                "Lake 7 yearly yield", [8_300, 11_975], key="lake7_yield",
                format_func={8_300: "8,300 acre-feet (regional plan)",
                             11_975: "11,975 acre-feet (city)"}.get)
        if st.checkbox("More water from Roberts County", key="crmwa",
                       help="Expanded wells and a second pipeline run by the Canadian River "
                            "Municipal Water Authority. Recommended in the regional plan."):
            projects["crmwa_expansion"] = st.slider("Roberts County first year", 2030, 2050, 2035,
                                                    key="crmwa_year")
        if st.checkbox("Direct potable reuse", key="dpr",
                       help="Treating wastewater to drinking standards. Recommended in the plan."):
            projects["potable_reuse"] = st.slider("Reuse first year", 2030, 2050, 2035,
                                                  key="dpr_year")
        cut = st.slider("Cut to existing supply", 0, 40, 0, 5, format="%d%%", key="cut",
                        help="For testing lower lake levels or well output.") / 100

    s = scenarios.Scenario(centers, growth / 100, weather, trend, projects, lake7_yield, cut)
    return Choice(picked, s, cooling, mw, rule)


def center_controls(preset, rule):
    """Keys include the preset, so picking a new preset resets these to its values."""
    k = f"{preset.key}_{rule}"
    with st.expander("Data center settings", expanded=False):
        count = st.number_input("How many", 1, 10, 1, key=f"count_{k}")
        mw = st.number_input("Size of each (megawatts)", 1, 1500, int(preset.megawatts),
                             key=f"mw_{k}", help="A measure of electricity use.")
        options = [c for c in COOLING if not rule or COOLING[c].meets_draft_rule != "no"]
        cooling = st.selectbox("Cooling", options, options.index(preset.cooling), key=f"cool_{k}",
                               format_func=lambda c: COOLING[c].name)
        st.caption(COOLING[cooling].description)
        levels = dict(LEVELS)
        if preset.stated_gallons_per_day and cooling == preset.cooling:
            levels = {"stated": "Company's figure", **levels}
        level = st.selectbox("Water use estimate", list(levels), key=f"level_{k}_{cooling}",
                             index=0 if "stated" in levels else 1, format_func=levels.get,
                             help="Published estimates vary widely, so try the low and high ends.")
        start = st.slider("First year", 2026, 2045, 2028, key=f"start_{k}")
        ramp = st.slider("Years to reach full use", 1, 10, 3, key=f"ramp_{k}")
        reclaimed = st.slider(
            "Share using treated wastewater", 0, 100, 0, 5, format="%d%%", key=f"reclaimed_{k}",
            help="Treated wastewater isn't drinking water, so this lowers demand on the city's "
                 "drinking water supply.") / 100
        peak = st.slider(
            "Hottest day compared with an average day", 1.0, 10.0,
            scenarios.PEAK_FACTOR[cooling], 0.5, format="%.1fx", key=f"peak_{k}_{cooling}",
            help="Assumed. Hybrid systems use most of their water on a few hot days.")
    per_mw = (preset.stated_gallons_per_day / preset.megawatts if level == "stated"
              else getattr(COOLING[cooling], level))
    return scenarios.DataCenters(count, mw * per_mw, start, ramp, reclaimed, peak), cooling, mw
