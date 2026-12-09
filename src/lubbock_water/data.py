"""Load the raw files for Lubbock. Nothing here fills, smooths or estimates values."""
import io
import re
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
PROCESSED = RAW.parent / "processed"

PWS_ID = "TX1520002"
SURVEY_NO = "0518000"  # TWDB's ID for TX1520002 (see twdb/survey_status.csv)
CLIMATE_DIVISION = "4101"  # NOAA: Texas (41), High Plains (01)
PLACE_FIPS = ("48", "45000")  # Texas, Lubbock city
POTABLE = ("Ground Water", "Surface Water")  # i.e. everything except Reuse
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _number(column):
    return pd.to_numeric(column.str.replace(",", ""), errors="coerce")


def intake_by_source(raw=RAW):
    """One row per year and water source, in gallons."""
    df = pd.read_csv(raw / "twdb/intake_region_o.csv", dtype=str, encoding="utf-8-sig")
    # Filter on survey number: the organization name changes in 2024.
    df = df[df["TWDB_Survey_No"] == SURVEY_NO].rename(columns={
        "Year": "year", "Water_Type": "water_type", "Purchasd___Self_Supplied": "supply",
        "Aquifer_Source": "aquifer", "Surface_Water_Source": "reservoir",
        "Source_County": "county", "TWDB_Estimated_Volume": "twdb_estimated",
        "Population_Served": "population_served", "Total_Intake__Gallons_": "total"})
    df["year"] = df["year"].astype(int)
    for col in [*MONTHS, "total", "population_served"]:
        df[col] = _number(df[col])
    keep = ["year", "water_type", "supply", "county", "aquifer", "reservoir",
            "twdb_estimated", "population_served", *MONTHS, "total"]
    return df[keep].sort_values(["year", "water_type", "supply"]).reset_index(drop=True)


def monthly_potable_intake(raw=RAW):
    """Monthly gallons of groundwater plus surface water, indexed by month start."""
    df = intake_by_source(raw)
    wide = df[df["water_type"].isin(POTABLE)].groupby("year")[MONTHS].sum(min_count=1)
    wide.columns = range(1, 13)
    series = wide.stack()
    series.index = pd.to_datetime([f"{y}-{m:02d}-01" for y, m in series.index])
    return series.rename("potable_gallons").sort_index()


def population(raw=RAW):
    """July 1 city population, 2000-2025, from Census series that meet at each census."""
    parts = [("sub-est00int.csv", range(2000, 2010)), ("sub-est2020int.csv", range(2010, 2020)),
             ("sub-est2025.csv", range(2020, 2026))]
    out = {}
    for name, years in parts:
        df = pd.read_csv(raw / "census" / name, dtype=str, encoding="latin-1")
        row = df[(df["SUMLEV"] == "162") & (df["STATE"] == PLACE_FIPS[0])
                 & (df["PLACE"] == PLACE_FIPS[1])]
        assert len(row) == 1, f"expected one Lubbock row in {name}, got {len(row)}"
        out.update({y: int(row.iloc[0][f"POPESTIMATE{y}"]) for y in years})
    return pd.Series(out, name="population")


def weather(raw=RAW):
    """Monthly mean temperatures (F) and precipitation (inches) at Lubbock airport."""
    df = pd.read_csv(raw / "noaa/lubbock_monthly.csv", parse_dates=["DATE"], index_col="DATE")
    return df[["TAVG", "TMAX", "TMIN", "PRCP"]].rename(columns=str.lower)


def drought(index, raw=RAW):
    """Monthly drought index ('pdsi', 'phdi' or 'sp12') for the High Plains division."""
    out = {}
    for line in (raw / f"noaa/climdiv_{index}.txt").read_text().splitlines():
        if line.startswith(CLIMATE_DIVISION):
            year, *values = line[6:10], *line[10:].split()
            out.update({pd.Timestamp(int(year), m, 1): float(v)
                        for m, v in enumerate(values, 1)})
    series = pd.Series(out, name=index).sort_index()
    return series[series > -99]  # -99.9 / -99.99 mark months not yet published


def gpcd_summary(year, raw=RAW):
    """TWDB's own annual totals for Lubbock, in gallons, with its population and GPCD."""
    text = (raw / f"twdb/gpcd_lubbock_{year}.csv").read_text(encoding="utf-8-sig")
    block = re.search(r"^EntityName,.*?(?=\r?\n\r?\n)", text, re.S | re.M)[0]
    row = pd.read_csv(io.StringIO(block), thousands=",").iloc[0]
    block = re.search(r"^SystemName1,.*?(?=\r?\n\r?\n)", text, re.S | re.M)[0]
    by_source = pd.read_csv(io.StringIO(block), thousands=",")
    reuse = by_source[["SysSelfRuIntake", "SysPurRuIntake"]].sum().sum()
    return pd.Series({"intake": row["Textbox69"], "reuse": reuse, "sales": row["Textbox54"],
                      "net_use": row["Textbox29"], "population": row["PopFinal"],
                      "gpcd": row["GPCD"]}, name=year)


def sales(year, raw=RAW):
    """Water Lubbock sold to each named buyer in a year, as TWDB reconciled it."""
    text = (raw / f"twdb/gpcd_lubbock_{year}.csv").read_text(encoding="utf-8-sig")
    block = re.search(r"^SystemName,SellerVol.*?(?=\r?\n\r?\n|\Z)", text, re.S | re.M)[0]
    df = pd.read_csv(io.StringIO(block), thousands=",")
    return df.rename(columns={"BuyerName": "buyer", "SalesCat": "category",
                              "SystemCalcSales": "gallons"})[["buyer", "category", "gallons"]]
