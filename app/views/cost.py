from dataclasses import replace

import plotly.graph_objects as go
import streamlit as st

import charts
import proposals
from lubbock_water import costs
from lubbock_water.scenarios import reference
from lubbock_water.units import acre_feet_per_year_to_mgd

choice = st.session_state["choice"]
centers = choice.scenario.centers
sold = centers.count * centers.gallons_per_day * (1 - centers.reclaimed_share)
RATES = (19.40, [(1_000, 0), (5_000, 4.14), (10_000, 7.22), (30_000, 8.84), (float("inf"), 9.34)])

st.title("What could it mean for a household water bill?")
st.markdown("This is arithmetic based on the assumptions below, not a prediction of city rates. It "
            "counts only costs and payments that happen **because of** data centers.")
proposals.button()

left, right = st.columns([2, 3], gap="large")
with left:
    st.markdown("#### New water supply")
    yield_gpd = acre_feet_per_year_to_mgd(choice.scenario.lake7_yield) * 1e6
    by_use = costs.share_by_use(sold, yield_gpd)
    need = st.radio(
        "Do data centers cause new supply to be built?", ["none", "by_use", "custom"], index=1,
        format_func={"none": "No: it's built anyway, or not needed",
                     "by_use": f"Partly: they cause the share they'd use ({by_use:.0%})",
                     "custom": "Let me choose"}.get,
        help="The biggest assumption on this page. Lake 7 is already in the city's plans, so "
             "charging all of it to data centers would usually be misleading.")
    share = {"none": 0.0, "by_use": by_use}.get(need)
    if share is None:
        share = st.slider("Share of the project they cause", 0, 100, 50, 5, format="%d%%") / 100
    cost = st.number_input("Project cost ($ million)", 0.0, 2000.0, 528.45, 10.0,
                           help="The city's December 2026 estimate for Lake 7, as reported.")
    upfront = st.slider("Part of that share data centers pay up front", 0, 100, 0, 5,
                        format="%d%%") / 100
    with st.expander("Financing, prices and households"):
        rate = st.slider("Interest rate", 0.0, 8.0, 3.5, 0.25, format="%.2f%%",
                         help="3.5% is the regional plan's assumption.") / 100
        years = st.slider("Loan length (years)", 10, 40, 30)
        price = st.number_input(
            "Price data centers pay ($ per 1,000 gallons)", 0.0, 30.0, 4.94, 0.10,
            help="$4.94 is the city's lowest business rate, which applies to all water used by "
                 "customers averaging over 1 million gallons a day. Smaller ones may pay more.")
        serve = st.number_input(
            "Cost to serve them from existing supply ($ per 1,000 gallons)", 0.0, 10.0, 2.00, 0.10,
            help="Assumed. Running costs of new projects in the regional plan range from about "
                 "$0.70 to $2.37.")
        house_share = st.slider("Share of system costs paid by households", 0, 100, 60, 5,
                                format="%d%%", help="Assumed. Homes used about 55-65% of metered drinking "
                                "water in 2016-2022; later data is inconsistent.") / 100
        households = st.number_input("Households", 1_000, 500_000,
                                     int(reference("single_family_connections")), 1_000,
                                     help="Single-family water connections in 2024.")
    gallons = st.number_input("Your monthly water use (gallons)", 0, 100_000, 7_000, 500,
                              help="Single-family homes averaged about 6,800 to 7,400 in 2016, 2020 "
                                   "and 2022.")

inputs = costs.CostInputs(sold, cost * 1e6, share, upfront, rate, years,
                          project_yield_gpd=yield_gpd, price=price, cost_to_serve=serve,
                          household_share=house_share, households=households)
change = costs.monthly_bill_change(inputs)
bill = costs.household_bill(gallons, RATES)

with right:
    if abs(change) < 0.005:
        st.subheader("No real change to a typical household bill")
    else:
        st.subheader(f"About ${abs(change):,.2f} a month {'more' if change > 0 else 'less'} "
                     "for a typical household")
    st.markdown(f"Scenario: **{choice.name}**. At {gallons:,} gallons a month, today's water "
                f"bill is **\\${bill:,.2f}**, not counting sewer or other charges.")
    if centers.count:
        def signed(project_share):
            v = costs.monthly_bill_change(replace(inputs, project_share=project_share))
            if abs(v) < 0.005:
                return "no real change"
            return f"\\${abs(v):,.2f} a month {'more' if v > 0 else 'less'}"
        st.info(f"This answer depends most on one assumption. If new supply would be built anyway: "
                f"**{signed(0)}**. If data centers cause the share they'd use: "
                f"**{signed(by_use)}**.")
    per_home = {k: v * house_share / households / 12
                for k, v in costs.yearly_effects(inputs).items()}
    c = charts.colors()
    # Two-line labels leave room for the bars on a phone.
    names = ["New supply:<br>loan payments", "New supply:<br>running costs",
             "Cost of serving<br>data centers", "Water payments<br>from data centers"]
    values = list(per_home.values())
    fig = go.Figure(go.Bar(
        x=values, y=names, orientation="h", width=0.5,
        marker=dict(color=[c["without"] if v > 0 else c["with"] for v in values], cornerradius=4),
        text=[f"{'+' if v >= 0.005 else '−' if v <= -0.005 else ''}${abs(v):,.2f}" for v in values],
        textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{text} a month<extra></extra>"))
    charts.style(fig, None, 290)
    span = max(max(map(abs, values)), 0.01)
    fig.update_layout(hovermode="closest", showlegend=False)
    fig.update_xaxes(range=[min(min(values), 0) - span * (1.0 if min(values) < 0 else 0.2), max(max(values), 0) + span * 0.6],
                     showticklabels=False, showline=False, zeroline=True, zerolinecolor=c["muted"])
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=c["ink"]),
                     automargin=True)
    charts.show(fig, "cost")
    st.caption("Dollars per household per month, once data centers are at full use and the loan is "
               "being repaid. Orange raises bills, blue lowers them. Modeled from assumed inputs.")

    st.markdown("#### The water reservation fee")
    each = centers.gallons_per_day * (1 - centers.reclaimed_share)
    fee = costs.reservation_fee(each)
    if not centers.count:
        st.markdown("Pick a data center preset to see whether the fee would apply.")
    elif fee:
        st.markdown(
            f"At {each:,.0f} gallons a day, each data center would be over the fee's "
            f"100,000-gallon line. By our reading of the ordinance, the fee would be about "
            f"**\\${fee:,.0f} a month**. It's credited back if the project is built, so it is **not** "
            f"in the chart. If there's no building permit within two years, the city would keep "
            f"up to \\${fee * 24:,.0f}.")
    else:
        st.markdown(f"At {each:,.0f} gallons a day, each data center would be **under** the fee's "
                    "100,000-gallon line.")
    st.caption("The city's own example is $2,264 a month at exactly 100,000 gallons a day. Using the "
               "published $4.94 rate we get $3,005, and we couldn't find the reason for the "
               "difference. It's also unclear whether the fee covers data centers before the zoning "
               "rules pass.")
