"""Plotly charts in one shared style, for light and dark mode."""
import plotly.graph_objects as go
import streamlit as st

LIGHT = {"with": "#257de0", "without": "#f47230", "band": "rgba(37,125,224,0.16)",
         "ink": "#191919", "muted": "#666666", "grid": "#e6e6e6", "surface": "#ffffff"}
DARK = {"with": "#338ced", "without": "#e76624", "band": "rgba(51,140,237,0.24)",
        "ink": "#efefef", "muted": "#9c9c9c", "grid": "#333333", "surface": "#0e1117"}


def colors():
    return DARK if st.context.theme.type == "dark" else LIGHT


def style(fig, y_title, height=400):
    c = colors()
    fig.update_layout(
        height=height, margin=dict(l=64, r=12, t=12, b=32), hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=c["ink"], size=14), hoverlabel=dict(bgcolor=c["surface"]),
        legend=dict(orientation="h", y=-0.14, x=0, font=dict(color=c["ink"])))
    fig.update_xaxes(showgrid=False, tickfont=dict(color=c["muted"]), linecolor=c["grid"])
    fig.update_yaxes(title=dict(text=y_title, font=dict(color=c["muted"], size=13)),
                     gridcolor=c["grid"], tickfont=dict(color=c["muted"]), zeroline=False, automargin=True)
    return fig


def show(fig, key):
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})


def outlook(years, scenario, baseline, limit_name, y_title, number, has_centers, plan=None):
    """Demand with and without data centers, against a limit."""
    c, fig = colors(), go.Figure()
    low, mid, high = (scenario.percentile(q) for q in (10, 50, 90))
    fig.add_scatter(x=years, y=high, mode="lines", line_width=0, showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=years, y=low, mode="lines", line_width=0, fill="tonexty", fillcolor=c["band"],
                    name="Likely range (8 in 10 runs)", customdata=high,
                    hovertemplate=f"%{{y:{number}}} to %{{customdata:{number}}}")
    if has_centers:
        fig.add_scatter(x=years, y=baseline.percentile(50), mode="lines",
                        line=dict(color=c["without"], width=2, dash="dash"),
                        name="Without data centers", hovertemplate=f"%{{y:{number}}}")
    fig.add_scatter(x=years, y=mid, mode="lines", line=dict(color=c["with"], width=2.5),
                    name="With data centers" if has_centers else "Middle forecast",
                    hovertemplate=f"%{{y:{number}}}")
    fig.add_scatter(x=years, y=scenario.limit, mode="lines", line=dict(color=c["ink"], width=2.5),
                    name=limit_name, hovertemplate=f"%{{y:{number}}}")
    if plan is not None:
        fig.add_scatter(x=years, y=plan, mode="lines",
                        line=dict(color=c["muted"], width=2, dash="dot"),
                        name="Regional plan's demand", hovertemplate=f"%{{y:{number}}}")
    return style(fig, y_title)
