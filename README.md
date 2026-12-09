# Lubbock Water and Data Center Simulator

How would data centers change Lubbock's water supply outlook, and what could that mean for household
water bills? This site lets anyone try scenarios and see the assumptions behind them. It takes no
position on whether data centers should be approved.

**[Open the simulator](https://sanjith-t-git.github.io/lubbock-water-simulator/)**

[![3D map of Lubbock's water sources in 2040 with a large evaporative data center added, showing supply and demand columns, a scenario panel and a timeline](docs/website.png)](https://sanjith-t-git.github.io/lubbock-water-simulator/)

*Shown: 2040, with a large evaporative data center added. The site opens with none.*

## What it shows
With recent population growth (1.1% a year), typical weather, and no new supply projects:

| One data center, starting 2028 | Gallons per day | Middle forecast passes supply | Chance of shortfall in 2035 | Monthly household bill* |
|---|---|---|---|---|
| None | 0 | 2036 | 48% | |
| Project Infrared, as proposed (27 MW) | 1,500 | 2036 | 48% | No real change |
| Large, sealed loop (100 MW) | 76,000 | 2036 | 50% | −$0.05 to +$0.13 |
| Large, evaporative cooling (100 MW) | 1.4 million | 2032 | 66% | −$0.91 to +$2.49 |
| Giant campus, evaporative cooling (540 MW) | 7.7 million | 2029 | 100% | −$4.91 to +$12.74 |

- **Supply gets tight even without data centers**, as the city grows and existing sources shrink.
- **Cooling type makes a big difference.** The same 100 MW center uses about 19 times
  more water with evaporative cooling than with a sealed loop.
- **The dates are uncertain.** Without data centers, the crossing year ranges from 2027 to 2044 (10th to
  90th percentile of simulated demand).
- **New supply changes the picture.** With Lake 7 in service in 2034, the crossing without data centers
  moves from 2036 to 2048.

Only Infrared is an actual Lubbock proposal; the other rows are what-if cases.

\* First number: new supply would be built anyway. Second: data centers cause the share of Lake 7 they
would use. This is arithmetic from stated assumptions, not a rate forecast.

## How it works
1. **Data.** Monthly city water intake (Texas Water Development Board), weather and drought (NOAA),
   population (Census), and supply (2026 regional water plan), for 2000-2025.
2. **Demand model.** Linear regression on the log of gallons per person per day, using month, temperature,
   rain, drought, a drop in 2007 and a slow trend.
3. **Testing.** Train on the past, forecast ahead, move forward a year, repeat. Future weather is treated as
   unknown. A test confirms that changing future data never changes a forecast.
4. **Simulation.** 3,000 possible futures to 2050 that vary weather, model error, the trend and habits.
5. **Scenarios.** Yearly demand against supply, and the busiest day against daily capacity, checked
   separately.
6. **Cost.** Loan payments, running costs and data center payments, shared among households.

| Average error (MAPE) | 1 year ahead, monthly | 5 years ahead, yearly |
|---|---|---|
| Same month last year | 11.7% | 10.2% |
| Seasonal average | 9.4% | 8.5% |
| **Regression (chosen)** | **8.4%** | **4.3%** |
| SARIMAX | 8.4% | 4.2% |
| Gradient boosting | 8.0% | 5.6% |

The 80% range contained 88% of months, and the 95% range contained 96%, so the ranges are slightly wide.

**Compared with the regional plan:** our middle forecast for 2030 is about 41,100 acre-feet; the plan's is
54,152. The plan assumes faster growth and 156 gallons per person a day (135 in 2025), and prepares for a
dry year.

## The map
Counties, roads, cities and existing lakes are Census Bureau shapes. Pipelines, well fields and Lake 7 were
traced by hand from maps in the regional plan, accurate to about a mile. Stretches the plan doesn't map are
drawn as straight lines. Data centers are placed for illustration only.

## Limits
- No Lubbock data center has published metered water use. Those figures are assumed from studies.
- Tests reach five years ahead. Nothing here can confirm a forecast to 2050.
- The 2007 drop was added after looking at the data, so past-year scores are a little optimistic.
- Not included: power, jobs, taxes, groundwater modeling, and how people respond to shortages.

The **Sources** page has the full list. Every cited figure is in
[data/reference.csv](data/reference.csv), labeled measured, modeled or assumed.

## Run it
The website is a 3D map built with three.js. It needs Node 20.19+ or 22.12+, and no Python server: forecasts
are computed ahead of time.

```
cd web
npm install
npm run dev      # or: npm run build, which puts a static site in web/dist
npm test         # checks the website's math against Python's answers
```

To rebuild everything from the original sources (needs Python 3.11+ and `curl`):

```
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt -e ".[web]"
.venv/bin/python scripts/download.py       # raw files, with checksums in data/raw/manifest.csv
.venv/bin/python scripts/build_dataset.py  # monthly table
.venv/bin/python scripts/run_backtest.py   # model comparison
.venv/bin/python scripts/fit_final.py      # simulated futures
.venv/bin/python scripts/build_web_data.py # forecasts for the website, and test cases
.venv/bin/python scripts/build_web_map.py  # map shapes
.venv/bin/pytest
```

Pushing a change in `web/` to `main` tests and republishes the site (`.github/workflows/pages.yml`).

## Layout
- `web/` the website. City proposals are explained in `web/src/content.js`; **update it after each council vote**
- `src/lubbock_water/` data loading, models, backtests, simulation, scenarios and costs
- `docs/` [data check](docs/data_check.md), [data center presets](docs/presets.md),
  [interview notes](docs/interview_notes.md)

## License
Code is under the [MIT License](LICENSE). Data in `data/raw/` comes from the agencies listed in
`data/raw/manifest.csv` and is not covered by it.
