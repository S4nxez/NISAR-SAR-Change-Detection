// The first view of the forecast tab: where to put the focus and the resources, at one glance. How many communities need
// attention and by when, who they are in order, how sure the forecast is, what the radar last saw, and where they are.
import { escapeHtml, formatDay, formatShortDay } from "../format.js";
import { TIERS, chanceText } from "../priorities.js";
import { KIND_LABELS, STATUSES } from "../status.js";
import { glyph } from "./glyph.js";
import { priorityMap } from "./priorityMap.js";

const plural = (count, one, many) => (count === 1 ? one : many);

/** The sentence: how many need attention first, and the line under it, when the rest are expected. */
export function headlineOf(priorities, hubName) {
  const { tiers, horizons } = priorities;
  const [week, , month] = horizons;
  const cut = tiers.cut.length;
  const soon = tiers.week.length;
  const later = tiers.fortnight.length + tiers.month.length;
  const count = cut + soon;
  const parts = [];
  if (cut) parts.push(`${cut} already cut off`);
  if (soon) parts.push(`${soon} expected to lose the water route to ${hubName} by ${formatShortDay(week.date)}`);
  if (later) parts.push(`${later} more by ${formatShortDay(month.date)}`);
  return {
    count,
    text: `${plural(count, "community needs", "communities need")} attention first.`,
    sub: parts.length ? `${parts.join(" · ")}.` : "No community is expected to lose its water route within 30 days.",
  };
}

// A river that moves less than this in 30 days is steady
const STEADY_CM = 10;

/** What to read the rest with: where the river is and is heading, and how many of those expected the radar saw linked. */
export function contextOf(priorities) {
  const { levelCm, issuedAt, horizons, focus, radarDay } = priorities;
  const ahead = horizons.at(-1);
  const parts = [];
  if (levelCm != null && ahead.levelCm != null) {
    const change = ahead.levelCm - levelCm;
    const trend = Math.abs(change) < STEADY_CM ? "holding at" : change > 0 ? "rising to" : "falling to";
    parts.push(
      `The river was at ${Math.round(levelCm)} cm on ${formatShortDay(issuedAt)}, ${trend} ~${Math.round(ahead.levelCm)} cm by ${formatShortDay(ahead.date)}.`,
    );
  }
  const expected = focus.filter((item) => item.tier !== "cut" && item.radarRoute != null);
  if (expected.length && radarDay) {
    const linked = expected.filter((item) => item.radarRoute).length;
    parts.push(
      `On ${formatShortDay(radarDay)} the radar still saw a route to ${linked} of the ${expected.length} expected to lose it.`,
    );
  }
  return parts.join(" ");
}

/** What a tier's card says under its count. */
function tierNote(tier, priorities, thresholdM) {
  if (tier.id === "cut") {
    return priorities.radarDay
      ? `No water route on the radar, ${formatShortDay(priorities.radarDay)}`
      : "No radar pass before the forecast";
  }
  const horizon = priorities.horizons.find((item) => item.days === tier.days);
  if (tier.id === "narrowing") {
    return `Only routes ${thresholdM ? `under ${thresholdM} m` : "too narrow"} within 30 days`;
  }
  const level = horizon.levelCm == null ? "" : ` · river ~${Math.round(horizon.levelCm)} cm`;
  return `By ${formatShortDay(horizon.date)}${level}`;
}

function tierCards(priorities, active, thresholdM) {
  return TIERS.map((tier) => {
    const count = priorities.tiers[tier.id].length;
    return `<button type="button" class="pr-card pr-tier-${tier.id}" data-tier="${tier.id}" aria-pressed="${tier.id === active}"${count ? "" : " disabled"}>
      <span class="pr-card-label">${tier.label}</span>
      <span class="pr-card-count">${count}</span>
      <span class="pr-card-note">${escapeHtml(tierNote(tier, priorities, thresholdM))}</span>
    </button>`;
  }).join("");
}

/** When a community is expected to be cut off, in words. */
function whenText(item) {
  if (item.tier === "cut") return "Cut off";
  if (item.tier === "narrowing") return "Narrow route";
  if (item.inDays == null) return "Expected";
  if (item.inDays <= 1) return "Any day";
  return `In ${item.inDays} days`;
}

function chanceCells(item) {
  const field = item.tier === "narrowing" ? "atRisk" : "isolated";
  return item.chances
    .map(
      (value) =>
        `<span class="pr-chance" style="--p: ${(value[field] ?? 0).toFixed(2)}">${chanceText(value[field])}</span>`,
    )
    .join("");
}

function row(item, { selectedId, radarDay }) {
  const kind = KIND_LABELS[item.kind] ?? "Community";
  const place = item.place ? ` · ${Math.round(item.place.km)} km ${item.place.wind}` : "";
  const status = item.radarStatus && STATUSES[item.radarStatus] ? item.radarStatus : null;
  const radar =
    status && radarDay
      ? `<span class="pr-radar" title="What the radar saw on ${formatDay(radarDay)}">${glyph(status, 9)}${STATUSES[status].label}</span>`
      : "";
  const rank = item.rank ? `<span class="pr-rank">${item.rank}</span>` : '<span class="pr-rank pr-rank-none">·</span>';
  const date = item.cutoffDate && item.tier !== "cut" ? `<small>~ ${formatShortDay(item.cutoffDate)}</small>` : "";
  return `<li><button type="button" class="pr-row pr-tier-${item.tier}${item.id === selectedId ? " is-selected" : ""}" data-priority="${escapeHtml(item.id)}" aria-pressed="${item.id === selectedId}">
    ${rank}
    <span class="pr-name"><b>${escapeHtml(item.name)}</b><small>${escapeHtml(kind)}${place}</small></span>
    <span class="pr-when">${whenText(item)}${date}</span>
    <span class="pr-chances">${chanceCells(item)}</span>
    ${radar || '<span class="pr-radar"></span>'}
  </button></li>`;
}

function list(priorities, { tier, selectedId }) {
  const groups = TIERS.filter((item) => (tier ? item.id === tier : item.focus || tier === item.id)).filter(
    (item) => priorities.tiers[item.id].length,
  );
  if (!groups.length) return '<p class="ew-empty">No community is expected to lose its water route within 30 days.</p>';
  const radar = priorities.radarDay ? `Radar ${formatShortDay(priorities.radarDay)}` : "";
  return `<div class="pr-columns telemetry" aria-hidden="true">
      <span></span><span>Community</span><span>When</span>
      <span class="pr-chances"><span>7 d</span><span>14 d</span><span>30 d</span></span><span>${radar}</span>
    </div>
    ${groups
      .map(
        (group) => `<section class="pr-group pr-tier-${group.id}">
          <h3 class="pr-group-title">${group.label} <b>${priorities.tiers[group.id].length}</b></h3>
          <ol>${priorities.tiers[group.id].map((item) => row(item, { selectedId, radarDay: priorities.radarDay })).join("")}</ol>
        </section>`,
      )
      .join("")}`;
}

/** The community picked: why it is here, and the ways to look closer. */
function pickCard(item, priorities) {
  if (!item) return "";
  const margin =
    item.marginCm == null
      ? ""
      : item.marginCm <= 0
        ? `The river was already ${Math.abs(item.marginCm)} cm below that on ${formatShortDay(priorities.issuedAt)}.`
        : `The river was ${item.marginCm} cm above that on ${formatShortDay(priorities.issuedAt)}.`;
  const level =
    item.cutOffCm == null
      ? "The forecast has no cut-off level for it."
      : `Cut off below ${item.cutOffCm} cm. ${margin}`;
  return `<div class="pr-pick pr-tier-${item.tier}" aria-live="polite">
    <p><b>${escapeHtml(item.name)}</b> ${escapeHtml(level)}</p>
    <p class="pr-pick-actions">
      <button type="button" class="pill" data-detail="${escapeHtml(item.id)}">Its forecast</button>
      <button type="button" class="pill" data-on-map="${escapeHtml(item.id)}">See it on the map</button>
    </p>
  </div>`;
}

function sectorsLine(priorities, hubName) {
  if (!priorities.sectors.length) return "";
  const parts = priorities.sectors.slice(0, 3).map(({ wind, count, nearKm, farKm }) => {
    const [near, far] = [Math.round(nearKm), Math.round(farKm)];
    return `<b>${count}</b> to the ${wind} (${near === far ? near : `${near}–${far}`} km)`;
  });
  return `<p class="pr-sectors">From ${escapeHtml(hubName)}: ${parts.join(" · ")}</p>`;
}

/**
 * Fills `container` with the priorities (`prioritiesOf`). `view` holds the picked `tier` and `selectedId`; `map` what
 * the map needs besides (`bounds`, `hub`, `others`, `water`). Handlers: `onTier(id | null)`, `onSelect(id)`,
 * `onDetail(id)` and `onMap(id)`. The list keeps its scroll and the focus stays where it was.
 */
export function renderPriorities(container, priorities, { view = {}, map = {}, hubName, thresholdM = null }, handlers) {
  const { tier = null, selectedId = null } = view;
  const scroll = container.querySelector(".pr-list")?.scrollTop ?? 0;
  const active = container.ownerDocument.activeElement;
  const focused = container.contains(active)
    ? ["priority", "tier", "detail", "onMap"].find((key) => active.dataset?.[key])
    : null;
  const focusedValue = focused ? active.dataset[focused] : null;
  const focusedTag = focused ? active.tagName : null;

  const sentence = headlineOf(priorities, hubName);
  const context = contextOf(priorities);
  const picked = Object.values(priorities.tiers)
    .flat()
    .find((item) => item.id === selectedId);
  const stale = priorities.stale
    ? `<p class="pr-stale" role="note"><b>A test on past data, not today's situation.</b> This forecast was issued on ${formatDay(priorities.issuedAt)}, ${priorities.age} days ago, with only the data of that day.</p>`
    : "";
  const possible =
    priorities.possible && !tier
      ? `<p class="pr-possible">${priorities.possible} more ${plural(priorities.possible, "has", "have")} a 20–50 % chance of being cut off in the next 30 days: keep an eye on the next forecasts.</p>`
      : "";
  container.innerHTML = `${stale}
    <header class="pr-head">
      <h2 class="headline-title"><span class="headline-count ${sentence.count ? "headline-count-alert" : "headline-count-clear"}">${sentence.count}</span> ${sentence.text}</h2>
      <p class="pr-sub">${escapeHtml(sentence.sub)}</p>
      ${context ? `<p class="pr-context">${escapeHtml(context)}</p>` : ""}
    </header>
    <div class="pr-cards" role="group" aria-label="Show one group">${tierCards(priorities, tier, thresholdM)}</div>
    <div class="pr-body">
      <div class="pr-list">${list(priorities, { tier, selectedId })}${possible}</div>
      <div class="pr-where">
        <div class="pr-map-box">
          ${priorityMap({ ...map, items: priorities.focus, selectedId, tier })}
          ${pickCard(picked, priorities)}
        </div>
        ${sectorsLine(priorities, hubName)}
      </div>
    </div>`;

  const on = (selector, handle) =>
    container.querySelectorAll(selector).forEach((element) => {
      element.addEventListener("click", () => handle(element));
      // SVG groups are not buttons to the browser: Enter and the space bar are theirs to answer
      if (element.tagName.toLowerCase() === "g") {
        element.addEventListener("keydown", (event) => {
          if (event.key !== "Enter" && event.key !== " ") return;
          event.preventDefault();
          handle(element);
        });
      }
    });
  on("[data-tier]", (element) => handlers.onTier(element.dataset.tier === tier ? null : element.dataset.tier));
  on("[data-priority]", (element) => handlers.onSelect(element.dataset.priority));
  on("[data-detail]", (element) => handlers.onDetail(element.dataset.detail));
  on("[data-on-map]", (element) => handlers.onMap(element.dataset.onMap));

  const listElement = container.querySelector(".pr-list");
  if (listElement) listElement.scrollTop = scroll;
  if (focused) {
    const again = [...container.querySelectorAll(focusedTag.toLowerCase())].find(
      (element) => element.dataset?.[focused] === focusedValue,
    );
    again?.focus?.({ preventScroll: true });
  }
}
