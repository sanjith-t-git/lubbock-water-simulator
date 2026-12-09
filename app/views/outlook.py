from dataclasses import replace

import pandas as pd
import streamlit as st

import charts
from controls import gallons, simulations
from state import keep
from lubbock_water.presets import COOLING, PRESETS, reservation_fee_applies
from lubbock_water.scenarios import (PEAK_FACTOR, YEARS, DataCenters, annual_outlook, peak_outlook,
                                     plan_potable_demand, reference)

choice = st.session_state["choice"]
scenario, sims = choice.scenario, simulations()
no_centers = replace(scenario, centers=DataCenters())
annual, annual_base = annual_outlook(scenario, sims), annual_outlook(no_centers, sims)
has_centers = scenario.centers.count > 0
full_use = (scenario.centers.count * scenario.centers.gallons_per_day
            * (1 - scenario.centers.reclaimed_share))
city_average = reference("average_day_use")[2025]


def year_text(year):
    return str(year) if year else "Not by 2050"


first, first_base = annual.first_year_short(), annual_base.first_year_short()
gaps, gaps_base = annual.gaps(), annual_base.gaps()
these = "these data centers" if scenario.centers.count > 1 else "this data center"


def span(gap):
    start, end = gap
    return (f"from {start} on" if end == YEARS[-1] else f"in {start}" if start == end
            else f"from {start} to {end}")


def headline():
    if any(end < YEARS[-1] for _, end in gaps + gaps_base):  # a new project closes a gap
        text = ("Water demand could be above supply " + " and ".join(map(span, gaps)) if gaps
                else "Water demand could stay within supply through 2050")
        return text + (f". Without {these}: " + (" and ".join(map(span, gaps_base)) or "never")
                       if has_centers else "")
    if not first:
        return ("Water demand could stay within supply through 2050"
                + (f", with or without {these}" if has_centers else ""))
    text = f"Water demand could pass supply around {first}"
    if not has_centers:
        return text + ", without any new data centers"
    if first == first_base:
        return text + f", with or without {these}"
    if not first_base:
        return text + f". Without {these}, it could stay within supply through 2050"
    years = first_base - first
    return text + f", about {years} year{'s' if years > 1 else ''} sooner than without {these}"


st.title(headline(), anchor=False)

at = list(YEARS).index(2035)
chance, chance_base = annual.chance_short()[at], annual_base.chance_short()[at]
share = full_use / city_average
early, late = annual.first_year_short(90), annual.first_year_short(10)
facts = ""
if has_centers:
    facts = (f"At full use, {these} would take **{gallons(full_use)} gallons** of city drinking water "
             f"a day. That's **{f'{share:.1%}' if share >= 0.001 else 'less than 0.1%'}** of what "
             "Lubbock used on an average day in 2025. ")
facts += f"The chance that demand is above supply in 2035 is **{chance:.0%}**"
facts += f", compared with {chance_base:.0%} without." if has_centers else "."
st.markdown(facts)

charts.show(charts.outlook(
    YEARS, annual, annual_base, "Supply", "Acre-feet of drinking water per year", ",.0f", has_centers,
    plan_potable_demand() if st.session_state.get("plan") else None), "annual")
st.toggle("Show the regional plan's demand", key=keep("plan", False), help="The official plan "
          "expects faster growth and more water use per person than recent years show.")
st.caption("The shaded range covers 8 in 10 simulated futures. "
           + (f"If use is high, demand could pass supply as early as {early}. " if early else "")
           + (f"If it's low, not until {late}. " if late and late != early else
              "If it's low, not by 2050. " if not late else "")
           + "That doesn't mean taps run dry: the city would need more water, less use, or both. "
             "An acre-foot is 325,851 gallons.")

st.space("medium")
peak, peak_base = peak_outlook(scenario, sims), peak_outlook(no_centers, sims)
peak_year = peak.first_year_short()
text, chart = st.columns([2, 3], gap="large", vertical_alignment="center")
with text:
    st.subheader("Can the system handle the busiest day?", anchor=False)
    st.markdown((f"The middle forecast passes daily capacity in **{peak_year}**." if peak_year else
                 "Yes, in the middle forecast, **through 2050**."))
    st.caption("This is a separate check: a city can have enough water for the year and still not be "
               "able to pump enough on the hottest day. Capacity is the city's current 71.35 million "
               "gallons a day, even when new projects are switched on.")
with chart:
    charts.show(charts.outlook(YEARS, peak, peak_base, "Daily capacity", "Million gallons on the "
                               "busiest day", ",.1f", has_centers, height=300), "peak")

st.space("medium")
st.subheader("How the data centers compare", anchor=False)
CHANCE = "Shortfall chance, 2035"
rows = []
for p in PRESETS:
    gpd = p.gallons_per_day()
    result = annual_outlook(replace(scenario, centers=DataCenters(
        1, gpd, peak_factor=PEAK_FACTOR[p.cooling])), sims)
    covered = p.megawatts >= 75 or gpd >= 100_000
    fits = {"yes": "Yes", "no": "No", "unclear": "Unclear"}[COOLING[p.cooling].meets_draft_rule]
    rows.append({
        "Preset": p.name, "Gallons per day": gallons(gpd),
        "Above supply": ", ".join(
            f"{a}+" if b == YEARS[-1] else str(a) if a == b else f"{a}-{b}"
            for a, b in result.gaps()) or "Not by 2050",
        CHANCE: round(result.chance_short()[at] * 100),
        "Over fee line": "Yes" if reservation_fee_applies(gpd) else "No",
        "Meets draft cooling rule": fits if covered else "Not covered (too small)"})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
    CHANCE: st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d%%")})
st.caption("One data center each, starting in 2028, with your growth, weather and supply "
           f"settings. Without any: {year_text(first_base)}, {chance_base:.0%}. \"Above supply\" is "
           "the middle forecast. The fee line is 100,000 gallons a day.")

with st.expander("See the numbers"):
    table = pd.DataFrame({
        "Year": YEARS, "Supply": annual.limit, "Without data centers": annual_base.percentile(50),
        "With: low": annual.percentile(10), "With: middle": annual.percentile(50),
        "With: high": annual.percentile(90)}).round(0).astype(int)
    st.dataframe(table, hide_index=True, width="stretch",
                 column_config={"Year": st.column_config.NumberColumn(format="%d")})
    st.caption("Acre-feet per year. Supply and demand are modeled; data center use is assumed.")
    st.download_button("Download as CSV", table.to_csv(index=False), "lubbock_water_scenario.csv",
                       "text/csv")
