// The forecast of one community in detail, and the notes on how it is made.
import { test } from "node:test";
import assert from "node:assert/strict";
import { assessment, community, installDom } from "./helpers/browser.js";
import { outlookText, radarPoints, renderCommunityForecast, verdictOf } from "../src/components/communityForecast.js";
import { renderNotes } from "../src/components/forecastNotes.js";
import { prioritiesOf } from "../src/priorities.js";
import { REPORT } from "./helpers/earlyWarning.js";

const CONTEXT = { issuedAt: "2026-09-01", radarDay: "2026-08-31", forecastEnd: "2026-12-30" };
const item = (fields) => ({
  tier: null,
  cutOffCm: 900,
  marginCm: 100,
  cutoffDate: null,
  inDays: null,
  untilDate: null,
  untilDays: null,
  untilBeyond: false,
  radarRoute: true,
  ...fields,
});
const text = (fields, context = CONTEXT) => outlookText(item(fields), context);

test("one already cut off: how much the river has to rise, and until when", () => {
  const cut = { tier: "cut", marginCm: -504, cutOffCm: 1340, radarRoute: false };
  assert.equal(
    text({ ...cut, untilDate: "2026-12-14", untilDays: 104 }),
    "The radar of 31 Aug 2026 saw no water route. The river has to rise 504 cm to its cut-off level (1340 cm), which the forecast expects around 14 Dec 2026, in 104 days.",
  );
  assert.match(
    text({ ...cut, untilBeyond: true }),
    /which the forecast doesn't expect before 30 Dec 2026, when it ends\.$/,
  );
  assert.match(text(cut), /and the forecast doesn't say when\.$/);
  assert.match(
    text({ ...cut, marginCm: 20 }),
    /20 cm above its cut-off level \(1340 cm\): it may have its route back\.$/,
  );
  assert.match(text({ ...cut, marginCm: null }), /Its cut-off level is 1340 cm\.$/);
  assert.match(text({ ...cut, cutOffCm: null }), /can't say until when\.$/);
});

test("one still linked: how far it is from being cut off, when, and what the radar last saw", () => {
  assert.equal(
    text({ tier: "week", cutoffDate: "2026-09-07", inDays: 6 }),
    "The river has to fall 100 cm to its cut-off level (900 cm), which the forecast expects around 7 Sep 2026, in 6 days. The radar of 31 Aug 2026 still saw a route.",
  );
  assert.match(text({ cutoffDate: "2026-09-02", inDays: 1 }), /expects any day now\./);
  assert.match(
    text({}),
    /100 cm above its cut-off level \(900 cm\) on 1 Sep, and the forecast doesn't take it there\./,
  );
  assert.match(
    text({ marginCm: -30, untilDate: "2026-09-21", untilDays: 1 }),
    /30 cm below its cut-off level.*may be cut off already.*in 1 day\./,
  );
  assert.match(text({ marginCm: 0 }), /was at its cut-off level/);
  assert.match(text({ radarRoute: false }), /saw no route, still to be confirmed\.$/);
  assert.match(text({ radarRoute: null, radarStatus: "no_data" }), /The radar of 31 Aug 2026 didn't cover it.$/);
  assert.match(text({ cutOffCm: null }), /no river level at which it loses its route\./);
  assert.match(text({ marginCm: null }), /It loses its route below 900 cm\./);
  assert.doesNotMatch(text({ radarRoute: null }), /radar/);
  assert.doesNotMatch(text({}, { ...CONTEXT, radarDay: null }), /radar/);
});

test("its title calls each tier by its name", () => {
  assert.equal(verdictOf({ tier: "cut" }), "Cut off");
  assert.equal(verdictOf({ tier: "week" }), "Cut off expected: within 7 days");
  assert.equal(verdictOf({ tier: "narrowing" }), "Route narrowing");
  assert.equal(verdictOf({ tier: null }), "No cut-off expected");
});

test("the radar passes with a level, in words; a loss to confirm says so", () => {
  const history = {
    assessments: [
      assessment("2026-08-01", "connected", 100),
      assessment("2026-08-31", "at_risk", null, "no_route_unconfirmed"),
      assessment("2026-09-12", "isolated", null, "no_route_confirmed"),
    ],
  };
  const levels = new Map([
    ["2026-08-31", 900.4],
    ["2026-09-12", 860],
  ]);
  assert.deepEqual(
    radarPoints(history, levels).map((point) => [point.date, point.cm, point.status, point.label]),
    [
      ["2026-08-31", 900.4, "at_risk", "31 Aug 2026: No route, to confirm, river at 900 cm"],
      ["2026-09-12", 860, "isolated", "12 Sep 2026: Isolated, river at 860 cm"],
    ],
  );
  assert.deepEqual(radarPoints(null, levels), []);
});

const PLACE = community({
  id: "soon",
  name: "Uarini",
  kind: "hamlet",
  lat: -3.0,
  lng: -64.711,
  latest: { status: "at_risk", reason: "narrow_route", routeWidthM: 40 },
});
function drawn({ id = "soon", history = null, report = REPORT } = {}) {
  const container = installDom('<div id="f"></div>').querySelector("#f");
  const priorities = prioritiesOf(report, {
    communities: [PLACE],
    hub: { name: "Tefé", lat: -3.354, lng: -64.711 },
    radar: { day: "2026-08-31", communities: [PLACE] },
  });
  const picked = [];
  renderCommunityForecast(
    container,
    priorities.all.find((one) => one.id === id) ?? null,
    {
      report,
      priorities,
      history,
      levels: new Map([["2026-08-31", 900]]),
      hubName: "Tefé",
      thresholdM: 60,
      classesM: [40, 60, 100],
    },
    { onMap: (one) => picked.push(one) },
  );
  return { container, picked };
}
const factsOf = (container) =>
  Object.fromEntries(
    [...container.querySelectorAll(".cf-list div")].map((one) => [
      one.querySelector("dt").textContent,
      one.querySelector("dd").textContent,
    ]),
  );

test("it names the community, says what is expected, and gives its levels and chances", () => {
  const { container, picked } = drawn();
  assert.equal(container.querySelector(".cf-name").textContent, "Uarini");
  assert.equal(container.querySelector(".cf-where").textContent, "Hamlet · 39 km N of Tefé");
  assert.equal(container.querySelector(".cf-verdict").textContent, "Cut off expected: 8 to 14 days");
  assert.match(container.querySelector(".cf-outlook").textContent, /has to fall 40 cm to its cut-off level \(860 cm\)/);
  assert.ok(container.querySelector(".cf-chart svg"));
  assert.deepEqual(
    [...container.querySelectorAll(".cf-chance-cut .pr-chance")].map((cell) => cell.textContent),
    ["40 %", "70 %", "90 %"],
  );
  assert.deepEqual(factsOf(container), {
    "Cut off below": "860 cm",
    "Under 60 m wide below": "900 cm",
    "River on 1 Sep": "900 cm40 cm above its cut-off level",
    "Cut off expected": "~ 8 Sepin 7 days",
    "Radar of 31 Aug": "At risk",
  });
  container.querySelector("[data-on-map]").click();
  assert.deepEqual(picked, ["soon"]);
});

test("its history adds what the radar saw: on the chart, the route's narrowest point and when it was last linked", () => {
  const history = {
    assessments: [
      assessment("2026-08-19", "at_risk", 40, "narrow_route"),
      assessment("2026-08-31", "isolated", null, "no_route_confirmed"),
    ],
  };
  const { container } = drawn({ history });
  assert.equal(container.querySelectorAll(".ew-pass").length, 1);
  const facts = factsOf(container);
  assert.equal(facts["Narrowest point of the route"], "no routeon 31 Aug");
  assert.equal(facts["Last linked to Tefé"], "19 Aug 2026");
  const none = drawn({ history: { assessments: [assessment("2026-08-31", "isolated", null, "no_route_confirmed")] } });
  assert.equal(factsOf(none.container)["Last linked to Tefé"], "not on record");
});

test("below its cut-off level it says when the river is over it again", () => {
  const low = { ...REPORT, observed_level: [{ date: "2026-09-01", level_cm: 800 }] };
  const { container } = drawn({ report: low });
  assert.equal(factsOf(container)["Over its cut-off level"], "~ 2 Sepin 1 day");
  const never = { ...low, level_forecast: [{ date: "2026-10-01", p10_cm: 700, p50_cm: 800, p90_cm: 850 }] };
  assert.equal(factsOf(drawn({ report: never }).container)["Over its cut-off level"], "After 1 Octpast the forecast");
});

test("one with no cut-off expected says so, and an empty forecast too", () => {
  const { container } = drawn({ id: "never" });
  assert.equal(container.querySelector(".cf-name").textContent, "never");
  assert.equal(factsOf(container)["Cut off expected"], "No");
  assert.equal(factsOf(container)["Cut off below"], "—");
  assert.match(drawn({ id: "nobody" }).container.textContent, /No community in this forecast/);
});

test("the notes give the method and the limits as published, and hide without either", () => {
  const container = installDom('<div id="part"><div id="notes"></div></div>').querySelector("#notes");
  renderNotes(container, REPORT);
  assert.equal(container.parentElement.hidden, false);
  assert.match(container.textContent, /The river twin\./);
  assert.equal(container.querySelectorAll("li").length, 2);
  renderNotes(container, { method: { limitations: ["<i>x</i>"] } });
  assert.equal(container.querySelector("i"), null);
  renderNotes(container, null);
  assert.equal(container.parentElement.hidden, true);
  assert.doesNotThrow(() => renderNotes(null, REPORT));
});
