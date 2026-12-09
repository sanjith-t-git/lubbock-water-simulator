import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import charts
from lubbock_water.data import PROCESSED

scores = pd.read_csv(PROCESSED / "backtest_scores.csv")
cover = pd.read_csv(PROCESSED / "backtest_coverage.csv")
ranges = pd.read_csv(PROCESSED / "backtest_ranges.csv", parse_dates=["month"])
monthly = pd.read_csv(PROCESSED / "monthly.csv", parse_dates=["month"])
CHOSEN = "Regression: weather + 2007 step + trend"
c = charts.colors()


def value(test, model, column="MAPE (%)"):
    return scores[(scores["test"] == test) & (scores["model"] == model)][column].iloc[0]


ONE, KNOWN, FIVE = scores["test"].unique()
st.title("How good is the forecast?")
st.markdown("We tested each model on years it hadn't seen: train on the past, predict ahead, compare "
            "with what happened, then move forward a year and repeat.")
a, b, d = st.columns(3)
a.metric("Typical error, 1 year ahead", f"{value(ONE, CHOSEN):.1f}%", border=True,
         help="Average error for a single month, without knowing the weather in advance.")
b.metric("Typical error, 5 years ahead", f"{value(FIVE, CHOSEN):.1f}%", border=True,
         help="Average error for a yearly average. Yearly averages are easier than single months.")
inside = cover[(cover["range"] == 80) & cover["forecast"].str.startswith("Each month")]["mean"].iloc[0]
d.metric("Months inside the 80% range", f"{inside:.0%}", border=True,
         help="Close to 80% is ideal. Higher means the ranges are a little too wide.")

st.markdown("#### Forecast one year ahead, compared with what happened")
fig = go.Figure()
fig.add_scatter(x=ranges["month"], y=ranges["high"], mode="lines", line_width=0, showlegend=False,
                hoverinfo="skip")
fig.add_scatter(x=ranges["month"], y=ranges["low"], mode="lines", line_width=0, fill="tonexty",
                fillcolor=c["band"], name="80% range", customdata=ranges["high"],
                hovertemplate="%{y:.1f} to %{customdata:.1f}")
fig.add_scatter(x=ranges["month"], y=ranges["middle"], mode="lines", name="Forecast",
                line=dict(color=c["with"], width=2), hovertemplate="%{y:.1f}")
fig.add_scatter(x=ranges["month"], y=ranges["actual"], mode="lines", name="Actual",
                line=dict(color=c["without"], width=2), hovertemplate="%{y:.1f}")
charts.show(charts.style(fig, "Million gallons per day"), "backtest")
st.caption("Each year was forecast using only earlier data. Actual use is measured (Texas Water "
           "Development Board); forecasts are modeled.")

st.markdown("#### Why this model?")
table = scores.pivot(index="model", columns="test", values="MAPE (%)")[[ONE, FIVE, KNOWN]]
table = table.loc[scores["model"].unique()].reset_index()
table["model"] = table["model"].where(table["model"] != CHOSEN, "✔ " + CHOSEN)
st.dataframe(table.rename(columns={"model": "Model", ONE: "1 year ahead", FIVE: "5 years ahead",
                                   KNOWN: "1 year ahead, if weather were known"}),
             hide_index=True, width="stretch",
             column_config={k: st.column_config.NumberColumn(format="%.1f%%") for k in
                            ("1 year ahead", "5 years ahead", "1 year ahead, if weather were known")})
st.markdown(
    f"Lower is better. **Gradient boosting** was slightly better one year ahead, but this tool looks "
    f"decades ahead, and there the regression did better ({value(FIVE, CHOSEN):.1f}% error against "
    f"{value(FIVE, 'Gradient boosting'):.1f}%). Tree-based models can't follow a trend past the data "
    "they were trained on. **SARIMAX** scored almost the same as the regression but is harder to "
    "explain, so we kept the simpler one.")

st.markdown("#### Water use per person dropped in 2007")
yearly = monthly.assign(year=monthly["month"].dt.year)
yearly = yearly.groupby("year").apply(
    lambda g: g["gallons"].sum() / (g["population"] * g["days"]).sum(), include_groups=False)
fig = go.Figure(go.Scatter(x=yearly.index, y=yearly, mode="lines+markers", name="Use per person",
                           line=dict(color=c["with"], width=2), marker_size=8,
                           hovertemplate="%{y:.0f} gallons a day"))
charts.style(fig, "Gallons per person per day", 330).update_yaxes(rangemode="tozero")
fig.add_vline(x=2006.5, line=dict(color=c["muted"], width=1, dash="dot"))
fig.add_annotation(x=2006.7, y=215, text="City starts charging more for heavier use", showarrow=False,
                   xanchor="left", font=dict(color=c["muted"], size=13))
fig.update_layout(showlegend=False)
charts.show(fig, "per_person")
st.caption("We tested a drop at every January and July from 2002 to 2019, and January 2007 fit best. "
           "The timing matches the new rates, but that doesn't prove they caused it. The 2011 peak "
           "is the worst drought of the period.")

with st.expander("Did the ranges hold up?"):
    st.dataframe(cover.rename(columns={"forecast": "Forecast", "range": "Range (%)",
                                       "mean": "Actual inside", "count": "Checks"}).assign(
        **{"Actual inside": (cover["mean"] * 100).round(0)}), hide_index=True, width="stretch",
        column_config={"Actual inside": st.column_config.NumberColumn(format="%d%%")})
    st.markdown("The five-year test has only 10 overlapping checks, so it can't prove much. **No test "
                "here can confirm a forecast to 2050.**")
