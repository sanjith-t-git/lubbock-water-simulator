"""Simulate many possible futures for use per person, to get ranges instead of one line.

Each simulated future draws:
1. regression coefficients, from their estimated uncertainty
2. a past weather year for each future year (last 30 years, or the driest of them)
3. a past year of model errors for each future year, kept in order within the year
4. how much of the slow downward trend continues: anywhere from none to all of it
5. a slow random drift in habits, which makes the range widen with time
"""
import numpy as np
import pandas as pd

from .backtest import months_after, weather_year
from .models import NORMAL_YEARS, Regression, decades

# Yearly drift in log use (standard deviation). An assumption: backtests of up to five years pass
# with anything from 0 to 0.03, so the data cannot pin it down. 0.01 adds about 5% by 2050.
DRIFT = 0.01
WEATHER = {
    "typical": "Typical mix of years",
    "dry": "Dry years only (driest third of the last 30)",
    "2011": "2011 drought every year (stress test)",
}


def weather_years(weather, kind="typical"):
    last = weather.index[-1].year
    years = np.arange(last - NORMAL_YEARS + 1, last + 1)
    if kind == "typical":
        return years
    if kind == "2011":
        return np.array([2011])
    warm = weather[weather.index.month.isin(range(4, 11))]
    dryness = warm["pdsi"].groupby(warm.index.year).mean().loc[years]
    return np.sort(dryness.nsmallest(NORMAL_YEARS // 3).index.to_numpy())


def simulate(train, weather, years, n=2000, kind="typical", drift=DRIFT, seed=0):
    """Returns (use, trend, monthly), where log use per person in future year k (1, 2, ...) is
    log(use[:, k-1]) + share * trend * k / 10.

    `use` is average gallons per person per day, shape (n, years), with the trend frozen at the
    origin. `monthly` is the same before averaging, shape (n, years, 12). `trend` is the change in log use per decade, shape (n,). Keeping them apart lets the
    app switch the trend on or off without refitting.
    """
    rng = np.random.default_rng(seed)
    model = Regression().fit(train, weather)
    origin = train.index[-1].year
    months = months_after(origin, 1)
    # Newey-West covariance: allows for errors that are related from month to month.
    robust = model.result.get_robustcov_results("HAC", maxlags=12)
    coef = rng.multivariate_normal(model.result.params, robust.cov_params(), size=n)
    names = list(model.result.params.index)

    pool = weather_years(weather, kind)
    designs = []
    for y in pool:
        x = model.design(weather_year(weather, y, months))
        x["trend"] = decades(pd.DatetimeIndex([f"{origin}-12-01"]))[0]
        designs.append(x.to_numpy())
    level = np.einsum("ymk,nk->nym", np.array(designs), coef)  # sim x weather year x month

    residual_years = [g.to_numpy() for _, g in model.residuals.groupby(model.residuals.index.year)]
    residual_years = np.array(residual_years)
    w = rng.integers(len(pool), size=(n, years))
    e = rng.integers(len(residual_years), size=(n, years))
    walk = np.cumsum(rng.normal(0, drift, size=(n, years)), axis=1)
    monthly = np.exp(level[np.arange(n)[:, None], w] + residual_years[e] + walk[:, :, None])
    days = months.days_in_month.to_numpy()
    return (monthly * days).sum(axis=2) / days.sum(), coef[:, names.index("trend")], monthly


def apply_trend(use, trend, share):
    """Add the slow trend. `share` is 0 (stops now) to 1 (continues), one value or one per run."""
    k = np.arange(1, use.shape[1] + 1) / 10
    return use * np.exp((np.asarray(share) * trend)[:, None] * k)


def trend_shares(n, seed=1):
    return np.random.default_rng(seed).uniform(0, 1, n)
