import numpy as np
import pandas as pd
import pytest

from lubbock_water import backtest, features, models, simulate

ORIGIN = 2018


@pytest.fixture(scope="module")
def inputs():
    return features.load()


@pytest.mark.parametrize("model", models.candidates(), ids=lambda m: m.name)
def test_no_future_information(model, inputs):
    """Scrambling everything after the origin must not change the forecast."""
    table, weather, pop = inputs
    before = backtest.forecast(model, table, weather, pop, ORIGIN, 1)["realistic"]
    t2, w2, p2 = table.copy(), weather.copy(), pop.copy().astype(float)
    t2.loc[t2.index.year > ORIGIN, ["gallons", "gpcd", "population", "tmax", "prcp", "pdsi"]] *= 3
    w2.loc[w2.index.year > ORIGIN] *= 3
    p2.loc[p2.index > ORIGIN] *= 3
    after = backtest.forecast(model, t2, w2, p2, ORIGIN, 1)["realistic"]
    pd.testing.assert_series_equal(before, after)


def test_regression_signs_make_sense(inputs):
    table, weather, _ = inputs
    p = models.Regression().fit(table, weather).result.params
    assert p["hot_warm_season"] > 0  # hotter: more use
    assert p["wet_warm_season"] < 0  # rainier: less use
    assert p["pdsi"] < 0  # PDSI is lower in drought
    assert p["step_summer"] < 0 and p["trend"] < 0


def test_simulation_is_repeatable_and_drier_means_more_use(inputs):
    table, weather, _ = inputs
    a, trend, _ = simulate.simulate(table, weather, 3, n=300)
    b, _, _ = simulate.simulate(table, weather, 3, n=300)
    dry, _, _ = simulate.simulate(table, weather, 3, n=300, kind="dry")
    drought, _, _ = simulate.simulate(table, weather, 3, n=300, kind="2011")
    np.testing.assert_array_equal(a, b)
    assert a.mean() < dry.mean() < drought.mean()


def test_trend_share(inputs):
    use, trend = np.full((2, 10), 100.0), np.array([-0.1, -0.1])
    np.testing.assert_allclose(simulate.apply_trend(use, trend, [0, 1])[:, -1],
                               [100, 100 * np.exp(-0.1)])


def test_future_population_continues_recent_growth():
    pop = pd.Series({y: 1000 * 1.01 ** (y - 2010) for y in range(2010, 2021)})
    months = pd.DatetimeIndex(["2025-06-15", "2025-07-01"])
    got = features.monthly_population(pop, months)
    assert got.iloc[1] == pytest.approx(1000 * 1.01 ** 15, rel=0.002)
