// Where to look first: the early warning read as priorities (priorities.js), their view and their map.
import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { community, installDom } from "./helpers/browser.js";
import { chanceText, placeFrom, prioritiesOf, sectorsOf, tierOf, untilOf } from "../src/priorities.js";
import { contextOf, headlineOf, layoutOf, renderPriorities } from "../src/components/prioritiesPanel.js";
import { frameOf, priorityMap, projection, spread } from "../src/components/priorityMap.js";

const chances = (cut, risk = cut) =>
  [7, 14, 30].map((days, index) => ({ horizon_days: days, p_isolated: cut[index], p_at_risk: risk[index] }));
const warned = (id, cut, risk, date = null, level = 1000) => ({
  community_id: id,
  class: "monitored",
  isolated_below_cm: level,
  at_risk_below_cm: level + 50,
  warnings: chances(cut, risk),
  expected_cutoff_date: date,
});
const REPORT = {
  issued_at: "2026-09-01",
  observed_level: [
    { date: "2026-08-31", level_cm: 1340 },
    { date: "2026-09-01", level_cm: 1326.5 },
    { date: "2026-09-02", level_cm: 1300 },
  ],
  level_forecast: [
    { date: "2026-09-08", p50_cm: 1221 },
    { date: "2026-09-15", p50_cm: 1119 },
    { date: "2026-10-01", p50_cm: 970 },
  ],
  communities: [
    warned("month", [0, 0.4, 0.7], [0, 0.5, 0.9], "2026-09-22", 1040),
    warned("week", [0.6, 1, 1], [1, 1, 1], "2026-09-08", 1230),
    warned("now", [1, 1, 1], [1, 1, 1], "2026-09-02", 1350),
    warned("gone", [1, 1, 1], [1, 1, 1], "2026-09-02", 1490),
    warned("narrow", [0, 0, 0.3], [0.6, 1, 1], null, 890),
    warned("maybe", [0, 0, 0.25], [0, 0, 0.4], null, 870),
    warned("safe", [0, 0, 0], [0, 0, 0.1], null, 500),
    { community_id: "hill", class: "inland", warnings: [], expected_cutoff_date: null },
  ],
};
const HUB = { name: "Tefé", lat: -3.354, lng: -64.711 };
const place = (id, lat, lng, status = "connected") =>
  community({ id, name: id.toUpperCase(), lat, lng, latest: { status } });
const PLACES = [
  place("month", -3.0, -64.711),
  place("week", -3.5, -64.85),
  place("now", -3.52, -64.87),
  place("gone", -3.45, -64.8, "isolated"),
  place("narrow", -3.1, -64.5),
];
const RADAR = { day: "2026-08-31", communities: PLACES };
const BOUNDS = [
  [-3.9, -65.2],
  [-2.9, -64.3],
];
const priorities = (options = {}) =>
  prioritiesOf(REPORT, { communities: PLACES, hub: HUB, radar: RADAR, today: "2026-09-02", ...options });
const ids = (items) => items.map((item) => item.id);

test("a community goes to the first tier it meets; what the radar saw comes before any chance", () => {
  const report = Object.fromEntries(REPORT.communities.map((item) => [item.community_id, item]));
  assert.equal(tierOf(report.week), "week");
  assert.equal(tierOf(report.month), "month");
  assert.equal(tierOf(report.narrow), null, "a narrow route is a route");
  assert.equal(tierOf(report.maybe), null);
  assert.equal(tierOf(report.safe, "isolated"), "cut");
  assert.equal(tierOf(warned("x", [0, 0.5, 1])), "fortnight");
  assert.equal(tierOf({ community_id: "x" }), null);
});

test("each tier is sorted and numbered on its own, the likeliest to be cut off first", () => {
  const result = priorities();

  assert.deepEqual(ids(result.tiers.cut), ["gone"]);
  assert.deepEqual(ids(result.tiers.week), ["now", "week"]);
  assert.deepEqual(
    result.tiers.week.map((item) => item.rank),
    [1, 2],
  );
  assert.deepEqual(ids(result.tiers.month), ["month"]);
  assert.equal(result.possible, 2, "narrow and maybe: 20 to 50 % within 30 days");
});

test("all of them: those of the tiers first, in order, then the rest by name", () => {
  const result = priorities();
  assert.deepEqual(ids(result.all), ["gone", "now", "week", "month", "maybe", "narrow", "safe"]);
  assert.equal(result.all.at(-1).tier, null);
});

test("at the same chance the other horizons decide, then the highest cut-off level, then the name", () => {
  const report = {
    ...REPORT,
    communities: [
      warned("low", [0.9, 0.9, 0.9], undefined, null, 900),
      warned("high", [0.9, 0.9, 0.9], undefined, null, 1100),
      warned("twin", [0.9, 0.9, 0.9], undefined, null, 900),
      warned("later", [0.9, 1, 1], undefined, null, 800),
      warned("top", [0.95, 0.5, 0.5], undefined, null, 700),
    ],
  };
  assert.deepEqual(ids(prioritiesOf(report).tiers.week), ["top", "later", "high", "low", "twin"]);
});

const RISING = {
  ...REPORT,
  level_forecast: [
    { date: "2026-12-30", p50_cm: 1400 },
    { date: "2026-09-08", p50_cm: 900 },
    { date: "2026-10-01", p50_cm: 1000 },
    { date: "2026-11-01", p50_cm: 1200 },
  ],
};

test("until when: the first day the river is forecast above the cut-off level", () => {
  assert.deepEqual(untilOf(RISING, 950), { untilDate: "2026-10-01", untilDays: 30, untilBeyond: false });
  assert.equal(untilOf(RISING, 1000).untilDate, "2026-11-01", "at the level it is still cut off");
  assert.deepEqual(untilOf(RISING, 1500), { untilDate: null, untilDays: null, untilBeyond: true });
  assert.deepEqual(untilOf(RISING, null), { untilDate: null, untilDays: null, untilBeyond: false });
  assert.equal(untilOf({ issued_at: "2026-09-01" }, 900).untilBeyond, false);
});

test("the ones already cut off: the longest to stay so first, the unknown last", () => {
  const cut = [
    ["soon", 950],
    ["unknown", null],
    ["never", 1500],
    ["late", 1100],
    ["ever", 1600],
  ];
  const result = prioritiesOf(
    { ...RISING, communities: cut.map(([id, level]) => ({ ...warned(id, [1, 1, 1]), isolated_below_cm: level })) },
    { radar: { day: "2026-08-31", communities: cut.map(([id]) => place(id, -3, -64.7, "isolated")) } },
  );
  assert.deepEqual(ids(result.tiers.cut), ["ever", "never", "late", "soon", "unknown"]);
  assert.equal(result.forecastEnd, "2026-12-30");
});

test("each one says when, how far the river is from its cut-off, and what the radar saw", () => {
  const { tiers } = priorities();
  const [gone] = tiers.cut;
  const [now, week] = tiers.week;

  assert.equal(gone.radarStatus, "isolated");
  assert.equal(now.inDays, 1);
  assert.equal(now.marginCm, -23, "the level of the day, not a later one");
  assert.equal(week.marginCm, 97);
  assert.equal(week.name, "WEEK");
  assert.equal(week.place.wind, "SW");
});

test("a narrow route is marked as at risk, and it is still a route", () => {
  const narrow = community({ id: "week", latest: { status: "at_risk", reason: "narrow_route", routeWidthM: 40 } });
  const item = priorities({ radar: { day: "2026-08-31", communities: [narrow] } }).all.find(({ id }) => id === "week");
  assert.equal(item.radarMark, "at_risk");
  assert.equal(item.radarRoute, true);
});

test("a pass that didn't cover a community doesn't say it lost its route", () => {
  const radar = { day: "2026-08-31", communities: [place("week", -3.5, -64.85, "no_data"), place("now", -3.5, -64.8)] };
  const [now, week] = priorities({ radar }).tiers.week.filter((item) => item.id !== "gone");
  assert.equal(week.radarRoute, null);
  assert.equal(now.radarRoute, true);
  assert.match(contextOf(priorities({ radar })), /a route to 1 of the 1 expected/);
});

test("the horizons carry their day and the river expected on it", () => {
  assert.deepEqual(priorities().horizons, [
    { days: 7, date: "2026-09-08", levelCm: 1221 },
    { days: 14, date: "2026-09-15", levelCm: 1119 },
    { days: 30, date: "2026-10-01", levelCm: 970 },
  ]);
});

test("without the radar or the places nothing is already cut off, and ids stand for names", () => {
  const result = prioritiesOf(REPORT);
  assert.deepEqual(ids(result.tiers.cut), []);
  assert.deepEqual(ids(result.tiers.week), ["gone", "now", "week"]);
  assert.equal(result.tiers.week[0].name, "gone");
  assert.equal(result.tiers.week[0].place, null);
  assert.equal(result.stale, false);
});

test("an old forecast is stale", () => {
  assert.equal(priorities({ today: "2026-09-11" }).stale, false);
  assert.equal(priorities({ today: "2026-09-12" }).stale, true);
  assert.equal(priorities({ today: "2026-11-22" }).age, 82);
});

test("distance and direction from the hub, in a straight line", () => {
  const north = placeFrom(HUB, { lat: -3.0, lng: -64.711 });
  assert.equal(north.wind, "N");
  assert.ok(Math.abs(north.km - 39.4) < 0.2);
  assert.equal(placeFrom(HUB, { lat: -3.354, lng: -64.9 }).wind, "W");
  assert.equal(placeFrom(HUB, { lat: -3.6, lng: -64.46 }).wind, "SE");
  assert.equal(placeFrom(null, HUB), null);
  assert.equal(placeFrom(HUB, null), null);
});

test("the sectors count where the priorities are, the most first", () => {
  const at = (wind, km) => ({ place: { wind, km } });
  const sectors = sectorsOf([at("N", 40), at("SW", 20), at("SW", 12.5), { place: null }]);
  assert.deepEqual(sectors, [
    { wind: "SW", count: 2, nearKm: 12.5, farKm: 20 },
    { wind: "N", count: 1, nearKm: 40, farKm: 40 },
  ]);
  assert.deepEqual(sectorsOf([{ place: null }]), []);
  assert.equal(priorities().sectors.week[0].count, 2);
});

test("with a rising river the worst chance is the nearest one, and it still counts", () => {
  const rising = { ...REPORT, communities: [warned("x", [0.4, 0.1, 0], [0.4, 0.1, 0])] };
  assert.equal(prioritiesOf(rising).possible, 1);
});

test("the context tells where the river heads and what the radar saw of those expected", () => {
  assert.equal(
    contextOf(priorities()),
    "The river was at 1327 cm on 1 Sep, falling to ~970 cm by 1 Oct. On 31 Aug the radar still saw a route to 3 of the 3 expected to lose it.",
  );
  const lost = PLACES.map((item) =>
    item.id === "now" ? { ...item, latest: { status: "at_risk", reason: "no_route_unconfirmed" } } : item,
  );
  const withLost = priorities({ radar: { day: "2026-08-31", communities: lost } });
  assert.match(contextOf(withLost), /a route to 2 of the 3/);
  const markOn = (id) => withLost.all.find((item) => item.id === id).radarMark;
  assert.equal(markOn("now"), "lost");
  assert.equal(markOn("gone"), "isolated");

  const to = (cm) => contextOf(prioritiesOf({ ...REPORT, level_forecast: [{ date: "2026-10-01", p50_cm: cm }] }));
  assert.equal(to(1500), "The river was at 1327 cm on 1 Sep, rising to ~1500 cm by 1 Oct.");
  assert.match(to(1330), /holding at ~1330 cm/);
  assert.equal(contextOf(prioritiesOf({ ...REPORT, observed_level: [] })), "");
});

test("a chance is never told as certain", () => {
  assert.equal(chanceText(1), "> 95 %");
  assert.equal(chanceText(0), "< 5 %");
  assert.equal(chanceText(0.574), "57 %");
  assert.equal(chanceText(null), "—");
});

test("the sentence counts who needs attention first, and the line under it says by when", () => {
  const sentence = headlineOf(priorities(), "Tefé");
  assert.equal(sentence.count, 3);
  assert.equal(sentence.text, "communities need attention first.");
  assert.equal(
    sentence.sub,
    "1 already cut off · 2 expected to lose the water route to Tefé by 8 Sep · 1 more by 1 Oct.",
  );

  const quiet = headlineOf(prioritiesOf({ ...REPORT, communities: [] }), "Tefé");
  assert.equal(quiet.count, 0);
  assert.match(quiet.sub, /No community is expected/);
  const one = headlineOf(prioritiesOf({ ...REPORT, communities: [REPORT.communities[1]] }), "Tefé");
  assert.equal(one.text, "community needs attention first.");
});

/** The view drawn in a page, with what its handlers were called with. */
function drawn({ view = {}, options = {}, size = null } = {}) {
  const document = installDom('<div id="p"></div>');
  const container = document.querySelector("#p");
  // jsdom lays nothing out: the room of the rows is the test's to give
  for (const [index, side] of ["clientWidth", "clientHeight"].entries()) {
    Object.defineProperty(window.HTMLElement.prototype, side, { configurable: true, get: () => size?.[index] ?? 0 });
  }
  const calls = [];
  const note = (name) => (value) => calls.push([name, value]);
  const draw = (nextView) =>
    renderPriorities(
      container,
      priorities(options),
      { view: nextView, map: { bounds: BOUNDS, hub: HUB, places: PLACES }, hubName: "Tefé" },
      {
        onTier: note("tier"),
        onPage: note("page"),
        onSelect: note("select"),
      },
    );
  draw(view);
  return { document, container, calls, draw };
}
const rows = (container) => [...container.querySelectorAll(".pr-row")].map((row) => row.dataset.priority);

test("a card per tier, empty ones out of reach, and the group within 7 days first", () => {
  const { container, calls } = drawn();

  const cards = [...container.querySelectorAll(".pr-card")];
  assert.deepEqual(
    cards.map((card) => card.querySelector(".pr-card-count").textContent),
    ["1", "2", "0", "1"],
  );
  assert.equal(cards[2].disabled, true);
  assert.equal(cards[1].getAttribute("aria-pressed"), "true");
  assert.match(cards[0].textContent, /No water route on the radar, 31 Aug/);
  assert.match(cards[1].textContent, /By 8 Sep · river ~1221 cm/);
  assert.doesNotMatch(container.textContent, /narrow route/i);
  assert.deepEqual(rows(container), ["now", "week"]);
  assert.match(container.querySelector(".pr-list-title").textContent, /Within 7 days most likely to be cut off first/);
  assert.match(container.textContent, /2 more have a 20–50 % chance/);
  assert.match(container.querySelector(".pr-sectors").textContent, /From Tefé: 2 to the SW/);

  cards[0].click();
  container.querySelector('.pr-row[data-priority="week"]').click();
  assert.deepEqual(calls, [
    ["tier", "cut"],
    ["select", "week"],
  ]);
});

test("only the group on screen is listed and numbered on the map; the rest are faint dots", () => {
  const { container } = drawn({ view: { tier: "month" } });
  assert.deepEqual(rows(container), ["month"]);
  assert.equal(container.querySelectorAll(".pr-mark").length, 1);
  assert.equal(container.querySelectorAll(".pr-dot").length, 4);
});

test("a group that emptied stays on screen and says so", () => {
  const { container } = drawn({ view: { tier: "fortnight" } });
  assert.match(container.querySelector(".pr-grid").textContent, /No community in this group/);
  assert.equal(container.querySelector('[data-tier="fortnight"]').disabled, false);
});

test("a row says who, where, when, how likely and what the radar saw", () => {
  const { container } = drawn();
  const text = container.querySelector('.pr-row[data-priority="week"]').textContent.replace(/\s+/g, " ").trim();
  assert.match(text, /^2 WEEK Town · 22 km SW In 7 days ~ 8 Sep 60 % ?> 95 % ?> 95 % ?Connected$/);
  assert.match(container.querySelector('.pr-row[data-priority="now"]').textContent, /Any day/);
});

test("one already cut off says until when", () => {
  const { container } = drawn({ view: { tier: "cut" } });
  // Cut off below 1490 cm, and the river is forecast to fall: past the end of the forecast
  assert.match(container.querySelector(".pr-when").textContent, /After 1 Oct/);

  const back = { ...RISING, communities: [REPORT.communities[3]] };
  renderPriorities(
    container,
    prioritiesOf({ ...back, level_forecast: [{ date: "2026-10-11", p50_cm: 1500 }] }, { radar: RADAR }),
    { view: { tier: "cut" }, hubName: "Tefé" },
    {},
  );
  assert.match(container.querySelector(".pr-when").textContent, /Until ~ 11 Oct 40 days/);

  const unknown = { ...REPORT.communities[3], isolated_below_cm: null };
  renderPriorities(
    container,
    prioritiesOf({ ...REPORT, communities: [unknown] }, { radar: RADAR }),
    { view: { tier: "cut" }, hubName: "Tefé" },
    {},
  );
  assert.match(container.querySelector(".pr-when").textContent, /Unknown/);
});

test("a group is laid out to fit: one column while it reads well, then more, then pages", () => {
  assert.deepEqual(layoutOf(9, 1000, 420), { columns: 1, rows: 9, perPage: 14, rowHeight: 46, density: 1 });
  assert.deepEqual(layoutOf(28, 1000, 420), { columns: 2, rows: 14, perPage: 28, rowHeight: 30, density: 2 });
  assert.equal(layoutOf(40, 1000, 420).columns, 3);
  assert.equal(layoutOf(40, 1000, 420).density, 3);
  assert.equal(layoutOf(50, 1000, 420).columns, 4);
  const crowd = layoutOf(130, 1000, 420);
  assert.deepEqual([crowd.columns, crowd.rows, crowd.perPage], [4, 14, 56]);
  assert.equal(layoutOf(40, 500, 420).columns, 2, "a narrow box has room for two at most");
  assert.equal(layoutOf(2, 1000, 420).rowHeight, 54);
  assert.deepEqual(layoutOf(40, 0, 0), { columns: 1, rows: 40, perPage: Infinity, rowHeight: 44, density: 1 });
  assert.equal(layoutOf(0, 1000, 420).rows, 1);
});

test("on a page that scrolls, a narrow box stacks every row on lines of its own, a wide one keeps a line each", () => {
  assert.deepEqual(layoutOf(40, 360, 0), { columns: 1, rows: 40, perPage: Infinity, rowHeight: 44, density: 4 });
  assert.equal(layoutOf(40, 639, 0).density, 4);
  assert.equal(layoutOf(40, 640, 0).density, 1);
  assert.equal(layoutOf(40, 360, 420).density, 3, "a box with a height still fits it");
});

test("stacked on a phone, a row still says all a full row does: what and where, when, its three chances and the radar", () => {
  const { container } = drawn({ size: [360, 0] });
  const grid = container.querySelector(".pr-grid");
  assert.ok(grid.classList.contains("pr-density-4"));
  assert.equal(container.querySelectorAll(".pr-column").length, 1);
  assert.deepEqual(rows(container), ["now", "week"]);

  const row = container.querySelector('.pr-row[data-priority="week"]');
  assert.equal(row.querySelectorAll(".pr-chance").length, 3);
  assert.match(row.querySelector(".pr-name small").textContent, /^Town · \d+ km SW$/);
  assert.match(row.querySelector(".pr-when").textContent, /^In 7 days ~ 8 Sep$/);
  assert.match(row.querySelector(".pr-radar").textContent, /^Connected$/);
  assert.equal(row.querySelector(".pr-radar .visually-hidden"), null, "the radar's word is shown, not only read out");

  // The heading names only the chances' horizons: the rows say the rest in words
  const head = container.querySelector(".pr-head-row");
  assert.equal(head.querySelectorAll(".pr-chances span").length, 3);
  assert.match(head.textContent, /Community/);
  assert.doesNotMatch(head.textContent, /When|Radar/);
});

test("stacked, the group already cut off says until when and how long, under the same heading", () => {
  const { container } = drawn({ size: [360, 0], view: { tier: "cut" } });
  assert.ok(container.querySelector(".pr-grid").classList.contains("pr-density-4"));
  assert.equal(container.querySelectorAll(".pr-head-row .pr-chances span").length, 3);
  const row = container.querySelector('.pr-row[data-priority="gone"]');
  assert.equal(row.querySelectorAll(".pr-chance").length, 3, "as a full row");
  assert.ok(row.querySelector(".pr-when small"), "how long, beside until when");
});

test("on a narrow page the map's marks are drawn again at a size a finger can pick", () => {
  const radiusIn = (container) => Number(container.querySelector(".pr-mark circle").getAttribute("r"));
  const narrow = drawn({ size: [360, 0] });
  assert.equal(radiusIn(narrow.container), 27, "a page without matchMedia keeps the map as drawn");

  const document = installDom('<div id="p"></div>');
  Object.defineProperty(window.HTMLElement.prototype, "clientWidth", { configurable: true, get: () => 360 });
  window.matchMedia = (query) => ({ matches: query === "(max-width: 900px)" });
  const container = document.querySelector("#p");
  renderPriorities(
    container,
    priorities(),
    { view: {}, map: { bounds: BOUNDS, hub: HUB, places: PLACES }, hubName: "Tefé" },
    { onTier() {}, onPage() {}, onSelect() {} },
  );
  assert.ok(radiusIn(container) > 27);
  assert.equal(container.querySelectorAll(".pr-mark").length, 2, "the same marks");

  window.matchMedia = () => ({ matches: false });
  renderPriorities(
    container,
    priorities(),
    { view: {}, map: { bounds: BOUNDS, hub: HUB, places: PLACES }, hubName: "Tefé" },
    { onTier() {}, onPage() {}, onSelect() {} },
  );
  assert.equal(radiusIn(container), 27, "a wide page keeps them");
});

test("a crowd is shown in columns and by pages, with no scroll", () => {
  const crowd = Array.from({ length: 70 }, (_, index) => warned(`c${index}`, [0.9, 0.9, 0.9], undefined, "2026-09-02"));
  const document = installDom('<div id="p"></div>');
  for (const [side, value] of [
    ["clientWidth", 1000],
    ["clientHeight", 444],
  ])
    Object.defineProperty(window.HTMLElement.prototype, side, { configurable: true, get: () => value });
  const container = document.querySelector("#p");
  const pages = [];
  const draw = (page) =>
    renderPriorities(
      container,
      prioritiesOf({ ...REPORT, communities: crowd }),
      { view: { page }, hubName: "Tefé" },
      { onPage: (number) => pages.push(number) },
    );

  draw(0);
  assert.equal(container.querySelectorAll(".pr-column").length, 4);
  assert.equal(rows(container).length, 56);
  assert.ok(container.querySelector(".pr-grid").classList.contains("pr-density-3"));
  assert.equal(container.querySelector(".pr-row .pr-chances").children.length, 1, "only the group's own horizon");
  assert.match(container.querySelector(".pr-pager").textContent, /1–56 of 70/);
  const [previous, next] = container.querySelectorAll("[data-page]");
  assert.equal(previous.disabled, true);
  next.click();
  assert.deepEqual(pages, [1]);

  draw(1);
  assert.equal(rows(container).length, 14);
  assert.match(container.querySelector(".pr-pager").textContent, /57–70 of 70/);
  draw(9);
  assert.match(container.querySelector(".pr-pager").textContent, /57–70 of 70/, "never past the last page");
});

test("a community picked in the list or on the map is reported, and the one seen last is marked", () => {
  const { container, calls } = drawn({ view: { selectedId: "now" } });
  assert.ok(container.querySelector('.pr-row[data-priority="now"]').classList.contains("is-selected"));
  assert.ok(container.querySelector('.pr-mark[data-priority="now"]').classList.contains("is-selected"));
  assert.equal(container.querySelector("[data-detail], [data-on-map]"), null, "no card of its own: its detail opens");

  container.querySelector('.pr-row[data-priority="week"]').click();
  container
    .querySelector('.pr-mark[data-priority="now"]')
    .dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  assert.deepEqual(calls, [
    ["select", "week"],
    ["select", "now"],
  ]);
});

test("the map's marks answer the keyboard", () => {
  const { container, calls } = drawn();
  const mark = container.querySelector('.pr-mark[data-priority="week"]');
  for (const key of ["Enter", " ", "a"])
    mark.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true }));
  assert.deepEqual(calls, [
    ["select", "week"],
    ["select", "week"],
  ]);
});

test("redrawing keeps the focus where it was", () => {
  const { document, container, draw } = drawn();
  container.querySelector('.pr-row[data-priority="week"]').focus();
  draw({ selectedId: "week" });
  assert.equal(document.activeElement, container.querySelector('.pr-row[data-priority="week"]'));
});

test("a stale forecast is flagged, a fresh one isn't", () => {
  assert.equal(drawn().container.querySelector(".pr-stale"), null);
  const { container } = drawn({ options: { today: "2026-11-22" } });
  assert.match(container.querySelector(".pr-stale").textContent, /not today's situation.*1 Sep 2026, 82 days ago/s);
});

test("names from the data are escaped", () => {
  const { container } = drawn({ options: { communities: [community({ id: "week", name: "<i>x</i>" })] } });
  assert.equal(container.querySelector("i"), null);
});

test("the map places the corners of its bounds, to scale", () => {
  const { width, at, unitsPerKm } = projection(BOUNDS);
  assert.deepEqual(at({ lat: -2.9, lng: -65.2 }), { x: 0, y: 0 });
  assert.deepEqual(at({ lat: -3.9, lng: -64.3 }), { x: width, y: 1000 });
  assert.ok(Math.abs(width - 905) < 5);
  assert.ok(Math.abs(unitsPerKm - 9.04) < 0.02);
});

test("the map frames the places with some room, within the area", () => {
  const [[south, west], [north, east]] = frameOf(BOUNDS, [HUB, { lat: -3.89, lng: -64.711 }, { lat: null }]);
  assert.equal(south, -3.9, "never past the area");
  assert.ok(north > -3.354 && north < -3.2);
  // Tall places: wider than high all the same, where the area allows it
  assert.ok((east - west) / (north - south) > 0.9);
  assert.ok(west >= -65.2 && east <= -64.3);
  assert.deepEqual(frameOf(BOUNDS, [null]), BOUNDS);
});

test("marks that would cover each other are spread apart; the ones alone stay", () => {
  const moved = spread(
    [
      { x: 100, y: 100 },
      { x: 100, y: 100 },
      { x: 110, y: 100 },
      { x: 500, y: 500 },
    ],
    50,
  );
  for (let i = 0; i < moved.length; i += 1) {
    for (let j = i + 1; j < moved.length; j += 1) {
      assert.ok(Math.hypot(moved[i].x - moved[j].x, moved[i].y - moved[j].y) > 49, `${i} and ${j}`);
    }
  }
  assert.deepEqual(moved[3], { x: 500, y: 500 });
});

test("the map draws the water, the rest of the communities, the ties of the spread marks and the scale", () => {
  const items = Object.values(priorities().tiers).flat();
  const svg = priorityMap({
    bounds: BOUNDS,
    hub: HUB,
    items: [...items, { ...items[0], id: "twin", rank: 5 }],
    others: [{ lat: -3.2, lng: -64.6 }, { lat: null }],
    water: { url: "./w.png?a=1&b=2", bounds: BOUNDS },
  });
  assert.equal(svg.match(/class="pr-dot"/g).length, 1);
  assert.equal(svg.match(/class="pr-mark /g).length, 5);
  assert.ok(svg.match(/class="pr-tie"/g).length >= 2);
  assert.match(svg, /href="\.\/w\.png\?a=1&amp;b=2"/);
  assert.match(svg, /20 km/);
  assert.equal(priorityMap({ bounds: null, items }), "");

  const many = (count) =>
    priorityMap({
      bounds: BOUNDS,
      hub: HUB,
      items: Array.from({ length: count }, (_, index) => ({ ...items[0], id: String(index) })),
    });
  assert.match(many(30), /<circle r="27"/);
  assert.match(many(31), /<circle r="21"/);
  assert.match(many(61), /<circle r="17"/);
});

test("shown narrow, the map's marks, its town and its scale grow to stay readable; shown wide, they don't", () => {
  const items = Object.values(priorities().tiers).flat();
  const drawnAt = (shownWidth) => priorityMap({ bounds: BOUNDS, hub: HUB, items, shownWidth });
  const radius = (svg) => Number(svg.match(/<circle r="(\d+)"/)[1]);
  const { width } = projection(frameOf(BOUNDS, [...items, HUB]));

  const phone = drawnAt(340);
  // At least 13 px on screen: the radius in map units times the screen's pixels per unit
  assert.ok((radius(phone) * 340) / width >= 12.9, `${radius(phone)} of ${width}`);
  assert.match(phone, /class="pr-hub" transform="translate\([^)]*\) scale\([\d.]+\)"/);
  assert.match(phone, /style="font-size: \d+px">20 km/);

  for (const svg of [drawnAt(5000), drawnAt(0), priorityMap({ bounds: BOUNDS, hub: HUB, items })]) {
    assert.equal(radius(svg), 27);
    assert.doesNotMatch(svg, /scale\(|font-size: /);
  }
});
