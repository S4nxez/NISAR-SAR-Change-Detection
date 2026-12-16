// The band under the map: the map key, with the figures of the pass on screen. The shape and colour of every status, as
// the markers draw them, with how many communities are in it and how that moved since the pass before (its tooltip says
// which); then how many communities changed status and the river level.
import { escapeHtml, formatChange, formatLevel, formatShortDay } from "../format.js";
import { t } from "../i18n.js";
import { LOST_MARK, MARKS, STATUS_ORDER, countByStatus, isUnconfirmedLoss } from "../status.js";
import { glyph } from "./glyph.js";

// The name of each status in a pass's counts
const COUNT_KEYS = { isolated: "isolated", at_risk: "atRisk", connected: "connected", no_data: "noData" };

/** How a figure moved since the previous pass; "" when there is nothing to compare it with. */
function changeOf(now, before, unit = "") {
  return now == null || before == null ? "" : formatChange(now - before, unit);
}

function item(label, value, change = "", since = "") {
  const title = change && since ? ` title="${since}"` : "";
  return `<div class="key-item">
    <dt>${label}</dt>
    <dd class="key-value">${value}</dd>
    <dd class="key-change"${title}>${change}</dd>
  </div>`;
}

/**
 * Renders the key with the figures of `pass` (its `communities` as loaded) against `previous`, the pass before it
 * (null: the first one). `gaugeName` names the river gauge. Without a pass it is just the key; without a river level
 * that figure is left out.
 */
export function renderMapKey(container, { pass = null, previous = null, communities = [], gaugeName = null } = {}) {
  const counts = countByStatus(communities);
  const since = previous ? t("key.since", { day: formatShortDay(previous.acquiredOn) }) : "";
  // Counted as at risk until the next pass confirms them, as the API does, but drawn with a mark of their own
  const lost = communities.filter(isUnconfirmedLoss).length;
  const lostNote = lost
    ? `<small class="key-lost" title="${t("key.lostTitle")}">${glyph(LOST_MARK, 10)}${t("key.lost", { count: lost })}</small>`
    : "";
  const items = STATUS_ORDER.map((status) =>
    item(
      `${glyph(status, 11)}<span>${MARKS[status].label}</span>${status === "at_risk" ? lostNote : ""}`,
      pass ? counts[status] : "",
      pass ? changeOf(counts[status], previous?.counts?.[COUNT_KEYS[status]]) : "",
      since,
    ),
  );
  if (pass?.counts?.changed != null) {
    items.push(item(`<span>${t("key.changed")}</span>`, pass.counts.changed));
  }
  if (pass?.riverLevelCm != null) {
    const gauge = gaugeName ? ` <small>${escapeHtml(t("key.at", { gauge: gaugeName }))}</small>` : "";
    items.push(
      item(
        `<span>${t("key.riverLevel")}${gauge}</span>`,
        formatLevel(pass.riverLevelCm),
        changeOf(pass.riverLevelCm, previous?.riverLevelCm, "cm"),
        since,
      ),
    );
  }
  container.innerHTML = `<dl class="key-list">${items.join("")}</dl>`;
}
