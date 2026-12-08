# Day 1 data check (December 8, 2026)

**Recommendation: go.** Monthly intake for 2000-2025 is complete and agrees with two
independent checks. No data was filled in or estimated.

Labels: *measured* = reported by a utility or agency; *modeled* = someone's projection;
*assumed* = a scenario input.

## 1. Monthly water intake: usable

Source: TWDB Historical Municipal Water Intake Report, Region O (measured).

| Check | Result |
|---|---|
| Right system? | Yes. TWDB's survey status report lists survey no. 0518000 as PWS ID TX1520002 |
| Units | Gallons per month, by source |
| 2000-2025 | All 312 months present, none zero, and months add up to annual totals |
| Other years | 1980-1999 present. 1956, 1957, 1959, 1979 missing. 1955, 1958 annual only. 1968-1970 far too low |
| TWDB's per-person (GPCD) report | Exact match for 2016-2024 once reuse is removed |
| City's 13.33 billion gal treated, 2025 | Intake is 13.49 billion, 1.2% higher |
| City's average-day use, 2021-2025 | Intake is 0.8% to 5.7% higher |

**Wholesale sales are included.** TWDB lists each buyer: Wolfforth, Shallowater, Ransom Canyon
and others. Sales to all listed buyers except power plants were 3.3% to 5.8% of potable intake
in 2016-2024. That includes factories inside the city, so sales to other towns are smaller.
We keep them in, because the city must supply that water too.

**Reuse is excluded.** It has no monthly values, and the 2025 figure (4.9 million gal, against
4 to 7 billion in other recent years) looks like a reporting error. The largest reuse buyer is
Xcel's Jones power plant.

### Things the model must handle
1. **Use per person stepped down around 2007.** It averaged 183 gal/day in 2000-2006, 152 in
   2008-2014 and 136 in 2015-2025. The drop is mostly in summer and lasted through later dry
   years, so the wet weather of 2007 doesn't explain it. The city
   switched to rising block rates in 2007, then tightened them and limited lawn watering to two
   days a week in 2017 (city code, sec. 22.08.039). The timing fits, but doesn't prove the cause.
   *Consequence:* a smooth trend from 2000 would be wrong. Compare a level shift with a 2008 start.
2. **1997 looks misreported.** Its monthly pattern has almost no relationship to temperature
   (correlation 0.03). Drop it from any test using data from 1990 onward.
3. **Drought matters.** In 2011, use per person jumped to 180 gal/day from 143 the year before.
   It is the only extreme drought year in the modern period, so drought effects will be uncertain.

## 2. Weather and drought: usable
NOAA station USW00023042 (Lubbock airport) and the High Plains climate division (NOAA assigns
Lubbock County to division 4101). Both are complete for 2000-2025 (measured).

## 3. Population: usable
Census July 1 estimates for Lubbock city, 2000-2025. The three series join without a jump.
The 1990s estimates are 4.5% too low by 2000, another reason to prefer the 2000+ window.
Limit: the water system also serves people outside the city, so per-person figures here run a
little high (the city reports 128 gal/day for 2025; we get 135).

## 4. Water rates: usable
From the city code, effective October 1, 2026 (measured):

| Single-family use | Rate |
|---|---|
| Base charge, 3/4-inch meter, first 1,000 gal included | $19.40/month |
| 1,001-5,000 gal | $4.14 per 1,000 gal |
| 5,001-10,000 gal | $7.22 |
| 10,001-30,000 gal | $8.84 |
| Over 30,000 gal | $9.34 |

Other customers pay $4.94, $6.74 or $8.08 per 1,000 gal, depending on how far use rises above
their own September-February average.

**What a data center would pay.** A commercial facility averaging more than 1 million gal/day
counts as "industrial" and pays $4.94 on all its water. A smaller one with steady year-round use
would also pay mostly $4.94; one that uses more in summer for cooling would pay more. This
assumes standard city rates: a special contract or the proposed reservation fee would change it.

TWDB's split of use by customer type is **not reliable**: single-family use goes from 6.1 to
10.6 billion gal between 2016 and 2024 while commercial falls by more than half. The household
share of costs should be an adjustable assumption.

## 5. Supply and costs: usable
From the final 2026 regional plan (modeled). All values and page numbers are in
`data/reference.csv`.

**Your reference figures, checked**

| Item | Result |
|---|---|
| 71.35 / 36.51 / 50.19 MGD | Confirmed in the March 2026 bond statement |
| Projected need, 2030 / 2040 / 2050 | Draft values are outdated. Final: **10,641 / 17,916 / 28,398** acre-feet |
| Projected demand | Confirmed, but includes 19,040 acre-feet of non-potable reuse in 2030 |
| Lake 7 cost | Plan says $304.9M for facilities, **$482.9M** in total (2023 dollars) |
| Lake 7 yield | Plan: 8,300 acre-feet/year (7.4 MGD). City: 11,975 (about 10.7 MGD) |
| Data center water use | Still secondhand. Keep labeled *assumed* |

### Findings that shape the scenarios
- **The plan's shortage depends on demand growing quickly.** Potable only, in acre-feet/year:
  actual 2025 intake was 41,396; plan supply for 2030 is 43,511; plan demand for 2030 is 54,152.
  The plan assumes 300,165 people (1.9% growth a year from 2025, against 1.1% over the last
  decade) and 156 gal/person/day (against 135 in 2025). Show both our forecast and the plan's.
- **A single peak factor of 1.37 is too low.** Peak day / average day was 1.39, 1.46, 1.48, 1.43
  and 1.37 in 2021-2025. Use 1.37 to 1.48 as the range.

### Source conflicts
- The plan's Table 3-9 gives 2030 supply as 72,873; Table 4-2 gives 62,551. Only Table 4-2
  is consistent with the plan's final needs, so we use it.
- The bond statement gives both 71.35 MGD "peak capacity of supply and treatment" and 127.0 MGD
  "maximum water production capacity", without explaining the difference. We use 71.35.
- It also gives the highest use to date as 58.4 MGD (July 2016). TWDB intake averaged 72 MGD for
  all of June 1998, so we don't treat 58.4 as a historical maximum.

## Manual downloads
Done: water rates and conservation plan, saved from ecode360.com in a browser (the site blocks
scripts). The PDFs are not in this repo; to get them, open https://ecode360.com/38870909 and
https://ecode360.com/38871953 and choose Download. No code depends on them: the rates are in
`data/reference.csv`.

Optional: the city's Strategic Water Supply Plan (published July 2025; an update was due March
2026), from mylubbock.us. Use this, not the 2018 plan. It may explain the 71.35 / 127 conflict.

The July 2026 council slides are no longer needed.

**Update, December 8, 2026:** the council adopted the water reservation fee (see
[presets.md](presets.md)). The city now estimates Lake 7 at $528.45 million, with service by 2034,
according to [Lubbock Lights](https://lubbocklights.com/lubbock-city-council-dec-8-2026/).
