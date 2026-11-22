// The masthead on scrolling: the geometry of every frame, and the page wiring that applies it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import {
  easeInOut,
  easeOut,
  mastFrame,
  offsetWithin,
  setUpMastScroll,
  snapTarget,
} from "../src/components/mastScroll.js";

// A masthead 250 px tall: kicker at 64, wordmark 920 x 100 at (260, 90), subtitle at 205; the brand slot is a
// 160 x 16 box at (1240, 16) in the tab bar
const LAYOUT = {
  barTop: 250,
  kicker: { top: 64 },
  sub: { top: 205 },
  wordmark: { left: 260, top: 90, width: 920, height: 100 },
  slot: { left: 1240, top: 16, width: 160, height: 16 },
};
const close = (actual, expected, message) => assert.ok(Math.abs(actual - expected) < 0.01, message);
// Where the wordmark's centre is on screen in a frame at `scroll`
const wordmarkCentre = (frame, scroll) => ({
  x: LAYOUT.wordmark.left + LAYOUT.wordmark.width / 2 + frame.wordmark.dx,
  y: LAYOUT.wordmark.top + LAYOUT.wordmark.height / 2 - scroll + frame.wordmark.dy,
});

test("the easings run from 0 to 1, the fast-start one ahead of the other half way", () => {
  for (const ease of [easeInOut, easeOut]) {
    assert.equal(ease(0), 0);
    assert.equal(ease(1), 1);
    assert.equal(ease(-1), 0);
    assert.equal(ease(2), 1);
  }
  assert.ok(easeOut(0.4) > easeInOut(0.4));
});

test("at the top nothing has moved and the small brand is hidden", () => {
  const frame = mastFrame(0, LAYOUT);

  assert.equal(frame.progress, 0);
  assert.deepEqual(frame.kicker, { dy: 0, opacity: 1 });
  assert.deepEqual(frame.wordmark, { dx: 0, dy: 0, scale: 1, opacity: 1 });
  assert.equal(frame.sub.dy, 0);
  assert.equal(frame.brand.opacity, 0);
});

test("on the way, the kicker holds its place on screen while it fades", () => {
  const frame = mastFrame(50, LAYOUT);

  assert.equal(frame.kicker.dy, 50, "moved down as much as the page moved up");
  assert.ok(frame.kicker.opacity > 0 && frame.kicker.opacity < 1);
  assert.equal(mastFrame(120, LAYOUT).kicker.opacity, 0, "gone before the wordmark is half way");
});

test("the subtitle holds its place until the bar reaches it, then goes under the bar", () => {
  // The bar's top is at 250 - scroll on screen: below the subtitle (205) until scroll 45
  assert.equal(mastFrame(30, LAYOUT).sub.dy, 30);
  const covered = mastFrame(100, LAYOUT);
  assert.equal(LAYOUT.sub.top - 100 + covered.sub.dy, 150, "on screen at the bar's top, behind it");
});

test("the wordmark shrinks early and lands centred on the brand slot, handing over to the brand", () => {
  const early = mastFrame(100, LAYOUT);
  assert.ok(early.wordmark.scale < 0.6, "already small at 40 % of the way");
  assert.equal(early.wordmark.opacity, 1);

  const docked = mastFrame(250, LAYOUT);
  const centre = wordmarkCentre(docked, 250);
  close(centre.x, 1320, "centred on the slot");
  close(centre.y, 24, "centred on the slot, the bar at the top");
  close(docked.wordmark.scale, 16 / 100, "the tighter of the slot's width and height");
  assert.equal(docked.wordmark.opacity, 0);
  assert.equal(docked.brand.opacity, 1);
  assert.equal(docked.progress, 1);
});

test("past the masthead the wordmark stays on the slot, out of sight", () => {
  const far = mastFrame(1200, LAYOUT);
  const centre = wordmarkCentre(far, 1200);

  close(centre.x, 1320);
  close(centre.y, 24);
  assert.equal(far.brand.opacity, 1);
});

test("with reduced motion nothing moves; the brand only shows once the bar is at the top", () => {
  const before = mastFrame(200, LAYOUT, { reduced: true });
  assert.deepEqual(before.wordmark, { dx: 0, dy: 0, scale: 1, opacity: 1 });
  assert.deepEqual(before.kicker, { dy: 0, opacity: 1 });
  assert.equal(before.sub.dy, 0);
  assert.equal(before.brand.opacity, 0);
  assert.equal(mastFrame(250, LAYOUT, { reduced: true }).brand.opacity, 1);
});

test("without a masthead to scroll past, the bar is docked from the start", () => {
  assert.equal(mastFrame(0, { ...LAYOUT, barTop: 0 }).progress, 1);
});

test("a stop at the top or past the masthead stays where it is", () => {
  assert.equal(snapTarget(0, 250), null);
  assert.equal(snapTarget(250, 250), null);
  assert.equal(snapTarget(900, 250, -1), null);
  assert.equal(snapTarget(100, 0), null, "no masthead, nothing to snap");
});

test("a stop half way is pulled on in the direction of travel, or back when it barely started", () => {
  // Going down: past a quarter of the way it docks, short of it it falls back to the top
  assert.equal(snapTarget(70, 250, 1), 250);
  assert.equal(snapTarget(40, 250, 1), 0);
  // Going up: past a quarter of the way back it returns to the top, short of it it stays docked
  assert.equal(snapTarget(180, 250, -1), 0);
  assert.equal(snapTarget(220, 250, -1), 250);
});

/** Gives an element the layout box a browser would (jsdom lays nothing out). */
function box(element, { left = 0, top = 0, width = 0, height = 0, parent = null }) {
  const define = (name, value) => Object.defineProperty(element, name, { configurable: true, get: () => value });
  define("offsetLeft", left);
  define("offsetTop", top);
  define("offsetWidth", width);
  define("offsetHeight", height);
  define("offsetParent", parent);
}

test("offsetWithin adds the offsets up to the ancestor, or up to the page", () => {
  const document = installDom('<div id="outer"><div id="inner"><span id="leaf"></span></div></div>');
  const [outer, inner, leaf] = ["outer", "inner", "leaf"].map((id) => document.getElementById(id));
  box(outer, { left: 10, top: 100 });
  box(inner, { left: 5, top: 20, parent: outer });
  box(leaf, { left: 2, top: 3, parent: inner });

  assert.deepEqual(offsetWithin(leaf), { left: 17, top: 123 });
  assert.deepEqual(offsetWithin(leaf, outer), { left: 7, top: 23 });
});

const PAGE = `
  <header class="mast"><div class="mast-title">
    <p class="mast-kicker">NASA Space Apps 2026</p>
    <h1 class="wordmark"><span class="wordmark-text">River Lifeline</span></h1>
    <p class="mast-sub">NISAR</p>
  </div></header>
  <div class="tabs"><button class="tabs-brand"><span class="tabs-brand-name">River Lifeline</span></button></div>`;

/** The page laid out as LAYOUT says, with a window whose scroll the test sets. */
function laidOutPage({ scrollEnd = false, reduced = false } = {}) {
  const document = installDom(PAGE);
  const $ = (selector) => document.querySelector(selector);
  box($(".mast"), { height: 250 });
  box($(".mast-title"), { parent: $(".mast") });
  box($(".mast-kicker"), { top: 64, parent: $(".mast-title") });
  box($(".wordmark-text"), { left: 260, top: 90, width: 920, height: 100, parent: $(".mast-title") });
  box($(".mast-sub"), { top: 205, parent: $(".mast-title") });
  box($(".tabs"), { top: 250 });
  box($(".tabs-brand-name"), { left: 1240, top: 16, width: 160, height: 16, parent: $(".tabs") });
  const listeners = {};
  const scrolledTo = [];
  // Timers run only when the test says the scroll has gone quiet
  let pending = null;
  const win = {
    scrollY: 0,
    addEventListener: (type, listener) => (listeners[type] = listener),
    requestAnimationFrame: (callback) => callback(),
    matchMedia: () => ({ matches: reduced }),
    scrollTo: (options) => scrolledTo.push(options),
    setTimeout: (callback) => (pending = callback),
    clearTimeout: () => (pending = null),
  };
  if (scrollEnd) win.onscrollend = null;
  const scrollTo = (y) => {
    win.scrollY = y;
    listeners.scroll();
  };
  const stop = () => {
    if (scrollEnd) listeners.scrollend();
    else pending?.();
    pending = null;
  };
  return { document, $, win, scrollTo, stop, scrolledTo, listeners };
}

test("setUpMastScroll does nothing on a page without the masthead or the brand", () => {
  const document = installDom('<header class="mast"></header>');
  assert.equal(setUpMastScroll({ doc: document, win: {} }), null);
});

test("on scrolling, the masthead follows the frames and the brand shows once docked", () => {
  const { document, $, win, scrollTo } = laidOutPage();
  setUpMastScroll({ doc: document, win });

  const brand = $(".tabs-brand");
  assert.equal(brand.style.visibility, "hidden");
  assert.equal(brand.tabIndex, -1, "hidden, out of the Tab order");
  assert.equal($(".wordmark-text").style.transform, "translate(0.0px, 0.0px) scale(1.0000)");

  scrollTo(50);
  assert.equal($(".mast-kicker").style.transform, "translateY(50.0px)");
  assert.ok(Number($(".mast-kicker").style.opacity) < 1);

  scrollTo(400);
  assert.equal(brand.style.visibility, "visible");
  assert.equal(Number(brand.style.opacity), 1);
  assert.equal(brand.tabIndex, 0);
  assert.equal(Number($(".wordmark-text").style.opacity), 0);
  assert.ok(document.documentElement.classList.contains("mast-docked"));

  scrollTo(0);
  assert.equal(document.documentElement.classList.contains("mast-docked"), false);
});

test("the brand takes the page back to the top", () => {
  const { document, $, win, scrolledTo } = laidOutPage();
  setUpMastScroll({ doc: document, win });

  $(".tabs-brand").click();

  assert.deepEqual(scrolledTo, [{ top: 0, behavior: "smooth" }]);
});

test("a scroll that stops half way glides on into the bar, and back to the top on the way up", () => {
  const { document, win, scrollTo, stop, scrolledTo } = laidOutPage();
  setUpMastScroll({ doc: document, win });

  scrollTo(40);
  scrollTo(120);
  stop();
  assert.deepEqual(scrolledTo, [{ top: 250, behavior: "smooth" }]);

  scrollTo(250);
  stop();
  assert.equal(scrolledTo.length, 1, "docked, nothing more to do");

  scrollTo(160);
  stop();
  assert.deepEqual(scrolledTo.at(-1), { top: 0, behavior: "smooth" });
});

test("only the stop counts: a scroll still under way is not pulled", () => {
  const { document, win, scrollTo, scrolledTo } = laidOutPage();
  setUpMastScroll({ doc: document, win });

  scrollTo(40);
  scrollTo(120);

  assert.deepEqual(scrolledTo, []);
});

test("where the browser reports the end of a scroll, the snap waits for it", () => {
  const { document, win, scrollTo, stop, scrolledTo, listeners } = laidOutPage({ scrollEnd: true });
  setUpMastScroll({ doc: document, win });
  assert.equal(typeof listeners.scrollend, "function");

  scrollTo(30);
  stop();

  assert.deepEqual(scrolledTo, [{ top: 0, behavior: "smooth" }], "barely started: back to the top");
});

test("with reduced motion a stop half way stays put", () => {
  const { document, win, scrollTo, stop, scrolledTo } = laidOutPage({ reduced: true });
  setUpMastScroll({ doc: document, win });

  scrollTo(120);
  stop();

  assert.deepEqual(scrolledTo, []);
});
