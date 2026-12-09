// One place for everything the visitor can change. Settings are also kept in the page address, so a
// scenario can be shared by copying the link.

// Start with no data centers, so the first answer visitors see is neutral.
export const DEFAULTS = {
  rule: false, preset: "none", count: 1, mw: null, cooling: null, level: null,
  start: 2028, ramp: 3, reclaimed: 0, peak: null,
  growth: 1.1, weather: "typical", trend: "range", cut: 0,
  lake7: false, lake7_year: 2034, lake7_yield: 8300,
  crmwa_expansion: false, crmwa_expansion_year: 2035,
  potable_reuse: false, potable_reuse_year: 2035,
  need: "by_use", share: 50, upfront: 0, cost: 528.45, interest: 3.5, loan: 30, price: 4.94, serve: 2,
  home_share: 60, home_gallons: 7000,
};
export const PROJECTS = ["lake7", "crmwa_expansion", "potable_reuse"];
// A shared link can be mistyped or edited, so every number is kept inside its slider's range.
const LIMITS = {
  count: [1, 9], mw: [5, 1000], start: [2026, 2045], ramp: [1, 10], reclaimed: [0, 100], peak: [1, 10],
  growth: [0, 2.5], cut: [0, 40], lake7_year: [2028, 2050], crmwa_expansion_year: [2028, 2050],
  potable_reuse_year: [2028, 2050], share: [0, 100], upfront: [0, 100], cost: [0, 1500], interest: [0, 8],
  loan: [10, 40], price: [0, 15], serve: [0, 10], home_share: [0, 100], home_gallons: [0, 40000],
};
const WHOLE = ["count", "start", "ramp", "loan", ...PROJECTS.map((p) => `${p}_year`)];
const VIEWS = ["map", "analysis", "sources"];

function readAddress() {
  const [view, query] = location.hash.slice(1).split("?");
  const settings = { ...DEFAULTS };
  for (const [key, text] of new URLSearchParams(query)) {
    if (!Object.hasOwn(DEFAULTS, key)) continue;
    const kind = typeof DEFAULTS[key];
    if (kind === "boolean") settings[key] = text === "true";
    else if (kind === "number" || ["mw", "peak"].includes(key)) {
      if (Number.isFinite(Number(text))) settings[key] = Number(text);
    } else settings[key] = text;
  }
  return { view: VIEWS.includes(view) ? view : "map", settings };
}

export function createStore(data) {
  const listeners = new Set();
  const state = { year: 2026, playing: false, selected: null, ...readAddress() };
  state.settings = valid(data, state.settings);

  function writeAddress() {
    const changed = Object.entries(state.settings).filter(([k, v]) => v !== DEFAULTS[k] && v !== null);
    const query = new URLSearchParams(changed).toString();
    history.replaceState(null, "", `#${state.view}${query ? `?${query}` : ""}`);
  }
  const store = {
    state,
    subscribe(fn) { listeners.add(fn); },
    set(patch) {
      Object.assign(state, patch);
      if ("view" in patch) writeAddress();
      listeners.forEach((fn) => fn(state, patch));
    },
    change(settings) {
      state.settings = valid(data, { ...state.settings, ...settings });
      writeAddress();
      listeners.forEach((fn) => fn(state, { settings }));
    },
  };
  addEventListener("hashchange", () => {
    const next = readAddress();
    state.settings = valid(data, next.settings);
    store.set({ view: next.view, settings: state.settings });
  });
  return store;
}

const banned = (data, cooling) => data.cooling[cooling]?.meets_draft_rule === "no";

/** Keep settings consistent: unknown values fall back, and the cooling rule removes evaporative. */
export function valid(data, settings) {
  let s = { ...settings };
  for (const [key, [low, high]] of Object.entries(LIMITS)) {
    if (s[key] === null) continue;
    s[key] = Math.min(Math.max(s[key], low), high);
    if (WHOLE.includes(key)) s[key] = Math.round(s[key]);
  }
  if (![8300, 11975].includes(s.lake7_yield)) s.lake7_yield = DEFAULTS.lake7_yield;
  if (!["stated", "low", "typical", "high"].includes(s.level)) s.level = null;
  let preset = data.presets.find((p) => p.key === s.preset);
  if (!preset && s.preset !== "none") s = { ...s, preset: DEFAULTS.preset };
  if (s.cooling && !Object.hasOwn(data.cooling, s.cooling)) s = { ...s, cooling: null };
  if (!Object.hasOwn(data.weather, s.weather)) s = { ...s, weather: "typical" };
  if (!["range", "flat", "continues"].includes(s.trend)) s = { ...s, trend: "range" };
  if (!["none", "by_use", "custom"].includes(s.need)) s = { ...s, need: "by_use" };
  preset = data.presets.find((p) => p.key === s.preset);
  if (s.rule && preset && banned(data, s.cooling ?? preset.cooling)) {
    const sealed = data.presets.find((p) => p.megawatts === preset.megawatts && p.cooling === "sealed");
    s = { ...s, preset: sealed.key, cooling: null, level: null, mw: null, peak: null };
  }
  return s;
}

/** The chosen data center, with the visitor's own values filled in over the preset's. */
export function center(data, s) {
  const preset = data.presets.find((p) => p.key === s.preset);
  if (!preset) return null;
  const cooling = s.cooling ?? preset.cooling;
  const stated = cooling === preset.cooling ? preset.stated_gallons_per_day : null;
  const level = s.level && (s.level !== "stated" || stated) ? s.level : stated ? "stated" : "typical";
  const mw = s.mw ?? preset.megawatts;
  const perMw = level === "stated" ? stated / preset.megawatts : data.cooling[cooling][level];
  return { preset, cooling, level, mw, stated, gallons: mw * perMw,
    peak: s.peak ?? data.peak_factor[cooling] };
}

export function toScenario(data, s) {
  const c = center(data, s);
  return {
    centers: { count: c ? s.count : 0, gallons_per_day: c?.gallons ?? 0, start_year: s.start,
      ramp_years: s.ramp, reclaimed_share: s.reclaimed / 100, peak_factor: c?.peak ?? 1 },
    growth: s.growth / 100, weather: s.weather, trend: s.trend, supply_cut: s.cut / 100,
    lake7_yield: s.lake7_yield,
    projects: Object.fromEntries(PROJECTS.filter((p) => s[p]).map((p) => [p, s[`${p}_year`]])),
  };
}
