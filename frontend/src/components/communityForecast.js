// The forecast of one community, in detail: what is expected of it in a sentence, the river against its cut-off level
// with every radar pass on it, how likely it is to be cut off and what the radar saw. How wide the
// route is stays out: it only shows as the radar's mark of at risk.
import { escapeHtml, formatDay, formatShortDay } from "../format.js";
import { TIERS, chanceText } from "../priorities.js";
import { KIND_LABELS, MARKS, markOfAssessment } from "../status.js";
import { lastLinked } from "./dossier.js";
import { glyph } from "./glyph.js";
import { renderLevelForecastChart } from "./levelForecastChart.js";

const days = (count) => `${count} ${count === 1 ? "day" : "days"}`;

/** What the tier of a community is called in its title. */
export function verdictOf(item) {
  if (item.tier === "cut") return "Cut off";
  const tier = TIERS.find(({ id }) => id === item.tier);
  return tier ? `Cut off expected: ${tier.label.toLowerCase()}` : "No cut-off expected";
}

/** When the river is forecast back over a community's cut-off level, as the end of a sentence. */
function backText(item, forecastEnd) {
  if (item.untilDate)
    return `which the forecast expects around ${formatDay(item.untilDate)}, in ${days(item.untilDays)}`;
  if (item.untilBeyond && forecastEnd)
    return `which the forecast doesn't expect before ${formatDay(forecastEnd)}, when it ends`;
  return "and the forecast doesn't say when";
}

/** What is expected of a community and why, in a few plain sentences. */
export function outlookText(item, { issuedAt, radarDay = null, forecastEnd = null }) {
  const { cutOffCm, marginCm } = item;
  const on = formatShortDay(issuedAt);
  const below = marginCm != null && marginCm <= 0;
  if (item.tier === "cut") {
    const seen = `The radar of ${formatDay(radarDay)} saw no water route.`;
    if (cutOffCm == null)
      return `${seen} The forecast has no level at which it loses its route, so it can't say until when.`;
    if (marginCm == null) return `${seen} Its cut-off level is ${cutOffCm} cm.`;
    if (!below) {
      return `${seen} By ${on} the river was ${marginCm} cm above its cut-off level (${cutOffCm} cm): it may have its route back.`;
    }
    return `${seen} The river has to rise ${Math.abs(marginCm)} cm to its cut-off level (${cutOffCm} cm), ${backText(item, forecastEnd)}.`;
  }
  let route = "";
  if (radarDay && item.radarStatus === "no_data") route = ` The radar of ${formatDay(radarDay)} didn't cover it.`;
  else if (radarDay && item.radarRoute != null) {
    const seen = item.radarRoute ? "still saw a route" : "saw no route, still to be confirmed";
    route = ` The radar of ${formatDay(radarDay)} ${seen}.`;
  }
  if (cutOffCm == null) return `The forecast has no river level at which it loses its route.${route}`;
  if (marginCm == null) return `It loses its route below ${cutOffCm} cm.${route}`;
  if (below) {
    const by = marginCm === 0 ? "at" : `${Math.abs(marginCm)} cm below`;
    return `On ${on} the river was ${by} its cut-off level (${cutOffCm} cm), so it may be cut off already. It has to rise over it, ${backText(item, forecastEnd)}.${route}`;
  }
  if (item.cutoffDate) {
    const when = item.inDays <= 1 ? "any day now" : `around ${formatDay(item.cutoffDate)}, in ${days(item.inDays)}`;
    return `The river has to fall ${marginCm} cm to its cut-off level (${cutOffCm} cm), which the forecast expects ${when}.${route}`;
  }
  return `The river was ${marginCm} cm above its cut-off level (${cutOffCm} cm) on ${on}, and the forecast doesn't take it there.${route}`;
}

/** The radar passes of a community's history to draw on the river: the day, its level and what was seen, in words. */
export function radarPoints(history, levels) {
  return (history?.assessments ?? [])
    .filter((item) => levels.has(item.acquiredOn))
    .map((item) => {
      const mark = markOfAssessment(item);
      return {
        date: item.acquiredOn,
        cm: levels.get(item.acquiredOn),
        mark,
        label: `${formatDay(item.acquiredOn)}: ${MARKS[mark].label}, river at ${Math.round(levels.get(item.acquiredOn))} cm`,
      };
    });
}

/**
 * The likely range of a cut-off level (its 10-90 % range): "likely 820–880 cm", or "likely up to 880 cm" when the low
 * end is "never" (below every level of the record); null without a range.
 */
export function rangeText(range) {
  const [low, high] = Array.isArray(range) ? range : [null, null];
  if (high == null) return null;
  if (low == null) return `likely up to ${Math.round(high)} cm`;
  if (Math.round(low) === Math.round(high)) return `likely ${Math.round(high)} cm`;
  return `likely ${Math.round(low)}–${Math.round(high)} cm`;
}

const counted = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/**
 * What a cut-off level rests on: the river twin, and the radar observations that moved it ("The river twin, 3 NISAR
 * passes and 12 Sentinel-1 scenes"); null for a report without the counts.
 */
export function evidenceText(observations) {
  if (!observations) return null;
  const parts = [];
  if (observations.nisar) parts.push(counted(observations.nisar, "NISAR pass", "NISAR passes"));
  if (observations.sentinel1) parts.push(counted(observations.sentinel1, "Sentinel-1 scene", "Sentinel-1 scenes"));
  if (!parts.length) return "The river twin alone: no radar pass has judged it yet";
  return parts.length === 1 ? `The river twin and ${parts[0]}` : `The river twin, ${parts[0]} and ${parts[1]}`;
}

const fact = (label, value, small = "") =>
  `<div><dt class="telemetry">${escapeHtml(label)}</dt><dd>${value}${small ? `<small>${escapeHtml(small)}</small>` : ""}</dd></div>`;
const centimetres = (cm) => (cm == null ? "—" : `${Math.round(cm)} cm`);

function chanceRow(item) {
  const cells = item.chances
    .map(
      ({ isolated }) =>
        `<td><span class="pr-chance" style="--p: ${(isolated ?? 0).toFixed(2)}">${chanceText(isolated)}</span></td>`,
    )
    .join("");
  return `<tr><th scope="row">Cut off</th>${cells}</tr>`;
}

function facts(item, { history, priorities, hubName }) {
  const { radarDay, issuedAt, levelCm } = priorities;
  const margin =
    item.marginCm == null
      ? ""
      : item.marginCm === 0
        ? "at its cut-off level"
        : `${Math.abs(item.marginCm)} cm ${item.marginCm > 0 ? "above" : "below"} its cut-off level`;
  const latest = (history?.assessments ?? []).filter((entry) => entry.status !== "no_data").at(-1) ?? null;
  const linked = history && latest ? lastLinked(history.assessments, latest.acquiredOn) : null;
  const below = item.marginCm != null && item.marginCm <= 0;
  const { radarMark } = item;
  const evidence = evidenceText(item.observations);
  return [
    fact("Cut off below", centimetres(item.cutOffCm), rangeText(item.cutOffRange) ?? ""),
    evidence ? fact("Cut-off level from", escapeHtml(evidence)) : "",
    fact(`River on ${formatShortDay(issuedAt)}`, centimetres(levelCm), margin),
    below && (item.untilDate || item.untilBeyond)
      ? fact(
          "Over its cut-off level",
          item.untilDate ? `~ ${formatShortDay(item.untilDate)}` : `After ${formatShortDay(priorities.forecastEnd)}`,
          item.untilDate ? `in ${days(item.untilDays)}` : "past the forecast",
        )
      : item.cutoffDate
        ? fact(
            "Cut off expected",
            `~ ${formatShortDay(item.cutoffDate)}`,
            item.inDays <= 1 ? "any day" : `in ${days(item.inDays)}`,
          )
        : fact("Cut off expected", "No"),
    radarMark && radarDay
      ? fact(
          `Radar of ${formatShortDay(radarDay)}`,
          `<span class="cf-status">${glyph(radarMark, 11)}${MARKS[radarMark].label}</span>`,
        )
      : "",
    latest ? fact(`Last linked to ${hubName}`, linked ? formatDay(linked.acquiredOn) : "not on record") : "",
  ].join("");
}

/**
 * Fills `container` with the forecast of `item` (one of the priorities' `all`). `context` brings the `report`, the
 * `priorities` it comes from, the community's `history` (null while it loads), the `levels` of the radar passes by day
 * and the hub's name (`hubName`). `onMap(id)` hears of the way to the map.
 */
export function renderCommunityForecast(container, item, context, { onMap = () => {} } = {}) {
  if (!item) {
    container.innerHTML = '<p class="ew-empty">No community in this forecast.</p>';
    return;
  }
  const { report, priorities, history, levels, hubName } = context;
  const kind = KIND_LABELS[item.kind] ?? "Community";
  const where = item.place ? `${kind} · ${Math.round(item.place.km)} km ${item.place.wind} of ${hubName}` : kind;
  container.innerHTML = `
    <header class="cf-head pr-tier-${item.tier ?? "none"}">
      <p class="cf-title"><b class="cf-name">${escapeHtml(item.name)}</b> <span class="cf-where">${escapeHtml(where)}</span> <span class="cf-verdict">${verdictOf(item)}</span> <button type="button" class="pill cf-on-map" data-on-map="${escapeHtml(item.id)}">See it on the map</button></p>
      <p class="cf-outlook">${escapeHtml(outlookText(item, priorities))}</p>
    </header>
    <div class="cf-body">
      <figure class="cf-figure">
        <figcaption class="telemetry">The river, its cut-off level and what the radar saw on each pass</figcaption>
        <div class="cf-chart"></div>
      </figure>
      <aside class="cf-facts">
        <table class="cf-chances">
          <thead><tr><th scope="col">Chance on that day</th>${priorities.horizons
            .map((horizon) => `<th scope="col">${horizon.days} d<small>${formatShortDay(horizon.date)}</small></th>`)
            .join("")}</tr></thead>
          <tbody>${chanceRow(item)}</tbody>
        </table>
        <dl class="cf-list">${facts(item, context)}</dl>
      </aside>
    </div>`;
  const community = report.communities.find((entry) => entry.community_id === item.id) ?? null;
  renderLevelForecastChart(container.querySelector(".cf-chart"), report, {
    community,
    radar: radarPoints(history, levels),
  });
  container.querySelector("[data-on-map]").addEventListener("click", () => onMap(item.id));
}
