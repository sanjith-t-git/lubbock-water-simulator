# Interview notes

## The project in 30 seconds
I built a tool that shows how data centers could change Lubbock's water outlook. It forecasts demand from 26
years of public data, compares it with the regional plan's supply, and lets people test data centers, growth,
drought and new projects. The main finding is that supply gets tight even without data centers, and that a data
center's effect depends mostly on how it is cooled.

## Why I made each choice

**Why predict use per person instead of total use?** Population growth and habits change for different reasons.
Separating them lets a user change growth without refitting the model.

**Why the log?** Weather and the 2007 drop change use by a percentage, not a fixed amount. Predictions also
can't go below zero.

**Why regression?** It tied with SARIMAX and did better than gradient boosting five years ahead (4.3% against
5.6% error). Gradient boosting won one year ahead (8.0% against 8.4%), but trees can't follow a trend beyond
their training data, and this tool looks far ahead.

**Why did SARIMAX add nothing?** Once weather, the 2007 drop and the trend were in the model, the errors were
almost unrelated from month to month (correlation about 0.03). There was nothing left for it to use.

**What happened in 2007?** Use per person fell by about 6% in cool months and 23% in summer. The city began
charging more for heavier use around then. The timing fits, but I can't prove the cause. I tested a drop at
every January and July from 2002 to 2019, and January 2007 fit best.

**How did I avoid using the future?** Each test refits using only data up to that year, including weather
averages and population growth. A unit test changes all later data and checks that forecasts stay the same.

**Why not use a weather forecast?** Nobody can forecast weather years ahead. I replay each of the last 30 years
of real weather instead.

**What does the trend do after 2025?** It's uncertain. Use fell about 8% a decade over the full period, but only
about 2% a decade since 2015. Each simulation picks a value between no more decline and the full 8%.

**Why check the busiest day separately?** A city can have enough water for the year and still not be able to
pump and treat enough on the hottest day.

**Why can data centers lower bills?** If no new supply is needed, they pay more for water ($4.94 per 1,000
gallons) than the assumed cost to serve them ($2.00). If they cause new supply to be built, bills can go up.

## Weak points to admit
- I added the 2007 drop after seeing the data, so the test scores are slightly optimistic.
- The five-year test has only 10 overlapping checks.
- The ranges are a bit wide: 88% of months fell inside the 80% range.
- The size of the random drift (1% a year) is my judgment. Five-year tests can't tell 0% from 3%.
- Data center water use comes from studies in other places.
- Only one extreme drought (2011) is in the data since 2007.
- The regional plan's supply is for drought conditions, while my default demand uses typical weather. That makes
  the default a cautious comparison on the supply side.

## What I would do next
- Get metered use from a running data center.
- Model the household share of costs from a city rate study.
- Add how people cut back during water restrictions.

## The website
**Why not Streamlit?** The first version used it. A full-screen 3D map with a playable timeline needs code that
runs in the browser, so the site is now plain JavaScript and three.js. It's only static files, so it needs no
server.

**How does it show 3,000 simulations without loading them?** City demand is use per person times population,
and population is the same in every simulation. So a percentile of use per person, times population, is exactly
that percentile of demand. Adding a data center shifts every future by the same amount. The site loads
percentiles in steps of 0.5 and estimates the shortfall chance between them.

**How do you know the JavaScript is right?** Python writes six test scenarios with its answers, and
`npm test` checks supply, demand, shortfall chance, busiest day and bills against them.

**What on the map is approximate?** Pipelines, well fields and Lake 7 were traced from the regional plan's maps.
Long stretches the plan doesn't show are straight lines. The data center's location isn't a real site.
