"""Build web/public/data.json, and web/test/cases.json for checking the website against Python.

The website can't ship 3,000 simulations, and doesn't need to. City demand is (use per person) x
population, and population is the same in every simulation. So multiplying a percentile of use per
person by population gives exactly the percentile of demand. We save percentiles only.
"""
import json
from dataclasses import asdict
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from lubbock_water import costs, scenarios, simulate
from lubbock_water.data import PROCESSED
from lubbock_water.presets import COOLING, PRESETS
from lubbock_water.scenarios import YEARS, DataCenters, Scenario, reference

WEB = Path(__file__).resolve().parents[1] / "web"
TRENDS = ("range", "flat", "continues")
GRID = np.linspace(0, 100, 201)


def per_person(sims):
    """Percentiles of gallons per person per day, for an average day and for the busiest day."""
    out = {}
    people = scenarios.population(0.011)
    capacity_rng = np.random.default_rng(2)  # same draw as scenarios.peak_outlook
    factors = (reference("peak_day_use") / reference("average_day_use")).to_numpy()
    drawn = capacity_rng.choice(factors, size=sims["use_typical"].shape)
    for weather, trend in product(simulate.WEATHER, TRENDS):
        use = scenarios.city_gpd(Scenario(weather=weather, trend=trend), sims) / people
        out[f"{weather}/{trend}"] = {
            "average": np.percentile(use, GRID, axis=0).T.round(3).tolist(),
            "peak": np.percentile(use * drawn, [10, 50, 90], axis=0).T.round(3).tolist()}
    return out


def by_decade(key):
    return scenarios._by_decade(key).round(2).tolist()


def model_check():
    scores = pd.read_csv(PROCESSED / "backtest_scores.csv")
    ranges = pd.read_csv(PROCESSED / "backtest_ranges.csv")
    monthly = pd.read_csv(PROCESSED / "monthly.csv", parse_dates=["month"])
    year = monthly["month"].dt.year
    use = monthly["gallons"].groupby(year).sum() / (
        monthly["population"] * monthly["days"]).groupby(year).sum()
    return {"scores": scores.to_dict("records"),
            "coverage": pd.read_csv(PROCESSED / "backtest_coverage.csv").to_dict("records"),
            "ranges": ranges.to_dict("list"),
            "per_person": {"year": use.index.tolist(), "value": use.round(1).tolist()}}


def cases(sims):
    """Scenarios with Python's answers. web/test/model.test.js must reproduce them."""
    picks = [
        Scenario(),
        Scenario(DataCenters(1, 1500)),
        Scenario(DataCenters(1, 1_427_000, peak_factor=1.5)),
        Scenario(DataCenters(1, 1_427_000, peak_factor=1.5), projects={"lake7": 2034}),
        Scenario(DataCenters(3, 217_000, 2031, 5, 0.25, 6.5), 0.019, "dry", "flat"),
        Scenario(DataCenters(2, 7_705_800, 2030, 1, 0, 1.5), 0.005, "2011", "continues",
                 {"lake7": 2036, "crmwa_expansion": 2035, "potable_reuse": 2040}, 11_975, 0.15)]
    out = []
    for s in picks:
        annual, peak = scenarios.annual_outlook(s, sims), scenarios.peak_outlook(s, sims)
        sold = s.centers.count * s.centers.gallons_per_day * (1 - s.centers.reclaimed_share)
        bills = [costs.monthly_bill_change(costs.CostInputs(sold, project_share=p)) for p in (0, .3, 1)]
        out.append({"scenario": asdict(s), "expected": {
            "supply": annual.limit.tolist(), "gaps": annual.gaps(),
            **{f"p{q}": annual.percentile(q).tolist() for q in (10, 50, 90)},
            "chance": annual.chance_short().tolist(),
            **{f"peak{q}": peak.percentile(q).tolist() for q in (10, 50, 90)},
            "bills": bills, "fee": costs.reservation_fee(s.centers.gallons_per_day)}})
    return out


def main():
    sims = scenarios.load_simulations()
    ref = pd.read_csv(PROCESSED.parent / "reference.csv", dtype=str).fillna("")
    data = {
        "years": YEARS.tolist(), "grid_step": 0.5, "base_population": int(
            scenarios.population(0)[0]),
        "average_day_2025": int(reference("average_day_use")[2025]),
        "capacity_mgd": reference("peak_supply_capacity") / 1e6,
        "households": int(reference("single_family_connections")),
        "use": per_person(sims),
        "supply": {k: by_decade(f"plan_supply_{k}") for k in scenarios.EXISTING},
        "projects": {"crmwa_expansion": by_decade("plan_project_crmwa_expansion"),
                     "potable_reuse": by_decade("plan_project_potable_reuse")},
        "plan_demand": scenarios.plan_potable_demand().round(2).tolist(),
        "weather": simulate.WEATHER, "peak_factor": scenarios.PEAK_FACTOR,
        "cooling": {k: asdict(v) for k, v in COOLING.items()},
        "presets": [asdict(p) for p in PRESETS],
        "model": model_check(),
        "reference": ref.to_dict("records")}
    (WEB / "public").mkdir(parents=True, exist_ok=True)
    (WEB / "test").mkdir(exist_ok=True)
    path = WEB / "public" / "data.json"
    path.write_text(json.dumps(data, separators=(",", ":")))
    (WEB / "test" / "cases.json").write_text(json.dumps(cases(sims)))
    print(f"data.json: {path.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
