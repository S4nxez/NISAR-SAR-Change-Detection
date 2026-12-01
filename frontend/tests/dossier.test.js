// The dossier: what the card of the selected community says (dossier.js).
import { test } from "node:test";
import assert from "node:assert/strict";
import { assessment, community, installDom } from "./helpers/browser.js";
import { barHeight, renderDossier } from "../src/components/dossier.js";

const CLASSES = [40, 60, 100, 200, 400];

test("the dossier gives the status, the route and when it was last linked to the hub", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");
  const isolated = community({
    id: "x",
    name: "Canaman",
    kind: "hamlet",
    latest: { acquiredOn: "2026-10-30", passId: "p3", status: "isolated", routeWidthM: null },
  });
  const history = {
    id: "x",
    monitored: true,
    assessments: [
      assessment("2026-10-11", "connected", 100),
      assessment("2026-10-23", "at_risk", 0),
      assessment("2026-10-30", "isolated", null, "no_route_confirmed"),
    ],
  };

  renderDossier(container, {
    community: isolated,
    history,
    passId: "nisar-2026-10-30",
    hubName: "Tefé",
    classesM: CLASSES,
  });

  assert.equal(container.querySelector(".dossier-name").textContent, "Canaman");
  assert.match(container.querySelector(".dossier-status").textContent, /Isolated on 30 Oct 2026/);
  const facts = Object.fromEntries(
    [...container.querySelectorAll(".dossier-facts div")].map((fact) => [
      fact.querySelector("dt").textContent,
      fact.querySelector("dd").textContent,
    ]),
  );
  assert.deepEqual(facts, {
    "Narrowest point of the route": "no route",
    "Last linked to Tefé": "23 Oct 2026",
    "Measured from": "the place itself",
    Type: "Hamlet",
  });
  const bars = [...container.querySelectorAll(".history-bar")];
  assert.equal(bars.length, 3);
  assert.ok(bars[2].classList.contains("is-current"));
  // Upright bars: only their height changes
  assert.deepEqual(
    bars.map((bar) => bar.getAttribute("style")),
    ["--h:66%", "--h:16%", "--h:10%"],
  );
  assert.match(container.querySelector(".history-dates").textContent, /11 Oct 2026.*30 Oct 2026/);
});

test("a pass that lost the route doesn't count as linked, even while the loss waits to be confirmed", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");
  const lastLinked = () =>
    [...container.querySelectorAll(".dossier-facts div")].find((fact) => /Last linked/.test(fact.textContent))
      .lastElementChild.textContent;
  const assessments = [
    assessment("2026-10-11", "at_risk", 0, "narrow_route"),
    assessment("2026-10-23", "at_risk", null, "no_route_unconfirmed"),
    assessment("2026-10-30", "isolated", null, "no_route_confirmed"),
  ];
  const on = (day, status, reason) =>
    renderDossier(container, {
      community: community({ latest: { acquiredOn: day, status, reason, routeWidthM: null } }),
      history: { monitored: true, assessments },
      hubName: "Tefé",
      classesM: CLASSES,
    });

  on("2026-10-30", "isolated", "no_route_confirmed");
  assert.equal(lastLinked(), "11 Oct 2026");
  on("2026-10-23", "at_risk", "no_route_unconfirmed");
  assert.equal(lastLinked(), "11 Oct 2026");
  assert.equal(container.querySelector(".dossier-status").textContent, "No route on 23 Oct 2026, to confirm");
  assert.deepEqual(
    [...container.querySelectorAll(".history-bar")].map((bar) => bar.classList[1]),
    ["history-at_risk", "history-lost", "history-isolated"],
  );
  on("2026-10-11", "at_risk", "narrow_route");
  assert.equal(lastLinked(), "on this pass");
});

test("a route lost on one pass only is flagged as waiting for the next", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");
  const lost = community({ latest: { status: "at_risk", reason: "no_route_unconfirmed", routeWidthM: null } });

  renderDossier(container, { community: lost, history: null, hubName: "Tefé", classesM: CLASSES });

  assert.match(container.textContent, /It counts as isolated if the next pass agrees\./);
  assert.ok(container.querySelector(".dossier-status .glyph-lost"));
  assert.match(container.textContent, /Narrowest point of the route\s*no route/);
});

test("a community the forecast covers has the way to its forecast; one it doesn't, none", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");
  const place = community({ id: "uarini", latest: { status: "connected", routeWidthM: 100 } });
  const draw = (forecast) =>
    renderDossier(container, { community: place, history: null, hubName: "Tefé", classesM: CLASSES, forecast });

  draw(true);
  const button = container.querySelector("[data-forecast]");
  assert.equal(button.dataset.forecast, "uarini");
  assert.equal(button.textContent, "See its forecast");

  draw(false);
  assert.equal(container.querySelector("[data-forecast]"), null);
});

test("a place left out of the monitor explains why instead", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");

  renderDossier(container, {
    community: community({ name: "Inland" }),
    history: { monitored: false, exclusionReason: "inland" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /Nothing ties it to the river/);

  renderDossier(container, {
    community: community(),
    history: { monitored: false, exclusionReason: "terra_firme" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /no path to the hub or to a monitored community/);

  renderDossier(container, {
    community: community(),
    history: { monitored: false, exclusionReason: "road_served" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /links it to Tefé: it is supplied by road/);

  renderDossier(container, {
    community: community(),
    history: { monitored: false, exclusionReason: "unseen_channel" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /the maps show a stream or river close by/);

  renderDossier(container, {
    community: community(),
    history: { monitored: false, exclusionReason: "never_navigable" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /too narrow/);

  renderDossier(container, {
    community: community(),
    history: { monitored: false, exclusionReason: "unresolvable" },
    hubName: "Tefé",
  });
  assert.match(container.textContent, /too narrow/);
});

test("history bars grow with the width class, and stay low without a route", () => {
  assert.equal(barHeight({ routeWidthM: 0 }, CLASSES), 16);
  assert.equal(barHeight({ routeWidthM: 400 }, CLASSES), 100);
  assert.equal(barHeight({ routeWidthM: null }, CLASSES), 10);
});

test("a community that reaches the river by land names the communities it depends on", () => {
  const container = installDom('<div id="d"></div>').querySelector("#d");
  const dependent = community({ latest: { status: "isolated", reason: "via_land_cut", routeWidthM: null } });

  renderDossier(container, {
    community: dependent,
    history: { monitored: true, dependsOn: ["geo-a", "geo-b"], assessments: [] },
    hubName: "Tefé",
    classesM: CLASSES,
    nameOf: (id) => ({ "geo-a": "Bacuri", "geo-b": "Nogueira" })[id],
  });

  assert.match(container.textContent, /reaches the river by land through Bacuri, Nogueira/);
  assert.match(container.textContent, /Reaches the river through\s*Bacuri, Nogueira/);
  assert.match(container.textContent, /Measured from\s*the routes of those communities/);
  assert.doesNotMatch(container.textContent, /Narrowest point of the route/);
});
