// The early warning in the whole page: its own forecast tab, next to the map's, never touching the main view.
import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { STORAGE_KEY } from "../src/i18n.js";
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
  <div id="clock"></div>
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
    <div id="early-warning">
      <section id="section-priorities"><div id="priorities"></div></section>
      <section id="section-communities" hidden>
        <button id="back-to-priorities">Priorities</button>
        <input id="community-search" /><ul id="community-options" hidden></ul>
        <div id="community-forecast"><p>Loading</p></div>
      </section>
    </div>
  </div>
  `;

const API = "./api/v1/aois/tefe";
const OVERVIEW = apiOverview([
  apiFeature({ id: "soon", name: "Uarini", status: "isolated", width: null }),
  apiFeature({ id: "late", name: "Nogueira", status: "connected", width: 400 }),
]);

let copies = 0;

/** Loads the page with `earlyWarning` as the API's answer (undefined: 404), opening on `hash`. */
async function startApp(earlyWarning, { hash = "" } = {}) {
  const document = installDom(PAGE);
  // These tests read the page in English: the language a visitor picked before
  window.localStorage.setItem(STORAGE_KEY, "en");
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
  await waitFor(() => document.querySelector("#priorities").children.length > 0);
  return { document, map };
}

const $ = (document, selector) => document.querySelector(selector);

/** The forecast of `id` in detail, as the page reaches it: the forecast tab, its group in the priorities, its row. */
function openDetail(document, id, tier = "fortnight") {
  $(document, "#tab-forecast").click();
  $(document, `[data-tier="${tier}"]`).click();
  $(document, `.pr-row[data-priority="${id}"]`).click();
}

test("the page opens on the map tab, the forecast tab hidden and out of the URL", async () => {
  const { document } = await startApp(REPORT);

  assert.equal($(document, "#panel-map").hidden, false);
  assert.equal($(document, "#panel-forecast").hidden, true);
  assert.equal($(document, "#tab-map").getAttribute("aria-selected"), "true");
  assert.doesNotMatch(window.location.hash, /t=/);
});

test("on 404 both views of the forecast say no early warning is published", async () => {
  const { document } = await startApp(undefined);
  $(document, "#tab-forecast").click();

  assert.match($(document, "#priorities").textContent, /No early warning has been published/);
  const detail = await startApp(undefined, { hash: "#t=forecast&s=communities" });
  assert.match($(detail.document, "#community-forecast").textContent, /No early warning has been published/);
});

test("the forecast tab shows each community's forecast, and the main view says exactly the same", async () => {
  const without = await startApp(undefined);
  const key = $(without.document, "#map-key").textContent;
  const headline = $(without.document, "#headline").textContent;

  const { document } = await startApp(REPORT);
  openDetail(document, "soon");

  assert.equal($(document, "#panel-forecast").hidden, false);
  assert.equal($(document, "#panel-map").hidden, true);
  assert.match(window.location.hash, /t=forecast/);
  assert.equal($(document, ".cf-name").textContent, "Uarini");
  assert.equal($(document, "#community-search").value, "Uarini");
  assert.ok($(document, ".cf-chart svg"));
  assert.equal($(document, "#map-key").textContent, key);
  assert.equal(document.body.dataset.view, "forecast");
  assert.equal($(document, "#headline").textContent, headline);
});

test("the chart waits for its view: a hidden one has no size to draw it to", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();
  assert.equal($(document, ".cf-chart"), null);
});

test("the browser's Back goes from a community's detail to the forecast, and from the forecast to the map", async () => {
  const { document } = await startApp(REPORT);
  openDetail(document, "soon");
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast&s=communities");

  window.history.back();
  await waitFor(() => window.location.hash === "#d=2026-09-09&t=forecast");
  await waitFor(() => $(document, "#section-priorities").hidden === false);
  assert.equal($(document, "#section-communities").hidden, true);
  assert.equal(document.body.dataset.view, "forecast");

  window.history.back();
  await waitFor(() => document.body.dataset.view === "map");
  assert.equal($(document, "#panel-map").hidden, false);
  assert.equal($(document, "#panel-forecast").hidden, true);
  assert.doesNotMatch(window.location.hash, /t=/);

  // Forward returns to the forecast, without adding an entry of its own
  window.history.forward();
  await waitFor(() => document.body.dataset.view === "forecast");
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast");
  window.history.forward();
  await waitFor(() => $(document, "#section-communities").hidden === false);
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast&s=communities");
});

test("a community's forecast opened from the map card goes Back to the forecast's priorities", async () => {
  const { document } = await startApp(REPORT);
  document.querySelectorAll("#community-list button")[1].click();
  await waitFor(() => $(document, "#map [data-forecast]"));
  $(document, "#map [data-forecast]").click();
  await waitFor(() => $(document, "#section-communities").hidden === false);

  window.history.back();
  await waitFor(() => $(document, "#section-priorities").hidden === false);
  assert.equal(document.body.dataset.view, "forecast");
});

test("the forecast opens on its priorities, a community's detail and the way back are in the URL", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();

  assert.equal($(document, "#section-priorities").hidden, false);
  assert.equal($(document, "#section-communities").hidden, true);
  assert.equal(document.body.dataset.section, "priorities");
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast");
  assert.match($(document, "#priorities").textContent, /attention first/);

  openDetail(document, "soon");
  assert.equal($(document, "#section-communities").hidden, false);
  assert.equal($(document, "#section-priorities").hidden, true);
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast&s=communities");

  $(document, "#back-to-priorities").click();
  assert.equal($(document, "#section-priorities").hidden, false);
  assert.equal(window.location.hash, "#d=2026-09-09&t=forecast");
  assert.ok($(document, '.pr-row[data-priority="soon"]').classList.contains("is-selected"), "the one seen last");

  openDetail(document, "soon");
  $(document, "#tab-map").click();
  assert.equal(document.body.dataset.section, undefined);
  assert.equal(window.location.hash, "#d=2026-09-09");
  $(document, "#tab-forecast").click();
  assert.equal($(document, "#section-priorities").hidden, false, "the forecast always opens on its priorities");
});

test("a link opens the forecast on one of its views; one to a view it no longer has opens the first", async () => {
  const { document } = await startApp(REPORT, { hash: "#t=forecast&s=communities" });
  assert.equal($(document, "#section-communities").hidden, false);
  assert.equal(document.body.dataset.section, "communities");

  const old = await startApp(REPORT, { hash: "#t=forecast&s=method" });
  assert.equal(old.document.body.dataset.section, "priorities");
});

test("in the priorities a community, in the list or on their map, opens its detail, which leads to the map", async () => {
  const { document } = await startApp(REPORT);
  $(document, "#tab-forecast").click();

  // It opens on the 7 days, which nobody is expected in: one community is in 14 days, none cut off
  assert.equal($(document, '[data-tier="week"]').getAttribute("aria-pressed"), "true");
  assert.equal(document.querySelectorAll(".pr-row").length, 0);
  $(document, '[data-tier="fortnight"]').click();
  assert.equal($(document, '[data-tier="fortnight"]').getAttribute("aria-pressed"), "true");
  assert.equal(document.querySelectorAll(".pr-row").length, 1);

  $(document, '.pr-row[data-priority="soon"]').click();
  assert.equal($(document, "#section-communities").hidden, false);
  assert.equal($(document, ".cf-name").textContent, "Uarini");

  $(document, "#back-to-priorities").click();
  $(document, '.pr-mark[data-priority="soon"]').dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  assert.equal($(document, "#section-communities").hidden, false);

  $(document, '[data-on-map="soon"]').click();
  assert.equal($(document, "#panel-map").hidden, false);
  assert.match(window.location.hash, /c=soon/);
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

test("the search finds any community, and its forecast and what the radar saw of it show", async () => {
  const { document } = await startApp(REPORT);
  openDetail(document, "soon");

  const input = $(document, "#community-search");
  input.value = "nogu";
  input.dispatchEvent(new window.Event("input"));
  assert.match($(document, "#community-options").textContent, /Nogueira/);
  input.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Enter" }));

  assert.equal($(document, ".cf-name").textContent, "Nogueira");
  assert.equal(document.querySelectorAll(".cf-chart .ew-threshold").length, 1);
  await waitFor(() => /Last linked/.test($(document, ".cf-list").textContent));
  assert.equal(input.value, "Nogueira");
  $(document, "[data-on-map]").click();
  assert.equal($(document, "#panel-map").hidden, false);
  assert.match(window.location.hash, /c=late/);
});

test("the card of a community on the map leads to its forecast in detail", async () => {
  const { document } = await startApp(REPORT);
  document.querySelectorAll("#community-list button")[1].click();
  await waitFor(() => $(document, "#map [data-forecast]"));
  assert.equal($(document, "#map .dossier-name").textContent, "Nogueira");

  $(document, "#map [data-forecast]").click();

  assert.equal($(document, "#panel-forecast").hidden, false);
  assert.equal($(document, "#section-communities").hidden, false);
  assert.equal($(document, ".cf-name").textContent, "Nogueira");
  assert.match(window.location.hash, /t=forecast&s=communities/);
});

test("a link to the forecast tab opens on it; the map is laid out only once its tab shows", async () => {
  const { document, map } = await startApp(REPORT, { hash: "#t=forecast&s=communities" });
  await waitFor(() => $(document, ".cf-chart svg"));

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
