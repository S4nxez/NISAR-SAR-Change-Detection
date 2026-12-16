// The first view of the forecast tab: where to put the focus and the resources, at one glance. How many communities need
// attention and by when, then one group at a time, whole on the screen without scrolling: who they are in order, how
// sure the forecast is, what the radar last saw, and where they are.
import { escapeHtml, formatDay, formatPlace, formatShortDay, formatWind } from "../format.js";
import { t } from "../i18n.js";
import { TIERS, chanceText } from "../priorities.js";
import { MARKS, kindLabel } from "../status.js";
import { glyph } from "./glyph.js";
import { priorityMap } from "./priorityMap.js";

/** The sentence: how many need attention first, and the line under it, when the rest are expected. */
export function headlineOf(priorities, hubName) {
  const { tiers, horizons } = priorities;
  const [week, , month] = horizons;
  const cut = tiers.cut.length;
  const soon = tiers.week.length;
  const later = tiers.fortnight.length + tiers.month.length;
  const count = cut + soon;
  const parts = [];
  if (cut) parts.push(t("priorities.cut", { count: cut }));
  if (soon) parts.push(t("priorities.soon", { count: soon, hub: hubName, date: formatShortDay(week.date) }));
  if (later) parts.push(t("priorities.later", { count: later, date: formatShortDay(month.date) }));
  return {
    count,
    text: t("priorities.attention", { count }),
    sub: parts.length ? `${parts.join(" · ")}.` : t("priorities.none"),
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
    const trend = Math.abs(change) < STEADY_CM ? "holding" : change > 0 ? "rising" : "falling";
    parts.push(
      t("priorities.river", {
        level: Math.round(levelCm),
        date: formatShortDay(issuedAt),
        trend: t(`priorities.trend.${trend}`),
        ahead: Math.round(ahead.levelCm),
        until: formatShortDay(ahead.date),
      }),
    );
  }
  const expected = [...tiers.week, ...tiers.fortnight, ...tiers.month].filter((item) => item.radarRoute != null);
  if (expected.length && radarDay) {
    const linked = expected.filter((item) => item.radarRoute).length;
    parts.push(t("priorities.radarSaw", { date: formatShortDay(radarDay), linked, total: expected.length }));
  }
  return parts.join(" ");
}

/** What a tier's card says under its count. */
function tierNote(tier, priorities) {
  if (tier.id === "cut") {
    return priorities.radarDay
      ? t("priorities.cutNote", { date: formatShortDay(priorities.radarDay) })
      : t("priorities.noRadar");
  }
  const horizon = priorities.horizons.find((item) => item.days === tier.days);
  const level = horizon.levelCm == null ? "" : t("priorities.byLevel", { level: Math.round(horizon.levelCm) });
  return `${t("priorities.by", { date: formatShortDay(horizon.date) })}${level}`;
}

function tierCards(priorities, active) {
  return TIERS.map((tier) => {
    const count = priorities.tiers[tier.id].length;
    const out = count === 0 && tier.id !== active;
    return `<button type="button" class="pr-card pr-tier-${tier.id}" data-tier="${tier.id}" aria-pressed="${tier.id === active}"${out ? " disabled" : ""}>
      <span class="pr-card-label">${tier.label}</span>
      <span class="pr-card-count">${count}</span>
      <span class="pr-card-note">${escapeHtml(tierNote(tier, priorities))}</span>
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
// What a row says, by the width of its column: everything, all but the words that repeat, or the essential. On a
// page that scrolls (a phone) a narrow column says everything too, stacked on three lines (STACKED).
const FULL = 1;
const HALF = 2;
const TIGHT = 3;
const STACKED = 4;
const FULL_WIDTH = 640;
const densityOf = (width) => (width >= FULL_WIDTH ? FULL : width >= 500 ? HALF : TIGHT);
// Phones and the narrow single column, where the priorities map gets its marks a size a finger can pick
const NARROW = "(max-width: 900px)";

/**
 * The columns, rows per column, row height and density that show `count` rows in a box without scrolling, and how many fit on a
 * page when not all of them do. A box without a height (a page that scrolls, a hidden tab) takes a single column, whole:
 * every row says everything, stacked on three lines when the box is narrower than a full row.
 */
export function layoutOf(count, width, height) {
  if (!height || !width) {
    const density = width && width < FULL_WIDTH ? STACKED : FULL;
    return { columns: 1, rows: Math.max(1, count), perPage: Infinity, rowHeight: 44, density };
  }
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
    if (item.untilDate) {
      return {
        main: t("priorities.until", { date: formatShortDay(item.untilDate) }),
        small: t("common.days", { count: item.untilDays }),
      };
    }
    if (item.untilBeyond) {
      return {
        main: t("common.after", { date: formatShortDay(priorities.forecastEnd) }),
        small: t("priorities.orLater"),
      };
    }
    return { main: t("priorities.unknown"), small: "" };
  }
  const small = item.cutoffDate ? t("forecast.approx", { date: formatShortDay(item.cutoffDate) }) : "";
  if (item.inDays == null) return { main: t("priorities.expected"), small };
  return {
    main: item.inDays <= 1 ? t("priorities.anyDay") : t("priorities.inDays", { count: item.inDays }),
    small,
  };
}

function chanceCells(item, days = null) {
  return item.chances
    .filter((value) => days == null || value.days === days)
    .map(
      ({ isolated }) =>
        `<span class="pr-chance" style="--p: ${(isolated ?? 0).toFixed(2)}">${chanceText(isolated)}</span>`,
    )
    .join("");
}

/** The one chance a narrow column has room for: at the group's own horizon. */
const soleHorizon = (item) => TIERS.find((tier) => tier.id === item.tier).days;

function row(item, { selectedId, priorities, density: layoutDensity }) {
  // Stacked, a row says what a full one does
  const density = layoutDensity === STACKED ? FULL : layoutDensity;
  const where = item.place ? formatPlace(item.place) : "";
  const kind = density === FULL ? kindLabel(item.kind) : "";
  const mark = item.radarMark;
  const radar =
    mark && priorities.radarDay
      ? `<span class="pr-radar" title="${t("priorities.onRadar", { status: MARKS[mark].label, date: formatDay(priorities.radarDay) })}">${glyph(mark, 10)}${
          density === FULL ? MARKS[mark].label : `<span class="visually-hidden">${MARKS[mark].label}</span>`
        }</span>`
      : '<span class="pr-radar"></span>';
  const when = whenOf(item, priorities);
  const whenCell =
    density <= HALF || item.tier === "cut"
      ? `<span class="pr-when">${when.main}${when.small && density === FULL ? ` <small>${when.small}</small>` : ""}</span>`
      : "";
  const chances = density <= HALF ? chanceCells(item) : item.tier === "cut" ? "" : chanceCells(item, soleHorizon(item));
  return `<li><button type="button" class="pr-row${item.id === selectedId ? " is-selected" : ""}" data-priority="${escapeHtml(item.id)}" aria-pressed="${item.id === selectedId}">
    <span class="pr-rank">${item.rank}</span>
    <span class="pr-name"><b title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</b> <small>${[kind, where].filter(Boolean).join(" · ")}</small></span>
    ${whenCell}
    ${chances ? `<span class="pr-chances">${chances}</span>` : ""}
    ${radar}
  </button></li>`;
}

function head(tier, layoutDensity, radarDay) {
  const horizons = [7, 14, 30].map((days) => `<span>${t("priorities.head.days", { days })}</span>`).join("");
  if (layoutDensity === STACKED) {
    // The rows name what each figure is, but for the chances: their horizons head their column
    return `<div class="pr-head-row telemetry" aria-hidden="true"><span></span><span>${t("priorities.head.community")}</span><span class="pr-chances">${horizons}</span></div>`;
  }
  const density = layoutDensity;
  const when =
    density <= HALF || tier === "cut"
      ? `<span>${tier === "cut" ? t("priorities.head.noRoute") : t("priorities.head.when")}</span>`
      : "";
  const sole = tier === "cut" ? "" : `<span class="pr-chances"><span>${t("priorities.head.chance")}</span></span>`;
  const chances = density <= HALF ? `<span class="pr-chances">${horizons}</span>` : sole;
  const radar = density === FULL && radarDay ? t("priorities.head.radar", { date: formatShortDay(radarDay) }) : "";
  return `<div class="pr-head-row telemetry" aria-hidden="true"><span></span><span>${t("priorities.head.community")}</span>${when}${chances}<span>${radar}</span></div>`;
}

/** How a group is sorted, in words. */
function orderOf(tier) {
  return tier === "cut" ? t("priorities.order.cut") : t("priorities.order.likely");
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

function sectorsLine(sectors, hubName) {
  if (!sectors.length) return "";
  const parts = sectors.slice(0, 3).map(({ wind, count, nearKm, farKm }) => {
    const [near, far] = [Math.round(nearKm), Math.round(farKm)];
    return t("priorities.sector", {
      number: `<b>${count}</b>`,
      wind: formatWind(wind),
      range: near === far ? near : `${near}–${far}`,
    });
  });
  return `<p class="pr-sectors">${t("priorities.from", { hub: escapeHtml(hubName), sectors: parts.join(" · ") })}</p>`;
}

/**
 * Fills `container` with the priorities (`prioritiesOf`). `view` holds the group shown (`tier`), its `page` and the
 * community seen last (`selectedId`), which is marked; `map` what the map needs besides (`bounds`, `hub`, `places`,
 * `water`). Handlers: `onTier(id)`, `onPage(number)` and `onSelect(id)`, a community picked in the list or on the map.
 * The focus stays where it was.
 */
export function renderPriorities(container, priorities, { view = {}, map = {}, hubName }, handlers) {
  const { tier = "week", selectedId = null } = view;
  const active = container.ownerDocument.activeElement;
  const focused = container.contains(active) ? ["priority", "tier", "page"].find((key) => active.dataset?.[key]) : null;
  const focusedValue = focused ? active.dataset[focused] : null;
  const focusedTag = focused ? active.tagName : null;

  const sentence = headlineOf(priorities, hubName);
  const context = contextOf(priorities);
  const items = priorities.tiers[tier];
  const inGroup = new Set(items.map((item) => item.id));
  const others = (map.places ?? []).filter((place) => !inGroup.has(place.id));
  const stale = priorities.stale
    ? `<p class="pr-stale" role="note"><b>${t("priorities.stale.title")}</b> ${t("priorities.stale.body", { date: formatDay(priorities.issuedAt), count: priorities.age })}</p>`
    : "";
  const label = TIERS.find((item) => item.id === tier).label;
  const possible = priorities.possible ? t("priorities.possible", { count: priorities.possible }) : "";
  container.innerHTML = `${stale}
    <header class="pr-head">
      <h2 class="headline-title"><span class="headline-count ${sentence.count ? "headline-count-alert" : "headline-count-clear"}">${sentence.count}</span> ${sentence.text}</h2>
      <p class="pr-sub">${escapeHtml(sentence.sub)}</p>
      ${context ? `<p class="pr-context">${escapeHtml(context)}</p>` : ""}
    </header>
    <div class="pr-cards" role="group" aria-label="${t("priorities.groups")}">${tierCards(priorities, tier)}</div>
    <div class="pr-body">
      <section class="pr-list pr-tier-${tier}" aria-label="${label}">
        <h3 class="pr-list-title">${label} <small>${orderOf(tier)}${priorities.radarDay ? t("priorities.shapes", { date: formatShortDay(priorities.radarDay) }) : ""}</small></h3>
        <div class="pr-grid"></div>
        <p class="pr-list-foot"><span>${possible}</span><span class="pr-pager"></span></p>
      </section>
      <div class="pr-where">
        <div class="pr-map-box">
          ${priorityMap({ ...map, items, others, selectedId })}
        </div>
        ${sectorsLine(priorities.sectors[tier], hubName)}
      </div>
    </div>`;

  // On a narrow page the map is drawn again once its width is known, with marks a finger can pick and a reader can read
  const win = container.ownerDocument.defaultView;
  const mapBox = container.querySelector(".pr-map-box");
  if (win?.matchMedia?.(NARROW).matches && mapBox.clientWidth) {
    mapBox.innerHTML = priorityMap({ ...map, items, others, selectedId, shownWidth: mapBox.clientWidth });
  }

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
    : `<p class="ew-empty">${t("priorities.emptyGroup")}</p>`;
  if (pages > 1) {
    const from = page * layout.perPage + 1;
    const to = Math.min(items.length, from + layout.perPage - 1);
    container.querySelector(".pr-pager").innerHTML = `
      <button type="button" class="pill" data-page="${page - 1}" aria-label="${t("priorities.previous")}"${page === 0 ? " disabled" : ""}>‹</button>
      ${t("priorities.range", { from, to, total: items.length })}
      <button type="button" class="pill" data-page="${page + 1}" aria-label="${t("priorities.next")}"${page === pages - 1 ? " disabled" : ""}>›</button>`;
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

  if (focused) {
    const again = [...container.querySelectorAll(focusedTag.toLowerCase())].find(
      (element) => element.dataset?.[focused] === focusedValue,
    );
    again?.focus?.({ preventScroll: true });
  }
}
