// The dossier of the selected community on the pass on screen, with its route on every evaluated pass: the content of
// the card that opens on the map next to it.
import { escapeHtml, formatDay, widthClassLabel } from "../format.js";
import { hasText, t } from "../i18n.js";
import { MARKS, foundRoute, isUnconfirmedLoss, kindLabel, markOf, markOfAssessment, statusOf } from "../status.js";
import { glyph } from "./glyph.js";

/**
 * A bar's height (%) for an assessment: from 16 % for the narrowest width class to 100 % for the widest, and 10 % when
 * the pass found no route or didn't see the community.
 */
export function barHeight(assessment, classesM) {
  if (assessment.routeWidthM == null) return 10;
  const levels = [0, ...[...classesM].sort((a, b) => a - b)];
  const rank = Math.max(0, levels.indexOf(assessment.routeWidthM));
  return levels.length < 2 ? 100 : Math.round(16 + (rank / (levels.length - 1)) * 84);
}

/** Why a place isn't monitored, in the page's words when the reason is one it knows. */
function exclusionText(reason) {
  const code = String(reason ?? "").toLowerCase();
  if (code.includes("inland") || code.includes("no_water") || code.includes("not_river")) {
    return t("dossier.inland");
  }
  if (code.includes("unresolv") || code.includes("narrow") || code.includes("resolution")) {
    return t("dossier.unresolved");
  }
  return t("dossier.notMonitored");
}

/** Where a route is measured from, by the API's boarding point `source`: in words when it is a known one. */
export function boardingText(source) {
  if (source == null) return t("dossier.placeItself");
  return hasText(`boarding.${source}`) ? t(`boarding.${source}`) : source;
}

/** The latest pass up to `day` on which the community still had a route, or null. */
export function lastLinked(assessments, day) {
  return [...assessments].reverse().find((item) => item.acquiredOn <= day && foundRoute(item)) ?? null;
}

function historyBars(history, passId, classesM) {
  const assessments = history?.assessments ?? [];
  if (assessments.length === 0) return "";
  const bars = assessments
    .map((item) => {
      const mark = markOfAssessment(item);
      const label = `${formatDay(item.acquiredOn)}: ${MARKS[mark].label}, ${widthClassLabel(item.routeWidthM, item.status, classesM, item.reason)}`;
      return `<li class="history-bar history-${mark}${item.passId === passId ? " is-current" : ""}" style="--h:${barHeight(item, classesM)}%" title="${escapeHtml(label)}"><span class="visually-hidden">${escapeHtml(label)}</span></li>`;
    })
    .join("");
  return `<div class="history">
    <p class="telemetry">${t("dossier.history")}</p>
    <ol class="history-bars">${bars}</ol>
    <p class="history-dates telemetry"><span>${formatDay(assessments[0].acquiredOn)}</span><span>${formatDay(assessments.at(-1).acquiredOn)}</span></p>
  </div>`;
}

/**
 * Renders the dossier. `community` is the selected one as the pass on screen saw it and `history` its card (null while
 * loading or when it failed).
 */
export function renderDossier(container, { community, history, passId, hubName, classesM = [], forecast = false }) {
  const status = statusOf(community);
  const latest = community.latest;
  const name = `<h3 class="dossier-name">${escapeHtml(community.name)}</h3>`;
  if (history && history.monitored === false) {
    container.innerHTML = `${name}<p class="dossier-copy">${escapeHtml(exclusionText(history.exclusionReason))}</p>`;
    return;
  }
  const day = latest?.acquiredOn;
  const lost = isUnconfirmedLoss(community);
  const statusLine = !day
    ? t("dossier.notAssessed")
    : lost
      ? t("dossier.lostOn", { day: formatDay(day) })
      : t("dossier.statusOn", { status: MARKS[status].label, day: formatDay(day) });
  const unconfirmed = lost ? `<p class="dossier-warning">${t("dossier.unconfirmed")}</p>` : "";
  const linked = day && history ? lastLinked(history.assessments ?? [], day) : null;
  const linkedText = !history
    ? null
    : foundRoute(latest)
      ? t("dossier.onThisPass")
      : linked
        ? formatDay(linked.acquiredOn)
        : t("common.notOnRecord");
  const facts = [
    [t("dossier.narrowest"), widthClassLabel(latest?.routeWidthM ?? null, status, classesM, latest?.reason)],
    linkedText ? [t("common.lastLinked", { hub: hubName }), linkedText] : null,
    [t("dossier.measuredFrom"), boardingText(community.boardingSource)],
    [t("dossier.type"), kindLabel(community.kind)],
  ]
    .filter(Boolean)
    .map(([label, value]) => `<div><dt class="telemetry">${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`)
    .join("");

  container.innerHTML = `${name}
    <p class="dossier-status">${glyph(markOf(community), 11)}<span>${escapeHtml(statusLine)}</span></p>
    ${unconfirmed}
    <dl class="dossier-facts">${facts}</dl>
    ${historyBars(history, passId, classesM)}
    ${forecast ? `<p class="dossier-actions"><button type="button" class="pill" data-forecast="${escapeHtml(community.id)}">${t("dossier.seeForecast")}</button></p>` : ""}`;
}
