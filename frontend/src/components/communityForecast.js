// The forecast of one community, in detail: what is expected of it in a sentence, the river against its cut-off level
// with every radar pass on it, how likely it is to be cut off and what the radar saw. How wide the
// route is stays out: it only shows as the radar's mark of at risk.
import { escapeHtml, formatDay, formatShortDay, formatWind } from "../format.js";
import { t } from "../i18n.js";
import { TIERS, chanceText } from "../priorities.js";
import { MARKS, kindLabel, markOfAssessment } from "../status.js";
import { lastLinked } from "./dossier.js";
import { glyph } from "./glyph.js";
import { renderLevelForecastChart } from "./levelForecastChart.js";

const days = (count) => t("common.days", { count });

/** What the tier of a community is called in its title. */
export function verdictOf(item) {
  if (item.tier === "cut") return t("forecast.cut");
  const tier = TIERS.find(({ id }) => id === item.tier);
  return tier ? t("forecast.expected", { tier: tier.label.toLowerCase() }) : t("forecast.notExpected");
}

/** When the river is forecast back over a community's cut-off level, as the end of a sentence. */
function backText(item, forecastEnd) {
  if (item.untilDate) return t("forecast.back.date", { date: formatDay(item.untilDate), days: days(item.untilDays) });
  if (item.untilBeyond && forecastEnd) return t("forecast.back.beyond", { date: formatDay(forecastEnd) });
  return t("forecast.back.unknown");
}

/** What is expected of a community and why, in a few plain sentences. */
export function outlookText(item, { issuedAt, radarDay = null, forecastEnd = null }) {
  const { cutOffCm, marginCm } = item;
  const on = formatShortDay(issuedAt);
  const below = marginCm != null && marginCm <= 0;
  if (item.tier === "cut") {
    const seen = t("forecast.cut.seen", { date: formatDay(radarDay) });
    if (cutOffCm == null) return t("forecast.cut.noLevel", { seen });
    if (marginCm == null) return t("forecast.cut.level", { seen, cutOff: cutOffCm });
    if (!below) return t("forecast.cut.above", { seen, on, margin: marginCm, cutOff: cutOffCm });
    return t("forecast.cut.below", {
      seen,
      rise: Math.abs(marginCm),
      cutOff: cutOffCm,
      back: backText(item, forecastEnd),
    });
  }
  let route = "";
  if (radarDay && item.radarStatus === "no_data") route = t("forecast.route.notCovered", { date: formatDay(radarDay) });
  else if (radarDay && item.radarRoute != null) {
    route = t(item.radarRoute ? "forecast.route.seen" : "forecast.route.unseen", { date: formatDay(radarDay) });
  }
  if (cutOffCm == null) return t("forecast.noLevel", { route });
  if (marginCm == null) return t("forecast.losesBelow", { cutOff: cutOffCm, route });
  if (below) {
    const back = backText(item, forecastEnd);
    if (marginCm === 0) return t("forecast.underAt", { on, cutOff: cutOffCm, back, route });
    return t("forecast.underBelow", { on, below: Math.abs(marginCm), cutOff: cutOffCm, back, route });
  }
  if (item.cutoffDate) {
    const when =
      item.inDays <= 1
        ? t("forecast.fall.anyDay")
        : t("forecast.fall.around", { date: formatDay(item.cutoffDate), days: days(item.inDays) });
    return t("forecast.fall", { margin: marginCm, cutOff: cutOffCm, when, route });
  }
  return t("forecast.steady", { margin: marginCm, cutOff: cutOffCm, on, route });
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
        label: t("forecast.radarPoint", {
          date: formatDay(item.acquiredOn),
          status: MARKS[mark].label,
          level: Math.round(levels.get(item.acquiredOn)),
        }),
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
  if (low == null) return t("forecast.likelyUpTo", { high: Math.round(high) });
  if (Math.round(low) === Math.round(high)) return t("forecast.likelyOne", { high: Math.round(high) });
  return t("forecast.likelyRange", { low: Math.round(low), high: Math.round(high) });
}

/**
 * What a cut-off level rests on: the river twin, and the radar observations that moved it ("The river twin, 3 NISAR
 * passes and 12 Sentinel-1 scenes"); null for a report without the counts.
 */
export function evidenceText(observations) {
  if (!observations) return null;
  const parts = [];
  if (observations.nisar) parts.push(t("forecast.nisarPasses", { count: observations.nisar }));
  if (observations.sentinel1) parts.push(t("forecast.sentinelScenes", { count: observations.sentinel1 }));
  if (!parts.length) return t("forecast.twinAlone");
  return parts.length === 1
    ? t("forecast.twinAnd", { first: parts[0] })
    : t("forecast.twinBoth", { first: parts[0], second: parts[1] });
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
  return `<tr><th scope="row">${t("forecast.cut")}</th>${cells}</tr>`;
}

function facts(item, { history, priorities, hubName }) {
  const { radarDay, issuedAt, levelCm } = priorities;
  const margin =
    item.marginCm == null
      ? ""
      : item.marginCm === 0
        ? t("forecast.atCutOff")
        : t(item.marginCm > 0 ? "forecast.aboveCutOff" : "forecast.belowCutOff", { margin: Math.abs(item.marginCm) });
  const latest = (history?.assessments ?? []).filter((entry) => entry.status !== "no_data").at(-1) ?? null;
  const linked = history && latest ? lastLinked(history.assessments, latest.acquiredOn) : null;
  const below = item.marginCm != null && item.marginCm <= 0;
  const { radarMark } = item;
  const evidence = evidenceText(item.observations);
  return [
    fact(t("forecast.cutOffBelow"), centimetres(item.cutOffCm), rangeText(item.cutOffRange) ?? ""),
    evidence ? fact(t("forecast.cutOffFrom"), escapeHtml(evidence)) : "",
    fact(t("forecast.riverOn", { date: formatShortDay(issuedAt) }), centimetres(levelCm), margin),
    below && (item.untilDate || item.untilBeyond)
      ? fact(
          t("forecast.overCutOff"),
          item.untilDate
            ? t("forecast.approx", { date: formatShortDay(item.untilDate) })
            : t("common.after", { date: formatShortDay(priorities.forecastEnd) }),
          item.untilDate ? t("forecast.inDays", { count: item.untilDays }) : t("forecast.pastForecast"),
        )
      : item.cutoffDate
        ? fact(
            t("forecast.cutOffExpected"),
            t("forecast.approx", { date: formatShortDay(item.cutoffDate) }),
            item.inDays <= 1 ? t("forecast.anyDay") : t("forecast.inDays", { count: item.inDays }),
          )
        : fact(t("forecast.cutOffExpected"), t("forecast.no")),
    radarMark && radarDay
      ? fact(
          t("forecast.radarOf", { date: formatShortDay(radarDay) }),
          `<span class="cf-status">${glyph(radarMark, 11)}${MARKS[radarMark].label}</span>`,
        )
      : "",
    latest
      ? fact(t("common.lastLinked", { hub: hubName }), linked ? formatDay(linked.acquiredOn) : t("common.notOnRecord"))
      : "",
  ].join("");
}

/**
 * Fills `container` with the forecast of `item` (one of the priorities' `all`). `context` brings the `report`, the
 * `priorities` it comes from, the community's `history` (null while it loads), the `levels` of the radar passes by day
 * and the hub's name (`hubName`). `onMap(id)` hears of the way to the map.
 */
export function renderCommunityForecast(container, item, context, { onMap = () => {} } = {}) {
  if (!item) {
    container.innerHTML = `<p class="ew-empty">${t("forecast.empty")}</p>`;
    return;
  }
  const { report, priorities, history, levels, hubName } = context;
  const kind = kindLabel(item.kind);
  const where = item.place
    ? t("place.whereOf", { kind, km: Math.round(item.place.km), wind: formatWind(item.place.wind), hub: hubName })
    : kind;
  container.innerHTML = `
    <header class="cf-head pr-tier-${item.tier ?? "none"}">
      <p class="cf-title"><b class="cf-name">${escapeHtml(item.name)}</b> <span class="cf-where">${escapeHtml(where)}</span> <span class="cf-verdict">${verdictOf(item)}</span> <button type="button" class="pill cf-on-map" data-on-map="${escapeHtml(item.id)}">${t("forecast.onMap")}</button></p>
      <p class="cf-outlook">${escapeHtml(outlookText(item, priorities))}</p>
    </header>
    <div class="cf-body">
      <figure class="cf-figure">
        <figcaption class="telemetry">${t("forecast.figure")}</figcaption>
        <div class="cf-chart"></div>
      </figure>
      <aside class="cf-facts">
        <table class="cf-chances">
          <thead><tr><th scope="col">${t("forecast.chanceOn")}</th>${priorities.horizons
            .map(
              (horizon) =>
                `<th scope="col">${t("priorities.head.days", { days: horizon.days })}<small>${formatShortDay(horizon.date)}</small></th>`,
            )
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
