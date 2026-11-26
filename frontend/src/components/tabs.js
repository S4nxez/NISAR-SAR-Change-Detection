// The page's views as tabs (WAI-ARIA tabs pattern): a `role="tablist"` of `role="tab"` buttons, each naming its panel
// with `aria-controls` and its view with `data-tab`. One panel shows at a time; the arrow keys, Home and End move
// between the tabs, and the tab that is shown is the only one in the Tab order. An optional indicator (the line under
// the tab on screen) is moved and resized to the picked tab; its container gets `is-ready` once it is first in place,
// so the CSS animates the moves but not that first placement. On a switch, the panel coming in gets `data-enter`:
// "forward" when its tab is after the one it replaces, "back" when before, for the CSS to slide it from that side.

const KEY_STEPS = { ArrowRight: 1, ArrowLeft: -1 };

/** The tab a key moves to from `current`, wrapping around; `current` for any other key. */
export function nextTab(names, current, key) {
  if (!names.length) return current;
  if (key === "Home") return names[0];
  if (key === "End") return names[names.length - 1];
  const step = KEY_STEPS[key];
  if (!step) return current;
  const index = Math.max(0, names.indexOf(current));
  return names[(index + step + names.length) % names.length];
}

/** `wanted` when it names one of the tabs, else the first tab (null without tabs). */
export function knownTab(names, wanted) {
  return names.includes(wanted) ? wanted : (names[0] ?? null);
}

/** "forward" when going from tab `from` to tab `to` moves right along `names`, else "back". */
export function enterDirection(names, from, to) {
  return names.indexOf(to) > names.indexOf(from) ? "forward" : "back";
}

/** Where the indicator goes for `tab`: its offset from the left of their shared container, and its width. */
export function indicatorBox(tab) {
  return { left: tab?.offsetLeft ?? 0, width: tab?.offsetWidth ?? 0 };
}

/**
 * Wires the tabs of `tablist` and shows `initial` (or the first one). `onChange(name)` is called after each switch,
 * not for the initial tab. Returns `{ show(name), current(), refresh() }`: `show` ignores unknown names, `refresh`
 * puts the indicator back under its tab after the tabs changed size (a resize, the web fonts arriving).
 */
export function setUpTabs(tablist, { initial = null, onChange = () => {}, indicator = null } = {}) {
  const tabs = [...(tablist?.querySelectorAll('[role="tab"]') ?? [])];
  const names = tabs.map((tab) => tab.dataset.tab);
  const panelOf = (tab) => tab.ownerDocument.getElementById(tab.getAttribute("aria-controls"));
  let current = null;

  function placeIndicator() {
    const tab = tabs[names.indexOf(current)];
    if (!indicator || !tab) return;
    const { left, width } = indicatorBox(tab);
    indicator.style.transform = `translateX(${left}px)`;
    indicator.style.width = `${width}px`;
  }

  function apply(name) {
    for (const tab of tabs) {
      const selected = tab.dataset.tab === name;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      const panel = panelOf(tab);
      if (panel) panel.hidden = !selected;
    }
    current = name;
    placeIndicator();
  }

  function show(name, { focus = false } = {}) {
    if (!names.includes(name) || name === current) return;
    const panel = panelOf(tabs[names.indexOf(name)]);
    if (panel) panel.dataset.enter = enterDirection(names, current, name);
    apply(name);
    if (focus) tabs[names.indexOf(name)].focus();
    onChange(name);
  }

  for (const tab of tabs) {
    tab.addEventListener("click", () => show(tab.dataset.tab));
    tab.addEventListener("keydown", (event) => {
      const next = nextTab(names, current, event.key);
      if (next === current) return;
      event.preventDefault();
      show(next, { focus: true });
    });
  }
  if (names.length) apply(knownTab(names, initial));
  // Animated from the next frame on: the first placement is not a move
  const later = globalThis.requestAnimationFrame ?? ((callback) => setTimeout(callback, 0));
  if (indicator) later(() => indicator.parentElement?.classList.add("is-ready"));

  return { show: (name) => show(name), current: () => current, refresh: placeIndicator };
}
