// The two reading pages: Analysis and Sources.
import { lineChart } from "./charts.js";
import { ASSUMPTIONS, DATA_LINKS, DATA_NOTES, LIMITS } from "./content.js";
import { dollars, gallons, h, percent, rich, whole } from "./dom.js";
import { billEffects, FEE_LINE, householdBill, outlook, reservationFee, toGallonsPerDay } from "./model.js";
import { controls, presetName } from "./panel.js";
import { facts, headline, mgd, rangeNote, shortSpan, waterChart } from "./story.js";

const CHOSEN = "Regression: weather + 2007 step + trend";
const one = (v) => v.toFixed(1);
const link = ([text, href]) => h("a", { href, target: "_blank", rel: "noreferrer" }, text);
const table = (head, rows, className = "") => h("div", { class: "table-wrap", tabindex: "0" }, h("table", { class: className },
  h("thead", {}, h("tr", {}, head.map((t) => h("th", { scope: "col" }, t)))),
  h("tbody", {}, rows.map((r) => h("tr", {}, r.map((v) => h("td", {}, v)))))));
const swatches = (...items) => h("div", { class: "legend" }, items.map(([c, t]) => h("span", {}, h("i", { class: c }), t)));

export function analysisPage(store, data, getResults) {
  let showPlan = false;
  const title = h("h1", {}), lead = h("p", { class: "lead" }), note = h("p", { class: "note" });
  const annualLegend = h("div", {}), peakText = h("p", {}), compare = h("div", {}), numbers = h("div", {});

  const annualHost = h("div", { class: "chart" });
  const annual = lineChart(annualHost, () => {
    const r = getResults(), w = r.withCenters;
    return { ...waterChart(data, r, showPlan), height: 400, title: `${headline(r)[0]}. The numbers are in the table at the end of this page.`,
      xTicks: annualHost.clientWidth < 500 ? [2026, 2035, 2050] : [2026, 2030, 2035, 2040, 2045, 2050], format: (v) => `${v}`,
      tip: (i) => [[data.years[i]], ["Supply", one(mgd(w.supply[i])), "key-water"],
        [r.hasCenters ? "Demand with" : "Demand", one(mgd(w.middle[i])), "key-demand"],
        ["Likely range", `${one(mgd(w.low[i]))}–${one(mgd(w.high[i]))}`, "key-band"],
        ...(r.hasCenters ? [["Demand without", one(mgd(r.without.middle[i])), "key-without"]] : []),
        ...(showPlan ? [["Regional plan", one(mgd(data.plan_demand[i])), "key-plan"]] : []),
        ["Shortfall chance", percent(w.chance[i]), "key-none"]] };
  });
  const planToggle = h("input", { type: "checkbox", role: "switch", onchange: () => { showPlan = planToggle.checked; sync(); } });

  const capacity = data.years.map(() => data.capacity_mgd);
  const peakHost = h("div", { class: "chart" });
  const peak = lineChart(peakHost, () => {
    const r = getResults(), p = r.withCenters.peak;
    return { x: data.years, height: 300, water: capacity, band: p, format: (v) => `${v}`, title: "Demand on the busiest day compared with daily capacity",
      xTicks: [2026, 2035, 2050],
      series: [...(r.hasCenters ? [{ values: r.without.peak.middle, className: "without" }] : []), { values: p.middle, className: "demand", dot: true }],
      tip: (i) => [[data.years[i]], ["Daily capacity", one(capacity[i]), "key-water"], ["Busiest day", one(p.middle[i]), "key-demand"],
        ["Likely range", `${one(p.low[i])}–${one(p.high[i])}`, "key-band"],
        ...(r.hasCenters ? [["Without", one(r.without.peak.middle[i]), "key-without"]] : [])] };
  });

  // --- Household cost ---
  const c = controls(store);
  const billTitle = h("h2", {}), billLead = h("p", {}), bars = h("div", { class: "bars" }), fee = h("p", {});
  const yieldGallons = (s) => toGallonsPerDay(s.lake7_yield);
  const byUse = (s) => Math.min(getResults().fullUse / yieldGallons(s), 1);
  const shareSlider = c.slider({ key: "share", label: "Share of the project they cause", min: 0, max: 100, step: 5, format: (v) => `${v}%` });
  c.onSync((s) => { shareSlider.hidden = s.need !== "custom"; });
  const costControls = h("div", { class: "cost-controls" },
    c.choice({ key: "need", label: "Do data centers cause new supply to be built?",
      options: (s) => [["none", "No"], ["by_use", `Their share (${percent(byUse(s))})`], ["custom", "Choose"]],
      help: "The biggest assumption here. Lake 7 is already in the city's plans, so charging all of it to data centers would usually be misleading." }),
    shareSlider,
    c.slider({ key: "home_gallons", label: "Your monthly water use", min: 0, max: 40000, step: 500, format: (v) => `${whole(v)} gallons`,
      help: "Single-family homes averaged about 6,800 to 7,400 in 2016, 2020 and 2022." }),
    h("details", { class: "more" }, h("summary", {}, "New supply and financing"),
      c.slider({ key: "cost", label: "Project cost", min: 0, max: 1500, step: 0.05, format: (v) => `$${whole(v)} million`, help: "$528 million is the city's December 2026 estimate for Lake 7, as reported." }),
      c.slider({ key: "upfront", label: "Part of their share paid up front", min: 0, max: 100, step: 5, format: (v) => `${v}%` }),
      c.slider({ key: "interest", label: "Interest rate", min: 0, max: 8, step: 0.25, format: (v) => `${v.toFixed(2)}%`, help: "3.5% is the regional plan's assumption." }),
      c.slider({ key: "loan", label: "Loan length", min: 10, max: 40, format: (v) => `${v} years` })),
    h("details", { class: "more" }, h("summary", {}, "Water prices and households"),
      c.slider({ key: "price", label: "Price data centers pay", min: 0, max: 15, step: 0.01, format: (v) => `${dollars(v)} per 1,000 gal`, help: "$4.94 is the city's lowest business rate. Smaller customers may pay more." }),
      c.slider({ key: "serve", label: "Cost to serve them from existing supply", min: 0, max: 10, step: 0.1, format: (v) => `${dollars(v)} per 1,000 gal`, help: "Assumed. Running costs of new projects in the regional plan range from about $0.70 to $2.37." }),
      c.slider({ key: "home_share", label: "Share of costs paid by households", min: 0, max: 100, step: 5, format: (v) => `${v}%`, help: "Assumed. Homes used about 55–65% of metered drinking water in 2016–2022." })));

  function syncCost(r, s) {
    const options = { project_cost: s.cost * 1e6, upfront_share: s.upfront / 100, interest: s.interest / 100, years: s.loan,
      project_yield_gpd: yieldGallons(s), price: s.price, cost_to_serve: s.serve, household_share: s.home_share / 100, households: data.households };
    const effects = (project_share) => billEffects(r.fullUse, { ...options, project_share });
    const anyway = effects(0).total, caused = effects(byUse(s)).total;
    const words = (v) => (Math.abs(v) < 0.005 ? "no real change" : `${dollars(v)} ${v > 0 ? "more" : "less"}`);
    const compareBill = `For comparison, a home using ${whole(s.home_gallons)} gallons a month pays **${dollars(householdBill(s.home_gallons))}** today, not counting sewer or other charges. This is arithmetic from the assumptions shown, not a prediction of city rates.`;
    const flat = Math.abs(anyway) < 0.005 && Math.abs(caused) < 0.005;
    billTitle.textContent = !r.hasCenters ? "No new data centers, so no change to household bills"
      : flat ? "No real change to a typical household water bill"
        : `A typical household could pay from ${words(anyway)} to ${words(caused)} a month`;
    billLead.replaceChildren(...rich((r.hasCenters && !flat ? `It depends on whether new supply is built because of data centers. If it would be built anyway: **${words(anyway)}**. If they cause the share they'd use: **${words(caused)}**. ` : "") + compareBill));
    const now = effects(s.need === "none" ? 0 : s.need === "by_use" ? byUse(s) : s.share / 100);
    const rows = [["New supply: loan payments", now.loan], ["New supply: running costs", now.running], ["Cost of serving data centers", now.serving],
      ["Water payments from data centers", now.payments], ["Total change", now.total]];
    const low = Math.min(0, ...rows.map((x) => x[1])), high = Math.max(0, ...rows.map((x) => x[1])), size = Math.max(high - low, 0.01);
    bars.replaceChildren(...rows.map(([name, v], i) => {
      const sign = v >= 0.005 ? "+" : v <= -0.005 ? "−" : "";
      const bar = h("i", { class: i === 4 ? "bar-total" : v < 0 ? "bar-less" : "bar-more" });
      bar.style.left = `${((Math.min(v, 0) - low) / size) * 100}%`;
      bar.style.width = `${(Math.abs(v) / size) * 100}%`;
      return h("div", { class: i === 4 ? "bar-row is-total" : "bar-row" }, h("span", {}, name), h("span", { class: "bar-track" }, bar), h("b", {}, `${sign}${dollars(v)}`));
    }));
    const each = r.scenario.centers.gallons_per_day * (1 - r.scenario.centers.reclaimed_share), monthly = reservationFee(each);
    fee.replaceChildren(...rich(!r.hasCenters ? "Pick a data center to see whether the fee would apply."
      : monthly ? `At ${whole(each)} gallons a day, each data center would be over the fee's 100,000-gallon line. By our reading of the ordinance, the fee would be about **${dollars(monthly, 0)} a month**. It's credited back if the project is built, so it is **not** in the bars above. If there's no building permit within two years, the city would keep up to ${dollars(monthly * 24, 0)}.`
        : `At ${whole(each)} gallons a day, each data center would be **under** the fee's 100,000-gallon line.`));
  }

  // --- Model check ---
  const { scores, coverage, ranges, per_person: perPerson } = data.model;
  const tests = [...new Set(scores.map((s) => s.test))], [ONE, KNOWN, FIVE] = tests;
  const score = (test, model) => scores.find((s) => s.test === test && s.model === model)["MAPE (%)"];
  const inside = coverage.find((x) => x.range === 80 && x.forecast.startsWith("Each month")).mean;
  const months = ranges.month.map((m) => Number(m.slice(0, 4)) + (Number(m.slice(5, 7)) - 1) / 12);
  const monthName = (m) => new Date(`${m}T12:00:00`).toLocaleDateString("en-US", { month: "long", year: "numeric" });
  const backHost = h("div", { class: "chart" }), personHost = h("div", { class: "chart" });
  const back = lineChart(backHost, () => ({ x: months, height: 320, band: ranges, format: (v) => `${v}`, title: "Forecasts of past years compared with actual use",
    xTicks: [2012, 2015, 2018, 2021, 2024],
    series: [{ values: ranges.middle, className: "without" }, { values: ranges.actual, className: "demand" }],
    tip: (i) => [[monthName(ranges.month[i])], ["Actual", one(ranges.actual[i]), "key-demand"], ["Forecast", one(ranges.middle[i]), "key-without"],
      ["80% range", `${one(ranges.low[i])}–${one(ranges.high[i])}`, "key-band"]] }));
  const person = lineChart(personHost, () => ({ x: perPerson.year, height: 260, fromZero: true, format: (v) => `${v}`, title: "Water use per person by year",
    xTicks: [2000, 2007, 2015, perPerson.year.at(-1)], series: [{ values: perPerson.value, className: "demand", dot: true }],
    tip: (i) => [[perPerson.year[i]], ["Gallons a day", whole(perPerson.value[i]), "key-demand"]] }));

  function download() {
    const r = getResults(), w = r.withCenters;
    const lines = [["year", "supply_mgd", "demand_without_mgd", "demand_low_mgd", "demand_middle_mgd", "demand_high_mgd", "shortfall_chance"],
      ...data.years.map((y, i) => [y, ...[w.supply, r.without.middle, w.low, w.middle, w.high].map((v) => mgd(v[i]).toFixed(3)), w.chance[i].toFixed(3)])];
    const url = URL.createObjectURL(new Blob([lines.map((l) => l.join(",")).join("\n")], { type: "text/csv" }));
    h("a", { href: url, download: "lubbock_water_scenario.csv" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const el = h("article", { class: "page" },
    h("header", { class: "page-head" }, title, lead),
    h("section", {}, h("div", { class: "chart-head" }, h("h2", {}, "Supply and demand for the year"), h("label", { class: "switch" }, planToggle, h("span", {}, "Show the regional plan's demand"))),
      h("p", { class: "unit" }, "Million gallons of drinking water on an average day"), annualLegend, annualHost, note),
    h("section", { class: "split" },
      h("div", {}, h("h2", {}, "Can the system handle the busiest day?"), peakText,
        h("p", { class: "note" }, "This is a separate check: a city can have enough water for the year and still not be able to pump enough on the hottest day. Capacity is the city's current 71.35 million gallons a day, even when new projects are built.")),
      h("div", {}, h("p", { class: "unit" }, "Million gallons on the busiest day"), peakHost)),
    h("section", {}, h("h2", {}, "How the data centers compare"), compare),
    h("section", { id: "cost" }, billTitle, billLead,
      h("div", { class: "split split-cost" }, h("div", {}, h("p", { class: "unit" }, "Dollars per household per month"), bars,
        h("p", { class: "note" }, "Once data centers are at full use and the loan is being repaid. Blue lowers bills."),
        h("h3", {}, "The water reservation fee"), fee,
        h("p", { class: "note" }, "The city's own example is $2,264 a month at exactly 100,000 gallons a day. Using the published $4.94 rate we get $3,005, and we couldn't find the reason for the difference. It's also unclear whether the fee covers data centers before the zoning rules pass.")), costControls)),
    h("section", {}, h("h2", {}, `One year ahead, the forecast is off by about ${score(ONE, CHOSEN).toFixed(0)}% in a typical month`),
      h("p", {}, rich(`We tested it on years it hadn't seen: train on the past, predict ahead, compare with what happened, then move forward a year and repeat. The weather wasn't known in advance. For a yearly average five years ahead, which is easier to predict than a single month, it was off by **${one(score(FIVE, CHOSEN))}%**. The 80% range held **${percent(inside)}** of months, so the ranges are slightly wide.`)),
      h("p", { class: "unit" }, "Million gallons a day, by month"), swatches(["key-demand", "Actual"], ["key-without", "Forecast"], ["key-band", "80% range"]), backHost,
      h("p", { class: "note" }, "Each year was forecast using only earlier data. Actual use is measured (Texas Water Development Board); forecasts are modeled."),
      h("h3", {}, "Why this model?"),
      table(["Model", "1 year ahead", "5 years ahead", "1 year, if weather were known"], [...new Set(scores.map((s) => s.model))].map((m) =>
        [m === CHOSEN ? h("b", {}, `${m} (used here)`) : m, ...[ONE, FIVE, KNOWN].map((t) => `${one(score(t, m))}%`)]), "numbers"),
      h("p", {}, rich(`Average error; lower is better. **Gradient boosting** was slightly better one year ahead, but this tool looks decades ahead, and there the regression did better (${one(score(FIVE, CHOSEN))}% error against ${one(score(FIVE, "Gradient boosting"))}%). Tree-based models can't follow a trend past the data they were trained on. **SARIMAX** scored almost the same as the regression but is harder to explain, so we kept the simpler one.`))),
    h("section", { class: "split" }, h("div", {}, h("h2", {}, "Water use per person dropped in 2007"),
      h("p", {}, "That's when the city started charging more for heavier use. We tested a drop at every January and July from 2002 to 2019, and January 2007 fit best. The timing matches, but that doesn't prove the rates caused it. The 2011 peak is the worst drought of the period.")),
    h("div", {}, h("p", { class: "unit" }, "Gallons per person per day"), personHost)),
    h("section", {}, h("details", { class: "more" }, h("summary", {}, "Did the ranges hold up?"),
      table(["Forecast", "Range", "Actual inside", "Checks"], coverage.map((x) => [x.forecast, `${x.range}%`, percent(x.mean), x.count]), "numbers"),
      h("p", {}, rich("The five-year test has only 10 overlapping checks, so it can't prove much. **No test here can confirm a forecast to 2050.**"))),
    h("details", { class: "more" }, h("summary", {}, "See this scenario's numbers"), numbers,
      h("p", { class: "note" }, "Million gallons on an average day. Supply and demand are modeled; data center use is assumed."),
      h("button", { type: "button", class: "button", onclick: download }, "Download as CSV"))));

  function sync() {
    const r = getResults(), s = store.state.settings, w = r.withCenters, at = data.years.indexOf(2035);
    const [main, second] = headline(r);
    title.replaceChildren(main, second ? h("span", {}, second) : "");
    lead.replaceChildren(...rich(facts(data, r)));
    note.textContent = rangeNote(r);
    annualLegend.replaceChildren(swatches(["key-water", "Supply"], ["key-demand", r.hasCenters ? "Demand with data centers" : "Demand"],
      ["key-band", "Likely range"], ...(r.hasCenters ? [["key-without", "Demand without"]] : []), ...(showPlan ? [["key-plan", "Regional plan's demand"]] : [])));
    const over = data.years.find((_, i) => w.peak.middle[i] > data.capacity_mgd);
    peakText.replaceChildren(...rich(over ? `The middle forecast passes daily capacity in **${over}**.` : "Yes, in the middle forecast, **through 2050**."));
    compare.replaceChildren(table(["Data center", "Gallons a day", "Demand above supply", "Shortfall chance, 2035", "Over fee line", "Meets draft cooling rule"],
      data.presets.map((p) => {
        const use = p.stated_gallons_per_day ?? p.megawatts * data.cooling[p.cooling].typical;
        const o = outlook(data, { ...r.scenario, centers: { count: 1, gallons_per_day: use, start_year: 2028, ramp_years: 3, reclaimed_share: 0, peak_factor: data.peak_factor[p.cooling] } });
        const covered = p.megawatts >= 75 || use >= FEE_LINE;
        const meter = h("i", {}); meter.style.width = percent(o.chance[at]);
        return [presetName(p), gallons(use), shortSpan(o.gaps), h("span", { class: "meter" }, h("span", {}, meter), percent(o.chance[at])),
          use >= FEE_LINE ? "Yes" : "No", covered ? { yes: "Yes", no: "No", unclear: "Unclear" }[data.cooling[p.cooling].meets_draft_rule] : "Not covered (too small)"];
      })), h("p", { class: "note" }, `One data center each, starting in 2028, with your growth, weather and supply settings. Without any: ${shortSpan(r.without.gaps)}, ${percent(r.without.chance[at])}. The fee line is 100,000 gallons a day.`));
    numbers.replaceChildren(table(["Year", "Supply", "Without data centers", "With: low", "With: middle", "With: high", "Shortfall chance"],
      data.years.map((y, i) => [y, ...[w.supply, r.without.middle, w.low, w.middle, w.high].map((v) => one(mgd(v[i]))), percent(w.chance[i])]), "numbers"));
    syncCost(r, s);
    c.sync();
    annual.draw(); peak.draw();
  }
  return { el, sync, redraw() { back.draw(); person.draw(); } };
}

export function sourcesPage(data) {
  const bullets = (items) => h("ul", {}, items.map((t) => h("li", {}, rich(t))));
  const tag = (label) => h("span", { class: "kind" }, label);
  return h("article", { class: "page" },
    h("header", { class: "page-head" }, h("h1", {}, "Where the numbers come from, and what we assumed"),
      h("p", { class: "lead" }, "Every number is measured, modeled or assumed. Most assumptions can be changed in the scenario panel.")),
    h("section", {}, h("h2", {}, "What this tool can't tell you"), bullets(LIMITS)),
    h("section", {}, h("h2", {}, "Assumptions"), table(["Topic", "What we assumed", "Why", "Can you change it?"], ASSUMPTIONS.map(([a, b, why, yes]) => [h("b", {}, a), b, why, yes ? "Yes" : "No"]))),
    h("section", {}, h("h2", {}, "About the data"), bullets(DATA_NOTES)),
    h("section", {}, h("h2", {}, "Main sources"), h("ul", {}, DATA_LINKS.map((l) => h("li", {}, link(l))))),
    h("section", {}, h("details", { class: "more" }, h("summary", {}, `Every cited figure (${data.reference.length})`),
      table(["Figure", "Year", "Value", "Kind", "Source"], data.reference.map((r) => [r.key.replaceAll("_", " "), r.year, `${Number.isFinite(Number(r.value)) ? Number(r.value).toLocaleString("en-US") : r.value} ${r.unit}`, tag(r.label), [r.source, r.location].filter(Boolean).join(", ")])))));
}
