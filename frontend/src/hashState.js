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

/** Puts the view in the address bar without adding a history entry. */
export function writeHash(view) {
  const hash = hashFor(view);
  if (globalThis.location && globalThis.history?.replaceState && globalThis.location.hash !== hash) {
    globalThis.history.replaceState(null, "", hash || globalThis.location.pathname + globalThis.location.search);
  }
}
