// Small SVG charts. Colors come from CSS, so they follow the light or dark theme.
const NS = "http://www.w3.org/2000/svg";
function svg(tag, attributes = {}, text) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attributes)) el.setAttribute(k, v);
  if (text !== undefined) el.textContent = text;
  return el;
}
const clamp = (v, low, high) => Math.min(Math.max(v, low), high);

function ticks(low, high, count) {
  const raw = (high - low) / count, power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * power).find((s) => s >= raw);
  const out = [];
  for (let v = Math.ceil(low / step) * step; v <= high + 1e-9; v += step) out.push(v);
  return out;
}

/**
 * x: list of numbers. series: [{ values, className, label, name, side }].
 * band: { low, high }. water: values drawn as a water surface. marks: [{ x, y, className, below }].
 */
export function lineChart(host, read) {
  let moveCursor = () => {};
  function draw() {
    const width = host.clientWidth;
    if (!width) return;
    const o = read(), height = o.height ?? 360, compact = o.compact;
    const pad = compact ? { l: 4, r: 4, t: 18, b: 18 } : { l: 52, r: 8, t: 14, b: 26 };
    const all = [...(o.series ?? []).flatMap((s) => s.values), ...(o.water ?? []), ...(o.band ? [...o.band.low, ...o.band.high] : [])];
    let low = o.fromZero ? 0 : Math.min(...all), high = Math.max(...all);
    const room = (high - low) * 0.07;
    if (!o.fromZero) low -= room;
    high += room;
    const x0 = o.x[0], x1 = o.x.at(-1);
    const X = (v) => pad.l + ((v - x0) / (x1 - x0)) * (width - pad.l - pad.r);
    const Y = (v) => pad.t + (1 - (v - low) / (high - low)) * (height - pad.t - pad.b);
    const line = (values) => values.map((v, i) => `${i ? "L" : "M"}${X(o.x[i]).toFixed(1)},${Y(v).toFixed(1)}`).join("");
    const back = (values) => values.map((v, i) => `L${X(o.x[i]).toFixed(1)},${Y(v).toFixed(1)}`).reverse().join("");
    const root = svg("svg", { width, height, role: "img", "aria-label": o.title });

    if (!compact) for (const t of ticks(low, high, 5)) {
      root.append(svg("line", { x1: pad.l, x2: width - pad.r, y1: Y(t), y2: Y(t), class: "grid" }),
        svg("text", { x: pad.l - 8, y: Y(t) + 4, class: "tick", "text-anchor": "end" }, o.format(t)));
    }
    for (const t of o.xTicks ?? []) {
      root.append(svg("text", { x: X(t), y: height - 4, class: "tick", "text-anchor": t === x0 ? "start" : t === x1 ? "end" : "middle" }, t));
    }
    if (o.water) {
      const id = `water-${Math.random().toString(36).slice(2)}`;
      const gradient = svg("linearGradient", { id, x1: 0, x2: 0, y1: 0, y2: 1 });
      gradient.append(svg("stop", { offset: 0, class: "water-top" }), svg("stop", { offset: 1, class: "water-bottom" }));
      root.append(gradient, svg("path", { d: `${line(o.water)}L${X(x1)},${height - pad.b}L${X(x0)},${height - pad.b}Z`, fill: `url(#${id})` }));
    }
    if (o.band) root.append(svg("path", { d: `${line(o.band.low)}${back(o.band.high)}Z`, class: "band" }));
    if (o.water) root.append(svg("path", { d: line(o.water), class: "line water-line" }));
    for (const s of o.series ?? []) root.append(svg("path", { d: line(s.values), class: `line ${s.className}` }));
    for (const l of o.labels ?? []) {
      root.append(svg("text", { x: X(l.x) + (l.anchor === "start" ? 2 : -2), y: Y(l.y) + (l.below ? 24 : -9), class: `series-label ${l.className}`, "text-anchor": l.anchor ?? "end" }, l.text));
    }
    for (const m of o.marks ?? []) {
      const x = clamp(X(m.x), 18, width - 18);
      root.append(svg("circle", { cx: X(m.x), cy: Y(m.y), r: compact ? 4 : 5.5, class: `mark ${m.className}` }),
        svg("text", { x, y: Y(m.y) + (m.below ? (compact ? 19 : 25) : (compact ? -9 : -14)), class: `mark-label ${m.className}`, "text-anchor": "middle" }, m.x));
    }
    const cursor = svg("g", { class: "cursor" });
    const cursorLine = svg("line", { y1: pad.t - 6, y2: height - pad.b });
    const dots = (o.series ?? []).filter((s) => s.dot).map((s) => [s, svg("circle", { r: 5, class: `dot ${s.className}` })]);
    cursor.append(cursorLine, ...dots.map((d) => d[1]));
    root.append(cursor);
    moveCursor = (value) => {
      cursor.style.display = value === null || value === undefined ? "none" : "";
      if (value === null || value === undefined) return;
      cursorLine.setAttribute("x1", X(value)); cursorLine.setAttribute("x2", X(value));
      const i = clamp(value - x0, 0, o.x.length - 1), a = Math.floor(i), b = Math.min(a + 1, o.x.length - 1);
      for (const [s, dot] of dots) {
        dot.setAttribute("cx", X(value)); dot.setAttribute("cy", Y(s.values[a] + (s.values[b] - s.values[a]) * (i - a)));
      }
    };
    moveCursor(o.cursor ?? null);
    host.replaceChildren(root);

    if (o.tip) {
      const tip = document.createElement("div");
      tip.className = "chart-tip";
      tip.hidden = true;
      host.append(tip);
      const leave = () => { tip.hidden = true; moveCursor(null); };
      root.addEventListener("pointerleave", leave);
      root.addEventListener("pointermove", (e) => {
        const box = root.getBoundingClientRect();
        const ratio = (e.clientX - box.left - pad.l) / (width - pad.l - pad.r);
        const i = clamp(Math.round(ratio * (o.x.length - 1)), 0, o.x.length - 1);
        moveCursor(o.x[i]);
        tip.replaceChildren(...o.tip(i).map(([name, value, className], n) => {
          const row = document.createElement(n ? "div" : "strong");
          if (!n) { row.textContent = name; return row; }
          const key = document.createElement("i");
          key.className = className;
          const amount = document.createElement("b");
          amount.textContent = value;
          row.append(key, name, amount);
          return row;
        }));
        tip.hidden = false;
        const left = X(o.x[i]) + 14;
        tip.style.left = `${left + tip.offsetWidth > width ? left - tip.offsetWidth - 28 : left}px`;
      });
    }
  }
  new ResizeObserver(draw).observe(host);
  return { draw, cursor: (v) => moveCursor(v) };
}
