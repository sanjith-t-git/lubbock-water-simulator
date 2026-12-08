import pytest

from lubbock_water import units


def test_round_trips():
    assert units.gallons_to_acre_feet(units.acre_feet_to_gallons(123.4)) == pytest.approx(123.4)
    assert units.acre_feet_per_year_to_mgd(units.mgd_to_acre_feet_per_year(7.4)) == pytest.approx(7.4)


def test_known_values():
    assert units.gallons_to_acre_feet(325_851) == 1
    # Hand check: 1 MGD for 365 days is 365e6 / 325,851 = 1,120.1 acre-feet.
    assert units.mgd_to_acre_feet_per_year(1, days=365) == pytest.approx(1120.1, abs=0.1)
    assert units.gallons_per_day_to_acre_feet_per_year(1500) == pytest.approx(1.68, abs=0.01)


def test_leap_year_uses_more_water_at_the_same_rate():
    assert units.mgd_to_acre_feet_per_year(1, days=366) > units.mgd_to_acre_feet_per_year(1, days=365)
