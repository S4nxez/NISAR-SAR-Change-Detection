// The band under the map: the map key, which is also "On this pass". The shape and colour of every status, as the
// markers draw them, with how many communities are in it on the pass on screen and how that moved since the pass
// before; then how many communities changed status, the river level and the hub.
import { escapeHtml, formatChange, formatLevel, formatShortDay } from "../format.js";
import { STATUSES, STATUS_ORDER, countByStatus } from "../status.js";
import { glyph } from "./glyph.js";

// The name of each status in a pass's counts
const COUNT_KEYS = { isolated: "isolated", at_risk: "atRisk", connected: "connected", no_data: "noData" };

/** How a figure moved since the previous pass; "" when there is nothing to compare it with. */
function changeOf(now, before, unit = "") {
  return now == null || before == null ? "" : formatChange(now - before, unit);
}

function item(label, value, change = "") {
  return `<div class="key-item">
    <dt>${label}</dt>
    <dd class="key-value">${value}</dd>
    <dd class="key-change">${change}</dd>
  </div>`;
}

/**
 * Renders the key with the figures of `pass` (its `communities` as loaded) against `previous`, the pass before it
 * (null: the first one). `hubName` names the hub's white diamond and `gaugeName` the river gauge. Without a pass it is
 * just the key; without a river level that figure is left out.
 */
export function renderMapKey(
  container,
  { hubName = null, pass = null, previous = null, communities = [], gaugeName = null } = {},
) {
  const counts = countByStatus(communities);
  const items = STATUS_ORDER.map((status) =>
    item(
      `${glyph(status, 11)}<span>${STATUSES[status].label}</span>`,
      pass ? counts[status] : "",
      pass ? changeOf(counts[status], previous?.counts?.[COUNT_KEYS[status]]) : "",
    ),
  );
  if (pass?.counts?.changed != null) {
    items.push(item("<span>Changed status</span>", pass.counts.changed));
  }
  if (pass?.riverLevelCm != null) {
    const gauge = gaugeName ? ` <small>at ${escapeHtml(gaugeName)}</small>` : "";
    items.push(
      item(
        `<span>River level${gauge}</span>`,
        formatLevel(pass.riverLevelCm),
        changeOf(pass.riverLevelCm, previous?.riverLevelCm, "cm"),
      ),
    );
  }
  const since = previous ? `Changes since ${formatShortDay(previous.acquiredOn)}` : "First pass on record";
  container.innerHTML = `<p class="key-lead"><b>On this pass</b>${pass ? ` <span>${since}</span>` : ""}</p>
    <dl class="key-list">${items.join("")}</dl>
    <p class="key-hub-row"><i class="key-hub" aria-hidden="true"></i><span>${
      hubName ? `${escapeHtml(hubName)}, the hub` : "Hub"
    }</span></p>`;
}
