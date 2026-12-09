// Plain-language text. Update AS_OF and the statuses after each council vote.
export const AS_OF = "December 8, 2026";

export const MEASURES = [
  { name: "Water fee", status: "Passed December 8", decided: true,
    lead: "Big new water users pay to hold water before they use it. It takes effect once the public notice is published.",
    says: [
      "It covers new industrial and manufacturing projects expected to use **100,000 gallons or more** of city water a day.",
      "They pay each month: **20% of what that water would cost** at the city's lowest business rate. Payments start when they apply to build.",
      "If they get a building permit within two years, the money is credited to their water bills. If not, the city keeps it."],
    means: [
      "**For residents:** the city learns about big water users early, and keeps some money if a project stalls. It doesn't limit how much water anyone can use.",
      "**For developers:** a cost for holding water they aren't using yet. If they build, they get it back."],
    unclear: "The fee is written for \"industrial and manufacturing\" uses. The text that says data centers must pay it is in the draft zoning rules, which haven't passed." },
  { name: "Cooling and zoning rules", status: "Not decided: vote January 26, 2027", decided: false,
    lead: "Large data centers could not cool themselves with a constant supply of city water. The council postponed the vote, and the draft could change.",
    says: [
      "It covers \"large-scale\" data centers: a power demand big enough to count as a \"large load\" under state rules (reported as 75 megawatts), and/or 100,000 gallons of water a day.",
      "**Cooling** must be closed-loop, air or similar, without a continuous supply of city water to remove heat.",
      "**Studies:** a licensed engineer must report the water and power the finished project would use.",
      "**Location:** light or general industrial areas only, and the council decides on each project.",
      "**Neighbors:** noise up to 57 decibels at the property line. Buildings at least 300 feet from the property line next to non-industrial land, and 500 feet for on-site power equipment.",
      "**Growth:** a new application if power or water use grows more than 10%."],
    means: [
      "**For water:** this would change water use the most. Switch \"City rules\" in the scenario to compare.",
      "**For power:** cooling with air instead of water usually takes more electricity.",
      "**For developers:** more studies, less choice of design and location, and a council vote."],
    unclear: "Whether \"hybrid\" cooling, which uses water only on hot days, would be allowed." },
  { name: "90-day pause", status: "Not decided: hearing December 10", decided: false,
    lead: "The city would stop handling new applications for large data centers for 90 days. The hearing may include a first vote; a second is tentatively planned for January 12, 2027.",
    says: [],
    means: [
      "**For residents:** time for the city to finish its rules before large projects apply.",
      "**For developers:** a delay. It wouldn't change how much water a finished project uses. To see the effect here, move the data center's first year later."] },
];

export const LOCAL_PROJECTS = [
  "**Project Infrared (proposed).** A 50,000-square-foot data center in northeast Lubbock, starting at 6 megawatts and growing to 27 at most. The company, Corva, says it would use about 1,500 gallons of water a day. It still needs a power grid connection. At that size and water use, it would fall below both the fee and the draft rules.",
  "**936-acre request, Northeast Loop 289 (withdrawn).** The builder pulled its rezoning request in January 2026 but said it planned to try again. No water or power figures were published.",
  "**Duos Edge, 18th Street (operating).** A small data center. No water or power figures published.",
  "**Near Lubbock:** Project Caprock, a 540-megawatt campus, is under construction by Abernathy. It is in Hale County, so Lubbock's rules don't apply to it."];

export const MEASURE_LINKS = [
  ["Fee ordinance", "https://lubbocklights.com/wp-content/uploads/2026/11/lubbock-proposed-water-reservation-fee-ordinance.pdf"],
  ["Draft zoning ordinance", "https://lubbocklights.com/wp-content/uploads/2026/11/lubbock-proposed-data-center-zoning-ordinance.pdf"],
  ["December 8 vote", "https://lubbocklights.com/lubbock-city-council-dec-8-2026/"],
  ["December 1 postponement", "https://lubbocklights.com/lubbock-council-delays-data-center-rules-advances-water-reservation-fee/"],
  ["Pause timeline", "https://lubbocklights.com/lubbock-data-center-rules-water-reservation-fee/"],
  ["Project list", "https://806connect.com/data-centers"]];

const PLAN = "2026 Llano Estacado Regional Water Plan";
export const SOURCES = {
  crmwa: { name: "Canadian River system", keys: ["crmwa"],
    text: "Water from Lake Meredith and from wells in Roberts County, more than 140 miles north. It reaches Lubbock through a shared pipeline that also serves ten other cities. This is Lubbock's largest source.",
    cite: `${PLAN}, Table 4-2 and section 1.6.2. South of Amarillo the pipeline is drawn as a straight line.` },
  lake_alan_henry: { name: "Lake Alan Henry", keys: ["lake_alan_henry"],
    text: "A reservoir the city owns in Garza and Kent counties. The plan counts on a little less from it each decade. Soil washing in has also shrunk the lake since it was built.",
    cite: `${PLAN}, Table 4-2 and section 3.5.3.` },
  bailey: { name: "Bailey County wells", keys: ["bailey_county", "lamb_county"],
    text: "175 active wells into the Ogallala Aquifer, on both sides of the Bailey and Lamb county line. The field could pump 50 million gallons a day in 2010, and about 30 million by 2017.",
    cite: `${PLAN}, Table 4-2 and section 5.6. The plan lists the two counties separately; we add them.` },
  lake7: { name: "Lake 7", keys: ["lake7"], project: true, on: "Build Lake 7",
    text: "A planned 20,000 acre-foot reservoir just upstream of Buffalo Springs Lake. Treated wastewater would be its largest source, along with stormwater. The city's latest cost estimate is $528 million, and it hopes to have the lake in service by 2034.",
    cite: `${PLAN}, section 5.23; cost and date from Lubbock Lights, December 8, 2026.` },
  crmwa_expansion: { name: "Roberts County expansion", keys: ["crmwa_expansion"], project: true, on: "Build the expansion",
    text: "More wells in Roberts County and a second pipeline, about 68 miles long, to carry the water toward Amarillo. The plan recommends it. It isn't built.",
    cite: `${PLAN}, Table 5-107 and section 5.9.` },
  potable_reuse: { name: "Direct potable reuse", keys: ["potable_reuse"], project: true, on: "Build the reuse plant",
    text: "Treating the city's wastewater to drinking standards next to the North Water Treatment Plant. The plan recommends it. It isn't built.",
    cite: `${PLAN}, Table 5-107 and section 5.24.` },
};

export const ASSUMPTIONS = [
  ["Data center water use", "Published estimates per megawatt", "No Lubbock data center has published metered use", true],
  ["Population growth", "1.1% a year", "The 2015-2025 average", true],
  ["Use per person", "Between staying flat and falling 8% a decade", "It has fallen since 2000, but more slowly since 2015: about 2% a decade after allowing for weather (likely between a 7% fall and a 2% rise)", true],
  ["Existing supply", "The regional plan's figures, falling over time", "The official estimate, for drought conditions", true],
  ["Supply before 2030", "Same as 2030", "The plan starts in 2030", false],
  ["New projects", "Off unless you build them", "None is built yet", true],
  ["Slow change in habits", "Random drift of about 1% a year", "A judgment call; past data can't settle it", false],
  ["Busiest day", "1.37 to 1.48 times an average day", "The city's 2021-2025 figures", false],
  ["Data center on the hottest day", "1x sealed, 1.5x evaporative, 6.5x hybrid", "Our judgment. A hybrid system acts like an evaporative one on hot days", true],
  ["Household share of costs", "60%", "Homes used about 55-65% of metered drinking water in 2016-2022. Later data is inconsistent", true],
];

export const LIMITS = [
  "**Whether data centers should be approved.** It leaves out power, jobs, taxes, noise and land.",
  "**What your bill will be.** The city council sets rates.",
  "**The future.** A forecast to 2050 from 26 years of data is uncertain. The ranges cover weather, model error and habits, but not surprises or different population growth. Use the growth slider to test that.",
  "**What happens in a shortage.** Cities respond with limits on use, new supply and higher prices. This tool doesn't model that.",
  "**Groundwater.** It uses the regional plan's supply figures and doesn't model the aquifer."];

export const DATA_NOTES = [
  "\"Use\" is water the city took in, including losses and water it sells to nearby towns. It runs 1% to 6% higher than the amount the city reports as used.",
  "Non-potable reuse, such as treated wastewater sold to a power plant, isn't included in demand or supply.",
  "The city gives two figures for daily capacity: 71.35 and 127 million gallons. We use the lower one.",
  "Population estimates were later revised using the 2020 census, so our tests on past years had slightly better data than a real forecaster would have had.",
  "Adding the 2007 drop to the model was our choice after seeing the data. That makes past-year scores look a little better than they would have in real time.",
  "Lake 7's running costs are in 2023 dollars. Its building cost is the city's December 2026 estimate.",
  "Treated wastewater used by data centers might reduce what's available for Lake 7. We don't model that.",
  "On the map, counties, roads, cities and existing lakes come from the Census Bureau. Pipelines, well fields and Lake 7 were traced from maps in the regional plan, accurate to about a mile. Data centers are placed only for illustration."];

export const DATA_LINKS = [
  ["Monthly water intake: Texas Water Development Board", "https://www.twdb.texas.gov/waterplanning/waterusesurvey/estimates/index.asp"],
  ["Weather and drought: NOAA", "https://www.ncei.noaa.gov/"],
  ["Population: U.S. Census Bureau", "https://www.census.gov/programs-surveys/popest.html"],
  ["Supply: 2026 regional water plan", "https://www.twdb.texas.gov/waterplanning/rwp/plans/2026/O/RegionO_2026_RWP.pdf"],
  ["Data center cooling: HARC", "https://www.uh.edu/energy/_docs/thirsty-data.pdf"],
  ["Data center cooling: Alston et al.", "https://arxiv.org/abs/2609.25437"]];
