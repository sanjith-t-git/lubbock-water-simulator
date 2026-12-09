"""Monthly modeling table: use per person per day plus weather and drought."""
import numpy as np
import pandas as pd

from . import data


def monthly_population(annual, months):
    """Population in each month, using only July 1 estimates up to that month's year.

    Within the known years we interpolate between July 1 estimates. After the last estimate we
    continue at the average growth rate of the previous five years. So a table cut off at any
    year never uses a later estimate.
    """
    log_pop = np.log(annual.sort_index())
    growth = (log_pop.iloc[-1] - log_pop.iloc[-6]) / 5 if len(log_pop) > 5 else log_pop.diff().mean()
    last, first = log_pop.index[-1], log_pop.index[0]
    early = log_pop.iloc[1] - log_pop.iloc[0]
    years = months.year + (months.month - 0.5) / 12 - 0.5  # 0.0 = July 1 of that year
    values = np.interp(years, log_pop.index, log_pop.to_numpy())
    values = np.where(years > last, log_pop.iloc[-1] + growth * (years - last), values)
    values = np.where(years < first, log_pop.iloc[0] - early * (first - years), values)
    return pd.Series(np.exp(values), index=months)


def monthly_table(start="2000-01", end="2025-12"):
    gallons = data.monthly_potable_intake()[start:end]
    table = pd.DataFrame({"gallons": gallons})
    table["days"] = table.index.days_in_month
    table["population"] = monthly_population(data.population(), table.index)
    table["gpcd"] = table["gallons"] / table["days"] / table["population"]
    table = table.join(weather_history())
    assert table.notna().all(axis=None)
    return table


def weather_history(start="1970-01", end="2025-12"):
    """Average daily high (F), rain (inches) and the PDSI drought index, by month."""
    table = data.weather()[["tmax", "prcp"]].join(data.drought("pdsi"))[start:end]
    assert table.notna().all(axis=None)
    return table


def load():
    """The processed monthly table, weather history and annual population."""
    table = pd.read_csv(data.PROCESSED / "monthly.csv", index_col="month", parse_dates=True)
    pop = pd.read_csv(data.PROCESSED / "population.csv", index_col="year")["population"]
    weather = pd.read_csv(data.PROCESSED / "weather.csv", index_col="month", parse_dates=True)
    return table, weather, pop
