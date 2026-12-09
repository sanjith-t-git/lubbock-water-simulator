import numpy as np
import pytest

from lubbock_water import costs
from lubbock_water.scenarios import (YEARS, DataCenters, Scenario, annual_outlook, load_simulations,
                                     peak_outlook, plan_potable_demand, reference, supply)


@pytest.fixture(scope="module")
def sims():
    return load_simulations()


def test_zero_data_centers_equals_baseline(sims):
    base = annual_outlook(Scenario(), sims)
    none = annual_outlook(Scenario(DataCenters(0, 5e6)), sims)
    np.testing.assert_array_equal(base.demand, none.demand)


def test_more_demand_never_delays_a_shortage(sims):
    firsts = [annual_outlook(Scenario(DataCenters(1, g)), sims).first_year_short()
              for g in (0, 1e5, 1e6, 5e6, 1e7)]
    assert firsts == sorted(firsts, reverse=True)
    chances = [annual_outlook(Scenario(DataCenters(1, g)), sims).chance_short() for g in (0, 1e6)]
    assert (chances[1] >= chances[0]).all()


def test_data_center_volume_and_ramp():
    gpd = DataCenters(2, 1000, start_year=2030, ramp_years=4, reclaimed_share=0.25).potable_gpd()
    by_year = dict(zip(YEARS, gpd))
    assert by_year[2029] == 0
    assert by_year[2030] == pytest.approx(2 * 1000 * 0.75 / 4)
    assert by_year[2033] == by_year[2050] == pytest.approx(1500)


def test_supply_matches_plan_and_projects_add():
    by_year = dict(zip(YEARS, supply(Scenario())))
    assert [by_year[y] for y in (2026, 2030, 2040, 2050)] == [43511, 43511, 41819, 37201]
    added = supply(Scenario(projects={"lake7": 2034})) - supply(Scenario())
    assert (added[YEARS < 2034] == 0).all() and (added[YEARS >= 2034] == 8300).all()
    assert plan_potable_demand()[YEARS == 2030][0] == 54152


def test_peak_uses_only_published_factors(sims):
    s = Scenario()
    ratio = peak_outlook(s, sims).demand * 1e6 / (annual_outlook(s, sims).demand * 325851 / 365.25)
    assert ratio.min() == pytest.approx(1.375, abs=0.001)
    assert ratio.max() == pytest.approx(1.476, abs=0.001)


def test_debt_service_matches_regional_plan():
    """Table 5-22: $16,106,000 (20 years) and $11,887,000 (40 years) at 3.5%."""
    reservoir = 11_887_000 / costs.annual_payment(1, 0.035, 40)
    other = reference("lake7_total_cost") - reservoir
    assert costs.annual_payment(other, 0.035, 20) == pytest.approx(16_106_000, rel=0.001)


def test_bill_change_can_be_zero_negative_or_positive():
    assert costs.monthly_bill_change(costs.CostInputs(0)) == 0
    assert costs.monthly_bill_change(costs.CostInputs(1e6)) < 0
    assert costs.monthly_bill_change(costs.CostInputs(1e6, project_share=1)) > 0


def test_project_water_is_not_charged_twice():
    c = costs.CostInputs(1e6, project_share=1e6 / 7_405_000)
    assert costs.yearly_effects(c)["Cost of serving data centers"] == pytest.approx(0, abs=1)


def test_household_bill_and_fee():
    rates = (19.40, [(1000, 0), (5000, 4.14), (10000, 7.22), (30000, 8.84), (float("inf"), 9.34)])
    assert costs.household_bill(8000, rates) == pytest.approx(19.40 + 4 * 4.14 + 3 * 7.22)
    assert costs.reservation_fee(99_999) == 0
    assert costs.reservation_fee(100_000) == pytest.approx(3005, abs=1)


def test_gaps_show_when_a_project_only_pauses_a_shortage(sims):
    s = Scenario(DataCenters(1, 1_427_000), projects={"lake7": 2034})
    gaps = annual_outlook(s, sims).gaps()
    assert gaps[0] == (2032, 2033)  # closed by Lake 7 in 2034
    assert len(gaps) == 2 and gaps[1][1] == 2050
    assert annual_outlook(Scenario(), sims).gaps() == [(2036, 2050)]
