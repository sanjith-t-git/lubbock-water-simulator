from dataclasses import replace

import pandas as pd
import streamlit as st

import charts
import proposals
from controls import simulations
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


def amount(gallons):
    return f"{gallons / 1e6:.1f} million" if gallons >= 1e6 else f"{gallons:,.0f}"


def year_text(year):
    return str(year) if year else "Not by 2050"


st.title("Lubbock Water and Data Center Simulator")
st.markdown("How would data centers change Lubbock's water outlook? Pick a preset or change the "
            "settings in the side panel. This tool takes no side on whether they should be built.")
proposals.button()

first, first_base = annual.first_year_short(), annual_base.first_year_short()
gaps, gaps_base = annual.gaps(), annual_base.gaps()


def span(gap):
    start, end = gap
    return (f"from {start} on" if end == YEARS[-1] else f"in {start} only" if start == end
            else f"from {start} to {end}")


if any(end < YEARS[-1] for _, end in gaps + gaps_base):  # a new project closes a gap
    headline = "The middle forecast is above supply " + " and ".join(map(span, gaps)) + "." \
        if gaps else "The middle forecast stays within supply through 2050."
    if has_centers:
        headline += " Without data centers: " + (" and ".join(map(span, gaps_base)) or "never") + "."
elif not has_centers:
    headline = (f"Without new data centers, the middle forecast passes supply in {first}."
                if first else "Without new data centers, the middle forecast stays within supply "
                              "through 2050.")
elif first == first_base:
    headline = (f"The middle forecast passes supply in {first}, the same year as without data "
                "centers." if first else "The middle forecast stays within supply through 2050, "
                                         "with or without data centers.")
elif first_base:
    gap = first_base - first
    headline = (f"The middle forecast passes supply in {first}, about {gap} "
                f"year{'s' if gap > 1 else ''} sooner than without data centers ({first_base}).")
else:
    headline = (f"The middle forecast passes supply in {first}. Without data centers it stays "
                "within supply through 2050.")
st.subheader(headline)

at = list(YEARS).index(2035)
chance, chance_base = annual.chance_short()[at], annual_base.chance_short()[at]
a, b, c = st.columns(3)
a.metric("Data center water use",
         f"{amount(full_use).replace(' million', 'M')} gal/day" if has_centers else "None", border=True,
         help="City drinking water at full use, averaged over a year.")
share = full_use / city_average
b.metric("Compared with city use", "0%" if not has_centers else
         f"{share:.1%}" if share >= 0.001 else "Under 0.1%", border=True,
         help="Compared with 36.51 million gallons a day in 2025.")
c.metric("Shortfall chance, 2035", f"{chance:.0%}", border=True,
         delta=f"{(chance - chance_base) * 100:+.0f} points" if has_centers else None,
         delta_color="off", delta_arrow="off",
         help="The share of 3,000 simulated futures where 2035 demand is higher than supply. "
              "The smaller number is how much data centers add.")

st.markdown("#### Is there enough water over a year?")
plan_on = st.toggle("Show the regional plan's demand", key="plan", help="The official plan expects "
                    "faster growth and more water use per person than recent years show.")
charts.show(charts.outlook(YEARS, annual, annual_base, "Supply", "Acre-feet per year", ",.0f",
                           has_centers, plan_potable_demand() if plan_on else None), "annual")
early, late = annual.first_year_short(90), annual.first_year_short(10)
st.caption(f"The line could cross as early as {year_text(early)} if use is high, or "
           f"{year_text(late).lower()} if it's low. Demand above supply "
           "doesn't mean taps run dry: it means the city would need more water, less use, or both. "
           "An acre-foot is 325,851 gallons.")

st.markdown("#### Can the system handle the busiest day?")
peak, peak_base = peak_outlook(scenario, sims), peak_outlook(no_centers, sims)
charts.show(charts.outlook(YEARS, peak, peak_base, "Daily capacity", "Million gallons per day",
                           ",.1f", has_centers), "peak")
peak_year = peak.first_year_short()
st.caption((f"The middle forecast passes daily capacity in {peak_year}. " if peak_year else
            "The middle forecast stays within daily capacity through 2050. ")
           + "Capacity is the city's current 71.35 million gallons a day, held constant even when "
             "new projects are switched on.")

with st.expander("Compare all presets", expanded=True):
    rows = []
    for p in PRESETS:
        gpd = p.gallons_per_day()
        result = annual_outlook(replace(scenario, centers=DataCenters(
            1, gpd, peak_factor=PEAK_FACTOR[p.cooling])), sims)
        covered = p.megawatts >= 75 or gpd >= 100_000
        fits = {"yes": "Yes", "no": "No", "unclear": "Unclear"}[COOLING[p.cooling].meets_draft_rule]
        rows.append({
            "Preset": p.name, "Gallons per day": amount(gpd),
            "Above supply": ", ".join(
                f"{a}+" if b == YEARS[-1] else str(a) if a == b else f"{a}-{b}"
                for a, b in result.gaps()) or "Not by 2050",
            "Shortfall chance, 2035": f"{result.chance_short()[at]:.0%}",
            "Over fee line": "Yes" if reservation_fee_applies(gpd) else "No",
            "Meets draft cooling rule": fits if covered else "Not covered (too small)"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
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
