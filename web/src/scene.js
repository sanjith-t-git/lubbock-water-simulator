// The 3D map. One unit is one mile; +x is east and -z is north, with downtown Lubbock at the center.
// Every water column and ring shares one height scale, so their heights can be compared directly.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { LineSegments2 } from "three/addons/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/addons/lines/LineSegmentsGeometry.js";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";

const MILES_PER_ACRE_FOOT = 0.00062;
const THEMES = {
  light: { land: 0xffffff, side: 0xc9d6dc, county: 0xc3d0d6, road: 0xd3dde1, major: 0xa9bac2, city: 0xe4ecef,
    edge: 0x8ba0aa, water: 0x1583b8, deep: 0x0b6e9e, field: 0xd2e8f2, ink: 0x14242c, muted: 0x7f939d,
    glass: 0x6f8b98, building: 0xf4f7f8, hover: 0xe6f0f4, steam: 0x8fa5af, surface: 0x7cc4e6, pulse: 0xa9dcf5, sun: 2.2, sky: 1.9, band: 0.13 },
  dark: { land: 0x17242b, side: 0x0b1216, county: 0x2c3f49, road: 0x24353e, major: 0x405763, city: 0x22343d,
    edge: 0x5b7480, water: 0x43aede, deep: 0x2d8fbd, field: 0x1b3d4d, ink: 0xe6eef2, muted: 0x8299a4,
    glass: 0x9fbac6, building: 0x93a7b1, hover: 0x20323b, steam: 0xffffff, surface: 0x9ad9f5, pulse: 0xd2f0fc, sun: 1.6, sky: 1.1, band: 0.2 },
};
const VIEWS = {
  region: { target: [2, 0, -57], from: [-44, 204, 168] },
  city: { target: [2, 12.5, 0], from: [42, 46, 88] },
};
const CAMPUS = [-11, -4]; // illustrative, not a real site
const at = ([x, y], height = 0) => new THREE.Vector3(x, height, -y);

export function createScene({ canvas, labels, map, onPick, reducedMotion, obstacles }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, 1, 2600);
  const controls = new OrbitControls(camera, canvas);
  Object.assign(controls, { enableDamping: true, dampingFactor: 0.08, maxPolarAngle: 1.42,
    minDistance: 18, maxDistance: 1100, zoomSpeed: 0.7 });
  const hemisphere = new THREE.HemisphereLight(0xffffff, 0xb9cbd4, 2);
  const sun = new THREE.DirectionalLight(0xffffff, 2);
  sun.position.set(-60, 120, 60);
  scene.add(hemisphere, sun);

  let colors = THEMES.light;
  const paint = []; // [material, color name], repainted when the theme changes
  const painted = (material, name) => { paint.push([material, name]); return material; };
  const basic = (name, options = {}) => painted(new THREE.MeshBasicMaterial(options), name);
  const solid = (name, options = {}) =>
    painted(new THREE.MeshStandardMaterial({ roughness: 0.85, ...options }), name);

  // --- Land ---
  const shape = (ring) => new THREE.Shape(ring.map(([x, y]) => new THREE.Vector2(x, y)));
  function flat(rings, material, height) {
    const mesh = new THREE.Mesh(new THREE.ShapeGeometry(rings.map(shape)), material);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.y = height;
    scene.add(mesh);
    return mesh;
  }
  function lines(paths, name, width, height, dashed = false) {
    const points = [];
    for (const path of paths) {
      for (let i = 1; i < path.length; i++) {
        points.push(...at(path[i - 1], height), ...at(path[i], height));
      }
    }
    const material = painted(new LineMaterial({ linewidth: width, dashed, dashSize: 1.2, gapSize: 0.9 }), name);
    const mesh = new LineSegments2(new LineSegmentsGeometry().setPositions(points), material);
    if (dashed) mesh.computeLineDistances();
    scene.add(mesh);
    return mesh;
  }
  const slab = new THREE.Mesh(
    new THREE.ExtrudeGeometry(map.region.map(shape), { depth: 2.4, bevelEnabled: false }),
    [basic("land"), solid("side")]);
  slab.rotation.x = -Math.PI / 2;
  slab.position.y = -2.45;
  scene.add(slab);
  const counties = map.counties.map((county) => {
    const mesh = flat(county.rings, basic("hover", { transparent: true, opacity: 0 }), 0.01);
    mesh.userData.county = county.name;
    return mesh;
  });
  flat(map.lubbock, basic("city"), 0.03);
  for (const rings of Object.values(map.well_fields)) flat(rings, basic("field"), 0.04);
  lines(map.roads.minor, "road", 1, 0.05);
  lines(map.counties.flatMap((c) => c.rings), "county", 1, 0.06);
  lines(map.roads.major, "major", 1.6, 0.07);
  lines(map.region, "edge", 1.8, 0.05);
  for (const rings of Object.values(map.lakes)) flat(rings, basic("water"), 0.09);
  const lake7 = flat(map.lake7, basic("water", { transparent: true }), 0.1);
  lines([[...map.lake7[0], map.lake7[0][0]]], "water", 1.5, 0.11);

  // --- Pipelines: tubes whose width follows the amount of water, with light moving downstream ---
  const time = { value: 0 };
  function pipe(path) {
    const curve = new THREE.CurvePath();
    for (let i = 1; i < path.length; i++) {
      curve.add(new THREE.LineCurve3(at(path[i - 1], 0.5), at(path[i], 0.5)));
    }
    const length = curve.getLength();
    const material = new THREE.ShaderMaterial({
      transparent: true,
      uniforms: { time, radius: { value: 0.2 }, length: { value: length }, flow: { value: 1 },
        color: { value: new THREE.Color() }, light: { value: new THREE.Color() } },
      vertexShader: `uniform float radius; varying float along;
        void main() { along = uv.x;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position + normal * (radius - 1.0), 1.0); }`,
      fragmentShader: `uniform float time, length, flow; uniform vec3 color, light; varying float along;
        void main() { float wave = fract((along * length - time * 9.0) / 9.0);
          float pulse = smoothstep(0.45, 0.95, wave) * (1.0 - smoothstep(0.95, 1.0, wave));
          gl_FragColor = vec4(mix(color, light, pulse * flow * 0.85), mix(0.3, 1.0, flow));
          #include <colorspace_fragment>
        }`,
    });
    paint.push([{ get color() { return material.uniforms.color.value; } }, "deep"]);
    paint.push([{ get color() { return material.uniforms.light.value; } }, "pulse"]);
    const steps = Math.min(Math.max(Math.round(length), 24), 220);
    const mesh = new THREE.Mesh(new THREE.TubeGeometry(curve, steps, 1, 8), material);
    scene.add(mesh);
    return (acreFeet) => {
      material.uniforms.radius.value = 0.1 + Math.sqrt(Math.max(acreFeet, 0)) * 0.0032;
      material.uniforms.flow.value = acreFeet > 1 ? 1 : 0;
      mesh.visible = acreFeet > 1;
    };
  }
  const ghosts = Object.fromEntries(["lake7", "crmwa_expansion", "potable_reuse"].map((key) =>
    [key, lines([map.pipes[key].path], "water", 1.6, 0.3, true)]));
  const pipes = Object.fromEntries(Object.entries(map.pipes).map(([key, p]) => [key, pipe(p.path)]));

  // --- Columns ---
  const unit = new THREE.CylinderGeometry(1, 1, 1, 40).translate(0, 0.5, 0);
  const shell = new THREE.CylinderGeometry(1, 1, 1, 40, 1, true).translate(0, 0.5, 0);
  const pickable = [...counties];
  function column(key, position, radius) {
    const group = new THREE.Group();
    group.position.copy(at(position));
    const water = new THREE.Mesh(unit, [
      solid("water", { transparent: true, opacity: 0.86, roughness: 0.35 }),
      solid("surface", { roughness: 0.2 }), solid("water")]);
    const glass = new THREE.Mesh(shell, basic("glass", { transparent: true, opacity: 0.12,
      side: THREE.DoubleSide, depthWrite: false }));
    const rim = ring("glass", radius * 1.0, 0.06);
    const target = new THREE.Mesh(unit, new THREE.MeshBasicMaterial({ visible: false }));
    target.userData.source = key;
    group.add(water, glass, rim, target);
    scene.add(group);
    pickable.push(target);
    return { group, radius, top: 0, set(acreFeet, full) {
      const h = Math.max(acreFeet * MILES_PER_ACRE_FOOT, 0.001), top = Math.max(full * MILES_PER_ACRE_FOOT, h);
      water.scale.set(radius, h, radius);
      water.visible = acreFeet > 1;
      glass.scale.set(radius * 1.01, top, radius * 1.01);
      rim.position.y = top;
      target.scale.set(radius * 1.5, Math.max(top, 2), radius * 1.5);
      this.top = top;
      return top;
    } };
  }
  function ring(name, radius, thickness) {
    const mesh = new THREE.Mesh(new THREE.TorusGeometry(radius, thickness, 10, 72), basic(name));
    mesh.rotation.x = Math.PI / 2;
    return mesh;
  }
  const positions = {
    city: [0, 0], crmwa: map.pipes.aqueduct.path[0], lake_alan_henry: map.pipes.alan_henry.path[0],
    bailey: map.pipes.bailey.path[0], lake7: map.pipes.lake7.path[0],
    crmwa_expansion: map.pipes.crmwa_expansion.path[0], potable_reuse: [map.plant[0] + 1.6, map.plant[1] + 1.2],
  };
  const columns = {
    city: column("city", positions.city, 3.3), crmwa: column("crmwa", positions.crmwa, 2.4),
    lake_alan_henry: column("lake_alan_henry", positions.lake_alan_henry, 2.4),
    bailey: column("bailey", positions.bailey, 2.4), lake7: column("lake7", positions.lake7, 1.5),
    crmwa_expansion: column("crmwa_expansion", positions.crmwa_expansion, 2.4),
    potable_reuse: column("potable_reuse", positions.potable_reuse, 1.1),
  };
  // Demand around the city's column: a solid ring with data centers, a gray ring without, and a
  // see-through band for the likely range.
  const demand = ring("ink", 4.3, 0.17), without = ring("muted", 4.3, 0.1);
  const band = new THREE.Mesh(shell, basic("ink", { transparent: true, opacity: 0.12,
    side: THREE.DoubleSide, depthWrite: false }));
  scene.add(demand, without, band);

  // --- Data centers: sized by megawatts. Their place on the map is only illustrative. ---
  const campus = new THREE.Group();
  campus.position.set(CAMPUS[0], 0, -CAMPUS[1]);
  scene.add(campus);
  const wall = solid("building"), roof = solid("muted");
  const steam = [];
  const puff = new THREE.CanvasTexture((() => {
    const c = Object.assign(document.createElement("canvas"), { width: 64, height: 64 });
    const g = c.getContext("2d"), fade = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    fade.addColorStop(0, "rgba(255,255,255,.9)"); fade.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = fade; g.fillRect(0, 0, 64, 64);
    return c;
  })());
  let built = "";
  function buildCampus(center, count) {
    const key = center ? `${center.mw}/${center.cooling}/${count}` : "";
    if (key === built) return;
    built = key;
    campus.traverse((o) => o.geometry?.dispose?.());
    campus.clear();
    steam.length = 0;
    if (!center) return;
    const size = 0.75 + Math.sqrt(center.mw) * 0.09;
    for (let i = 0; i < count; i++) {
      const site = new THREE.Group();
      site.position.set(-(i % 3) * size * 2.3, 0, -Math.floor(i / 3) * size * 2.7);
      const halls = center.mw > 300 ? 3 : center.mw > 60 ? 2 : 1;
      for (let j = 0; j < halls; j++) {
        const depth = (size * 1.7) / halls - 0.15, z = (j - (halls - 1) / 2) * ((size * 1.7) / halls);
        const hall = new THREE.Mesh(new THREE.BoxGeometry(size * 1.9, size * 0.5, depth), wall);
        hall.position.set(0, size * 0.25, z);
        site.add(hall);
        for (let k = 0; k < 4; k++) {
          const unitBox = new THREE.Mesh(new THREE.BoxGeometry(size * 0.28, size * 0.16, depth * 0.55), roof);
          unitBox.position.set((k - 1.5) * size * 0.44, size * 0.58, z);
          site.add(unitBox);
          // Only cooling that evaporates water gives off vapor.
          const puffs = { evaporative: 3, hybrid: 1, sealed: 0 }[center.cooling];
          for (let p = 0; p < puffs && steam.length < 90; p++) {
            const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: puff, transparent: true, depthWrite: false }));
            sprite.userData = { x: unitBox.position.x, z, base: size * 0.6, size, phase: (p / puffs + k * 0.23 + j * 0.4) % 1 };
            steam.push(sprite);
            site.add(sprite);
          }
        }
      }
      campus.add(site);
    }
  }
  const campusPipe = pipe([[-3.2, -1.2], [CAMPUS[0] + 1, CAMPUS[1] + 0.4]]);
  const plantPipe = pipe([map.plant, [map.plant[0] * 0.62, map.plant[1] * 0.62]]);

  // --- Labels: real HTML, so they stay sharp, and the water sources work as buttons ---
  const tags = [];
  function tag(kind, text, position, height, priority, key) {
    const el = document.createElement(key ? "button" : "span");
    el.className = `tag tag-${kind}`;
    if (key) {
      el.type = "button";
      el.addEventListener("click", () => onPick(key));
    } else el.textContent = text;
    labels.append(el);
    const item = { el, key, position: at(position, height), priority, kind, width: 0, shown: null };
    tags.push(item);
    return item;
  }
  for (const c of map.cities) if (c.name !== "Lubbock") tag("city", c.name, c.at, 0.2, 2);
  for (const c of map.counties) tag("county", c.name, c.label, 0.1, 1);
  const sourceTags = Object.fromEntries(Object.keys(columns).map((key) =>
    [key, tag("source", "", positions[key], 0, key === "city" ? 9 : 6, key)]));
  const campusTag = tag("source", "", CAMPUS, 3, 7, "center");
  let cityHeight = 27;
  const compass = new THREE.Vector3();

  let size = { width: 1, height: 1 };
  function resize() {
    const box = canvas.parentElement.getBoundingClientRect();
    if (!box.width || !box.height) return;
    size = { width: box.width, height: box.height };
    renderer.setSize(box.width, box.height, false);
    camera.aspect = box.width / box.height;
    // Center the map in the space the panels leave free.
    const wide = box.width > 760, right = wide ? 250 : 0, bottom = wide ? 170 : 250, top = wide ? 0 : 150;
    camera.setViewOffset(box.width, box.height, right / 2, (bottom - top) / 2, box.width, box.height);
    for (const t of tags) t.width = 0;
  }
  new ResizeObserver(resize).observe(canvas.parentElement);

  const projected = new THREE.Vector3();
  const stepBack = () => Math.max(1, 1.25 / camera.aspect); // tall phone screens need more distance
  const NEAR_CITY = new Set(["lake7", "potable_reuse", "center"]); // too crowded to label from afar
  let blocked = [], frames = 0;
  function placeLabels() {
    const distance = camera.position.distanceTo(controls.target) / stepBack();
    if (frames++ % 20 === 0) blocked = obstacles();
    const placed = [...blocked];
    const behind = Object.values(columns).filter((c) => c.top > 3).map((c) => { // don't write place names over columns
      const base = projected.copy(c.group.position).project(camera).clone();
      const top = projected.copy(c.group.position).setY(c.top).project(camera);
      const half = ((c.radius / camera.position.distanceTo(c.group.position)) * size.height) / (2 * Math.tan((camera.fov * Math.PI) / 360));
      const x = ((base.x + 1) / 2) * size.width;
      return [x - half, ((1 - top.y) / 2) * size.height, x + half, ((1 - base.y) / 2) * size.height + half * 0.4];
    });
    const order = [...tags].sort((a, b) => b.priority - a.priority);
    for (const t of order) {
      projected.copy(t.position).project(camera);
      const x = ((projected.x + 1) / 2) * size.width, y = ((1 - projected.y) / 2) * size.height;
      if (!t.width) [t.width, t.height] = [t.el.offsetWidth, t.el.offsetHeight];
      const far = t.kind === "county" ? distance > 170 : t.kind === "city" ? distance > 420
        : NEAR_CITY.has(t.key) && distance > 170;
      // Water sources can slide sideways to stay readable; place names just hide.
      let shift = 0, visible = false;
      if (!t.hidden && !far && projected.z < 1) {
        for (shift of t.key ? [0, t.width * 0.42, -t.width * 0.42] : [0]) {
          const box = [x + shift - t.width / 2 - 3, y - t.height - 2, x + shift + t.width / 2 + 3, y + 2];
          visible = box[0] > 0 && box[2] < size.width && box[1] > 0 && box[3] < size.height
            && ![...placed, ...(t.key ? [] : behind)].some((p) => box[0] < p[2] && box[2] > p[0] && box[1] < p[3] && box[3] > p[1]);
          if (visible) { placed.push(box); break; }
        }
      }
      if (visible !== t.shown) { t.el.classList.toggle("is-hidden", !visible); t.el.tabIndex = visible ? 0 : -1; t.shown = visible; }
      t.el.style.transform = `translate(${(x + shift).toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -100%)`;
    }
  }

  // --- Camera ---
  let flight = null, framed = null; // framed: the city height the Lubbock view was set up for
  function fly(target, from, instant) {
    const end = { target: new THREE.Vector3(...target) };
    end.from = new THREE.Vector3(...from).sub(end.target).multiplyScalar(stepBack()).add(end.target);
    if (instant || reducedMotion) {
      controls.target.copy(end.target); camera.position.copy(end.from); flight = null;
    } else flight = { t: 0, start: { target: controls.target.clone(), from: camera.position.clone() }, end };
  }
  controls.addEventListener("start", () => { flight = null; framed = null; });

  // --- Pointer ---
  const ray = new THREE.Raycaster(), pointer = new THREE.Vector2();
  let hovered = null, pressed = null;
  function hit(event) {
    const box = canvas.getBoundingClientRect();
    pointer.set(((event.clientX - box.left) / box.width) * 2 - 1, 1 - ((event.clientY - box.top) / box.height) * 2);
    ray.setFromCamera(pointer, camera);
    return ray.intersectObjects(pickable.filter((m) => m.parent.visible))[0]?.object ?? null;
  }
  const tip = document.createElement("div");
  tip.className = "map-tip";
  tip.hidden = true;
  labels.append(tip);
  function hover(mesh, event) {
    if (hovered?.userData.county) hovered.material.opacity = 0;
    hovered = mesh;
    if (mesh?.userData.county) mesh.material.opacity = 1;
    canvas.style.cursor = mesh?.userData.source ? "pointer" : "grab";
    const name = mesh?.userData.county;
    tip.hidden = !name;
    if (name) {
      const box = canvas.getBoundingClientRect();
      tip.textContent = `${name} County`;
      tip.style.transform = `translate(${event.clientX - box.left + 14}px, ${event.clientY - box.top + 14}px)`;
    }
  }
  canvas.addEventListener("pointermove", (e) => { if (!e.buttons && e.pointerType === "mouse") hover(hit(e), e); });
  canvas.addEventListener("pointerleave", (e) => hover(null, e));
  canvas.addEventListener("pointerdown", (e) => { pressed = [e.clientX, e.clientY]; });
  canvas.addEventListener("pointerup", (e) => {
    if (!pressed || Math.hypot(e.clientX - pressed[0], e.clientY - pressed[1]) > 5) return;
    onPick(hit(e)?.userData.source ?? null);
  });

  // --- Frame loop ---
  let running = false, last = 0, before = () => {};
  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    const seconds = Math.min((now - last) / 1000, 0.1);
    last = now;
    before(seconds);
    if (!reducedMotion) time.value += seconds;
    if (flight) {
      flight.t = Math.min(flight.t + seconds / 1.3, 1);
      const ease = 1 - (1 - flight.t) ** 4;
      controls.target.lerpVectors(flight.start.target, flight.end.target, ease);
      camera.position.lerpVectors(flight.start.from, flight.end.from, ease);
      if (flight.t === 1) flight = null;
    }
    for (const s of steam) {
      const { x, z, base, size: scale, phase } = s.userData, t = (time.value * 0.22 + phase) % 1;
      s.position.set(x + t * scale * 0.5, base + t * scale * 1.9, z);
      s.scale.setScalar(scale * (0.25 + t * 0.8));
      s.material.color.set(colors.steam);
      s.material.opacity = Math.sin(t * Math.PI) * 0.5;
    }
    controls.update();
    renderer.render(scene, camera);
    placeLabels();
  }

  return {
    /** Draw one moment. Values are in acre-feet per year, already worked out for this year. */
    show(now, center, count) {
      for (const [key, item] of Object.entries(columns)) {
        if (key === "city") continue;
        const source = now.sources[key];
        const planned = !source.on;
        item.group.visible = true;
        const top = item.set(source.value, planned ? source.full : Math.max(source.full, source.value));
        sourceTags[key].position.y = top + 0.8;
        write(sourceTags[key], source.name, source.text, source.planned);
        if (ghosts[key]) ghosts[key].visible = source.value <= 1;
      }
      const cityTop = columns.city.set(now.supply, now.supplyStart);
      const y = (v) => v * MILES_PER_ACRE_FOOT;
      demand.position.y = y(now.middle);
      without.position.y = y(now.without);
      without.visible = now.middle - now.without > 1;
      band.position.y = y(now.low);
      band.scale.set(4.3, y(now.high - now.low), 4.3);
      cityHeight = Math.max(now.supply, now.supplyStart, now.high) * MILES_PER_ACRE_FOOT;
      if (framed && Math.max(cityHeight, 27) / Math.max(framed, 27) > 1.15) this.view("city");
      sourceTags.city.position.y = Math.max(cityTop, y(now.high)) + 1;
      write(sourceTags.city, "Lubbock", now.cityText);
      const { sources } = now;
      pipes.aqueduct(sources.crmwa.value + sources.crmwa_expansion.value);
      pipes.meredith(sources.crmwa.value / 2); // the plan doesn't split these two, so draw them equal
      pipes.roberts(sources.crmwa.value / 2);
      pipes.bailey(sources.bailey.value);
      pipes.alan_henry(sources.lake_alan_henry.value);
      for (const key of ["lake7", "crmwa_expansion", "potable_reuse"]) pipes[key](sources[key].value);
      plantPipe(["crmwa", "crmwa_expansion", "lake7", "potable_reuse"].reduce((t, k) => t + sources[k].value, 0));
      lake7.material.opacity = sources.lake7.value > 1 ? 1 : 0.15;
      buildCampus(center, count);
      const grown = now.centerShare;
      campus.scale.set(1, Math.max(grown, 0.02), 1);
      campus.visible = Boolean(center) && grown > 0;
      campusTag.hidden = !campus.visible;
      campusPipe(campus.visible ? Math.max(now.centers, 2) : 0);
      if (center) {
        campusTag.position.y = 1.6 + Math.sqrt(center.mw) * 0.09;
        write(campusTag, count > 1 ? `${count} data centers` : "Data center", now.centerText);
      }
    },
    theme(name) {
      colors = THEMES[name];
      for (const [material, key] of paint) material.color.set(colors[key]);
      hemisphere.intensity = colors.sky;
      sun.intensity = colors.sun;
      band.material.opacity = colors.band;
    },
    view(name, instant = false) {
      resize();
      const { target, from } = VIEWS[name];
      framed = name === "city" ? cityHeight : null;
      const zoom = framed ? Math.max(framed / 27, 1) : 1; // step back when the columns are tall
      fly([target[0], target[1] * zoom, target[2]], from.map((v) => v * zoom), instant);
    },
    focus(key) {
      if (key === "city" || key === "center" || key === "lake7" || key === "potable_reuse") return this.view("city");
      const p = at(positions[key]);
      framed = null;
      fly([p.x, 5, p.z], [p.x - 20, 36, p.z + 52]);
    },
    turn(amount) {
      framed = null;
      compass.copy(camera.position).sub(controls.target).applyAxisAngle(new THREE.Vector3(0, 1, 0), amount);
      fly(controls.target.toArray(), controls.target.clone().add(compass.divideScalar(stepBack())).toArray());
    },
    select(key) {
      for (const [k, t] of Object.entries({ ...sourceTags, center: campusTag })) t.el.classList.toggle("is-selected", k === key);
    },
    onFrame(fn) { before = fn; },
    start() { if (!running) { running = true; resize(); last = performance.now(); requestAnimationFrame(frame); } },
    stop() { running = false; },
  };

  function write(item, name, text, planned = false) {
    const next = `${name}|${text}|${planned}`;
    if (item.text === next) return;
    const widthChanged = !item.text || item.text.length !== next.length;
    item.text = next;
    item.el.replaceChildren(Object.assign(document.createElement("b"), { textContent: name }),
      Object.assign(document.createElement("span"), { textContent: text }));
    item.el.classList.toggle("is-planned", planned);
    if (widthChanged) item.width = 0;
  }
}
