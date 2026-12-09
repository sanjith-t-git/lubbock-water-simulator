import pandas as pd
import streamlit as st

import proposals
from lubbock_water.data import RAW
from lubbock_water.presets import COOLING

st.title("Assumptions and limits")
st.markdown("""
Every number in this tool is one of three kinds:
- **Measured:** reported by a utility or public agency.
- **Modeled:** calculated, by us or by someone else, such as the regional water plan.
- **Assumed:** a choice we or you made, because no good data exists.
""")
proposals.button()

st.markdown("""
#### The assumptions that matter most
| Assumption | What we use | Why | You can change it |
|---|---|---|---|
| Data center water use | Published estimates per megawatt | No Lubbock data center has published metered use | Yes |
| Population growth | 1.1% a year | The 2015-2025 average | Yes |
| Use per person | Between staying flat and falling 8% a decade | It has fallen since 2000, but more slowly since 2015: about 2% a decade after allowing for weather (likely between a 7% fall and a 2% rise) | Yes |
| Existing supply | The regional plan's figures, falling over time | The official estimate, for drought conditions | Yes |
| Supply before 2030 | Same as 2030 | The plan starts in 2030 | No |
| New projects | Off unless you switch them on | None is built yet | Yes |
| Slow change in habits | Random drift of about 1% a year | A judgment call; past data can't settle it | No |
| Busiest day | 1.37 to 1.48 times an average day | The city's 2021-2025 figures | No |
| Data center on the hottest day | 1x sealed, 1.5x evaporative, 6.5x hybrid | Our judgment. A hybrid system acts like an evaporative one on hot days | Yes |
| Household share of costs | 60% | Homes used about 55-65% of metered drinking water in 2016-2022. Later data is inconsistent | Yes |

#### What this tool can't tell you
- **Whether data centers should be approved.** It leaves out power, jobs, taxes, noise and land.
- **What your bill will be.** The city council sets rates.
- **The future.** A forecast to 2050 from 26 years of data is uncertain. The shaded ranges cover
  weather, model error and habits, but not surprises such as another change like 2007's, or different
  population growth. Use the growth slider to test that.
- **What happens in a shortage.** Cities respond with limits on use, new supply and higher prices. This
  tool doesn't model that.
- **Groundwater.** It uses the regional plan's supply figures and doesn't model the aquifer.

#### Why our forecast is lower than the regional plan's
For 2030, the plan expects 54,152 acre-feet of drinking water demand. Actual use in 2025 was 41,396. The
plan assumes 300,165 people (there were 273,071 in 2025) and 156 gallons per person a day (135 in 2025).
Plans like this prepare for a dry year, so they aim high on purpose. You can show the plan's line on the
Water outlook page.

#### Good to know about the data
- "Use" is water the city took in, including losses and water it sells to nearby towns. It runs 1% to 6%
  higher than the amount the city reports as used.
- Non-potable reuse, such as treated wastewater sold to a power plant, isn't included in demand or supply.
- The city gives two figures for daily capacity: 71.35 and 127 million gallons. We use the lower one.
- Population estimates were later revised using the 2020 census, so our tests on past years had slightly
  better population data than a real forecaster would have had.
- Adding the 2007 drop to the model was our choice after seeing the data. That makes past-year scores look
  a little better than they would have in real time.
- Lake 7's running costs are in 2023 dollars. Its building cost is the city's December 2026 estimate.
- Treated wastewater used by data centers might reduce what's available for Lake 7. We don't model that.
""")

st.markdown("#### Data center water use by cooling type")
st.dataframe(pd.DataFrame([{
    "Cooling": c.name, "How it works": c.description, "Low": c.low, "Typical": c.typical,
    "High": c.high} for c in COOLING.values()]), hide_index=True, width="stretch")
st.caption("Assumed, in gallons per day for each megawatt. Sources: [HARC]"
           "(https://www.uh.edu/energy/_docs/thirsty-data.pdf), [Alston et al.]"
           "(https://arxiv.org/abs/2609.25437), and Corva's figure for Project Infrared. \"Closed loop\" "
           "can be misleading: some closed-loop systems still evaporate water outside the building.")

st.markdown("#### Every cited figure")
ref = pd.read_csv(RAW.parent / "reference.csv", dtype=str).fillna("")
ref["key"] = ref["key"].str.replace("_", " ")
kinds = st.multiselect("Show", ["measured", "modeled", "assumed"], ["measured", "modeled", "assumed"])
st.dataframe(ref[ref["label"].isin(kinds)].rename(columns=str.capitalize), hide_index=True,
             width="stretch")
st.markdown("""
**Main data sources:** monthly water intake, [Texas Water Development Board]
(https://www.twdb.texas.gov/waterplanning/waterusesurvey/estimates/index.asp); weather and drought,
[NOAA](https://www.ncei.noaa.gov/); population, [U.S. Census Bureau]
(https://www.census.gov/programs-surveys/popest.html); supply, [2026 Llano Estacado Regional Water Plan]
(https://www.twdb.texas.gov/waterplanning/rwp/plans/2026/O/RegionO_2026_RWP.pdf).
""".replace("]\n(", "]("))
