import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import {
  communityOutlook,
  evidenceText,
  cutoffIn,
  cutoffWindow,
  daysBetween,
  headline,
  isolationChance,
  levelOn,
  marginText,
  rangeText,
  renderCommunityCard,
  renderEarlyWarningPanel,
  renderLimits,
  sortedCommunities,
  windowCounts,
} from "../src/components/earlyWarningPanel.js";
import {
  CHART_HEIGHT,
  forecastScene,
  renderLevelForecastChart,
  thresholdZones,
} from "../src/components/levelForecastChart.js";
import { REPORT } from "./helpers/earlyWarning.js";

test("the headline says how early the warnings came, how many and how many were wrong", () => {
  assert.equal(
    headline(REPORT.hindcast),
    "Median warning: 24 days before the radar saw the cut-off; 4 of 6 communities warned; 1 false alarm.",
  );
  assert.equal(
    headline({ summary: { observed: 2, warned: 0, median_lead_days: null, false_alarms: 3 } }),
    "No community was warned before the radar saw its cut-off; 0 of 2 communities warned; 3 false alarms.",
  );
  assert.equal(
    headline({ summary: { observed: 0, false_alarms: 0 } }),
    "No community was seen cut off by the radar in the hindcast; 0 false alarms.",
  );
});

test("monitored communities are listed by expected cut-off, those never cut off last", () => {
  assert.deepEqual(
    sortedCommunities(REPORT).map((c) => c.community_id),
    ["soon", "late", "never"],
  );
});

test("the chance of being cut off is shown as a percentage, a dash when unknown", () => {
  const soon = REPORT.communities[2];
  assert.equal(isolationChance(soon, 7), "40 %");
  assert.equal(isolationChance(soon, 30), "90 %");
  assert.equal(isolationChance(REPORT.communities[1], 7), "—");
});

test("the panel lists the communities with their names and reports a pick", () => {
  const document = installDom('<div id="panel"></div><div id="limits"></div>');
  const picked = [];

  renderEarlyWarningPanel(document.querySelector("#panel"), REPORT, {
    names: { soon: "Uarini" },
    selectedId: "soon",
    onSelect: (id) => picked.push(id),
  });
  renderLimits(document.querySelector("#limits"), REPORT);

  const rows = [...document.querySelectorAll(".ew-row")];
  assert.equal(rows.length, 3);
  assert.match(rows[0].textContent, /Uarini/);
  assert.match(rows[0].textContent, /7 d 40 %/);
  assert.equal(rows[0].getAttribute("aria-pressed"), "true");
  assert.match(document.querySelector(".ew-headline").textContent, /Median warning: 24 days/);
  rows[1].click();
  assert.deepEqual(picked, ["late"]);
  assert.match(document.querySelector("#limits").textContent, /The river twin\./);
  assert.equal(document.querySelectorAll("#limits li").length, 2);
});

test("the panel never names a forecast with the statuses of the main view: a probability is not an observation", () => {
  const document = installDom('<div id="panel"></div>');
  renderEarlyWarningPanel(document.querySelector("#panel"), REPORT);
  assert.doesNotMatch(document.querySelector("#panel").innerHTML, /isolated|at_risk|at-risk|connected/);
});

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

const soonCommunity = () => REPORT.communities.find((community) => community.community_id === "soon");

test("levelOn is the reading of that day, else the last one before it, else null", () => {
  assert.deepEqual(levelOn(REPORT, "2026-09-02"), { date: "2026-09-02", level_cm: 885 });
  assert.deepEqual(levelOn(REPORT, "2026-09-01"), { date: "2026-08-31", level_cm: 900 });
  assert.equal(levelOn(REPORT, "2026-08-01"), null);
  assert.equal(levelOn(REPORT, null), null);
  assert.equal(levelOn({}, "2026-09-01"), null);
});

test("a community's outlook: its cut-off, thresholds, the level on the forecast day and the margin to the cut-off", () => {
  const outlook = communityOutlook(REPORT, soonCommunity());

  assert.equal(outlook.cutoffDate, "2026-09-08");
  assert.equal(outlook.atRiskCm, 900);
  assert.equal(outlook.cutOffCm, 860);
  assert.equal(outlook.levelCm, 900);
  assert.equal(outlook.levelDate, "2026-08-31");
  assert.equal(outlook.marginCm, 40);
  assert.deepEqual(outlook.chances, [
    { horizon: 7, atRisk: null, isolated: 0.4 },
    { horizon: 14, atRisk: null, isolated: 0.7 },
    { horizon: 30, atRisk: null, isolated: 0.9 },
  ]);
});

test("without a threshold or a reading the outlook has no margin", () => {
  const never = REPORT.communities.find((community) => community.community_id === "never");
  assert.equal(communityOutlook(REPORT, never).marginCm, null);
  assert.equal(communityOutlook({ ...REPORT, observed_level: [] }, soonCommunity()).marginCm, null);
});

test("rangeText gives a threshold's likely range, open below when it may never be reached", () => {
  assert.equal(rangeText([820, 880]), "likely 820–880 cm");
  assert.equal(rangeText([null, 880]), "likely up to 880 cm");
  assert.equal(rangeText([860.2, 859.8]), "likely 860 cm");
  assert.equal(rangeText([null, null]), null);
  assert.equal(rangeText(null), null);
});

test("evidenceText says what the thresholds rest on", () => {
  assert.equal(
    evidenceText({ nisar: 3, sentinel1: 12 }),
    "From the river twin and 3 NISAR passes and 12 Sentinel-1 scenes",
  );
  assert.equal(evidenceText({ nisar: 1, sentinel1: 0 }), "From the river twin and 1 NISAR pass");
  assert.equal(evidenceText({ nisar: 0, sentinel1: 1 }), "From the river twin and 1 Sentinel-1 scene");
  assert.equal(evidenceText({ nisar: 0, sentinel1: 0 }), "From the river twin alone: no radar observation of it yet");
  assert.equal(evidenceText(null), null);
});

test("marginText says how far above or below the cut-off the river was", () => {
  assert.equal(marginText(40), "40 cm above the cut-off");
  assert.equal(marginText(-15), "15 cm below the cut-off");
  assert.equal(marginText(0), "at the cut-off");
  assert.equal(marginText(null), null);
});

test("the community card names it, dates its cut-off, gives its levels and draws its chances", () => {
  const container = installDom('<div id="card"></div>').querySelector("#card");

  renderCommunityCard(container, REPORT, soonCommunity(), { name: "Uarini" });

  assert.equal(container.querySelector(".ew-card-name").textContent, "Uarini");
  assert.match(container.querySelector(".ew-card-cutoff").textContent, /Cut off expected around 8 Sep 2026/);
  assert.match(container.querySelector(".ew-card-levels").textContent, /At risk below\s*900 cm\s*likely 870–930 cm/);
  assert.match(container.querySelector(".ew-card-levels").textContent, /Cut off below\s*860 cm\s*likely up to 880 cm/);
  assert.equal(
    container.querySelector(".ew-card-evidence").textContent,
    "From the river twin and 3 NISAR passes and 12 Sentinel-1 scenes",
  );
  assert.match(container.querySelector(".ew-card-levels").textContent, /900 cm\s*40 cm above the cut-off/);
  const bars = [...container.querySelectorAll(".ew-chance-bar")];
  assert.equal(bars.length, 3);
  assert.equal(bars[0].getAttribute("aria-label"), "Within 7 days: 40 % cut off, — at risk");
  assert.equal(bars[2].querySelector(".ew-chance-cut").style.width, "90%");
  assert.equal(bars[2].querySelector(".ew-chance-risk").style.width, "0%");
  assert.deepEqual(
    [...container.querySelectorAll(".ew-chance-value")].map((value) => value.textContent),
    ["40 %", "70 %", "90 %"],
  );
});

test("the card falls back to the id, says when no cut-off is expected, and asks for a pick without a community", () => {
  const container = installDom('<div id="card"></div>').querySelector("#card");
  const never = REPORT.communities.find((community) => community.community_id === "never");

  renderCommunityCard(container, REPORT, never);
  assert.equal(container.querySelector(".ew-card-name").textContent, "never");
  assert.match(container.textContent, /No cut-off expected/);
  assert.doesNotMatch(container.textContent, /above the cut-off/);

  renderCommunityCard(container, REPORT, null);
  assert.match(container.textContent, /Pick a community/);
});

test("the notes give how it works as a paragraph and the limits numbered, and hide without either", () => {
  const container = installDom('<div id="notes" hidden></div>').querySelector("#notes");

  renderLimits(container, REPORT);
  assert.equal(container.hidden, false);
  assert.equal(container.querySelector(".ew-notes-text").textContent, "The river twin.");
  assert.deepEqual(
    [...container.querySelectorAll(".ew-limit-index")].map((index) => index.textContent),
    ["01", "02"],
  );
  assert.match(container.querySelector(".ew-limit").textContent, /Width is not depth\./);

  renderLimits(container, { method: {} });
  assert.equal(container.hidden, true);
});

const withCutoff = (date) => ({ community_id: "x", class: "monitored", expected_cutoff_date: date });

test("daysBetween counts whole days between two dates, null without either", () => {
  assert.equal(daysBetween("2026-09-01", "2026-09-08"), 7);
  assert.equal(daysBetween("2026-09-01", "2026-08-30"), -2);
  assert.equal(daysBetween(null, "2026-09-08"), null);
  assert.equal(daysBetween("2026-09-01", null), null);
});

test("a cut-off falls in the window of its days from the forecast, edges included", () => {
  const report = { issued_at: "2026-09-01" };
  assert.equal(cutoffWindow(report, withCutoff("2026-09-01")), "week");
  assert.equal(cutoffWindow(report, withCutoff("2026-09-08")), "week");
  assert.equal(cutoffWindow(report, withCutoff("2026-09-09")), "fortnight");
  assert.equal(cutoffWindow(report, withCutoff("2026-09-15")), "fortnight");
  assert.equal(cutoffWindow(report, withCutoff("2026-10-01")), "month");
  assert.equal(cutoffWindow(report, withCutoff("2026-10-02")), "later");
  assert.equal(cutoffWindow(report, withCutoff(null)), "none");
  assert.equal(cutoffWindow({}, withCutoff("2026-09-08")), "later", "no forecast day: not placed in a close window");
});

test("cutoffIn says how soon, in days", () => {
  assert.equal(cutoffIn(1), "in 1 day");
  assert.equal(cutoffIn(7), "in 7 days");
  assert.equal(cutoffIn(0), "on the forecast day");
  assert.equal(cutoffIn(-3), "on the forecast day");
  assert.equal(cutoffIn(null), null);
});

test("windowCounts counts the monitored communities of each window", () => {
  assert.deepEqual(windowCounts(REPORT), { all: 3, week: 1, fortnight: 0, month: 0, later: 1, none: 1 });
  assert.deepEqual(windowCounts({}), { all: 0, week: 0, fortnight: 0, month: 0, later: 0, none: 0 });
});

test("each row shows when, in its window's colour, and fills in the chances of 50 % or more", () => {
  const container = installDom('<div id="panel"></div>').querySelector("#panel");
  renderEarlyWarningPanel(container, REPORT, { names: { soon: "Uarini" } });

  const [soon, late, never] = [...container.querySelectorAll(".ew-row")];
  assert.ok(soon.classList.contains("ew-when-week"));
  assert.ok(late.classList.contains("ew-when-later"));
  assert.ok(never.classList.contains("ew-when-none"));
  assert.equal(soon.querySelector(".ew-when").textContent, "Cut off in 7 days");
  assert.equal(never.querySelector(".ew-when").textContent, "Cut-off not expected");
  assert.match(soon.querySelector(".ew-date").textContent, /8 Sep 2026/);
  assert.deepEqual(
    [...soon.querySelectorAll(".ew-chip")].map((chip) => chip.classList.contains("is-likely")),
    [false, true, true],
  );
});

test("the spread and the filters give each window its share and count; empty windows get no filter", () => {
  const container = installDom('<div id="panel"></div>').querySelector("#panel");
  renderEarlyWarningPanel(container, REPORT);

  assert.deepEqual(
    [...container.querySelectorAll(".ew-seg")].map((segment) => [segment.className, segment.style.flexGrow]),
    [
      ["ew-seg ew-when-week", "1"],
      ["ew-seg ew-when-later", "1"],
      ["ew-seg ew-when-none", "1"],
    ],
  );
  const filter = (id) => container.querySelector(`[data-window="${id}"]`);
  assert.equal(filter("all").getAttribute("aria-pressed"), "true");
  assert.match(filter("all").textContent, /All\s*3/);
  assert.match(filter("week").textContent, /≤ 7 d\s*1/);
  assert.equal(filter("week").title, "Cut off expected within 7 days");
  assert.equal(filter("fortnight"), null, "no community in 8 to 14 days: no filter for it");
  assert.equal(filter("month"), null);
  assert.deepEqual(
    [...container.querySelectorAll(".ew-filter")].map((button) => button.dataset.window),
    ["all", "week", "later", "none"],
  );
});

test("a window filter lists only its communities and reports the pick", () => {
  const container = installDom('<div id="panel"></div>').querySelector("#panel");
  const picked = [];

  const shown = renderEarlyWarningPanel(container, REPORT, {
    windowId: "later",
    onWindow: (id) => picked.push(id),
  });

  assert.deepEqual(
    shown.map((community) => community.community_id),
    ["late"],
  );
  assert.equal(container.querySelectorAll(".ew-row").length, 1);
  assert.equal(container.querySelector('[data-window="later"]').getAttribute("aria-pressed"), "true");
  container.querySelector('[data-window="week"]').click();
  assert.deepEqual(picked, ["week"]);
});

test("a window with no community says so; a report without monitored ones has no filters", () => {
  const container = installDom('<div id="panel"></div>').querySelector("#panel");

  renderEarlyWarningPanel(container, REPORT, { windowId: "month" });
  assert.match(container.querySelector(".ew-empty").textContent, /No community in this window/);

  renderEarlyWarningPanel(container, { ...REPORT, communities: [] });
  assert.match(container.querySelector(".ew-empty").textContent, /No monitored community/);
  assert.equal(container.querySelector(".ew-filters"), null);
});

test("the card takes the colour of its community's window and says how soon", () => {
  const container = installDom('<div id="card"></div>').querySelector("#card");

  renderCommunityCard(container, REPORT, soonCommunity(), { name: "Uarini" });

  assert.ok(container.querySelector(".ew-card").classList.contains("ew-when-week"));
  assert.equal(container.querySelector(".ew-card-cutoff .ew-when").textContent, "in 7 days");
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
