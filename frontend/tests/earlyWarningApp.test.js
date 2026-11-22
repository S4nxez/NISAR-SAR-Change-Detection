// The early warning in the whole page: its own forecast tab, next to the map's, never touching the main view.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  apiFeature,
  apiHistoryEntry,
  apiMeta,
  apiOverview,
  apiPassDetail,
  apiPassItem,
  apiRiverLevel,
  installDom,
  installLeaflet,
  waitFor,
} from "./helpers/browser.js";
import { loadEarlyWarning } from "../src/services/api.js";
import { REPORT } from "./helpers/earlyWarning.js";

const PAGE = `
  <span data-hub-name></span><span data-gauge-name></span><span data-gauge-source></span>
  <div id="clock"></div>
  <button id="theme-toggle" type="button" role="switch" aria-checked="true"></button>
  <div role="tablist">
    <button id="tab-map" role="tab" data-tab="map" aria-controls="panel-map">Map</button>
    <button id="tab-forecast" role="tab" data-tab="forecast" aria-controls="panel-forecast">Forecast</button>
  </div>
  <div id="panel-map" role="tabpanel">
    <div id="headline"></div><div id="map"></div>
    <button id="layers-toggle" aria-controls="layer-controls" aria-expanded="true">Layers</button>
    <div id="layer-controls"></div><div id="map-key"></div>
    <span id="list-count"></span><input id="list-search" /><div id="list-filters"></div><div id="community-list"></div>
    <div id="list-download" hidden><a data-format="csv"></a><a data-format="geojson"></a></div>
  </div>
  <div id="panel-forecast" role="tabpanel" hidden>
    <div id="forecast-tabs" role="tablist">
      <button id="subtab-priorities" role="tab" data-tab="priorities" aria-controls="section-priorities">Priorities</button>
      <button id="subtab-communities" role="tab" data-tab="communities" aria-controls="section-communities">Each</button>
      <button id="subtab-method" role="tab" data-tab="method" aria-controls="section-method">How it works</button>
    </div>
    <section id="section-priorities"><div id="priorities"></div></section>
    <section id="section-method" hidden></section>
    <section id="early-warning"><div id="section-communities" hidden></div>
      <span id="early-warning-tag"></span><p id="early-warning-hindcast" hidden></p>
      <div id="early-warning-content"><p>Loading</p></div>
      <div id="early-warning-figure" hidden>
        <div id="level-forecast-chart"></div><div id="early-warning-community"></div>
      </div>
      <div id="early-warning-limits"></div>
    </section>
  </div>
  <span id="record-updated" hidden></span>`;

const API = "./api/v1/aois/tefe";
const OVERVIEW = apiOverview([
  apiFeature({ id: "soon", name: "Uarini", status: "isolated", width: null }),
  apiFeature({ id: "late", name: "Nogueira", status: "connected", width: 400 }),
]);

let copies = 0;

/** Loads the page with `earlyWarning` as the API's answer (undefined: 404), opening on `hash`. */
async function startApp(earlyWarning, { hash = "" } = {}) {
  const document = installDom(PAGE);
  if (hash) window.location.hash = hash;
  globalThis.location = window.location;
  globalThis.history = window.history;
  const map = installLeaflet();
  globalThis.fetch = async (url) => {
    let body;
    if (url === `${API}/early-warning`) body = earlyWarning;
    else if (url === API) body = OVERVIEW.aoi;
    else if (url === `${API}/summary`) body = OVERVIEW.summary;
    else if (url === `${API}/passes/latest/communities`) body = OVERVIEW.collection;
    else if (url === "./api/v1/meta") body = apiMeta();
    else if (url === `${API}/passes`) body = { items: [apiPassItem("2026-09-09")] };
    else if (url === `${API}/passes/latest`) body = apiPassDetail("2026-09-09");
    else if (url === `${API}/passes/nisar-2026-09-09/communities`) body = OVERVIEW.collection;
    else if (url === `${API}/passes/nisar-2026-09-09`) body = apiPassDetail("2026-09-09");
    else if (url === `${API}/river-level`) body = apiRiverLevel();
    else if (url.startsWith(`${API}/communities/`))
      body = {
        id: "soon",
        name: "Uarini",
        kind: "village",
        monitored: true,
        village_location: [-64.6, -3.3],
        history: [apiHistoryEntry("2026-09-09", "isolated")],
      };
    return { ok: body !== undefined, status: body === undefined ? 404 : 200, json: async () => body };
  };
  await import(`../src/app.js?ew=${++copies}`);
  await waitFor(() => document.querySelector("#community-list").children.length > 0);
  if (!hash.includes("t=forecast")) await waitFor(() => map.invalidated);
  await waitFor(() => !/Loading/.test(document.querySelector("#early-warning-content").textContent));
  return { document, map };
}

const $ = (document, selector) => document.querySelector(selector);

test("the page opens on the map tab, the forecast tab hidden and out of the URL", async () => {
  const { document } = await startApp(REPORT);

  assert.equal($(document, "#panel-map").hidden, false);
  assert.equal($(document, "#panel-forecast").hidden, true);
  assert.equal($(document, "#tab-map").getAttribute("aria-selected"), "true");
  assert.doesNotMatch(window.location.hash, /t=/);
});

test("on 404 the forecast tab says no early warning is published, without a chart", async () => {
  const { document } = await startApp(undefined);

  $(document, "#tab-forecast").click();

  assert.match($(document, "#early-warning-content").textContent, /No early warning has been published/);
  assert.equal($(document, "#early-warning-figure").hidden, true);
  assert.equal($(document, "#level-forecast-chart").innerHTML, "");
});

test("the forecast tab shows the early warning and its chart, and the main view says exactly the same", async () => {
  const without = await startApp(undefined);
  const key = $(without.document, "#map-key").textContent;
  const headline = $(without.document, "#headline").textContent;

  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  $(document, "#subtab-communities").click();

  assert.equal($(document, "#panel-forecast").hidden, false);
  assert.equal($(document, "#panel-map").hidden, true);
  assert.match(window.location.hash, /t=forecast/);
  assert.match($(document, "#early-warning-content").textContent, /Uarini/);
  assert.equal($(document, "#early-warning-figure").hidden, false);
  assert.ok($(document, "#level-forecast-chart svg"), "the chart is drawn without a click on a community");
  assert.equal(document.querySelectorAll("#early-warning-limits li").length, 2);
  assert.equal($(document, "#map-key").textContent, key);
  assert.equal(document.body.dataset.view, "forecast");
  assert.equal($(document, "#headline").textContent, headline);
});

test("the chart waits for its tab: a hidden tab has no width to draw it to", async () => {
  const { document } = await startApp(REPORT);

  assert.match($(document, "#early-warning-content").textContent, /Uarini/, "the list is ready");
  assert.equal($(document, "#level-forecast-chart").innerHTML, "");
});

test("the forecast opens on its priorities, its own views in the URL", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();

  assert.equal($(document, "#section-priorities").hidden, false);
  assert.equal(document.body.dataset.section, "priorities");
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast");
  assert.match($(document, "#priorities").textContent, /attention first/);

  $(document, "#subtab-method").click();
  assert.equal($(document, "#section-method").hidden, false);
  assert.equal($(document, "#section-priorities").hidden, true);
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast&s=method");

  $(document, "#tab-map").click();
  assert.equal(document.body.dataset.section, undefined);
  assert.equal(window.location.hash, "#d=2026-09-09");
});

test("a link opens the forecast on one of its views", async () => {
  const { document } = await startApp(REPORT, { hash: "#t=forecast&s=method" });
  assert.equal($(document, "#section-method").hidden, false);
  assert.equal(document.body.dataset.section, "method");
});

test("the priorities pick a group and a community, and lead to its forecast and to the map", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();

  // It opens on the 7 days, which nobody is expected in: one community is in 14 days, none cut off
  assert.equal($(document, '[data-tier="week"]').getAttribute("aria-pressed"), "true");
  assert.equal(document.querySelectorAll(".pr-row").length, 0);
  $(document, '[data-tier="fortnight"]').click();
  assert.equal($(document, '[data-tier="fortnight"]').getAttribute("aria-pressed"), "true");
  assert.equal(document.querySelectorAll(".pr-row").length, 1);

  $(document, '.pr-row[data-priority="soon"]').click();
  assert.match($(document, ".pr-pick").textContent, /Uarini.*Cut off below 860 cm/s);

  $(document, '[data-detail="soon"]').click();
  assert.equal($(document, "#section-communities").hidden, false);
  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Uarini");

  $(document, "#subtab-priorities").click();
  $(document, '[data-on-map="soon"]').click();
  assert.equal($(document, "#panel-map").hidden, false);
  assert.match(window.location.hash, /c=soon/);
});

test("a forecast without a hindcast is not introduced as one", async () => {
  const past = await startApp(REPORT);
  assert.equal($(past.document, "#early-warning-tag").textContent, "Hindcast · experimental");
  assert.equal($(past.document, "#early-warning-hindcast").hidden, false);
  assert.match($(past.document, ".ew-headline").textContent, /Median warning/);

  const { document } = await startApp({ ...REPORT, hindcast: undefined });
  assert.equal($(document, "#early-warning-tag").textContent, "Experimental");
  assert.equal($(document, "#early-warning-hindcast").hidden, true);
  assert.equal($(document, ".ew-headline"), null);
});

test("without a report the priorities say so", async () => {
  const { document } = await startApp(undefined);
  assert.match($(document, "#priorities").textContent, /No early warning has been published/);
});

test("the radar of the pass before the forecast says who is already cut off", async () => {
  const { document } = await startApp({ ...REPORT, issued_at: "2026-09-12" });
  await waitFor(() => $(document, '[data-tier="cut"]')?.textContent.includes("9 Sep"));

  assert.match($(document, '[data-tier="cut"]').textContent, /Already cut off\s*1/);
  $(document, '[data-tier="cut"]').click();
  assert.match($(document, '.pr-row[data-priority="soon"]').textContent, /Until ~/);
});

test("picking a community in the forecast tab draws its thresholds", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  $(document, "#subtab-communities").click();

  document.querySelector('[data-community="late"]').click();

  assert.equal(document.querySelector('[data-community="late"]').getAttribute("aria-pressed"), "true");
  assert.equal(document.querySelectorAll("#level-forecast-chart .ew-threshold").length, 1);
  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Nogueira");
});

test("a window filter narrows the list, and the chart and card move to its first community", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  $(document, "#subtab-communities").click();
  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Uarini");

  $(document, '[data-window="later"]').click();

  assert.deepEqual(
    [...document.querySelectorAll(".ew-row")].map((row) => row.dataset.community),
    ["late"],
  );
  assert.equal($(document, '[data-window="later"]').getAttribute("aria-pressed"), "true");
  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Nogueira");

  $(document, '[data-window="all"]').click();
  assert.equal(document.querySelectorAll(".ew-row").length, 3);
  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Nogueira", "the pick is kept");
});

test("the card under the chart follows the community picked, named as on the map", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  $(document, "#subtab-communities").click();

  assert.equal($(document, "#early-warning-community .ew-card-name").textContent, "Uarini");
  assert.match($(document, "#early-warning-community").textContent, /Cut off expected around/);
});

test("a link to the forecast tab opens on it; the map is laid out only once its tab shows", async () => {
  const { document, map } = await startApp(REPORT, { hash: "#t=forecast&s=communities" });
  await waitFor(() => $(document, "#level-forecast-chart svg"));

  assert.equal($(document, "#panel-forecast").hidden, false);
  assert.equal(map.mapContainer, null, "no map drawn in a hidden tab");

  $(document, "#tab-map").click();
  await waitFor(() => map.invalidated);

  assert.equal(map.mapContainer, "map");
  assert.equal($(document, "#panel-map").hidden, false);
  assert.doesNotMatch(window.location.hash, /t=/);
});

test("back on the map tab, Leaflet measures the map again", async () => {
  const { document, map } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  map.invalidated = false;

  $(document, "#tab-map").click();

  assert.equal(map.invalidated, true);
});

test("loadEarlyWarning is null on 404, on a failed request and on a document that is not experimental", async () => {
  globalThis.fetch = async () => ({ ok: false, status: 404, json: async () => ({}) });
  assert.equal(await loadEarlyWarning("tefe"), null);
  globalThis.fetch = async () => {
    throw new Error("down");
  };
  assert.equal(await loadEarlyWarning("tefe"), null);
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ ...REPORT, experimental: false }) });
  assert.equal(await loadEarlyWarning("tefe"), null);
  globalThis.fetch = async (url) => ({ ok: url === "./api/v1/aois/tefe/early-warning", json: async () => REPORT });
  assert.equal((await loadEarlyWarning("tefe")).aoi_id, "tefe");
});
