// The river's chart behind the forecast: its geometry and what it draws.
import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { installDom } from "./helpers/browser.js";
import { CHART_HEIGHT, forecastScene, renderLevelForecastChart } from "../src/components/levelForecastChart.js";
import { REPORT } from "./helpers/earlyWarning.js";

const soonCommunity = () => REPORT.communities.find((community) => community.community_id === "soon");

test("the chart scene has the observed line, the forecast band and median, and the community's cut-off level", () => {
  const scene = forecastScene(REPORT, REPORT.communities[2], 600);

  assert.ok(scene.observed.startsWith("M"));
  assert.equal(scene.observed.split("L").length, 2);
  assert.equal(scene.median.split("L").length, 2);
  assert.equal(scene.band.split(" ").length, 4);
  assert.equal(scene.cutOff.cm, 860);
  assert.ok(scene.cutOff.y > 0 && scene.cutOff.y < CHART_HEIGHT);
  const none = forecastScene(REPORT, { ...REPORT.communities[2], isolated_below_cm: null }, 600);
  assert.equal(none.cutOff, null);
  assert.ok(scene.issued > 0 && scene.issued < 600);
});

test("without a selected community the chart has no cut-off line; with no data it draws nothing", () => {
  const document = installDom('<div id="c"></div>');

  renderLevelForecastChart(document.querySelector("#c"), REPORT);
  assert.ok(document.querySelector("#c svg"));
  assert.equal(document.querySelectorAll("#c .ew-threshold").length, 0);

  renderLevelForecastChart(document.querySelector("#c"), REPORT, { community: REPORT.communities[2] });
  assert.equal(document.querySelectorAll("#c .ew-threshold").length, 1);
  assert.match(document.querySelector("#c .ew-threshold").textContent, /Cut off below 860 cm/);
  assert.doesNotMatch(document.querySelector("#c").textContent, /narrow/i);

  assert.equal(renderLevelForecastChart(document.querySelector("#c"), { communities: [] }), null);
  assert.equal(document.querySelector("#c").innerHTML, "");
});

test("the chart shades the levels below the cut-off one under everything else, and none without a community", () => {
  const document = installDom('<div id="c"></div>');
  const chart = document.querySelector("#c");

  renderLevelForecastChart(chart, REPORT, { community: soonCommunity() });
  assert.equal(chart.querySelectorAll(".ew-zone").length, 1);
  const markup = chart.innerHTML;
  assert.ok(markup.indexOf("ew-zone") < markup.indexOf("ew-band"), "drawn before the forecast band");
  assert.ok(chart.querySelector(".ew-swatch-cut-off"));

  assert.ok(chart.querySelector("linearGradient#ew-cut-off-fade"), "the cut-off zone fades from its line");

  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelectorAll(".ew-zone").length, 0);
  assert.equal(chart.querySelector("linearGradient"), null);
});

const RADAR = [
  { date: "2026-08-31", cm: 900, mark: "connected", label: "31 Aug 2026: Connected, river at 900 cm" },
  { date: "2026-09-02", cm: 885, mark: "isolated", label: "<b>2 Sep</b>" },
  { date: "2026-07-01", cm: 1500, mark: "connected", label: "before the chart" },
];

test("the radar passes sit on the river, on their day; those outside the chart's days are left out", () => {
  const scene = forecastScene(REPORT, soonCommunity(), 600, { height: 400, radar: RADAR });
  assert.equal(scene.height, 400);
  assert.deepEqual(
    scene.radar.map((pass) => pass.date),
    ["2026-08-31", "2026-09-02"],
  );
  assert.ok(scene.radar[0].x < scene.radar[1].x);
  assert.ok(scene.radar[0].y < scene.radar[1].y, "a higher level is higher up");
  assert.ok(scene.radar[1].y < scene.base);
});

test("each radar pass is drawn as its status's shape, named, with the shapes in the legend", () => {
  const chart = installDom('<div id="c"></div>').querySelector("#c");
  renderLevelForecastChart(chart, REPORT, { community: soonCommunity(), radar: RADAR });
  const passes = [...chart.querySelectorAll(".ew-pass")];
  assert.equal(passes.length, 2);
  assert.equal(passes[0].querySelector("title").textContent, "31 Aug 2026: Connected, river at 900 cm");
  assert.ok(passes[1].querySelector(".glyph-isolated"));
  assert.equal(passes[1].querySelector("title").textContent, "<b>2 Sep</b>", "escaped");
  assert.match(chart.querySelector(".log-legend").textContent, /Radar: Connected\s*Isolated/);

  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelectorAll(".ew-pass").length, 0);
  assert.doesNotMatch(chart.querySelector(".log-legend").textContent, /Radar/);
});

test("a loss still to confirm is a hollow square, and the legend gives only the marks on the chart", () => {
  const chart = installDom('<div id="c"></div>').querySelector("#c");
  const lost = { date: "2026-09-02", cm: 885, mark: "lost", label: "2 Sep 2026: Lost, to confirm, river at 885 cm" };
  renderLevelForecastChart(chart, REPORT, { community: soonCommunity(), radar: [lost] });
  assert.ok(chart.querySelector(".ew-pass .glyph-lost.glyph-frame .glyph-hole"));
  const legend = chart.querySelector(".log-legend");
  assert.match(legend.textContent, /Radar: Lost, to confirm/);
  assert.equal(legend.querySelectorAll(".glyph").length, 1);
});

test("the chart takes the height it is given, never less than its own", () => {
  const chart = installDom('<div id="c"></div>').querySelector("#c");
  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelector("svg").getAttribute("height"), String(CHART_HEIGHT));

  Object.defineProperty(chart, "clientHeight", { configurable: true, get: () => 500 });
  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelector("svg").getAttribute("height"), "440", "the legend of a small one is on two lines");
  Object.defineProperty(chart, "clientWidth", { configurable: true, get: () => 1300 });
  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelector("svg").getAttribute("height"), "466");
});
