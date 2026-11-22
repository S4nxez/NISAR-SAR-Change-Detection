// The forecast of one community, in detail: what is expected of it in a sentence, the river against its levels with
// every radar pass on it, how likely each thing is and what the radar saw. Why it is (or isn't) among the priorities.
import { escapeHtml, formatDay, formatShortDay, widthClassLabel } from "../format.js";
import { TIERS, chanceText } from "../priorities.js";
import { KIND_LABELS, STATUSES, foundRoute } from "../status.js";
import { lastLinked } from "./dossier.js";
import { glyph } from "./glyph.js";
import { renderLevelForecastChart } from "./levelForecastChart.js";

const days = (count) => `${count} ${count === 1 ? "day" : "days"}`;

/** What the tier of a community is called in its title. */
export function verdictOf(item) {
  if (item.tier === "cut") return "Cut off";
  if (item.tier === "narrowing") return "Route narrowing";
  if (!item.tier) return "No cut-off expected";
  return `Cut off expected: ${TIERS.find((tier) => tier.id === item.tier).label.toLowerCase()}`;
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
      const lost = item.status === "at_risk" && !foundRoute(item);
      const seen = lost ? "No route, to confirm" : (STATUSES[item.status]?.label ?? item.status);
      return {
        date: item.acquiredOn,
        cm: levels.get(item.acquiredOn),
        status: item.status,
        label: `${formatDay(item.acquiredOn)}: ${seen}, river at ${Math.round(levels.get(item.acquiredOn))} cm`,
      };
    });
}

const fact = (label, value, small = "") =>
  `<div><dt class="telemetry">${escapeHtml(label)}</dt><dd>${value}${small ? `<small>${escapeHtml(small)}</small>` : ""}</dd></div>`;
const centimetres = (cm) => (cm == null ? "—" : `${Math.round(cm)} cm`);

function chanceRow(label, item, field, tone) {
  const cells = item.chances
    .map(
      (value) =>
        `<td><span class="pr-chance" style="--p: ${(value[field] ?? 0).toFixed(2)}">${chanceText(value[field])}</span></td>`,
    )
    .join("");
  return `<tr class="cf-chance-${tone}"><th scope="row">${label}</th>${cells}</tr>`;
}

function facts(item, { history, priorities, hubName, thresholdM, classesM }) {
  const { radarDay, issuedAt, levelCm } = priorities;
  const margin =
    item.marginCm == null
      ? ""
      : item.marginCm === 0
        ? "at its cut-off level"
        : `${Math.abs(item.marginCm)} cm ${item.marginCm > 0 ? "above" : "below"} its cut-off level`;
  const latest = (history?.assessments ?? []).filter((entry) => entry.status !== "no_data").at(-1) ?? null;
  const linked = history && latest ? lastLinked(history.assessments, latest.acquiredOn) : null;
  const status = item.radarStatus && STATUSES[item.radarStatus] ? item.radarStatus : null;
  const below = item.marginCm != null && item.marginCm <= 0;
  return [
    fact("Cut off below", centimetres(item.cutOffCm)),
    fact(thresholdM ? `Under ${thresholdM} m wide below` : "Narrow route below", centimetres(item.atRiskCm)),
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
    status && radarDay
      ? fact(
          `Radar of ${formatShortDay(radarDay)}`,
          `<span class="cf-status">${glyph(status, 11)}${STATUSES[status].label}</span>`,
        )
      : "",
    latest
      ? fact(
          "Narrowest point of the route",
          escapeHtml(widthClassLabel(latest.routeWidthM, latest.status, classesM, latest.reason)),
          `on ${formatShortDay(latest.acquiredOn)}`,
        )
      : "",
    latest ? fact(`Last linked to ${hubName}`, linked ? formatDay(linked.acquiredOn) : "not on record") : "",
  ].join("");
}

/**
 * Fills `container` with the forecast of `item` (one of the priorities' `all`). `context` brings the `report`, the
 * `priorities` it comes from, the community's `history` (null while it loads), the `levels` of the radar passes by day
 * and what the page calls things (`hubName`, `thresholdM`, `classesM`). `onMap(id)` hears of the way to the map.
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
        <figcaption class="telemetry">The river, its levels and what the radar saw on each pass</figcaption>
        <div class="cf-chart"></div>
      </figure>
      <aside class="cf-facts">
        <table class="cf-chances">
          <thead><tr><th scope="col">Chance on that day</th>${priorities.horizons
            .map((horizon) => `<th scope="col">${horizon.days} d<small>${formatShortDay(horizon.date)}</small></th>`)
            .join("")}</tr></thead>
          <tbody>${chanceRow("Cut off", item, "isolated", "cut")}${chanceRow("Narrow or cut off", item, "atRisk", "narrow")}</tbody>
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
