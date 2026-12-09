"""Compare models on past years and check that the forecast ranges hold up.

Writes data/processed/backtest_*.csv, which the app's Model check page shows.
"""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm

from lubbock_water import backtest, data, features, models, simulate

ONE_YEAR = range(2011, 2025)  # last training year; forecasts cover 2012-2025
FIVE_YEAR = range(2011, 2021)


def coverage(table, weather, population):
    """How often actual use fell inside the 80% and 95% ranges."""
    daily = table["gallons"] / table["days"] / 1e6
    yearly = (table["gallons"].groupby(table.index.year).sum()
              / table["days"].groupby(table.index.year).sum() / 1e6)
    hits, ranges = [], []
    for origin in ONE_YEAR:
        train, past, pop = backtest.cut(table, weather, population, origin)
        use, trend, monthly = simulate.simulate(train, past, 5, n=2000)
        share = simulate.trend_shares(len(trend))
        people = features.monthly_population(pop, backtest.months_after(origin, 5))
        people = people.to_numpy().reshape(5, 12)
        part = (np.arange(12) + 0.5) / 120
        month_sims = monthly[:, 0] * np.exp((share * trend)[:, None] * part) * people[0] / 1e6
        year_sims = simulate.apply_trend(use, trend, share) * people.mean(axis=1) / 1e6
        checks = [("Each month, 1 year ahead", month_sims, daily[str(origin + 1)].to_numpy()),
                  ("Yearly average, 1 year ahead", year_sims[:, [0]], [yearly[origin + 1]])]
        if origin in FIVE_YEAR:
            checks.append(("Yearly average, 5 years ahead", year_sims[:, [4]], [yearly[origin + 5]]))
        for label, sims, actual in checks:
            for level in (80, 95):
                low, high = np.percentile(sims, [50 - level / 2, 50 + level / 2], axis=0)
                for lo, hi, a in zip(low, high, actual):
                    hits.append((label, level, lo <= a <= hi))
        low, mid, high = np.percentile(month_sims, [10, 50, 90], axis=0)
        ranges.append(pd.DataFrame({"low": low, "middle": mid, "high": high,
                                    "actual": daily[str(origin + 1)]}))
    out = pd.DataFrame(hits, columns=["forecast", "range", "inside"])
    out = out.groupby(["forecast", "range"], sort=False)["inside"].agg(["mean", "count"])
    return out.reset_index(), pd.concat(ranges).rename_axis("month")


def break_scan(table, weather):
    """Fit the regression with the drop placed at each January and July; lower BIC is better."""
    rows, original = [], models.BREAK
    for date in pd.date_range("2002-01-01", "2019-07-01", freq="6MS"):
        models.BREAK = date
        rows.append((date, models.Regression(trend=False).fit(table, weather).result.bic))
    models.BREAK = original
    return pd.DataFrame(rows, columns=["break_date", "bic"])


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=sm.tools.sm_exceptions.ConvergenceWarning)
    table, weather, population = features.load()
    one = backtest.run(models.candidates(), table, weather, population, ONE_YEAR, 1)
    five = backtest.annual(
        backtest.run(models.candidates(), table, weather, population, FIVE_YEAR, 5))
    five = five[five["year"] == five["origin"] + 5]
    scores = pd.concat({
        "1 year ahead, monthly": backtest.score(one),
        "1 year ahead, monthly, weather known": backtest.score(one, "known_weather"),
        "5 years ahead, yearly average": backtest.score(five)}, names=["test"])
    out = data.PROCESSED
    scores.round(3).to_csv(out / "backtest_scores.csv")
    cover, ranges = coverage(table, weather, population)
    cover.round(3).to_csv(out / "backtest_coverage.csv", index=False)
    ranges.round(3).to_csv(out / "backtest_ranges.csv")
    scan = break_scan(table, weather)
    scan.to_csv(out / "break_scan.csv", index=False, float_format="%.2f")
    final = models.Regression().fit(table, weather)
    robust = final.result.get_robustcov_results("HAC", maxlags=12)
    pd.DataFrame({"coefficient": final.result.params, "low": robust.conf_int()[:, 0],
                  "high": robust.conf_int()[:, 1]}).round(4).to_csv(out / "coefficients.csv",
                                                                    index_label="term")
    print(scores.round(2).to_string(), "\n\n", cover.to_string(), "\n")
    print("Best break:", scan.loc[scan["bic"].idxmin(), "break_date"].date(),
          "| R2:", round(final.result.rsquared, 3))
