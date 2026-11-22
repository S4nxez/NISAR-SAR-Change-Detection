// The river's chart behind the forecast: its geometry and what it draws.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import {
  CHART_HEIGHT,
  forecastScene,
  renderLevelForecastChart,
  thresholdZones,
} from "../src/components/levelForecastChart.js";
import { REPORT } from "./helpers/earlyWarning.js";

const soonCommunity = () => REPORT.communities.find((community) => community.community_id === "soon");

test("the chart scene has the observed line, the forecast band and median, and the selected community's levels", () => {
  const scene = forecastScene(REPORT, REPORT.communities[2], 600);

  assert.ok(scene.observed.startsWith("M"));
  assert.equal(scene.observed.split("L").length, 2);
  assert.equal(scene.median.split("L").length, 2);
  assert.equal(scene.band.split(" ").length, 4);
  assert.deepEqual(
    scene.thresholds.map((t) => [t.kind, t.cm]),
    [
      ["at-risk", 900],
      ["cut-off", 860],
    ],
  );
  // A lower level sits lower on the chart, inside it
  const [atRisk, cutOff] = scene.thresholds;
  assert.ok(cutOff.y > atRisk.y && cutOff.y < CHART_HEIGHT);
  assert.ok(scene.issued > 0 && scene.issued < 600);
});

test("without a selected community the chart has no threshold lines; with no data it draws nothing", () => {
  const document = installDom('<div id="c"></div>');

  renderLevelForecastChart(document.querySelector("#c"), REPORT);
  assert.ok(document.querySelector("#c svg"));
  assert.equal(document.querySelectorAll("#c .ew-threshold").length, 0);

  renderLevelForecastChart(document.querySelector("#c"), REPORT, { community: REPORT.communities[2] });
  assert.equal(document.querySelectorAll("#c .ew-threshold").length, 2);

  assert.equal(renderLevelForecastChart(document.querySelector("#c"), { communities: [] }), null);
  assert.equal(document.querySelector("#c").innerHTML, "");
});

test("close thresholds keep their labels apart: the cut-off one goes under its line", () => {
  const document = installDom('<div id="c"></div>');
  const close = { ...REPORT.communities[2], at_risk_below_cm: 880, isolated_below_cm: 870 };

  renderLevelForecastChart(document.querySelector("#c"), REPORT, { community: close });

  const [atRisk, cutOff] = [...document.querySelectorAll("#c .ew-threshold")].map((group) => ({
    line: Number(group.querySelector("line").getAttribute("y1")),
    label: Number(group.querySelector("text").getAttribute("y")),
  }));
  assert.ok(atRisk.label < atRisk.line);
  assert.ok(cutOff.label > cutOff.line);
});

test("the thresholds bound an at-risk zone between them and a cut-off zone below the lower one", () => {
  const y = (cm) => 1000 - cm; // higher level, smaller y, as on screen
  assert.deepEqual(thresholdZones({ at_risk_below_cm: 900, isolated_below_cm: 860 }, y, 500), {
    atRisk: { top: 100, bottom: 140 },
    cutOff: { top: 140, bottom: 500 },
  });
  assert.deepEqual(thresholdZones({ at_risk_below_cm: null, isolated_below_cm: 860 }, y, 500), {
    atRisk: null,
    cutOff: { top: 140, bottom: 500 },
  });
  assert.equal(
    thresholdZones({ at_risk_below_cm: 860, isolated_below_cm: 860 }, y, 500).atRisk,
    null,
    "no zone when both thresholds are the same level",
  );
  assert.deepEqual(thresholdZones(null, y, 500), { atRisk: null, cutOff: null });
});

test("the chart shades the selected community's zones under everything else, and none without a community", () => {
  const document = installDom('<div id="c"></div>');
  const chart = document.querySelector("#c");

  renderLevelForecastChart(chart, REPORT, { community: soonCommunity() });
  const zones = [...chart.querySelectorAll(".ew-zone")];
  assert.deepEqual(
    zones.map((zone) => zone.getAttribute("class")),
    ["ew-zone ew-zone-at-risk", "ew-zone ew-zone-cut-off"],
  );
  const [atRisk, cutOff] = zones.map((zone) => [Number(zone.getAttribute("y")), Number(zone.getAttribute("height"))]);
  assert.ok(Math.abs(atRisk[0] + atRisk[1] - cutOff[0]) < 0.2, "the at-risk zone ends where the cut-off one starts");
  const markup = chart.innerHTML;
  assert.ok(markup.indexOf("ew-zone") < markup.indexOf("ew-band"), "drawn before the forecast band");
  assert.ok(chart.querySelector(".ew-swatch-at-risk") && chart.querySelector(".ew-swatch-cut-off"));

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
  assert.equal(chart.querySelector("svg").getAttribute("height"), "440", "a narrow one has its legend on two lines");
  Object.defineProperty(chart, "clientWidth", { configurable: true, get: () => 1500 });
  renderLevelForecastChart(chart, REPORT);
  assert.equal(chart.querySelector("svg").getAttribute("height"), "466");
});
