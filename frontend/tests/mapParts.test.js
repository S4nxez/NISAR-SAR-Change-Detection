// The small pieces around the map: status glyphs, the image plate, the map key, and the view kept in the URL hash.
import { test } from "node:test";
import assert from "node:assert/strict";
import { community, installDom } from "./helpers/browser.js";
import { glyph } from "../src/components/glyph.js";
import { plateText, renderPlate } from "../src/components/imagePlate.js";
import { renderMapKey } from "../src/components/mapKey.js";
import { hashFor, readHash } from "../src/hashState.js";

test("each status is drawn as its own shape, coloured by the theme", () => {
  assert.match(glyph("connected"), /class="glyph glyph-connected glyph-circle"/);
  assert.match(glyph("at_risk"), /<polygon/);
  assert.match(glyph("isolated", 14, "glyph-outlined"), /glyph-square glyph-outlined.*width="14"/);
  assert.match(glyph("no_data"), /glyph-ring/);
  // An unknown status draws as no data rather than failing
  assert.match(glyph("flooded"), /glyph-no_data/);
  assert.match(glyph("connected"), /aria-hidden="true"/);
});

const plate = {
  platform: "NISAR",
  band: "L",
  polarizations: ["HH", "HV"],
  track: 161,
  orbitDirection: "ascending",
  acquiredAt: "2026-10-23T10:02:00Z",
  pixelSizeM: 20,
  coverage: 1,
  product: "GCOV",
};

test("the plate reads like a mission's image caption", () => {
  const text = plateText(plate, "radar_hh");
  assert.equal(text.platform, "NISAR");
  assert.deepEqual(text.parts, [
    "L-band HH",
    "Track 161 ↑ ascending",
    "23 Oct 2026 10:02 UTC",
    "20 m grid",
    "100 % of the area",
  ]);
  assert.ok(plateText({ ...plate, product: "GCOV beta" }, null).parts.includes("beta product"));
});

test("with Sentinel-1 on the map the plate says it is the cross-check image", () => {
  const text = plateText(plate, "sentinel1_vv");
  assert.equal(text.platform, "Sentinel-1");
  assert.deepEqual(text.parts, ["C-band VV", "cross-check of the NISAR pass of 23 Oct 2026"]);
});

test("the plate hides when the pass has no image card", () => {
  const container = installDom('<p id="p"></p>').querySelector("#p");

  renderPlate(container, plate, "radar_hh");
  assert.equal(container.hidden, false);
  assert.equal(container.querySelector("b").textContent, "NISAR");

  renderPlate(container, null, "radar_hh");
  assert.equal(container.hidden, true);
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
const keyRows = (container) => [...container.querySelectorAll(".key-row")].map(plain);

test("the map key shows every status's glyph with its count on the pass and its change since the one before", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { hubName: "Tefé", pass, previous, communities, gaugeName: "Tefé-Missões" });

  assert.deepEqual(keyRows(container), [
    "Isolated 1 +1",
    "At risk 1 no change",
    "Connected 1 −2",
    "No data 1 +1",
    "Changed status 2",
    "River level 797 cm −132 cm",
  ]);
  assert.equal(container.querySelectorAll("svg.glyph").length, 4);
  assert.equal(plain(container.querySelector(".key-hub-row")), "Tefé, the hub");
  assert.match(container.querySelector(".key-note").textContent, /Changes since 11 Oct.*River gauge: Tefé-Missões/);
});

test("the statuses of the key add up to the communities watched", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { hubName: "Tefé", pass, previous, communities });

  const values = [...container.querySelector(".key-list").querySelectorAll(".key-value")].map((value) =>
    Number(value.textContent),
  );
  assert.equal(
    values.reduce((sum, value) => sum + value, 0),
    communities.length,
  );
});

test("the first pass has nothing to compare with, and a pass without a level leaves the river out of the key", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, {
    hubName: "Tefé",
    pass: { ...pass, riverLevelCm: null, counts: null },
    previous: null,
    communities,
    gaugeName: "Tefé-Missões",
  });

  assert.deepEqual(keyRows(container), ["Isolated 1", "At risk 1", "Connected 1", "No data 1"]);
  assert.equal(plain(container.querySelector(".key-note")), "First pass on record");
});

test("without a pass it is just the key, and the names in it are safe to show", () => {
  const container = installDom('<div id="k"></div>').querySelector("#k");

  renderMapKey(container, { hubName: "<i>Tefé</i>" });

  assert.deepEqual(keyRows(container), ["Isolated", "At risk", "Connected", "No data"]);
  assert.equal(plain(container.querySelector(".key-hub-row")), "<i>Tefé</i>, the hub");
  assert.equal(container.querySelector(".key-note"), null);

  renderMapKey(container);
  assert.equal(plain(container.querySelector(".key-hub-row")), "Hub");
});

test("the view travels in the hash: day, community and tab", () => {
  assert.deepEqual(readHash("#d=2026-10-23&c=osm123"), { day: "2026-10-23", communityId: "osm123", tab: null });
  assert.deepEqual(readHash("#d=2026-10-23&t=forecast"), { day: "2026-10-23", communityId: null, tab: "forecast" });
  assert.deepEqual(readHash("#d=yesterday&t="), { day: null, communityId: null, tab: null });
  assert.deepEqual(readHash(""), { day: null, communityId: null, tab: null });
  assert.equal(hashFor({ day: "2026-10-23", communityId: "a b" }), "#d=2026-10-23&c=a+b");
  assert.equal(hashFor({ day: "2026-10-23", tab: "forecast" }), "#d=2026-10-23&t=forecast");
  assert.equal(hashFor({ day: null, communityId: null, tab: null }), "");
});
