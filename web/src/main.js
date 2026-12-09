import "@fontsource-variable/overpass";
import "@fontsource-variable/public-sans";
import "./style.css";
import { lineChart } from "./charts.js";
import { AS_OF, LOCAL_PROJECTS, MEASURE_LINKS, MEASURES, SOURCES } from "./content.js";
import { gallons, h, icon, percent, rich } from "./dom.js";
import { controls, scenarioPanel } from "./panel.js";
import { analysisPage, sourcesPage } from "./pages.js";
import { headline, mgd, results, waterChart } from "./story.js";
import { createStore } from "./store.js";

const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const app = document.getElementById("app");
const load = async (name) => {
  const response = await fetch(`./${name}`);
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response.json();
};

start().catch((error) => {
  console.error(error);
  app.replaceChildren(h("p", { class: "fatal" }, "The simulator couldn't load. Check your connection and reload the page."));
});

async function start() {
  app.append(h("p", { class: "fatal" }, "Loading the map…"));
  const [data, map] = await Promise.all([load("data.json"), load("map.json")]);
  const store = createStore(data), { state } = store;
  let r = results(data, state.settings);
  const getResults = () => r;
  const button = (name, label, onclick) => h("button", { type: "button", class: "icon-button", "aria-label": label, title: label, onclick }, icon(name));

  // --- Top bar ---
  const VIEWS = { map: "Map", analysis: "Analysis", sources: "Sources" };
  const nav = Object.entries(VIEWS).map(([view, name]) => h("button", { type: "button", onclick: () => store.set({ view, playing: false }) }, name));
  const themeButton = button("moon", "Switch to dark mode", () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark", true));
  const toast = h("div", { class: "toast", role: "status" });
  const share = button("link", "Copy a link to this scenario", async () => {
    try { await navigator.clipboard.writeText(location.href); toast.textContent = "Link copied"; } catch { toast.textContent = "Copy the address from your browser's address bar"; }
    toast.classList.add("is-on");
    setTimeout(() => toast.classList.remove("is-on"), 2200);
  });
  const topbar = h("header", { class: "topbar" },
    h("div", { class: "brand" }, h("b", {}, "Lubbock Water and Data Center Simulator"), h("span", {}, "Takes no side on whether data centers should be approved")),
    h("nav", { "aria-label": "Pages" }, nav),
    h("div", { class: "topbar-tools" }, h("button", { type: "button", class: "button", onclick: () => explainer.showModal() }, "What's being decided?"), share, themeButton));

  // --- Map page ---
  const canvas = h("canvas", { "aria-label": "3D map of Lubbock's water sources. The same information is on the Analysis page.", role: "img" });
  const labels = h("div", { class: "labels" });
  const title = h("h1", {}), second = h("p", {});
  const card = h("aside", { class: "card", "aria-label": "Details", hidden: true });
  const panel = scenarioPanel(store, data);
  const panelBox = h("aside", { class: "panel", id: "scenario", "aria-label": "Scenario" },
    h("div", { class: "panel-close" }, h("b", {}, "Scenario"), button("close", "Close scenario", () => openPanel(false))), panel.el);
  const panelButton = h("button", { type: "button", class: "button panel-open", "aria-controls": "scenario", onclick: () => openPanel(true) }, icon("sliders"), "Change scenario");
  const openPanel = (open) => { panelBox.classList.toggle("is-open", open); panelButton.setAttribute("aria-expanded", open); };

  const play = button("play", "Play 2026 to 2050", () => store.set({ playing: !state.playing, year: !state.playing && state.year >= 2050 ? 2026 : state.year }));
  play.classList.add("play");
  const year = h("output", { class: "year" });
  const stats = h("dl", { class: "stats" });
  const timelineHost = h("div", { class: "timeline-chart" });
  const timeline = lineChart(timelineHost, () => ({ ...waterChart(data, r), compact: true, height: 112, title: "Supply and demand, 2026 to 2050",
    xTicks: timelineHost.clientWidth < 500 ? [2026, 2035, 2050] : [2026, 2030, 2035, 2040, 2045, 2050], cursor: state.year }));
  const scrub = h("input", { type: "range", min: "2026", max: "2050", step: "1", "aria-label": "Year", oninput: () => store.set({ year: Number(scrub.value), playing: false }) });
  const dock = h("section", { class: "dock", "aria-label": "Timeline" }, play, h("div", { class: "dock-now" }, h("div", { class: "year-row" }, year, h("span", {}, "million gallons a day")), stats),
    h("div", { class: "timeline" }, h("div", { class: "legend" }, [["key-water", "Supply"], ["key-demand", "Demand"], ["key-band", "Likely range"], ["key-without", "Without data centers"]].map(([c, t]) => h("span", { class: c === "key-without" ? "if-centers" : "" }, h("i", { class: c }), t))), timelineHost, scrub));
  const views = h("div", { class: "views" },
    h("button", { type: "button", onclick: () => scene?.view("region") }, "Region"), h("button", { type: "button", onclick: () => scene?.view("city") }, "Lubbock"),
    button("left", "Turn map left", () => scene?.turn(-0.5)), button("right", "Turn map right", () => scene?.turn(0.5)));
  const mapPage = h("main", { class: "map-page" }, h("div", { class: "stage" }, canvas, labels), h("div", { class: "left" }, h("div", { class: "answer" }, title, second, panelButton), card), panelBox, views, dock);

  const analysis = analysisPage(store, data, getResults);
  const analysisPanel = scenarioPanel(store, data);
  const reading = {
    analysis: h("main", { class: "reading" }, h("aside", { class: "side", "aria-label": "Scenario" }, h("details", { open: innerWidth > 1000 }, h("summary", {}, "Scenario"), analysisPanel.el)), analysis.el),
    sources: h("main", { class: "reading reading-plain" }, sourcesPage(data)),
  };

  // --- Explainer ---
  const list = (items) => h("ul", {}, items.map((t) => h("li", {}, rich(t))));
  const explainer = h("dialog", { class: "explainer", "aria-labelledby": "explainer-title", onclick: (e) => { if (e.target === explainer) explainer.close(); } },
    h("div", { class: "explainer-body" }, h("div", { class: "explainer-head" }, h("div", {}, h("h2", { id: "explainer-title" }, "What Lubbock is deciding about data centers"), h("p", { class: "note" }, `As of ${AS_OF}. This is a summary, not legal advice.`)), button("close", "Close", () => explainer.close())),
      MEASURES.map((m, i) => h("details", { name: "measure", open: i === 0 }, h("summary", {}, h("b", {}, m.name), h("span", { class: m.decided ? "status is-decided" : "status" }, m.status)),
        h("p", {}, m.lead), m.says.length ? [h("h3", {}, "What it says"), list(m.says)] : null, h("h3", {}, "What it would mean"), list(m.means),
        m.unclear ? h("p", {}, h("b", {}, "Still unclear: "), m.unclear) : null)),
      h("details", { name: "measure" }, h("summary", {}, h("b", {}, "Data centers in and near Lubbock")), list(LOCAL_PROJECTS)),
      h("p", { class: "note links" }, "Sources: ", MEASURE_LINKS.map(([t, href], i) => [i ? ", " : "", h("a", { href, target: "_blank", rel: "noreferrer" }, t)]))));

  app.replaceChildren(topbar, mapPage, reading.analysis, reading.sources, explainer, toast);

  // --- 3D scene, with a plain message where WebGL isn't available ---
  let scene = null;
  try {
    const { createScene } = await import("./scene.js");
    scene = createScene({ canvas, labels, map, reducedMotion, onPick: pick, obstacles });
    scene.view("region", true);
  } catch (error) {
    console.error(error);
    views.hidden = true;
    canvas.replaceWith(h("p", { class: "no-3d" }, "This browser can't show the 3D map. The timeline and the Analysis page have the same numbers."));
  }

  /** Screen areas map labels should stay out of. */
  function obstacles() {
    const stage = canvas.getBoundingClientRect();
    return [title, second, panelButton, card, panelBox, views, dock].map((el) => el.getBoundingClientRect()).filter((b) => b.width)
      .map((b) => [b.left - stage.left - 6, b.top - stage.top - 4, b.right - stage.left + 6, b.bottom - stage.top + 4]);
  }
  function pick(key) {
    const selected = key && key === state.selected ? null : key;
    store.set({ selected });
    if (selected) scene?.focus(selected);
  }

  // --- Values for one moment. `t` can fall between years while the timeline plays. ---
  function moment(t) {
    const i = Math.min(Math.floor(t - 2026), 23), part = t - 2026 - i;
    const mix = (v) => v[i] + (v[i + 1] - v[i]) * part;
    const { withCenters: w, without: b } = r, s = state.settings;
    const values = { supply: mix(w.supply), supplyStart: w.supply[0], low: mix(w.low), middle: mix(w.middle), high: mix(w.high), without: mix(b.middle), centers: mix(w.centers), chance: mix(w.chance),
      centerShare: Math.min(Math.max((t - s.start + 1) / s.ramp, 0), 1) };
    for (const [key, info] of Object.entries(SOURCES)) {
      values[key] = info.keys.reduce((sum, k) => sum + (w.sources[k] ? mix(w.sources[k]) : 0), 0);
      values[`${key}_full`] = !info.project ? info.keys.reduce((sum, k) => sum + w.sources[k][0], 0)
        : key === "lake7" ? s.lake7_yield : data.projects[key][Math.max(Math.round(t), s[`${key}_year`]) - 2026];
    }
    return values;
  }
  let shown = moment(state.year);
  const million = (v) => `${mgd(v).toFixed(1)} million gal/day`;
  function drawScene(seconds) {
    if (state.playing) {
      const next = Math.min(state.year + seconds * 1.6, 2050);
      store.set({ year: next, playing: next < 2050 });
    }
    const goal = moment(state.year), ease = reducedMotion ? 1 : 1 - Math.exp(-seconds * 9);
    for (const k in goal) shown[k] += (goal[k] - shown[k]) * ease;
    const sources = {};
    for (const [key, info] of Object.entries(SOURCES)) {
      const on = !info.project || state.settings[key], running = goal[key] > 1;
      sources[key] = { name: info.name, on, value: shown[key], full: shown[`${key}_full`], planned: !running,
        text: running ? million(goal[key]) : on ? `Opens ${state.settings[`${key}_year`]}` : "Planned. Click to build" };
    }
    const c = r.center;
    scene.show({ ...shown, sources, cityText: `Demand is ${percent(goal.middle / goal.supply)} of supply`,
      centerText: goal.centers > 0 ? `${gallons(goal.centers * 325851 / 365.25)} gal/day` : "No city water" }, c, state.settings.count);
  }
  scene?.onFrame(drawScene);

  // --- Detail card ---
  const cardControls = {};
  for (const key of Object.keys(SOURCES).filter((k) => SOURCES[k].project)) {
    const c = controls(store);
    const toggle = h("button", { type: "button", class: "button button-main", onclick: () => {
      const on = !state.settings[key];
      store.change({ [key]: on });
      if (on && state.year < state.settings[`${key}_year`]) store.set({ year: state.settings[`${key}_year`] });
    } });
    c.onSync((s) => { toggle.textContent = s[key] ? "Remove it" : SOURCES[key].on; });
    const el = h("div", { class: "card-controls" }, toggle, c.slider({ key: `${key}_year`, label: "First year in service", min: 2028, max: 2050, format: String }),
      key === "lake7" && c.choice({ key: "lake7_yield", label: "How much water it adds", options: [[8300, "Regional plan: 7.4"], [11975, "City: 10.7"]], change: (v) => ({ lake7_yield: Number(v) }), help: "Million gallons a day. The two estimates disagree; we start with the lower one." }));
    cardControls[key] = { el, sync: c.sync };
  }
  const cardNow = h("p", { class: "card-now" });
  function buildCard() {
    const key = state.selected;
    card.hidden = !key;
    mapPage.classList.toggle("has-card", Boolean(key));
    scene?.select(key);
    if (!key) return;
    const info = SOURCES[key], close = button("close", "Close details", () => store.set({ selected: null }));
    const name = info?.name ?? (key === "city" ? "Lubbock" : "Data centers");
    const body = info ? [h("p", {}, info.text), cardControls[key]?.el, h("p", { class: "note" }, `Source: ${info.cite}`)]
      : key === "city" ? [h("div", { class: "legend legend-stack" }, h("span", {}, h("i", { class: "key-fill" }), "The water column is supply"), h("span", {}, h("i", { class: "key-demand" }), "The dark ring is demand"), h("span", {}, h("i", { class: "key-without" }), "The gray ring is demand without data centers"), h("span", {}, h("i", { class: "key-band" }), "The shaded band is the likely range")),
        h("p", {}, "When the dark ring rises above the water, the middle forecast is above supply. All columns on the map use the same height scale."), h("p", { class: "note" }, "Supply is from the 2026 regional water plan, for drought conditions. Demand is our model.")]
        : [h("p", {}, r.center ? data.cooling[r.center.cooling].description : ""), h("p", {}, "The location is only for illustration. Building size follows the megawatts you choose, and vapor appears only for cooling that evaporates water."), h("p", { class: "note" }, "Water use is assumed from published estimates per megawatt, except Project Infrared, which is the company's own figure.")];
    card.replaceChildren(h("div", { class: "card-head" }, h("h2", {}, name), close), cardNow, ...body.filter(Boolean));
  }
  function syncCard() {
    const key = state.selected;
    if (!key) return;
    const v = moment(Math.round(state.year)), y = Math.round(state.year);
    if (key === "city") cardNow.replaceChildren(...rich(`In ${y}: supply **${mgd(v.supply).toFixed(1)}**, demand **${mgd(v.middle).toFixed(1)}** million gallons a day`));
    else if (key === "center") cardNow.replaceChildren(...rich(`In ${y}: **${gallons(v.centers * 325851 / 365.25)}** gallons of city water a day`));
    else if (v[key] > 1) cardNow.replaceChildren(...rich(`In ${y}: **${million(v[key])}**, or ${percent(v[key] / v.supply)} of supply`));
    else cardNow.replaceChildren(...rich(`Would add about **${million(v[`${key}_full`])}**`));
    cardControls[key]?.sync();
  }

  // --- Keep everything in step ---
  let lastYear = null;
  function syncYear(force) {
    timeline.cursor(state.year);
    const y = Math.round(state.year);
    if (y === lastYear && !force) return;
    lastYear = y;
    const i = y - 2026, w = r.withCenters;
    year.textContent = y;
    scrub.value = y;
    stats.replaceChildren(...[["Supply", mgd(w.supply[i]).toFixed(1)], ["Demand", mgd(w.middle[i]).toFixed(1)], ["Shortfall chance", percent(w.chance[i])]].map(([a, b]) => h("div", {}, h("dt", {}, a), h("dd", {}, b))));
    scrub.setAttribute("aria-valuetext", `${y}: supply ${mgd(w.supply[i]).toFixed(1)}, demand ${mgd(w.middle[i]).toFixed(1)} million gallons a day`);
    syncCard();
  }
  function syncSettings() {
    r = results(data, state.settings);
    const [a, b] = headline(r);
    title.textContent = a;
    second.textContent = b;
    dock.classList.toggle("has-centers", r.hasCenters);
    panel.sync(); analysisPanel.sync(); timeline.draw();
    if (state.view === "analysis") analysis.sync();
    if (state.selected === "center") { if (!r.hasCenters) state.selected = null; buildCard(); }
    syncYear(true);
  }
  function syncPlay() {
    play.replaceChildren(icon(state.playing ? "pause" : "play"));
    play.setAttribute("aria-label", state.playing ? "Pause" : "Play 2026 to 2050");
    play.title = play.getAttribute("aria-label");
  }
  function syncView() {
    mapPage.hidden = state.view !== "map";
    for (const [k, el] of Object.entries(reading)) el.hidden = state.view !== k;
    Object.keys(VIEWS).forEach((v, i) => (v === state.view ? nav[i].setAttribute("aria-current", "page") : nav[i].removeAttribute("aria-current")));
    document.body.dataset.view = state.view;
    scrollTo(0, 0);
    if (state.view === "map") { scene?.start(); timeline.draw(); } else scene?.stop();
    if (state.view === "analysis") { analysis.sync(); analysis.redraw(); }
  }
  store.subscribe((_, patch) => {
    if ("settings" in patch) syncSettings();
    if ("selected" in patch) { buildCard(); syncCard(); }
    if ("year" in patch) syncYear();
    if ("playing" in patch) syncPlay();
    if ("view" in patch) syncView();
  });
  if (!scene) setInterval(() => { // play still works without 3D
    if (state.playing) { const next = Math.min(state.year + 0.16, 2050); store.set({ year: next, playing: next < 2050 }); }
  }, 100);
  addEventListener("keydown", (e) => {
    if (explainer.open || state.view !== "map") return;
    if (e.key === "Escape") { openPanel(false); store.set({ selected: null }); }
    if (e.key === " " && (e.target === document.body || e.target === scrub)) { e.preventDefault(); play.click(); }
  });

  function setTheme(name, save) {
    document.documentElement.dataset.theme = name;
    if (save) try { localStorage.setItem("theme", name); } catch { /* private browsing */ }
    themeButton.replaceChildren(icon(name === "dark" ? "sun" : "moon"));
    themeButton.setAttribute("aria-label", `Switch to ${name === "dark" ? "light" : "dark"} mode`);
    themeButton.title = themeButton.getAttribute("aria-label");
    scene?.theme(name);
  }
  let saved = null;
  try { saved = localStorage.getItem("theme"); } catch { /* private browsing */ }
  setTheme(["light", "dark"].includes(saved) ? saved : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  syncSettings(); syncPlay(); syncView();
}
