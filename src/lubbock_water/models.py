"""Demand models. Each predicts log(gallons per person per day) for future months.

    model = SomeModel().fit(table, weather)
    log_gpcd = model.predict(months, weather_for_those_months)

`table` and `weather` must end at the forecast origin. Models never look past them.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import GradientBoostingRegressor

NORMAL_YEARS = 30  # weather "normals" use the 30 years before the origin
BREAK = pd.Timestamp("2007-01-01")  # use per person dropped; see docs/interview_notes.md
WARM = range(4, 11)  # April-October: irrigation season
PEAK_SEASON = range(5, 10)


class Normals:
    """Typical weather for each calendar month, from the years before the origin."""

    def __init__(self, weather):
        recent = weather[weather.index.year > weather.index[-1].year - NORMAL_YEARS]
        self.tmax = recent["tmax"].groupby(recent.index.month).mean()
        self.rain = np.sqrt(recent["prcp"]).groupby(recent.index.month).mean()

    def anomalies(self, weather):
        month = weather.index.month
        out = pd.DataFrame(index=weather.index)
        out["hot"] = (weather["tmax"] - self.tmax.reindex(month).to_numpy()) / 10
        # Square root: the first inch of rain matters more than the fifth.
        out["wet"] = np.sqrt(weather["prcp"]) - self.rain.reindex(month).to_numpy()
        out["wet_last_month"] = out["wet"].shift(1).fillna(0)
        out["pdsi"] = weather["pdsi"]
        return out


class SeasonalNaive:
    """Same month last year."""
    name = "Same month last year"

    def fit(self, table, weather):
        last = table.iloc[-12:]
        self.by_month = np.log(last["gpcd"]).set_axis(last.index.month)
        return self

    def predict(self, months, weather=None):
        return pd.Series(self.by_month.reindex(months.month).to_numpy(), index=months)


class SeasonalAverage:
    """Average for that month over the last five years."""
    name = "Seasonal average"

    def fit(self, table, weather):
        last = np.log(table["gpcd"].iloc[-60:])
        self.by_month = last.groupby(last.index.month).mean()
        return self

    predict = SeasonalNaive.predict


class Regression:
    """Linear regression on month, weather, drought, the 2007 step and a slow trend."""

    def __init__(self, step=True, trend=True):
        self.step, self.trend = step, trend
        extras = [n for n, on in (("2007 step", step), ("trend", trend)) if on]
        self.name = "Regression: weather" + "".join(f" + {e}" for e in extras)

    def design(self, weather):
        month = weather.index.month
        x = pd.DataFrame({f"month_{m}": (month == m).astype(float) for m in range(1, 13)},
                         index=weather.index)
        a = self.normals.anomalies(weather)
        warm = month.isin(WARM).astype(float)
        x["hot_warm_season"], x["hot_cool_season"] = a["hot"] * warm, a["hot"] * (1 - warm)
        x["wet_warm_season"] = a["wet"] * warm
        x["wet_last_month"] = a["wet_last_month"] * warm
        x["pdsi"] = a["pdsi"]
        if self.step:
            after = (weather.index >= BREAK).astype(float)
            x["step"] = after
            x["step_summer"] = after * month.isin(PEAK_SEASON)
        if self.trend:
            x["trend"] = decades(weather.index)
        return x

    def fit(self, table, weather):
        self.normals = Normals(weather)
        self.result = sm.OLS(np.log(table["gpcd"]), self.design(table)).fit()
        self.residuals = self.result.resid
        return self

    def predict(self, months, weather):
        return self.result.predict(self.design(weather))


class Sarimax(Regression):
    """The full regression plus errors that carry over from last month and last year."""
    name = "SARIMAX"

    def __init__(self):
        super().__init__()
        self.name = "SARIMAX"

    def fit(self, table, weather):
        self.normals = Normals(weather)
        y = np.log(table["gpcd"]).asfreq("MS")
        x = self.design(table).asfreq("MS")
        self.result = sm.tsa.SARIMAX(y, exog=x, order=(1, 0, 0),
                                     seasonal_order=(1, 0, 0, 12)).fit(disp=False, maxiter=200)
        return self

    def predict(self, months, weather):
        return self.result.forecast(len(months), exog=self.design(weather)).set_axis(months)


class Boosting(Regression):
    """Gradient-boosted trees on the same information."""

    def __init__(self):
        super().__init__()
        self.name = "Gradient boosting"

    def design(self, weather):
        x = self.normals.anomalies(weather)
        angle = 2 * np.pi * weather.index.month / 12
        x["sin"], x["cos"], x["time"] = np.sin(angle), np.cos(angle), decades(weather.index)
        return x

    def fit(self, table, weather):
        self.normals = Normals(weather)
        # Small, slow-learning trees: there are only a few hundred months.
        self.result = GradientBoostingRegressor(
            n_estimators=300, learning_rate=0.03, max_depth=3, min_samples_leaf=8,
            subsample=0.7, random_state=0).fit(self.design(table), np.log(table["gpcd"]))
        return self

    def predict(self, months, weather):
        return pd.Series(self.result.predict(self.design(weather)), index=months)


def decades(months):
    return (months.year + (months.month - 0.5) / 12 - 2015) / 10


def candidates():
    return [SeasonalNaive(), SeasonalAverage(), Regression(step=False, trend=True),
            Regression(step=True, trend=False), Regression(), Sarimax(), Boosting()]
