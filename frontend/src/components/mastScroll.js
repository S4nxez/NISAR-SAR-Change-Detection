// The masthead as the page scrolls: the kicker (NASA Space Apps 2026 · area) holds its place and fades out behind the
// wordmark; the wordmark shrinks and travels to the brand slot on the right of the tab bar, where the small brand
// (a few canopy leaves and the name) takes over; the line under the title holds its place while the tab bar slides
// over it. `mastFrame` is the geometry, plain numbers so it can be checked on its own; `setUpMastScroll` measures the
// page, applies a frame on every scroll and, when a scroll stops half way, pulls the page to the top or docks the bar.

const clamp01 = (value) => Math.min(1, Math.max(0, value));
const lerp = (from, to, t) => from + (to - from) * t;

/** Slow start, slow end: the wordmark lingers in place, then travels, then settles into the bar. */
export function easeInOut(t) {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
}

/** Fast start: the wordmark is already small by the time it crosses the tabs. */
export function easeOut(t) {
  return 1 - (1 - clamp01(t)) ** 3;
}

// Share of the way (to the tab bar reaching the top) by which the kicker has faded out
const KICKER_FADE = 0.45;
// Share of the way after which the wordmark hands over to the small brand in the bar
const HANDOVER_START = 0.88;

/**
 * Where everything is at a `scroll` (px from the top), from a `layout` measured at rest in page coordinates:
 * `barTop` (the tab bar's top before it sticks), `kicker.top`, `sub.top`, the `wordmark` box and the brand `slot` box
 * (its `left` and `top` within the bar, which spans the page from x = 0). Returns the offsets (`dx`, `dy`) to apply on
 * top of each element's place in the page, the wordmark's `scale` (about its centre, which travels to the slot's
 * centre), and opacities. With `reduced` motion nothing moves: the brand just shows once the bar has reached the top.
 */
export function mastFrame(scroll, layout, { reduced = false } = {}) {
  const { barTop, kicker, sub, wordmark, slot } = layout;
  const y = Math.max(0, scroll);
  const progress = barTop > 0 ? clamp01(y / barTop) : 1;
  if (reduced) {
    const docked = progress >= 1 ? 1 : 0;
    return {
      progress,
      kicker: { dy: 0, opacity: 1 },
      wordmark: { dx: 0, dy: 0, scale: 1, opacity: 1 },
      sub: { dy: 0 },
      brand: { opacity: docked },
    };
  }
  const barOnScreen = Math.max(0, barTop - y);
  const t = easeInOut(progress);
  const fit = Math.min(slot.width / wordmark.width, slot.height / wordmark.height);
  const centre = { x: wordmark.left + wordmark.width / 2, y: wordmark.top + wordmark.height / 2 };
  const target = { x: slot.left + slot.width / 2, y: barOnScreen + slot.top + slot.height / 2 };
  const handover = clamp01((progress - HANDOVER_START) / (1 - HANDOVER_START));
  return {
    progress,
    // Held where it was on screen (it moves down as much as the page moves up) while it fades
    kicker: { dy: Math.min(y, barTop), opacity: 1 - clamp01(progress / KICKER_FADE) },
    wordmark: {
      // Sideways and smaller early, so it clears the tabs; down into the bar at its own pace
      dx: lerp(centre.x, target.x, easeOut(progress)) - centre.x,
      dy: lerp(centre.y, target.y, t) - (centre.y - y),
      scale: lerp(1, fit, easeOut(progress)),
      opacity: 1 - handover,
    },
    // Held where it was on screen until the bar's top reaches it, then carried under the bar, out of sight
    sub: { dy: Math.min(sub.top, barOnScreen) - (sub.top - y) },
    brand: { opacity: handover },
  };
}

// Share of the way past which a stop carries on to the end it was heading for; short of it, it falls back
const SNAP_PULL = 0.25;
// Quiet time that counts as the end of a scroll where the browser has no `scrollend` event
const SNAP_IDLE_MS = 150;

/**
 * Where the page should glide to when a scroll stops at `scroll` (px), so the masthead never rests half way into the
 * tab bar: null when it is already at the top or docked (`scroll` 0 or past `barTop`), otherwise 0 or `barTop`. The
 * pull is magnetic: past a quarter of the way in the `direction` of travel (+1 down, -1 up) it carries on to that end;
 * short of that it falls back.
 */
export function snapTarget(scroll, barTop, direction = 1) {
  if (!(barTop > 0) || scroll <= 0 || scroll >= barTop) return null;
  const progress = scroll / barTop;
  if (direction < 0) return progress <= 1 - SNAP_PULL ? 0 : barTop;
  return progress >= SNAP_PULL ? barTop : 0;
}

/** An element's offset from `ancestor` (or the page), from the layout boxes: transforms don't change it. */
export function offsetWithin(element, ancestor = null) {
  let left = 0;
  let top = 0;
  for (let node = element; node && node !== ancestor; node = node.offsetParent) {
    left += node.offsetLeft;
    top += node.offsetTop;
  }
  return { left, top };
}

/**
 * Wires the masthead to the scroll. Needs the page's `.mast`, `.mast-kicker`, `.wordmark-text`, `.mast-sub`, `.tabs`,
 * `.tabs-brand` and `.tabs-brand-name`; returns null without them. Returns `{ measure, update }`.
 */
export function setUpMastScroll({ doc = globalThis.document, win = globalThis.window } = {}) {
  const $ = (selector) => doc?.querySelector(selector);
  const mast = $(".mast");
  const kicker = $(".mast-kicker");
  const word = $(".wordmark-text");
  const sub = $(".mast-sub");
  const bar = $(".tabs");
  const brand = $(".tabs-brand");
  const slot = $(".tabs-brand-name");
  if (!mast || !kicker || !word || !sub || !bar || !brand || !slot) return null;

  let layout = null;
  let queued = false;
  let lastY = win.scrollY ?? 0;
  let direction = 1;
  let idle = null;
  const reduced = () => win.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

  function measure() {
    const wordAt = offsetWithin(word);
    const slotAt = offsetWithin(slot, bar);
    layout = {
      // The bar comes right after the masthead: measured from it, since a stuck bar reports where it is stuck
      barTop: offsetWithin(mast).top + mast.offsetHeight,
      kicker: { top: offsetWithin(kicker).top },
      sub: { top: offsetWithin(sub).top },
      wordmark: { ...wordAt, width: word.offsetWidth || 1, height: word.offsetHeight || 1 },
      slot: { ...slotAt, width: slot.offsetWidth || 1, height: slot.offsetHeight || 1 },
    };
    update();
  }

  function update() {
    queued = false;
    if (!layout) return;
    const frame = mastFrame(win.scrollY ?? 0, layout, { reduced: reduced() });
    kicker.style.transform = `translateY(${frame.kicker.dy.toFixed(1)}px)`;
    kicker.style.opacity = frame.kicker.opacity.toFixed(3);
    word.style.transform = `translate(${frame.wordmark.dx.toFixed(1)}px, ${frame.wordmark.dy.toFixed(1)}px) scale(${frame.wordmark.scale.toFixed(4)})`;
    word.style.opacity = frame.wordmark.opacity.toFixed(3);
    sub.style.transform = `translateY(${frame.sub.dy.toFixed(1)}px)`;
    const shown = frame.brand.opacity > 0;
    brand.style.opacity = frame.brand.opacity.toFixed(3);
    brand.style.visibility = shown ? "visible" : "hidden";
    brand.tabIndex = shown ? 0 : -1;
    doc.documentElement.classList.toggle("mast-docked", frame.progress >= 1);
  }

  // Once the scroll stops, a masthead left half way glides to the top or into the bar (with reduced motion nothing
  // moves, so nothing is ever half way)
  function snap() {
    if (!layout || reduced()) return;
    const target = snapTarget(win.scrollY ?? 0, layout.barTop, direction);
    if (target !== null) win.scrollTo?.({ top: target, behavior: "smooth" });
  }

  const hasScrollEnd = "onscrollend" in win;
  const schedule = () => {
    const y = win.scrollY ?? 0;
    if (y !== lastY) direction = Math.sign(y - lastY);
    lastY = y;
    if (!hasScrollEnd) {
      (win.clearTimeout ?? clearTimeout)(idle);
      idle = (win.setTimeout ?? setTimeout)(snap, SNAP_IDLE_MS);
    }
    if (queued) return;
    queued = true;
    (win.requestAnimationFrame ?? ((callback) => setTimeout(callback, 0)))(update);
  };
  win.addEventListener?.("scroll", schedule, { passive: true });
  if (hasScrollEnd) win.addEventListener?.("scrollend", snap);
  win.addEventListener?.("resize", measure);
  doc.fonts?.ready?.then(measure);
  brand.addEventListener("click", () => win.scrollTo?.({ top: 0, behavior: reduced() ? "auto" : "smooth" }));
  measure();
  return { measure, update };
}
