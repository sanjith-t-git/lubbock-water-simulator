// The scenario and cost math, ported from src/lubbock_water/scenarios.py and costs.py.
// test/model.test.js checks every function here against Python's answers.

const GALLONS_PER_ACRE_FOOT = 325851;
const DAYS = 365.25;
export const EXISTING = ["crmwa", "lake_alan_henry", "bailey_county", "lamb_county"];
export const FEE_LINE = 100_000;

export const toAcreFeet = (gallonsPerDay) => (gallonsPerDay * DAYS) / GALLONS_PER_ACRE_FOOT;
export const toGallonsPerDay = (acreFeet) => (acreFeet * GALLONS_PER_ACRE_FOOT) / DAYS;

/** City drinking water used by data centers in each year, gallons per day. */
export function centerUse(data, c) {
  const full = c.count * c.gallons_per_day * (1 - c.reclaimed_share);
  return data.years.map((y) => {
    const ramp = (y - c.start_year + 1) / Math.max(c.ramp_years, 1);
    return full * Math.min(Math.max(ramp, 0), 1);
  });
}

/** Acre-feet per year from each source, before adding them up. */
export function supplyBySource(data, s) {
  const out = {};
  for (const key of EXISTING) out[key] = data.supply[key].map((v) => v * (1 - s.supply_cut));
  for (const [key, start] of Object.entries(s.projects)) {
    out[key] = data.years.map((y, i) => {
      if (y < start) return 0;
      return key === "lake7" ? s.lake7_yield : data.projects[key][i];
    });
  }
  return out;
}

const sum = (lists) => lists[0].map((_, i) => lists.reduce((t, l) => t + l[i], 0));

/** Share of simulated futures above `value`, from a sorted list of percentiles. */
function shareAbove(percentiles, value) {
  const last = percentiles.length - 1;
  if (value <= percentiles[0]) return 1;
  if (value >= percentiles[last]) return 0;
  let i = 1;
  while (percentiles[i] < value) i++;
  const part = (value - percentiles[i - 1]) / (percentiles[i] - percentiles[i - 1] || 1);
  return 1 - (i - 1 + part) / last;
}

/** Each stretch of years when demand is above the limit, as [first, last]. */
export function gaps(years, demand, limit) {
  const out = [];
  years.forEach((y, i) => {
    if (demand[i] <= limit[i]) return;
    const open = out.at(-1);
    if (open && open[1] === y - 1) open[1] = y;
    else out.push([y, y]);
  });
  return out;
}

/** Everything the page shows for one scenario. */
export function outlook(data, s) {
  const { years } = data;
  const people = years.map((y) => data.base_population * (1 + s.growth) ** (y - 2025));
  const use = data.use[`${s.weather}/${s.trend}`];
  const centers = centerUse(data, s.centers);
  const sources = supplyBySource(data, s);
  const supply = sum(Object.values(sources));
  const at = (q) => use.average.map((row, i) => toAcreFeet(row[q / data.grid_step] * people[i] + centers[i]));
  const peakAt = (k) =>
    use.peak.map((row, i) => (row[k] * people[i] + centers[i] * s.centers.peak_factor) / 1e6);
  const low = at(10), middle = at(50), high = at(90);
  return {
    years, sources, supply, low, middle, high,
    centers: centers.map(toAcreFeet),
    chance: use.average.map((row, i) =>
      shareAbove(row, (toGallonsPerDay(supply[i]) - centers[i]) / people[i])),
    gaps: gaps(years, middle, supply),
    firstIfHigh: gaps(years, high, supply)[0]?.[0] ?? null,
    firstIfLow: gaps(years, low, supply)[0]?.[0] ?? null,
    peak: { low: peakAt(0), middle: peakAt(1), high: peakAt(2) },
  };
}

export const withoutCenters = (s) => ({ ...s, centers: { ...s.centers, count: 0 } });

// --- Household cost ---

export const COST_DEFAULTS = {
  project_cost: 528_450_000, project_share: 0, upfront_share: 0, interest: 0.035, years: 30,
  operating_cost: 6_405_000, project_yield_gpd: 7_405_000, price: 4.94, cost_to_serve: 2.0,
  household_share: 0.6, households: 84_218,
};

export function annualPayment(principal, rate, years) {
  return rate === 0 ? principal / years : (principal * rate) / (1 - (1 + rate) ** -years);
}

/** Dollars per household per month. Positive raises bills, negative lowers them. */
export function billEffects(gallonsPerDay, options = {}) {
  const c = { ...COST_DEFAULTS, ...options };
  const sold = (gallonsPerDay * DAYS) / 1000;
  // The project's running costs already cover the water it supplies, so don't charge for it twice.
  const fromProject = Math.min(c.project_share * c.project_yield_gpd, gallonsPerDay);
  const fromExisting = ((gallonsPerDay - fromProject) * DAYS) / 1000;
  const yearly = {
    loan: annualPayment(c.project_cost * c.project_share * (1 - c.upfront_share), c.interest, c.years),
    running: c.operating_cost * c.project_share,
    serving: fromExisting * c.cost_to_serve,
    payments: -sold * c.price,
  };
  const perHome = (v) => (v * c.household_share) / c.households / 12;
  const effects = Object.fromEntries(Object.entries(yearly).map(([k, v]) => [k, perHome(v)]));
  return { ...effects, total: Object.values(effects).reduce((a, b) => a + b, 0) };
}

export function householdBill(gallons) {
  let total = 19.4, floor = 0;
  for (const [top, price] of [[1000, 0], [5000, 4.14], [10000, 7.22], [30000, 8.84], [Infinity, 9.34]]) {
    total += (Math.max(Math.min(gallons, top) - floor, 0) / 1000) * price;
    floor = top;
  }
  return total;
}

/** Monthly water reservation fee, from the ordinance text. */
export function reservationFee(gallonsPerDay) {
  return gallonsPerDay < FEE_LINE ? 0 : ((0.2 * gallonsPerDay * (365 / 12)) / 1000) * 4.94;
}
