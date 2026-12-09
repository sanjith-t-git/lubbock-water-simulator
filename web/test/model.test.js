// Python is the source of truth. These cases come from scripts/build_web_data.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { billEffects, householdBill, outlook, reservationFee, withoutCenters } from "../src/model.js";

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const data = read("../public/data.json");
const cases = read("./cases.json");

function close(actual, expected, tolerance, name) {
  expected.forEach((e, i) => assert.ok(Math.abs(actual[i] - e) <= tolerance,
    `${name}, ${data.years[i]}: got ${actual[i]}, Python says ${e}`));
}

cases.forEach(({ scenario, expected }, n) => {
  test(`scenario ${n + 1} matches Python`, () => {
    const got = outlook(data, scenario);
    close(got.supply, expected.supply, 0.1, "supply");
    close(got.low, expected.p10, 1, "10th percentile");
    close(got.middle, expected.p50, 1, "middle");
    close(got.high, expected.p90, 1, "90th percentile");
    close(got.chance, expected.chance, 0.005, "chance");
    close(got.peak.middle, expected.peak50, 0.01, "peak day");
    close(got.peak.high, expected.peak90, 0.01, "peak day, high");
    assert.deepEqual(got.gaps, expected.gaps);
    const c = scenario.centers;
    const sold = c.count * c.gallons_per_day * (1 - c.reclaimed_share);
    [0, 0.3, 1].forEach((project_share, i) =>
      assert.ok(Math.abs(billEffects(sold, { project_share }).total - expected.bills[i]) < 1e-6));
    assert.ok(Math.abs(reservationFee(c.gallons_per_day) - expected.fee) < 1e-6);
  });
});

test("no data centers means no change", () => {
  const s = withoutCenters(cases[2].scenario);
  assert.deepEqual(outlook(data, s).middle, outlook(data, cases[0].scenario).middle);
  assert.equal(billEffects(0).total, 0);
});

test("household bill at 7,000 gallons", () => {
  assert.ok(Math.abs(householdBill(7000) - 50.4) < 1e-9);
});
