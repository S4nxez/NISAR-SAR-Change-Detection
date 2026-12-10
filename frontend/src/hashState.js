// The day, the community, the tab and the forecast's view on screen live in the URL hash
// (`#d=2026-10-23&c=<id>&t=forecast&s=method`), so a link opens the same view. The page leaves out the default tab and
// view, so a link to the main view stays as it was.

const DAY = /^\d{4}-\d{2}-\d{2}$/;

/** The `day`, `communityId`, `tab` and `section` a hash asks for; each null when absent or malformed. */
export function readHash(hash = globalThis.location?.hash ?? "") {
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  const day = params.get("d");
  const communityId = params.get("c");
  const tab = params.get("t");
  const section = params.get("s");
  return {
    day: day && DAY.test(day) ? day : null,
    communityId: communityId || null,
    tab: tab || null,
    section: section || null,
  };
}

/** The hash for a view: `#d=...&c=...&t=...&s=...`, leaving out what isn't set. */
export function hashFor({ day = null, communityId = null, tab = null, section = null }) {
  const params = new URLSearchParams();
  if (day) params.set("d", day);
  if (communityId) params.set("c", communityId);
  if (tab) params.set("t", tab);
  if (section) params.set("s", section);
  const text = params.toString();
  return text ? `#${text}` : "";
}

/**
 * Whether `view` is another page than the one `hash` shows: another tab or another of the forecast's views. A new page
 * gets its own history entry, so the browser's Back returns to the one before; a day or a community does not.
 */
export function isNewPage(hash, view) {
  const shown = readHash(hash);
  return (shown.tab ?? null) !== (view.tab ?? null) || (shown.section ?? null) !== (view.section ?? null);
}

/** Puts the view in the address bar: a new history entry for a new page (isNewPage), else in place of the current one. */
export function writeHash(view) {
  const hash = hashFor(view);
  const { location, history } = globalThis;
  if (!location || !history?.replaceState || location.hash === hash) return;
  const url = hash || location.pathname + location.search;
  if (history.pushState && isNewPage(location.hash, view)) history.pushState(null, "", url);
  else history.replaceState(null, "", url);
}
