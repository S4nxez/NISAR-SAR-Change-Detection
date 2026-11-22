// The first view of the forecast tab: where to put the focus and the resources, at one glance. How many communities need
// attention and by when, then one group at a time, whole on the screen without scrolling: who they are in order, how
// sure the forecast is, what the radar last saw, and where they are.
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
  const { levelCm, issuedAt, horizons, tiers, radarDay } = priorities;
  const ahead = horizons.at(-1);
  const parts = [];
  if (levelCm != null && ahead.levelCm != null) {
    const change = ahead.levelCm - levelCm;
    const trend = Math.abs(change) < STEADY_CM ? "holding at" : change > 0 ? "rising to" : "falling to";
    parts.push(
      `The river was at ${Math.round(levelCm)} cm on ${formatShortDay(issuedAt)}, ${trend} ~${Math.round(ahead.levelCm)} cm by ${formatShortDay(ahead.date)}.`,
    );
  }
  const expected = [...tiers.week, ...tiers.fortnight, ...tiers.month].filter((item) => item.radarRoute != null);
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
    const out = count === 0 && tier.id !== active;
    return `<button type="button" class="pr-card pr-tier-${tier.id}" data-tier="${tier.id}" aria-pressed="${tier.id === active}"${out ? " disabled" : ""}>
      <span class="pr-card-label">${tier.label}</span>
      <span class="pr-card-count">${count}</span>
      <span class="pr-card-note">${escapeHtml(tierNote(tier, priorities, thresholdM))}</span>
    </button>`;
  }).join("");
}

// How a group is laid out to fit: the least height of a row, the most it is worth, the height from which a single column
// reads better than two, how many columns at most and the least width of one
const ROW_MIN = 30;
const ROW_MAX = 54;
const ROW_EASY = 40;
const COLUMNS_MAX = 4;
const COLUMN_MIN = 225;
// What a row says, by the width of its column: everything, all but the words that repeat, or the essential
const FULL = 1;
const HALF = 2;
const TIGHT = 3;
const densityOf = (width) => (width >= 640 ? FULL : width >= 500 ? HALF : TIGHT);

/**
 * The columns, rows per column, row height and density that show `count` rows in a box without scrolling, and how many fit on a
 * page when not all of them do. A box without a size (a page that scrolls, a hidden tab) takes a single column, whole.
 */
export function layoutOf(count, width, height) {
  if (!height || !width)
    return { columns: 1, rows: Math.max(1, count), perPage: Infinity, rowHeight: 44, density: FULL };
  const most = Math.max(1, Math.floor(height / ROW_MIN));
  const widest = Math.min(COLUMNS_MAX, Math.max(1, Math.floor(width / COLUMN_MIN)));
  const possible = Array.from({ length: widest }, (_, index) => index + 1);
  const columns =
    possible.find((number) => (number === 1 ? count * ROW_EASY <= height : count <= number * most)) ?? possible.at(-1);
  const rows = Math.min(most, Math.max(1, Math.ceil(count / columns)));
  return {
    columns,
    rows,
    perPage: columns * most,
    rowHeight: Math.min(ROW_MAX, Math.max(ROW_MIN, Math.floor(height / rows))),
    density: densityOf(width / columns),
  };
}

/** When a community is expected to be cut off, or for how long it is expected to stay so. */
function whenOf(item, priorities) {
  if (item.tier === "cut") {
    if (item.untilDate) return { main: `Until ~ ${formatShortDay(item.untilDate)}`, small: `${item.untilDays} days` };
    if (item.untilBeyond) return { main: `After ${formatShortDay(priorities.forecastEnd)}`, small: "or later" };
    return { main: "Unknown", small: "" };
  }
  if (item.tier === "narrowing") return { main: "Narrow route", small: "" };
  const small = item.cutoffDate ? `~ ${formatShortDay(item.cutoffDate)}` : "";
  if (item.inDays == null) return { main: "Expected", small };
  return { main: item.inDays <= 1 ? "Any day" : `In ${item.inDays} days`, small };
}

function chanceCells(item, days = null) {
  const field = item.tier === "narrowing" ? "atRisk" : "isolated";
  return item.chances
    .filter((value) => days == null || value.days === days)
    .map(
      (value) =>
        `<span class="pr-chance" style="--p: ${(value[field] ?? 0).toFixed(2)}">${chanceText(value[field])}</span>`,
    )
    .join("");
}

/** The one chance a narrow column has room for: at the group's own horizon; a group already cut off, at the last. */
const soleHorizon = (item) => (item.tier === "cut" ? 30 : (TIERS.find((tier) => tier.id === item.tier)?.days ?? 30));

function row(item, { selectedId, priorities, density }) {
  const where = item.place ? `${Math.round(item.place.km)} km ${item.place.wind}` : "";
  const kind = density === FULL ? (KIND_LABELS[item.kind] ?? "Community") : "";
  const status = item.radarStatus && STATUSES[item.radarStatus] ? item.radarStatus : null;
  const radar =
    status && priorities.radarDay
      ? `<span class="pr-radar" title="${STATUSES[status].label} on the radar, ${formatDay(priorities.radarDay)}">${glyph(status, 10)}${
          density === FULL ? STATUSES[status].label : `<span class="visually-hidden">${STATUSES[status].label}</span>`
        }</span>`
      : '<span class="pr-radar"></span>';
  const when = whenOf(item, priorities);
  const whenCell =
    density <= HALF || item.tier === "cut"
      ? `<span class="pr-when">${when.main}${when.small && density === FULL ? ` <small>${when.small}</small>` : ""}</span>`
      : "";
  const chances =
    density <= HALF
      ? chanceCells(item)
      : item.tier === "cut"
        ? ""
        : chanceCells(item, item.tier === "narrowing" ? null : soleHorizon(item)).split("</span>")[0] + "</span>";
  return `<li><button type="button" class="pr-row${item.id === selectedId ? " is-selected" : ""}" data-priority="${escapeHtml(item.id)}" aria-pressed="${item.id === selectedId}">
    <span class="pr-rank">${item.rank}</span>
    <span class="pr-name"><b title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</b> <small>${[kind, where].filter(Boolean).join(" · ")}</small></span>
    ${whenCell}
    ${chances ? `<span class="pr-chances">${chances}</span>` : ""}
    ${radar}
  </button></li>`;
}

function head(tier, density, radarDay) {
  const when = density <= HALF || tier === "cut" ? `<span>${tier === "cut" ? "No route" : "When"}</span>` : "";
  const sole = tier === "cut" ? "" : `<span class="pr-chances"><span>Chance</span></span>`;
  const chances =
    density <= HALF ? '<span class="pr-chances"><span>7 d</span><span>14 d</span><span>30 d</span></span>' : sole;
  const radar = density === FULL && radarDay ? `Radar ${formatShortDay(radarDay)}` : "";
  return `<div class="pr-head-row telemetry" aria-hidden="true"><span></span><span>Community</span>${when}${chances}<span>${radar}</span></div>`;
}

/** How a group is sorted, in words. */
function orderOf(tier) {
  if (tier === "cut") return "longest to stay without a route first, as the river is forecast";
  if (tier === "narrowing") return "most likely to be left with a narrow route first";
  return "most likely to be cut off first";
}

/** The rows of the page of a group, in columns read downwards. */
function columnsOf(items, layout, page, { tier, selectedId, priorities }) {
  const { density } = layout;
  const shown = layout.perPage === Infinity ? items : items.slice(page * layout.perPage, (page + 1) * layout.perPage);
  const perColumn = layout.perPage === Infinity ? shown.length : layout.rows;
  const columns = [];
  for (let start = 0; start < shown.length; start += perColumn) {
    const rows = shown.slice(start, start + perColumn).map((item) => row(item, { selectedId, priorities, density }));
    columns.push(`<div class="pr-column">${head(tier, density, priorities.radarDay)}<ol>${rows.join("")}</ol></div>`);
  }
  return columns.join("");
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

function sectorsLine(sectors, hubName) {
  if (!sectors.length) return "";
  const parts = sectors.slice(0, 3).map(({ wind, count, nearKm, farKm }) => {
    const [near, far] = [Math.round(nearKm), Math.round(farKm)];
    return `<b>${count}</b> to the ${wind} (${near === far ? near : `${near}–${far}`} km)`;
  });
  return `<p class="pr-sectors">From ${escapeHtml(hubName)}: ${parts.join(" · ")}</p>`;
}

/**
 * Fills `container` with the priorities (`prioritiesOf`). `view` holds the group shown (`tier`), its `page` and the
 * community picked (`selectedId`); `map` what the map needs besides (`bounds`, `hub`, `places`, `water`). Handlers:
 * `onTier(id)`, `onPage(number)`, `onSelect(id)`, `onDetail(id)` and `onMap(id)`. The focus stays where it was.
 */
export function renderPriorities(container, priorities, { view = {}, map = {}, hubName, thresholdM = null }, handlers) {
  const { tier = "week", selectedId = null } = view;
  const active = container.ownerDocument.activeElement;
  const focused = container.contains(active)
    ? ["priority", "tier", "page", "detail", "onMap"].find((key) => active.dataset?.[key])
    : null;
  const focusedValue = focused ? active.dataset[focused] : null;
  const focusedTag = focused ? active.tagName : null;

  const sentence = headlineOf(priorities, hubName);
  const context = contextOf(priorities);
  const items = priorities.tiers[tier];
  const picked = items.find((item) => item.id === selectedId);
  const inGroup = new Set(items.map((item) => item.id));
  const others = (map.places ?? []).filter((place) => !inGroup.has(place.id));
  const stale = priorities.stale
    ? `<p class="pr-stale" role="note"><b>A test on past data, not today's situation.</b> This forecast was issued on ${formatDay(priorities.issuedAt)}, ${priorities.age} days ago, with only the data of that day.</p>`
    : "";
  const label = TIERS.find((item) => item.id === tier).label;
  const possible =
    priorities.possible && tier !== "narrowing"
      ? `${priorities.possible} more ${plural(priorities.possible, "has", "have")} a 20–50 % chance of being cut off in the next 30 days.`
      : "";
  container.innerHTML = `${stale}
    <header class="pr-head">
      <h2 class="headline-title"><span class="headline-count ${sentence.count ? "headline-count-alert" : "headline-count-clear"}">${sentence.count}</span> ${sentence.text}</h2>
      <p class="pr-sub">${escapeHtml(sentence.sub)}</p>
      ${context ? `<p class="pr-context">${escapeHtml(context)}</p>` : ""}
    </header>
    <div class="pr-cards" role="group" aria-label="Groups">${tierCards(priorities, tier, thresholdM)}</div>
    <div class="pr-body">
      <section class="pr-list pr-tier-${tier}" aria-label="${label}">
        <h3 class="pr-list-title">${label} <small>${orderOf(tier)}${priorities.radarDay ? ` · the shapes are the radar's of ${formatShortDay(priorities.radarDay)}` : ""}</small></h3>
        <div class="pr-grid"></div>
        <p class="pr-list-foot"><span>${possible}</span><span class="pr-pager"></span></p>
      </section>
      <div class="pr-where">
        <div class="pr-map-box">
          ${priorityMap({ ...map, items, others, selectedId })}
          ${pickCard(picked, priorities)}
        </div>
        ${sectorsLine(priorities.sectors[tier], hubName)}
      </div>
    </div>`;

  // Laid out to the room there is once the rest of the page has taken its own
  const grid = container.querySelector(".pr-grid");
  const headHeight = 24;
  const layout = layoutOf(items.length, grid.clientWidth, Math.max(0, grid.clientHeight - headHeight));
  const pages = layout.perPage === Infinity ? 1 : Math.max(1, Math.ceil(items.length / layout.perPage));
  const page = Math.min(view.page ?? 0, pages - 1);
  grid.className = `pr-grid pr-density-${layout.density}`;
  grid.style.setProperty("--columns", layout.columns);
  grid.style.setProperty("--row", `${layout.rowHeight}px`);
  grid.innerHTML = items.length
    ? columnsOf(items, layout, page, { tier, selectedId, priorities })
    : '<p class="ew-empty">No community in this group.</p>';
  if (pages > 1) {
    const from = page * layout.perPage + 1;
    const to = Math.min(items.length, from + layout.perPage - 1);
    container.querySelector(".pr-pager").innerHTML = `
      <button type="button" class="pill" data-page="${page - 1}" aria-label="Previous"${page === 0 ? " disabled" : ""}>‹</button>
      ${from}–${to} of ${items.length}
      <button type="button" class="pill" data-page="${page + 1}" aria-label="Next"${page === pages - 1 ? " disabled" : ""}>›</button>`;
  }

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
  on("[data-tier]", (element) => handlers.onTier(element.dataset.tier));
  on("[data-page]", (element) => handlers.onPage(Number(element.dataset.page)));
  on("[data-priority]", (element) => handlers.onSelect(element.dataset.priority));
  on("[data-detail]", (element) => handlers.onDetail(element.dataset.detail));
  on("[data-on-map]", (element) => handlers.onMap(element.dataset.onMap));

  if (focused) {
    const again = [...container.querySelectorAll(focusedTag.toLowerCase())].find(
      (element) => element.dataset?.[focused] === focusedValue,
    );
    again?.focus?.({ preventScroll: true });
  }
}
