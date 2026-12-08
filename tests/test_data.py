"""Checks on the downloaded data. Run scripts/download.py first."""
import pandas as pd
import pytest

from lubbock_water import data

REFERENCE = data.RAW.parent / "reference.csv"
needs_census = pytest.mark.skipif(not (data.RAW / "census").exists(), reason="run download.py")
needs_noaa = pytest.mark.skipif(not (data.RAW / "noaa/climdiv_pdsi.txt").exists(),
                                reason="run download.py")


def reference(key):
    df = pd.read_csv(REFERENCE)
    return df[df["key"] == key].set_index("year")["value"]


def test_survey_number_is_lubbocks_pws_id():
    df = pd.read_csv(data.RAW / "twdb/survey_status.csv", dtype=str, encoding="utf-8-sig")
    assert set(df.loc[df["surveyNo"] == data.SURVEY_NO, "PWSCode"]) == {data.PWS_ID}


def test_no_missing_or_zero_months_2000_2025():
    series = data.monthly_potable_intake()["2000":"2025"]
    assert list(series.index) == list(pd.date_range("2000-01-01", "2025-12-01", freq="MS"))
    assert (series > 0).all()


def test_months_add_up_to_reported_totals():
    df = data.intake_by_source()
    df = df[df["water_type"].isin(data.POTABLE) & (df["year"] >= 2000)]
    assert (df[data.MONTHS].sum(axis=1) - df["total"]).abs().max() <= 12  # rounding


def test_2025_intake_is_within_2_percent_of_city_treated_volume():
    intake = data.monthly_potable_intake()["2025"].sum()
    treated = reference("water_treated").iloc[0]
    assert intake == pytest.approx(treated, rel=0.02)


def test_intake_matches_twdb_per_person_report():
    """Two separate TWDB reports should agree once reuse is removed."""
    for year in range(2016, 2025):
        potable = data.monthly_potable_intake()[str(year)].sum()
        summary = data.gpcd_summary(year)
        assert potable == pytest.approx(summary["intake"] - summary["reuse"], abs=50)


@needs_census
def test_population_has_no_jump_where_series_join():
    growth = data.population().pct_change().dropna()
    assert list(data.population().index) == list(range(2000, 2026))
    assert growth.between(0, 0.025).all()


@needs_noaa
def test_weather_and_drought_are_complete():
    months = pd.date_range("2000-01-01", "2025-12-01", freq="MS")
    assert data.weather().loc[months].notna().all(axis=None)
    for index in ("pdsi", "phdi", "sp12"):
        assert data.drought(index).reindex(months).notna().all()


def test_plan_supplies_add_up():
    parts = sum(reference(f"plan_supply_{s}") for s in
                ("lake_alan_henry", "bailey_county", "lamb_county", "crmwa", "reuse"))
    assert (parts - reference("plan_supply_total")).abs().max() <= 1
