"""Build the small tables in data/processed/ from the raw downloads."""
from lubbock_water import data, features

if __name__ == "__main__":
    out = data.PROCESSED
    out.mkdir(parents=True, exist_ok=True)
    table = features.monthly_table()
    table.to_csv(out / "monthly.csv", index_label="month", float_format="%.4f")
    features.weather_history().to_csv(out / "weather.csv", index_label="month")
    data.population().to_csv(out / "population.csv", index_label="year")
    print(f"wrote {len(table)} months, {table.index[0]:%Y-%m} to {table.index[-1]:%Y-%m}")
