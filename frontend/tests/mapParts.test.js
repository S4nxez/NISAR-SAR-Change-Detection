// The small pieces around the map: status glyphs, the map key, and the view kept in the URL hash.
import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { community, installDom } from "./helpers/browser.js";
import { glyph } from "../src/components/glyph.js";
import { renderMapKey } from "../src/components/mapKey.js";
import { hashFor, isNewPage, readHash, writeHash } from "../src/hashState.js";

test("each status is drawn as its own shape, coloured by the theme", () => {
  assert.match(glyph("connected"), /class="glyph glyph-connected glyph-circle"/);
  assert.match(glyph("at_risk"), /<polygon/);
  assert.match(glyph("isolated", 14, "glyph-outlined"), /glyph-square glyph-outlined.*width="14"/);
  assert.match(glyph("no_data"), /glyph-ring/);
  assert.match(glyph("lost"), /glyph-lost glyph-frame.*glyph-hole/);
  // An unknown status draws as no data rather than failing
  assert.match(glyph("flooded"), /glyph-no_data/);
  assert.match(glyph("connected"), /aria-hidden="true"/);
});

const communities = [
  community({ id: "a", latest: { status: "isolated", routeWidthM: null } }),
  community({ id: "b", latest: { status: "at_risk", routeWidthM: 40 } }),
  community({ id: "c", latest: { status: "connected", routeWidthM: 100 } }),
  community({ id: "d", latest: null }),
];
const pass = { id: "p2", acquiredOn: "2026-10-23", riverLevelCm: 797, counts: { changed: 2 } };
const previous = {
  id: "p1",
  acquiredOn: "2026-10-11",
  riverLevelCm: 929,
  counts: { isolated: 0, atRisk: 1, connected: 3, noData: 0 },
};
const plain = (element) => element.textContent.replace(/\s+/g, " ").trim();
const keyRows = (container) => [...container.querySelectorAll(".key-item")].map(plain);

test("the map key shows every status's glyph with its count on the pass and its change since the one before", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { pass, previous, communities, gaugeName: "Tefé-Missões" });

  assert.deepEqual(keyRows(container), [
    "Isolated 1 +1",
    "At risk 1 no change",
    "Connected 1 −2",
    "No data 1 +1",
    "Changed status 2",
    "River level at Tefé-Missões 797 cm −132 cm",
  ]);
  assert.equal(container.querySelectorAll("svg.glyph").length, 4);
  assert.doesNotMatch(container.textContent, /hub/i);
  assert.equal(container.querySelector(".key-change").title, "Since the pass of 11 Oct");
  // Nothing to compare: no tooltip
  assert.equal(container.querySelectorAll(".key-change")[4].title, "");
  assert.doesNotMatch(container.textContent, /On this pass/);
});

test("the routes lost on this pass only count as at risk, and the key says how many they are", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");
  const lost = community({ id: "e", latest: { status: "at_risk", reason: "no_route_unconfirmed", routeWidthM: null } });

  renderMapKey(container, { pass, previous, communities: [...communities, lost] });

  const atRisk = container.querySelectorAll(".key-item")[1];
  assert.equal(atRisk.querySelector(".key-value").textContent, "2");
  assert.equal(atRisk.querySelector(".key-lost").textContent, "1 lost, to confirm");
  assert.ok(atRisk.querySelector(".key-lost .glyph-lost"));
  assert.equal(container.querySelectorAll(".key-lost").length, 1);
});

test("the statuses of the key add up to the communities watched", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { pass, previous, communities });

  // The four statuses; after them come other figures
  const values = [...container.querySelectorAll(".key-value")].slice(0, 4).map((value) => Number(value.textContent));
  assert.equal(
    values.reduce((sum, value) => sum + value, 0),
    communities.length,
  );
});

test("the first pass has nothing to compare with, and a pass without a level leaves the river out of the key", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, {
    pass: { ...pass, riverLevelCm: null, counts: null },
    previous: null,
    communities,
    gaugeName: "Tefé-Missões",
  });

  assert.deepEqual(keyRows(container), ["Isolated 1", "At risk 1", "Connected 1", "No data 1"]);
  assert.ok([...container.querySelectorAll(".key-change")].every((change) => !change.textContent && !change.title));
});

test("the gauge's name is safe to show", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { pass, previous, communities, gaugeName: "<i>Tefé</i>" });

  assert.equal(container.querySelector("i"), null);
  assert.match(container.textContent, /at <i>Tefé<\/i>/);
});

test("without a pass it is just the key", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container);

  assert.deepEqual(keyRows(container), ["Isolated", "At risk", "Connected", "No data"]);
});

test("the view travels in the hash: day, community, tab and the forecast's view", () => {
  const nothing = { day: null, communityId: null, tab: null, section: null };
  assert.deepEqual(readHash("#d=2026-10-23&c=osm123"), { ...nothing, day: "2026-10-23", communityId: "osm123" });
  assert.deepEqual(readHash("#d=2026-10-23&t=forecast&s=method"), {
    ...nothing,
    day: "2026-10-23",
    tab: "forecast",
    section: "method",
  });
  assert.deepEqual(readHash("#d=yesterday&t=&s="), nothing);
  assert.deepEqual(readHash(""), nothing);
  assert.equal(hashFor({ day: "2026-10-23", communityId: "a b" }), "#d=2026-10-23&c=a+b");
  assert.equal(hashFor({ day: "2026-10-23", tab: "forecast" }), "#d=2026-10-23&t=forecast");
  assert.equal(hashFor({ tab: "forecast", section: "method" }), "#t=forecast&s=method");
  assert.equal(hashFor(nothing), "");
});

test("a new tab or forecast view is a new page, a day or a community is not", () => {
  assert.equal(isNewPage("#d=2026-10-23", { day: "2026-10-23", tab: "forecast" }), true);
  assert.equal(isNewPage("#t=forecast", { tab: "forecast", section: "communities" }), true);
  assert.equal(isNewPage("#t=forecast&s=communities", { tab: "forecast" }), true);
  assert.equal(isNewPage("#t=forecast", {}), true);
  assert.equal(isNewPage("", { day: "2026-10-23", communityId: "a" }), false);
  assert.equal(isNewPage("#d=2026-10-22&t=forecast", { day: "2026-10-23", tab: "forecast" }), false);
});

test("writing the hash adds a history entry only for a new page", () => {
  const calls = [];
  const fakeLocation = { hash: "#d=2026-10-23", pathname: "/terra-pulse/", search: "" };
  const record = (kind) => (_state, _title, url) => {
    calls.push([kind, url]);
    fakeLocation.hash = url.startsWith("#") ? url : "";
  };
  const saved = { location: globalThis.location, history: globalThis.history };
  globalThis.location = fakeLocation;
  globalThis.history = { pushState: record("push"), replaceState: record("replace") };
  try {
    writeHash({ day: "2026-10-23" });
    writeHash({ day: "2026-10-23", tab: "forecast" });
    writeHash({ day: "2026-10-23", tab: "forecast", section: "communities" });
    writeHash({ day: "2026-10-24", tab: "forecast", section: "communities", communityId: "a" });
    writeHash({});
  } finally {
    Object.assign(globalThis, saved);
  }
  assert.deepEqual(calls, [
    ["push", "#d=2026-10-23&t=forecast"],
    ["push", "#d=2026-10-23&t=forecast&s=communities"],
    ["replace", "#d=2026-10-24&c=a&t=forecast&s=communities"],
    ["push", "/terra-pulse/"],
  ]);
});
