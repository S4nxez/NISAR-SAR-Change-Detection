// The map key, which is also "On this pass": the shape and colour of every status, as the markers draw them, with how
// many communities are in it on the pass on screen and how that moved since the pass before; then the hub, how many
// communities changed status and the river level.
import { escapeHtml, formatChange, formatLevel, formatShortDay } from "../format.js";
import { STATUSES, STATUS_ORDER, countByStatus } from "../status.js";
import { glyph } from "./glyph.js";

// The name of each status in a pass's counts
const COUNT_KEYS = { isolated: "isolated", at_risk: "atRisk", connected: "connected", no_data: "noData" };

/** How a figure moved since the previous pass; "" when there is nothing to compare it with. */
function changeOf(now, before, unit = "") {
  return now == null || before == null ? "" : formatChange(now - before, unit);
}

function row(label, value, change = "") {
  return `<div class="key-row">
    <dt>${label}</dt>
    <dd class="key-value">${value}</dd>
    <dd class="key-change">${change}</dd>
  </div>`;
}

/**
 * Renders the key with the figures of `pass` (its `communities` as loaded) against `previous`, the pass before it
 * (null: the first one). `hubName` names the hub's white diamond and `gaugeName` the river gauge. Without a pass it is
 * just the key; without a river level that row is left out.
 */
export function renderMapKey(
  container,
  { hubName = null, pass = null, previous = null, communities = [], gaugeName = null } = {},
) {
  const counts = countByStatus(communities);
  const statuses = STATUS_ORDER.map((status) =>
    row(
      `${glyph(status, 11)}<span>${STATUSES[status].label}</span>`,
      pass ? counts[status] : "",
      pass ? changeOf(counts[status], previous?.counts?.[COUNT_KEYS[status]]) : "",
    ),
  );
  const figures = [];
  if (pass?.counts?.changed != null) {
    figures.push(row("<span>Changed status</span>", pass.counts.changed));
  }
  if (pass?.riverLevelCm != null) {
    figures.push(
      row(
        "<span>River level</span>",
        formatLevel(pass.riverLevelCm),
        changeOf(pass.riverLevelCm, previous?.riverLevelCm, "cm"),
      ),
    );
  }
  const notes = [previous ? `Changes since ${formatShortDay(previous.acquiredOn)}` : "First pass on record"];
  if (gaugeName && pass?.riverLevelCm != null) notes.push(`River gauge: ${escapeHtml(gaugeName)}`);
  container.innerHTML = `<dl class="key-list">${statuses.join("")}</dl>
    <p class="key-hub-row"><i class="key-hub" aria-hidden="true"></i><span>${
      hubName ? `${escapeHtml(hubName)}, the hub` : "Hub"
    }</span></p>
    ${figures.length ? `<dl class="key-list key-figures">${figures.join("")}</dl>` : ""}
    ${pass ? `<p class="key-note">${notes.join("<br />")}</p>` : ""}`;
}
