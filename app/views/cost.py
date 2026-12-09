from dataclasses import replace

import plotly.graph_objects as go
import streamlit as st

import charts
from lubbock_water import costs
from lubbock_water.scenarios import reference
from lubbock_water.units import acre_feet_per_year_to_mgd
from state import keep

choice = st.session_state["choice"]
centers = choice.scenario.centers
sold = centers.count * centers.gallons_per_day * (1 - centers.reclaimed_share)
RATES = (19.40, [(1_000, 0), (5_000, 4.14), (10_000, 7.22), (30_000, 8.84), (float("inf"), 9.34)])

# The answer comes first on the page but needs the inputs below it, so reserve its place.
answer = st.container()
result, settings = st.columns([3, 2], gap="large")

with settings:
    st.subheader("Assumptions you can change", anchor=False)
    yield_gpd = acre_feet_per_year_to_mgd(choice.scenario.lake7_yield) * 1e6
    by_use = costs.share_by_use(sold, yield_gpd)
    need = st.radio(
        "Do data centers cause new supply to be built?", ["none", "by_use", "custom"],
        key=keep("need", "by_use"),
        format_func={"none": "No: it's built anyway, or not needed",
                     "by_use": f"Partly: they cause the share they'd use ({by_use:.0%})",
                     "custom": "Let me choose"}.get,
        help="The biggest assumption on this page. Lake 7 is already in the city's plans, so "
             "charging all of it to data centers would usually be misleading.")
    share = {"none": 0.0, "by_use": by_use}.get(need)
    if share is None:
        share = st.slider("Share of the project they cause", 0, 100, step=5, format="%d%%",
                          key=keep("project_share", 50)) / 100
    gallons = st.number_input("Your monthly water use (gallons)", 0, 100_000, step=500,
                              key=keep("home_gallons", 7_000),
                              help="Single-family homes averaged about 6,800 to 7,400 in 2016, 2020 "
                                   "and 2022.")
    with st.expander("New supply and financing"):
        cost = st.number_input("Project cost ($ million)", 0.0, 2000.0, step=10.0,
                               key=keep("project_cost", 528.45),
                               help="The city's December 2026 estimate for Lake 7, as reported.")
        upfront = st.slider("Part of their share data centers pay up front", 0, 100, step=5,
                            format="%d%%", key=keep("upfront", 0)) / 100
        rate = st.slider("Interest rate", 0.0, 8.0, step=0.25, format="%.2f%%",
                         key=keep("interest", 3.5),
                         help="3.5% is the regional plan's assumption.") / 100
        years = st.slider("Loan length (years)", 10, 40, key=keep("loan_years", 30))
    with st.expander("Water prices and households"):
        price = st.number_input(
            "Price data centers pay ($ per 1,000 gallons)", 0.0, 30.0, step=0.10,
            key=keep("price", 4.94),
            help="$4.94 is the city's lowest business rate, which applies to all water used by "
                 "customers averaging over 1 million gallons a day. Smaller ones may pay more.")
        serve = st.number_input(
            "Cost to serve them from existing supply ($ per 1,000 gallons)", 0.0, 10.0, step=0.10,
            key=keep("serve", 2.00),
            help="Assumed. Running costs of new projects in the regional plan range from about "
                 "$0.70 to $2.37.")
        house_share = st.slider("Share of system costs paid by households", 0, 100, step=5,
                                format="%d%%", key=keep("house_share", 60),
                                help="Assumed. Homes used about 55-65% of metered drinking "
                                "water in 2016-2022; later data is inconsistent.") / 100
        households = st.number_input("Households", 1_000, 500_000, step=1_000,
                                     key=keep("households",
                                              int(reference("single_family_connections"))),
                                     help="Single-family water connections in 2024.")

inputs = costs.CostInputs(sold, cost * 1e6, share, upfront, rate, years,
                          project_yield_gpd=yield_gpd, price=price, cost_to_serve=serve,
                          household_share=house_share, households=households)
change = costs.monthly_bill_change(inputs)
anyway = costs.monthly_bill_change(replace(inputs, project_share=0))
caused = costs.monthly_bill_change(replace(inputs, project_share=by_use))
bill = costs.household_bill(gallons, RATES)


def words(v):
    return "no real change" if abs(v) < 0.005 else f"\\${abs(v):,.2f} {'more' if v > 0 else 'less'}"


with answer:
    if not centers.count:
        st.title("No new data centers, so no change to household water bills", anchor=False)
    elif abs(anyway) < 0.005 and abs(caused) < 0.005:
        st.title("No real change to a typical household water bill", anchor=False)
    else:
        st.title(f"A typical household could pay from {words(anyway)} to {words(caused)} a month",
                 anchor=False)
        st.markdown(f"It depends on whether new supply is built because of data centers. If it would "
                    f"be built anyway: **{words(anyway)}**. If they cause the share they'd use: "
                    f"**{words(caused)}**.")
    st.markdown(f"For comparison, a home using {gallons:,} gallons a month pays **\\${bill:,.2f}** "
                "today, not counting sewer or other charges. This is arithmetic from the assumptions "
                "shown, not a prediction of city rates.")
    st.space("small")

with result:
    st.subheader("What adds to the bill, and what lowers it", anchor=False)
    c = charts.colors()
    # Two-line labels leave room for the bars on a phone.
    names = ["New supply:<br>loan payments", "New supply:<br>running costs",
             "Cost of serving<br>data centers", "Water payments<br>from data centers",
             "<b>Total change</b>"]
    values = [v * house_share / households / 12 for v in costs.yearly_effects(inputs).values()]
    values.append(change)
    texts = [f"{'+' if v >= 0.005 else '−' if v <= -0.005 else ''}${abs(v):,.2f}" for v in values]
    texts[-1] = f"<b>{texts[-1]}</b>"
    fig = go.Figure(go.Bar(
        x=values, y=names, orientation="h", width=0.5,
        marker=dict(color=[c["water"] if v < 0 else c["muted"] for v in values[:-1]] + [c["ink"]],
                    cornerradius=4),
        text=texts, textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{text} a month<extra></extra>"))
    charts.style(fig, height=340)
    span = max(max(map(abs, values)), 0.01)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(range=[min(min(values), 0) - span * (0.7 if min(values) <= -0.005 else 0.1),
                            max(max(values), 0) + span * 0.5],
                     showticklabels=False, showline=False, zeroline=True, zerolinecolor=c["muted"])
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=c["ink"]))
    fig.add_hline(y=3.5, line=dict(color=c["grid"], width=1))
    charts.show(fig, "cost")
    st.caption("Dollars per household per month, using the assumptions shown, once data centers are "
               "at full use and the loan is being repaid. Blue lowers bills.")

st.space("medium")
st.subheader("The water reservation fee", anchor=False)
each = centers.gallons_per_day * (1 - centers.reclaimed_share)
fee = costs.reservation_fee(each)
if not centers.count:
    st.markdown("Pick a data center above to see whether the fee would apply.")
elif fee:
    st.markdown(
        f"At {each:,.0f} gallons a day, each data center would be over the fee's 100,000-gallon "
        f"line. By our reading of the ordinance, the fee would be about **\\${fee:,.0f} a month**. "
        f"It's credited back if the project is built, so it is **not** in the chart. If there's no "
        f"building permit within two years, the city would keep up to \\${fee * 24:,.0f}.")
else:
    st.markdown(f"At {each:,.0f} gallons a day, each data center would be **under** the fee's "
                "100,000-gallon line.")
st.caption("The city's own example is \\$2,264 a month at exactly 100,000 gallons a day. Using the "
           "published \\$4.94 rate we get \\$3,005, and we couldn't find the reason for the "
           "difference. It's also unclear whether the fee covers data centers before the zoning "
           "rules pass.")
