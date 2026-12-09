// The scenario panel: every setting that changes the outlook.
import { gallons, h, whole } from "./dom.js";
import { center } from "./store.js";

const LEVELS = { stated: "Company's figure", low: "Low", typical: "Typical", high: "High" };
const SHORT = { infrared: "Project Infrared, as proposed", small_evaporative: "Small, evaporative",
  large_sealed: "Large, sealed loop", large_hybrid: "Large, hybrid", large_evaporative: "Large, evaporative",
  campus_sealed: "Giant campus, sealed loop", campus_evaporative: "Giant campus, evaporative" };
export const presetName = (p) => SHORT[p.key] ?? p.name;

/** Controls built once, then kept in step with the settings, so dragging a slider never loses focus. */
export function controls(store) {
  const syncs = [];
  const settings = () => store.state.settings;
  return {
    sync() { syncs.forEach((fn) => fn(settings())); },
    onSync(fn) { syncs.push(fn); },
    slider({ key, label, min, max, step = 1, format, help, value = (s) => s[key] }) {
      const output = h("output", {});
      const input = h("input", { type: "range", min: String(min), max: String(max), step: String(step),
        "aria-label": label, oninput: () => store.change({ [key]: Number(input.value) }) });
      syncs.push((s) => {
        const v = value(s);
        input.value = v;
        output.textContent = format(v);
        input.setAttribute("aria-valuetext", format(v));
        input.style.setProperty("--fill", `${((v - min) / (max - min)) * 100}%`);
      });
      return h("label", { class: "field" }, h("span", { class: "field-top" }, label, output), input,
        help && h("small", {}, help));
    },
    choice({ key, label, options, help, value = (s) => s[key], change = (v) => ({ [key]: v }) }) {
      const name = `${key}-${Math.random().toString(36).slice(2)}`;
      const list = h("div", { class: "segments" });
      syncs.push((s) => {
        const shown = typeof options === "function" ? options(s) : options;
        const current = value(s);
        const signature = shown.map((o) => o.join("|")).join();
        if (list.dataset.options !== signature) {
          list.dataset.options = signature;
          list.replaceChildren(...shown.map(([v, text]) => h("label", {},
            h("input", { type: "radio", name, value: String(v), onchange: () => store.change(change(v)) }),
            h("span", {}, text))));
        }
        for (const input of list.querySelectorAll("input")) input.checked = input.value === String(current);
      });
      return h("fieldset", { class: "field" }, h("legend", { class: "field-top" }, label), list, help && h("small", {}, help));
    },
  };
}

export function scenarioPanel(store, data) {
  const c = controls(store);
  const picked = (s) => center(data, s);
  const list = h("div", { class: "presets" });
  const group = `preset-${Math.random().toString(36).slice(2)}`; // the Map and Analysis pages each have a panel
  const rows = [{ key: "none", none: true }, ...data.presets].map((p) => {
    const input = h("input", { type: "radio", name: group, value: p.key, onchange: () =>
      store.change({ preset: p.key, mw: null, cooling: null, level: null, peak: null }) });
    const use = p.none ? "0" : gallons(p.stated_gallons_per_day ?? p.megawatts * data.cooling[p.cooling].typical);
    const row = h("label", { class: "preset" }, input,
      h("span", { class: "preset-name" }, p.none ? "No new data centers" : presetName(p)),
      h("span", { class: "preset-use" }, use));
    c.onSync((s) => {
      input.checked = s.preset === p.key;
      const blocked = s.rule && !p.none && data.cooling[p.cooling].meets_draft_rule === "no";
      input.disabled = blocked;
      row.classList.toggle("is-blocked", blocked);
      row.title = blocked ? "The draft cooling rule wouldn't allow this" : "";
    });
    return row;
  });
  list.append(...rows);

  const description = h("small", {});
  const details = h("details", { class: "more" }, h("summary", {}, "Change this data center"),
    c.slider({ key: "count", label: "How many", min: 1, max: 9, format: String }),
    c.slider({ key: "mw", label: "Size of each", min: 5, max: 1000, format: (v) => `${whole(v)} megawatts`,
      value: (s) => picked(s)?.mw ?? 5 }),
    c.choice({ key: "cooling", label: "Cooling", value: (s) => picked(s)?.cooling,
      change: (cooling) => ({ cooling, level: null, peak: null }),
      options: (s) => Object.entries({ sealed: "Sealed loop", hybrid: "Hybrid", evaporative: "Evaporative" })
        .filter(([k]) => !s.rule || data.cooling[k].meets_draft_rule !== "no") }),
    description,
    c.choice({ key: "level", label: "Water use estimate", value: (s) => picked(s)?.level,
      options: (s) => Object.entries(LEVELS).filter(([k]) => k !== "stated" || picked(s)?.stated),
      help: "Published estimates vary widely, so try the low and high ends." }),
    c.slider({ key: "start", label: "First year", min: 2026, max: 2045, format: String }),
    c.slider({ key: "ramp", label: "Years to reach full use", min: 1, max: 10, format: String }),
    c.slider({ key: "reclaimed", label: "Share using treated wastewater", min: 0, max: 100, step: 5, format: (v) => `${v}%`,
      help: "That isn't drinking water, so it lowers demand on the city's supply." }),
    c.slider({ key: "peak", label: "Hottest day, compared with average", min: 1, max: 10, step: 0.5, format: (v) => `${v.toFixed(1)}x`,
      value: (s) => picked(s)?.peak ?? 1, help: "Assumed. Hybrid systems use most of their water on a few hot days." }));
  c.onSync((s) => {
    details.hidden = !picked(s);
    description.textContent = picked(s) ? data.cooling[picked(s).cooling].description : "";
  });

  const city = h("details", { class: "more" }, h("summary", {}, "City growth and weather"),
    c.slider({ key: "growth", label: "Population growth", min: 0, max: 2.5, step: 0.1, format: (v) => `${v.toFixed(1)}% a year`,
      help: "1.1% is the 2015-2025 average. The regional plan implies 1.9% through 2030." }),
    c.choice({ key: "weather", label: "Weather", options: [["typical", "Typical mix"], ["dry", "Dry years only"], ["2011", "2011 drought, every year"]],
      help: "Drier years raise demand. They don't lower supply here; use the slider below for that." }),
    c.choice({ key: "trend", label: "Water use per person", options: [["range", "Uncertain"], ["flat", "Stays level"], ["continues", "Falls 8% a decade"]],
      help: "\"Uncertain\" covers everything between the other two." }),
    c.slider({ key: "cut", label: "Cut to existing supply", min: 0, max: 40, step: 5, format: (v) => `${v}%`,
      help: "For testing lower lake levels or well output." }));

  const projects = h("div", { class: "switches" },
    [["lake7", "Lake 7"], ["crmwa_expansion", "Roberts County expansion"], ["potable_reuse", "Direct potable reuse"]].map(([key, name]) => {
      const input = h("input", { type: "checkbox", role: "switch", onchange: () => store.change({ [key]: input.checked }) });
      const year = h("span", { class: "switch-year" });
      c.onSync((s) => { input.checked = s[key]; year.textContent = s[key] ? `from ${s[`${key}_year`]}` : "not built"; });
      return h("label", { class: "switch" }, input, h("span", {}, name), year);
    }));

  const el = h("div", { class: "panel-body" },
    h("div", { class: "panel-group" },
      h("div", { class: "panel-title" }, h("h2", {}, "Add a data center"), h("span", {}, "gallons a day")), list, details),
    h("div", { class: "panel-group" }, c.choice({ key: "rule", label: "City rules", options: [[false, "Today's rules"], [true, "If the cooling rule passes"]] })),
    h("div", { class: "panel-group" }, h("h2", {}, "Build new supply"), projects),
    h("div", { class: "panel-group" }, city));
  return { el, sync: c.sync };
}
