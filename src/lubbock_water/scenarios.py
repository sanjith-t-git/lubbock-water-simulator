"""Compare demand with supply, year by year. Two separate checks:

- annual: potable demand against potable supply, in acre-feet per year
- peak day: the busiest day against daily capacity, in million gallons per day (MGD)
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data import PROCESSED, RAW
from .simulate import apply_trend, trend_shares
from .units import gallons_per_day_to_acre_feet_per_year as gpd_to_afy

YEARS = np.arange(2026, 2051)
BASE_YEAR = 2025
PEAK_FACTOR = {"sealed": 1.0, "hybrid": 6.5, "evaporative": 1.5}  # assumed; docs/presets.md


def reference(key):
    df = pd.read_csv(RAW.parent / "reference.csv")
    values = df[df["key"] == key].set_index("year")["value"]
    return values.iloc[0] if len(values) == 1 else values.rename(index=int)


@dataclass
class DataCenters:
    count: int = 0
    gallons_per_day: float = 0  # each, yearly average
    start_year: int = 2028
    ramp_years: int = 3  # years to reach full use
    reclaimed_share: float = 0  # share met with treated wastewater, not drinking water
    peak_factor: float = 1.0

    def potable_gpd(self):
        """City drinking water used in each year of YEARS, in gallons per day."""
        ramp = np.clip((YEARS - self.start_year + 1) / max(self.ramp_years, 1), 0, 1)
        return self.count * self.gallons_per_day * (1 - self.reclaimed_share) * ramp


@dataclass
class Scenario:
    centers: DataCenters = field(default_factory=DataCenters)
    growth: float = 0.011  # population growth per year
    weather: str = "typical"
    trend: str = "range"  # "range", "flat" or "continues"
    projects: dict = field(default_factory=dict)  # name -> first year of service
    lake7_yield: float = 8_300
    supply_cut: float = 0  # share of existing supply lost


def _by_decade(key):
    """Plan values between 2030 and 2050, joined by straight lines; 2030's value before that."""
    values = reference(key)
    return np.interp(YEARS, values.index, values)


EXISTING = ("lake_alan_henry", "bailey_county", "lamb_county", "crmwa")


def supply(s: Scenario):
    """Potable supply, acre-feet per year. Plan projects count only if switched on."""
    total = sum(_by_decade(f"plan_supply_{k}") for k in EXISTING) * (1 - s.supply_cut)
    yields = {"lake7": np.full(len(YEARS), float(s.lake7_yield)),
              "crmwa_expansion": _by_decade("plan_project_crmwa_expansion"),
              "potable_reuse": _by_decade("plan_project_potable_reuse")}
    for name, start in s.projects.items():
        total = total + np.where(YEARS >= start, yields[name], 0)
    return total


def plan_potable_demand():
    """The regional plan's demand without its non-potable reuse customers."""
    return _by_decade("plan_demand_total") - _by_decade("plan_supply_reuse")


def load_simulations():
    with np.load(PROCESSED / "simulations.npz") as f:
        return {k: f[k] for k in f.files}


def population(growth):
    base = pd.read_csv(PROCESSED / "population.csv", index_col="year")["population"][BASE_YEAR]
    return base * (1 + growth) ** (YEARS - BASE_YEAR)


def city_gpd(s: Scenario, sims):
    """City use without new data centers: gallons per day, shape (simulations, years)."""
    use, trend = sims[f"use_{s.weather}"], sims["trend"]
    share = {"range": trend_shares(len(trend)), "flat": 0.0, "continues": 1.0}[s.trend]
    return apply_trend(use, trend, np.broadcast_to(share, len(trend))) * population(s.growth)


@dataclass
class Outlook:
    demand: np.ndarray  # (simulations, years)
    limit: np.ndarray  # (years,)

    def percentile(self, q):
        return np.percentile(self.demand, q, axis=0)

    def chance_short(self):
        """Share of simulations above the limit, in each year."""
        return (self.demand > self.limit).mean(axis=0)

    def first_year_short(self, q=50):
        """First year the q-th percentile of demand passes the limit, or None."""
        over = self.percentile(q) > self.limit
        return int(YEARS[over.argmax()]) if over.any() else None

    def gaps(self, q=50):
        """Every stretch of years above the limit, as (first, last). A new project can close a
        gap that later reopens, so the first year alone can mislead."""
        over = np.concatenate([[False], self.percentile(q) > self.limit, [False]])
        edges = np.flatnonzero(over[1:] != over[:-1])
        return [(int(YEARS[a]), int(YEARS[b - 1])) for a, b in zip(edges[::2], edges[1::2])]


def annual_outlook(s: Scenario, sims):
    return Outlook(gpd_to_afy(city_gpd(s, sims) + s.centers.potable_gpd()), supply(s))


def peak_outlook(s: Scenario, sims, seed=2):
    """Peak factors are drawn from the five years the city has published (1.37 to 1.48)."""
    factors = (reference("peak_day_use") / reference("average_day_use")).to_numpy()
    city = city_gpd(s, sims)
    drawn = np.random.default_rng(seed).choice(factors, size=city.shape)
    peak = city * drawn + s.centers.potable_gpd() * s.centers.peak_factor
    return Outlook(peak / 1e6, np.full(len(YEARS), reference("peak_supply_capacity") / 1e6))
