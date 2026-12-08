import pytest

from lubbock_water.presets import COOLING, PRESETS, reservation_fee_applies

BY_KEY = {p.key: p for p in PRESETS}


def test_ranges_are_ordered():
    for c in COOLING.values():
        assert c.low <= c.typical <= c.high
    for p in PRESETS:
        low, typical, high = (p.gallons_per_day(x) for x in ("low", "typical", "high"))
        assert 0 < low <= typical <= high


def test_infrared_uses_the_company_figure():
    assert BY_KEY["infrared"].gallons_per_day() == 1_500
    # Its stated use per MW is the basis for the low end of sealed-loop cooling.
    assert 1_500 / 27 == pytest.approx(COOLING["sealed"].low, abs=1)


def test_rates_match_their_sources():
    litres_per_gallon = 3.785412
    # Alston et al., Table 2: 200 MW of IT load for a year, direct water in million m3.
    for m3, rate in ((0.21e6, COOLING["sealed"].high), (6.45e6, COOLING["evaporative"].high)):
        assert m3 * 1000 / litres_per_gallon / 365 / 200 == pytest.approx(rate, rel=0.01)
    # HARC, slide 20: a 1,200 MW campus in Abilene, billion gallons a year.
    for billions, rate in ((0.6, COOLING["hybrid"].low), (1.3, COOLING["hybrid"].high),
                           (4.9, COOLING["evaporative"].low)):
        assert billions * 1e9 / 365 / 1200 == pytest.approx(rate, rel=0.01)


def test_fee_threshold():
    assert reservation_fee_applies(100_000)
    assert not reservation_fee_applies(99_999)
