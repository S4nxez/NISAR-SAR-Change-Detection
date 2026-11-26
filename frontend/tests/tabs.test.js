// The page's tabs: one panel at a time, the ARIA state that goes with it, and the keys that move between them.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import { enterDirection, indicatorBox, knownTab, nextTab, setUpTabs } from "../src/components/tabs.js";

const TABS = `
  <div role="tablist">
    <button id="tab-a" role="tab" data-tab="a" aria-controls="panel-a">A</button>
    <button id="tab-b" role="tab" data-tab="b" aria-controls="panel-b">B</button>
    <button id="tab-c" role="tab" data-tab="c" aria-controls="panel-c">C</button>
  </div>
  <div id="panel-a" role="tabpanel"></div><div id="panel-b" role="tabpanel"></div><div id="panel-c" role="tabpanel"></div>`;

function page(options) {
  const document = installDom(TABS);
  const changes = [];
  const tabs = setUpTabs(document.querySelector('[role="tablist"]'), {
    onChange: (name) => changes.push(name),
    ...options,
  });
  const shown = () => [...document.querySelectorAll('[role="tabpanel"]')].filter((panel) => !panel.hidden);
  const key = (id, name) =>
    document.getElementById(id).dispatchEvent(new document.defaultView.KeyboardEvent("keydown", { key: name }));
  return { document, tabs, changes, shown, key };
}

test("nextTab moves with the arrows, wrapping at both ends, and jumps with Home and End", () => {
  const names = ["a", "b", "c"];
  assert.equal(nextTab(names, "a", "ArrowRight"), "b");
  assert.equal(nextTab(names, "c", "ArrowRight"), "a");
  assert.equal(nextTab(names, "a", "ArrowLeft"), "c");
  assert.equal(nextTab(names, "b", "Home"), "a");
  assert.equal(nextTab(names, "a", "End"), "c");
  assert.equal(nextTab(names, "b", "Enter"), "b");
  assert.equal(nextTab([], null, "ArrowRight"), null);
});

test("knownTab keeps a tab that exists and falls back to the first one", () => {
  assert.equal(knownTab(["a", "b"], "b"), "b");
  assert.equal(knownTab(["a", "b"], "nope"), "a");
  assert.equal(knownTab(["a", "b"], null), "a");
  assert.equal(knownTab([], "a"), null);
});

test("opens on the first tab: only its panel shows and only it is in the Tab order", () => {
  const { document, tabs, shown, changes } = page();

  assert.equal(tabs.current(), "a");
  assert.deepEqual(
    shown().map((panel) => panel.id),
    ["panel-a"],
  );
  assert.equal(document.getElementById("tab-a").getAttribute("aria-selected"), "true");
  assert.equal(document.getElementById("tab-b").getAttribute("aria-selected"), "false");
  assert.equal(document.getElementById("tab-a").tabIndex, 0);
  assert.equal(document.getElementById("tab-b").tabIndex, -1);
  assert.deepEqual(changes, [], "the initial tab is no change");
});

test("opens on the tab asked for, and on the first one when it names no tab", () => {
  assert.equal(page({ initial: "c" }).tabs.current(), "c");
  assert.deepEqual(
    page({ initial: "c" })
      .shown()
      .map((panel) => panel.id),
    ["panel-c"],
  );
  assert.equal(page({ initial: "missing" }).tabs.current(), "a");
});

test("a click shows that tab's panel and reports the change once", () => {
  const { document, tabs, shown, changes } = page();

  document.getElementById("tab-b").click();
  document.getElementById("tab-b").click();

  assert.equal(tabs.current(), "b");
  assert.deepEqual(
    shown().map((panel) => panel.id),
    ["panel-b"],
  );
  assert.equal(document.getElementById("tab-b").getAttribute("aria-selected"), "true");
  assert.equal(document.getElementById("tab-a").getAttribute("aria-selected"), "false");
  assert.deepEqual(changes, ["b"]);
});

test("the arrow keys move to the next tab and focus it; other keys do nothing", () => {
  const { document, tabs, changes, key } = page();

  key("tab-a", "ArrowLeft");
  assert.equal(tabs.current(), "c");
  assert.equal(document.activeElement.id, "tab-c");

  key("tab-c", "Home");
  key("tab-a", "Enter");
  assert.equal(tabs.current(), "a");
  assert.deepEqual(changes, ["c", "a"]);
});

test("show switches from code and ignores unknown tabs", () => {
  const { tabs, changes } = page();

  tabs.show("c");
  tabs.show("nope");

  assert.equal(tabs.current(), "c");
  assert.deepEqual(changes, ["c"]);
});

test("without a tab list there is nothing to show", () => {
  installDom("");
  const tabs = setUpTabs(null);

  assert.equal(tabs.current(), null);
  tabs.show("a");
  assert.equal(tabs.current(), null);
});

/** Tabs laid out side by side as the browser would: jsdom does no layout, so each one gets its box by hand. */
function laidOut(document, boxes) {
  for (const [id, { left, width }] of Object.entries(boxes)) {
    const tab = document.getElementById(id);
    Object.defineProperty(tab, "offsetLeft", { configurable: true, get: () => left });
    Object.defineProperty(tab, "offsetWidth", { configurable: true, get: () => width });
  }
}

/** The tabs with an indicator next to their list, as in index.html. */
function pageWithIndicator(options = {}) {
  const document = installDom(`<div class="tabs-track">${TABS}<span class="tab-indicator"></span></div>`);
  laidOut(document, {
    "tab-a": { left: 0, width: 80 },
    "tab-b": { left: 84, width: 150 },
    "tab-c": { left: 238, width: 60 },
  });
  const indicator = document.querySelector(".tab-indicator");
  const tabs = setUpTabs(document.querySelector('[role="tablist"]'), { indicator, ...options });
  return { document, indicator, tabs };
}

test("indicatorBox is the tab's offset and width, zero without a tab", () => {
  const document = installDom(TABS);
  laidOut(document, { "tab-b": { left: 84, width: 150 } });

  assert.deepEqual(indicatorBox(document.getElementById("tab-b")), { left: 84, width: 150 });
  assert.deepEqual(indicatorBox(null), { left: 0, width: 0 });
});

test("the indicator starts under the tab on screen", () => {
  const { indicator } = pageWithIndicator({ initial: "b" });

  assert.equal(indicator.style.transform, "translateX(84px)");
  assert.equal(indicator.style.width, "150px");
});

test("the indicator moves to the picked tab and takes its width", () => {
  const { document, indicator } = pageWithIndicator();

  document.getElementById("tab-c").click();

  assert.equal(indicator.style.transform, "translateX(238px)");
  assert.equal(indicator.style.width, "60px");
});

test("refresh puts the indicator back under its tab after the tabs changed size", () => {
  const { document, indicator, tabs } = pageWithIndicator();
  laidOut(document, { "tab-a": { left: 10, width: 95 } });

  tabs.refresh();

  assert.equal(indicator.style.transform, "translateX(10px)");
  assert.equal(indicator.style.width, "95px");
});

test("the move is animated only after the first placement", async () => {
  const { document } = pageWithIndicator();
  const track = document.querySelector(".tabs-track");

  assert.equal(track.classList.contains("is-ready"), false, "no slide in when the page opens");
  await new Promise((resolve) => setTimeout(resolve, 20));
  assert.equal(track.classList.contains("is-ready"), true);
});

test("enterDirection is forward towards a later tab and back towards an earlier one", () => {
  assert.equal(enterDirection(["a", "b", "c"], "a", "c"), "forward");
  assert.equal(enterDirection(["a", "b", "c"], "c", "b"), "back");
});

test("the panel coming in is told which side to slide from; the first one is not", () => {
  const { document } = page();
  const panel = (id) => document.getElementById(id);

  assert.equal(panel("panel-a").dataset.enter, undefined, "no slide when the page opens");

  document.getElementById("tab-c").click();
  assert.equal(panel("panel-c").dataset.enter, "forward");

  document.getElementById("tab-b").click();
  assert.equal(panel("panel-b").dataset.enter, "back");
});
