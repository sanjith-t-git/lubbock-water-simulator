"""The scenario controls, shared by the outlook and cost pages."""
from dataclasses import dataclass

import streamlit as st

from lubbock_water import scenarios, simulate
from lubbock_water.presets import COOLING, PRESETS
from state import keep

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


def gallons(n):
    return f"{n / 1e6:.1f} million" if n >= 1e6 else f"{n:,.0f}"


def scenario_controls():
    """The two main choices sit on the page, where phone visitors see them. The rest is in the
    side panel."""
    left, right = st.columns([3, 2])
    rule = right.segmented_control(
        "City rules", [TODAY, RULE], key=keep("rule", TODAY), required=True,
        help="The draft cooling rule would stop large data centers from continuously drawing city "
             "water for cooling. The council vote is set for January 26, 2027.") == RULE
    allowed = {p.name: p for p in PRESETS if not rule or COOLING[p.cooling].meets_draft_rule != "no"}
    picked = left.selectbox(
        "Data center", [NONE, *allowed],
        key=keep(f"preset_{rule}", "Large, sealed loop" if rule else "Large, evaporative cooling"),
        format_func=lambda n: f"{n} ({gallons(allowed[n].gallons_per_day()).replace(' million', 'M')} gal/day)"
        if n in allowed else n,
        help="Only Project Infrared is an actual Lubbock proposal. The others are what-if cases."
             + (" Evaporative presets are hidden: the draft rule wouldn't allow them at 100,000 or "
                "more gallons a day." if rule else ""))

    centers, cooling, mw = scenarios.DataCenters(), "sealed", 0
    with st.sidebar:
        st.header("Change the details")
        if picked in allowed:
            centers, cooling, mw = center_controls(allowed[picked], rule)
        growth, weather, trend = city_controls()
        projects, lake7_yield, cut = supply_controls()
    s = scenarios.Scenario(centers, growth / 100, weather, trend, projects, lake7_yield, cut)
    return Choice(picked, s, cooling, mw, rule)


def city_controls():
    with st.expander("City growth and weather"):
        growth = st.slider(
            "Population growth per year", 0.0, 2.5, step=0.1, format="%.1f%%", key=keep("growth", 1.1),
            help="1.1% is the average for 2015-2025. The regional plan implies 1.9% through 2030.")
        weather = st.selectbox(
            "Weather", list(simulate.WEATHER), format_func=simulate.WEATHER.get,
            key=keep("weather", "typical"),
            help="Drier years raise demand. This does not reduce supply; use the supply settings.")
        trend = st.selectbox(
            "Water use per person", ["range", "flat", "continues"], key=keep("trend", "range"),
            format_func={"range": "Uncertain: between the two below", "flat": "Stays at today's level",
                         "continues": "Keeps falling about 8% a decade"}.get)
    return growth, weather, trend


def supply_controls():
    projects, lake7_yield = {}, 8_300
    with st.expander("Water supply"):
        if st.checkbox("Lake 7", key=keep("lake7", False), help="A planned reservoir that reuses "
                       "treated wastewater and stormwater. The city hopes to have it in service by "
                       "2034."):
            projects["lake7"] = st.slider("Lake 7 first year", 2030, 2050, key=keep("lake7_year", 2034))
            lake7_yield = st.radio(
                "Lake 7 yearly yield", [8_300, 11_975], key=keep("lake7_yield", 8_300),
                format_func={8_300: "8,300 acre-feet (regional plan)",
                             11_975: "11,975 acre-feet (city)"}.get)
        if st.checkbox("More water from Roberts County", key=keep("crmwa", False),
                       help="Expanded wells and a second pipeline run by the Canadian River "
                            "Municipal Water Authority. Recommended in the regional plan."):
            projects["crmwa_expansion"] = st.slider("Roberts County first year", 2030, 2050,
                                                    key=keep("crmwa_year", 2035))
        if st.checkbox("Direct potable reuse", key=keep("dpr", False),
                       help="Treating wastewater to drinking standards. Recommended in the plan."):
            projects["potable_reuse"] = st.slider("Reuse first year", 2030, 2050,
                                                  key=keep("dpr_year", 2035))
        cut = st.slider("Cut to existing supply", 0, 40, step=5, format="%d%%", key=keep("cut", 0),
                        help="For testing lower lake levels or well output.") / 100
    return projects, lake7_yield, cut


def center_controls(preset, rule):
    """Keys include the preset, so each preset starts from its own values."""
    k = f"{preset.key}_{rule}"
    with st.expander("Data center"):
        count = st.number_input("How many", 1, 10, key=keep(f"count_{k}", 1))
        mw = st.number_input("Size of each (megawatts)", 1, 1500, key=keep(f"mw_{k}", int(preset.megawatts)),
                             help="A measure of electricity use.")
        options = [c for c in COOLING if not rule or COOLING[c].meets_draft_rule != "no"]
        cooling = st.selectbox("Cooling", options, key=keep(f"cool_{k}", preset.cooling),
                               format_func=lambda c: COOLING[c].name)
        st.caption(COOLING[cooling].description)
        levels = dict(LEVELS)
        if preset.stated_gallons_per_day and cooling == preset.cooling:
            levels = {"stated": "Company's figure", **levels}
        level = st.selectbox(
            "Water use estimate", list(levels), format_func=levels.get,
            key=keep(f"level_{k}_{cooling}", "stated" if "stated" in levels else "typical"),
            help="Published estimates vary widely, so try the low and high ends.")
        start = st.slider("First year", 2026, 2045, key=keep(f"start_{k}", 2028))
        ramp = st.slider("Years to reach full use", 1, 10, key=keep(f"ramp_{k}", 3))
        reclaimed = st.slider(
            "Share using treated wastewater", 0, 100, step=5, format="%d%%",
            key=keep(f"reclaimed_{k}", 0),
            help="Treated wastewater isn't drinking water, so this lowers demand on the city's "
                 "drinking water supply.") / 100
        peak = st.slider(
            "Hottest day compared with an average day", 1.0, 10.0, step=0.5, format="%.1fx",
            key=keep(f"peak_{k}_{cooling}", scenarios.PEAK_FACTOR[cooling]),
            help="Assumed. Hybrid systems use most of their water on a few hot days.")
    per_mw = (preset.stated_gallons_per_day / preset.megawatts if level == "stated"
              else getattr(COOLING[cooling], level))
    return scenarios.DataCenters(count, mw * per_mw, start, ramp, reclaimed, peak), cooling, mw
