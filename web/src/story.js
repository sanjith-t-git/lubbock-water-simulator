// Turns a scenario's numbers into sentences. The answer changes as the visitor changes settings.
import { gallons, percent } from "./dom.js";
import { outlook, toGallonsPerDay, withoutCenters } from "./model.js";
import { center, toScenario } from "./store.js";

const LAST = 2050;
export const mgd = (acreFeet) => toGallonsPerDay(acreFeet) / 1e6;

export function results(data, settings) {
  const scenario = toScenario(data, settings);
  const c = scenario.centers;
  return { scenario, center: center(data, settings), withCenters: outlook(data, scenario),
    without: outlook(data, withoutCenters(scenario)), hasCenters: c.count > 0,
    fullUse: c.count * c.gallons_per_day * (1 - c.reclaimed_share) };
}

const these = (r) => (r.scenario.centers.count > 1 ? "these data centers" : "this data center");
const span = ([a, b]) => (b === LAST ? `from ${a} on` : a === b ? `in ${a}` : `from ${a} to ${b}`);
export const shortSpan = (gaps) => gaps.map(([a, b]) =>
  (b === LAST ? `${a} on` : a === b ? `${a}` : `${a}–${b}`)).join(", ") || "Not by 2050";

/** [main answer, smaller second line] */
export function headline(r) {
  const gaps = r.withCenters.gaps, base = r.without.gaps;
  if ([...gaps, ...base].some(([, end]) => end < LAST)) { // a new project closes a gap
    return [gaps.length ? `Water demand could be above supply ${gaps.map(span).join(" and ")}`
      : "Water demand could stay within supply through 2050",
    r.hasCenters ? `Without ${these(r)}: ${base.map(span).join(" and ") || "not by 2050"}.` : ""];
  }
  const first = gaps[0]?.[0], firstBase = base[0]?.[0];
  if (!first) return ["Water demand could stay within supply through 2050", r.hasCenters ? `With or without ${these(r)}.` : ""];
  const main = `Water demand could pass supply around ${first}`;
  if (!r.hasCenters) return [main, "Without any new data centers."];
  if (first === firstBase) return [main, `With or without ${these(r)}.`];
  if (!firstBase) return [main, `Without ${these(r)}, it could stay within supply through 2050.`];
  const n = firstBase - first;
  return [main, `About ${n} year${n > 1 ? "s" : ""} sooner than without ${these(r)}.`];
}

export function facts(data, r) {
  const i = data.years.indexOf(2035);
  const chance = `The chance that demand is above supply in 2035 is **${percent(r.withCenters.chance[i])}**`;
  if (!r.hasCenters) return `${chance}.`;
  const share = r.fullUse / data.average_day_2025;
  return `At full use, ${these(r)} would take **${gallons(r.fullUse)} gallons** of city drinking water a day. `
    + `That's **${share >= 0.001 ? percent(share, 1) : "less than 0.1%"}** of what Lubbock used on an average day in 2025. `
    + `${chance}, compared with ${percent(r.without.chance[i])} without.`;
}

export function rangeNote(r) {
  const { firstIfHigh: early, firstIfLow: late } = r.withCenters;
  return "The shaded range covers 8 in 10 simulated futures. "
    + (early ? `If use is high, demand could pass supply as early as ${early}. ` : "")
    + (late ? (late === early ? "" : `If it's low, not until ${late}. `) : "If it's low, not by 2050. ")
    + "That doesn't mean taps run dry: the city would need more water, less use, or both.";
}

/** Settings shared by the dock timeline and the large chart, so they always agree. */
export function waterChart(data, r, showPlan = false) {
  const { withCenters: w, without: b } = r;
  const marks = (gaps, demand, className, below) => gaps.map(([y]) =>
    ({ x: y, y: mgd(demand[data.years.indexOf(y)]), className, below }));
  const same = JSON.stringify(w.gaps) === JSON.stringify(b.gaps);
  return {
    x: data.years, water: w.supply.map(mgd), band: { low: w.low.map(mgd), high: w.high.map(mgd) },
    series: [
      ...(showPlan ? [{ values: data.plan_demand.map(mgd), className: "plan" }] : []),
      ...(r.hasCenters ? [{ values: b.middle.map(mgd), className: "without" }] : []),
      { values: w.middle.map(mgd), className: "demand", dot: true }],
    marks: [...(r.hasCenters && !same ? marks(b.gaps, b.middle, "without", true) : []),
      ...marks(w.gaps, w.middle, "demand", false)],
  };
}
