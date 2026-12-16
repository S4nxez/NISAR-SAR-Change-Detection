import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { community, installDom } from "./helpers/browser.js";
import { headlineMeta, headlineSentence, renderHeadline } from "../src/components/headline.js";

const pass = { id: "p", acquiredOn: "2026-10-23", evaluated: true, coverage: 1 };
const isolated = (id) => community({ id, latest: { status: "isolated", routeWidthM: null } });
const atRisk = (id, reason = "narrow_route") => community({ id, latest: { status: "at_risk", reason } });
const connected = (id) => community({ id, latest: { status: "connected", routeWidthM: 100 } });

test("the meta line names the pass", () => {
  assert.equal(headlineMeta(pass), "23 Oct 2026");
  assert.equal(headlineMeta(pass, "2026-10-23"), "23 Oct 2026");
});

test("a day with no pass of its own says which pass it shows, and how far it is", () => {
  assert.equal(headlineMeta(pass, "2026-10-30"), "23 Oct 2026 · latest pass before 30 Oct, 7 days earlier");
  assert.equal(headlineMeta(pass, "2026-10-22"), "23 Oct 2026 · no full pass before 22 Oct: first one 1 day later");
});

test("the sentence agrees with its count, and none is said as a good thing", () => {
  assert.deepEqual(headlineSentence(9, "Tefé"), { count: 9, text: "communities have lost the water route to Tefé." });
  assert.deepEqual(headlineSentence(1, "Tefé"), { count: 1, text: "community has lost the water route to Tefé." });
  assert.equal(headlineSentence(0, "Tefé").text, "communities have lost their water route to Tefé.");
});

test("renders the count apart, in the alert colour when communities are cut off", () => {
  const container = installDom('<div id="h"></div>').querySelector("#h");

  renderHeadline(container, {
    pass,
    communities: [isolated("a"), isolated("b"), atRisk("c"), connected("d")],
    hubName: "Tefé",
    day: "2026-10-23",
  });

  const count = container.querySelector(".headline-count");
  assert.equal(count.textContent, "2");
  assert.ok(count.classList.contains("headline-count-alert"));
  assert.match(
    container.querySelector(".headline-title").textContent,
    /2 communities have lost the water route to Tefé\./,
  );
});

test("it is just the sentence, unless the day asked for has no pass of its own", () => {
  const container = installDom('<div id="h"></div>').querySelector("#h");
  const communities = [isolated("a"), atRisk("b")];

  renderHeadline(container, { pass, communities, hubName: "Tefé", day: "2026-10-23" });
  assert.equal(container.textContent.trim(), "1 community has lost the water route to Tefé.");

  renderHeadline(container, { pass, communities, hubName: "Tefé", day: "2026-10-30" });
  assert.match(container.querySelector(".headline-meta").textContent, /latest pass before 30 Oct/);
});

test("a partial pass and no pass at all are said plainly", () => {
  const container = installDom('<div id="h"></div>').querySelector("#h");

  renderHeadline(container, { pass: { ...pass, evaluated: false, coverage: 0.64 }, communities: [], hubName: "Tefé" });
  assert.match(container.textContent, /This pass covers only part of the area\..*\(64 % covered\)/s);

  renderHeadline(container, { pass: null, communities: [], hubName: "Tefé" });
  assert.match(container.textContent, /No NISAR pass over the area yet\./);
});

test("names from the data are escaped", () => {
  const container = installDom('<div id="h"></div>').querySelector("#h");

  renderHeadline(container, { pass, communities: [connected("a")], hubName: "<i>x</i>" });

  assert.equal(container.querySelector("i"), null);
});
