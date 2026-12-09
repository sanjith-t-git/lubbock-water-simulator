// The headline must tell the truth for every preset, including when a new project closes a gap.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { facts, headline, results } from "../src/story.js";
import { DEFAULTS, valid } from "../src/store.js";

const data = JSON.parse(readFileSync(new URL("../public/data.json", import.meta.url)));
const run = (changes) => results(data, valid(data, { ...DEFAULTS, ...changes }));

test("a gap that Lake 7 closes is reported as temporary", () => {
  const [main, second] = headline(run({ preset: "large_evaporative", lake7: true }));
  assert.match(main, /from 2032 to 2033 and from 2046 on/);
  assert.match(second, /from 2048 on/);
});

test("the site opens with no data centers", () => {
  assert.deepEqual(headline(run({})),
    ["Water demand could pass supply around 2036", "Without any new data centers."]);
});

test("every preset gives a complete answer under both sets of rules", () => {
  for (const rule of [false, true]) {
    for (const { key } of data.presets) {
      const r = run({ rule, preset: key });
      assert.doesNotMatch([...headline(r), facts(data, r)].join(" "), /NaN|undefined|null/);
    }
  }
});
