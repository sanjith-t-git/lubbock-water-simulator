// Settings can arrive from an edited or damaged link, so they must always give a usable scenario.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { outlook } from "../src/model.js";
import { center, DEFAULTS, toScenario, valid } from "../src/store.js";

const data = JSON.parse(readFileSync(new URL("../public/data.json", import.meta.url)));
const check = (changes) => valid(data, { ...DEFAULTS, ...changes });

test("bad values fall back and still produce numbers", () => {
  const s = check({ count: 99, level: "bogus", weather: "zzz", cooling: "toString", preset: "?", growth: 80,
    lake7: true, lake7_year: 1, lake7_yield: -5 });
  assert.equal(s.count, 9);
  assert.equal(s.lake7_year, 2028);
  assert.ok(outlook(data, toScenario(data, s)).middle.every(Number.isFinite));
});

test("the cooling rule swaps evaporative cooling for a sealed loop of the same size", () => {
  const s = check({ rule: true, preset: "campus_evaporative" });
  assert.equal(s.preset, "campus_sealed");
  assert.equal(center(data, s).gallons, 410_400);
});

test("Project Infrared uses the company's own figure", () => {
  const c = center(data, check({ preset: "infrared" }));
  assert.equal(c.level, "stated");
  assert.equal(c.gallons, 1500);
});
