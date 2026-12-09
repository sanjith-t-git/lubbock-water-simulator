"""Rolling-origin backtests: train through December, forecast ahead, move on a year.

Two scores per model:
- realistic: future weather is unknown, so average over each of the previous 30 weather years
- known weather: uses the weather that really happened, to separate model error from weather
"""
import numpy as np
import pandas as pd

from .features import monthly_population
from .models import NORMAL_YEARS


def cut(table, weather, population, origin):
    """Everything known at the end of `origin`, with population re-derived from that point."""
    pop = population[population.index <= origin]
    train = table[table.index.year <= origin].copy()
    train["population"] = monthly_population(pop, train.index)
    train["gpcd"] = train["gallons"] / train["days"] / train["population"]
    return train, weather[weather.index.year <= origin], pop


def months_after(origin, years):
    return pd.date_range(f"{origin + 1}-01-01", periods=12 * years, freq="MS")


def weather_year(weather, year, months):
    """Replay one past calendar year for every year in `months`."""
    source = weather[weather.index.year == year]
    tiled = np.tile(source.to_numpy(), (len(months) // 12, 1))
    return pd.DataFrame(tiled, index=months, columns=source.columns)


def forecast(model, table, weather, population, origin, years=1):
    """Forecast total use (million gallons per day) with realistic and known weather."""
    train, past_weather, pop = cut(table, weather, population, origin)
    model.fit(train, past_weather)
    months = months_after(origin, years)
    people = monthly_population(pop, months)
    past_years = range(origin - NORMAL_YEARS + 1, origin + 1)
    runs = [np.exp(model.predict(months, weather_year(past_weather, y, months)))
            for y in past_years]
    out = pd.DataFrame({"realistic": np.mean(runs, axis=0) * people / 1e6}, index=months)
    if months[-1] <= weather.index[-1]:
        out["known_weather"] = np.exp(model.predict(months, weather.loc[months])) * people / 1e6
    return out


def run(models, table, weather, population, origins, years):
    """Forecasts against actual use for every model and origin."""
    actual = table["gallons"] / table["days"] / 1e6
    rows = []
    for model in models:
        for origin in origins:
            f = forecast(model, table, weather, population, origin, years)
            f["actual"] = actual.reindex(f.index)
            rows.append(f.assign(model=model.name, origin=origin).rename_axis("month").reset_index())
    return pd.concat(rows, ignore_index=True)


def score(results, column="realistic"):
    error = results[column] - results["actual"]
    grouped = pd.DataFrame({
        "model": results["model"], "abs": error.abs(),
        "pct": error.abs() / results["actual"] * 100, "bias": error}).groupby("model", sort=False)
    out = grouped.mean()
    return out.rename(columns={"abs": "MAE (MGD)", "pct": "MAPE (%)", "bias": "Bias (MGD)"})


def annual(results):
    """Collapse monthly forecasts to calendar-year averages."""
    r = results.assign(year=results["month"].dt.year, days=results["month"].dt.days_in_month)
    cols = [c for c in ("realistic", "known_weather", "actual") if c in r]
    weighted = r[cols].multiply(r["days"], axis=0).join(r[["model", "origin", "year", "days"]])
    out = weighted.groupby(["model", "origin", "year"], sort=False).sum()
    return out[cols].div(out["days"], axis=0).reset_index()
