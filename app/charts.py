"""Plotly charts in one shared style, for light and dark mode.

Blue always means water supply, or money that lowers bills. Demand is drawn in the text color, so
no color suggests that data centers are good or bad.
"""
import plotly.graph_objects as go
import streamlit as st

LIGHT = {"water": "#0b6e9e", "water_fill": "rgba(11,110,158,0.20)", "water_none": "rgba(11,110,158,0)",
         "band": "rgba(20,36,44,0.10)", "ink": "#14242c", "muted": "#566973", "grid": "#e3eaed",
         "surface": "#f9fbfc"}
DARK = {"water": "#4db0de", "water_fill": "rgba(77,176,222,0.28)", "water_none": "rgba(77,176,222,0)",
        "band": "rgba(230,238,242,0.12)", "ink": "#e6eef2", "muted": "#9db0ba", "grid": "#223038",
        "surface": "#0f181d"}
FONT = "'Public Sans', sans-serif"


def colors():
    return DARK if st.context.theme.type == "dark" else LIGHT


def style(fig, y_title=None, height=400):
    """The unit sits above the axis, where it reads left to right."""
    c = colors()
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=32 if y_title else 8, b=28), hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
        dragmode=False, font=dict(family=FONT, color=c["ink"], size=14),
        hoverlabel=dict(bgcolor=c["surface"], bordercolor=c["grid"], font=dict(family=FONT)))
    fig.update_xaxes(showgrid=False, tickfont=dict(color=c["muted"]), linecolor=c["grid"],
                     fixedrange=True, spikecolor=c["muted"], spikethickness=1, spikedash="solid")
    fig.update_yaxes(gridcolor=c["grid"], tickfont=dict(color=c["muted"]), zeroline=False,
                     automargin=True, fixedrange=True, separatethousands=True, tickformat=",")
    if y_title:
        fig.add_annotation(text=y_title, xref="paper", yref="paper", x=0, y=1, yshift=26,
                           xanchor="left", showarrow=False, font=dict(color=c["muted"], size=13))
    return fig


def label(fig, x, y, text, color, above=True, align="right", bold=False):
    fig.add_annotation(x=x, y=y, text=f"<b>{text}</b>" if bold else text, showarrow=False,
                       xanchor=align, yshift=14 if above else -32,  # clear of a line rising to the right
                       font=dict(color=color, size=13))


def show(fig, key):
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})


def outlook(years, scenario, baseline, limit_name, unit, number, has_centers, plan=None, height=440):
    """Supply as a water surface, with demand rising through it."""
    c, fig = colors(), go.Figure()
    low, mid, high = (scenario.percentile(q) for q in (10, 50, 90))
    base, limit = baseline.percentile(50), scenario.limit
    starts = [start for start, _ in scenario.gaps()]
    starts_base = [start for start, _ in baseline.gaps()]
    # Name lines at their right end, or further left when a marked year is in the way.
    end = -1 if max(starts + starts_base, default=0) < years[-8] else -12
    bottom = min(low.min(), limit.min())
    top = max(high.max(), limit.max(), plan.max() if plan is not None else 0)
    pad = (top - bottom) * 0.08
    # The axis doesn't start at zero, so the water fades out instead of filling to a false floor.
    fig.add_scatter(x=years, y=[bottom - pad] * len(years), mode="lines", line_width=0,
                    hoverinfo="skip")
    fig.add_scatter(x=years, y=limit, mode="lines", line=dict(color=c["water"], width=3),
                    fill="tonexty", fillgradient=dict(type="vertical", colorscale=[
                        [0, c["water_none"]], [1, c["water_fill"]]]),
                    name=limit_name, hovertemplate=f"%{{y:{number}}}")
    fig.add_scatter(x=years, y=high, mode="lines", line_width=0, hoverinfo="skip")
    fig.add_scatter(x=years, y=low, mode="lines", line_width=0, fill="tonexty", fillcolor=c["band"],
                    name="Likely range", customdata=high,
                    hovertemplate=f"%{{y:{number}}} to %{{customdata:{number}}}")
    if plan is not None:
        fig.add_scatter(x=years, y=plan, mode="lines", line=dict(color=c["muted"], width=2, dash="dot"),
                        name="Regional plan's demand", hovertemplate=f"%{{y:{number}}}")
        label(fig, years[-1], plan[-1], "Regional plan's demand", c["muted"], above=False)
    if has_centers:
        fig.add_scatter(x=years, y=base, mode="lines", line=dict(color=c["muted"], width=2, dash="dash"),
                        name="Demand without", hovertemplate=f"%{{y:{number}}}")
        label(fig, years[end], base[end], "Without", c["muted"], above=False)
    fig.add_scatter(x=years, y=mid, mode="lines", line=dict(color=c["ink"], width=3),
                    name="Demand with" if has_centers else "Demand", hovertemplate=f"%{{y:{number}}}")
    label(fig, years[end], mid[end], "With data centers" if has_centers else "Demand", c["ink"], bold=True)
    label(fig, years[0], limit[0], limit_name, c["water"], align="left", bold=True)

    if has_centers:
        for year in set(starts_base) - set(starts):
            mark(fig, years, limit, year, c["muted"], above=False)
    for year in starts:
        mark(fig, years, limit, year, c["ink"], above=True)
    style(fig, unit, height).update_yaxes(range=[bottom - pad, top + pad])
    return fig


def mark(fig, years, limit, year, color, above):
    """Label a year when demand rises above the limit."""
    y = limit[list(years).index(year)]
    fig.add_scatter(x=[year], y=[y], mode="markers", hoverinfo="skip",
                    marker=dict(size=11, color=colors()["surface"], line=dict(color=color, width=3)))
    fig.add_annotation(x=year, y=y, text=f"<b>{year}</b>", showarrow=False, yshift=24 if above else -24,
                       font=dict(family="Overpass, sans-serif", size=18, color=color))
