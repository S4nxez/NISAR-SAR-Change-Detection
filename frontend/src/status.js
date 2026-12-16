// What each connectivity status means on screen. Codes are the API's (`status` of an assessment). A status never
// shows by colour alone: each has its own shape (components/glyph.js), as the API's status table also gives them.
// Their `label` is read in the language on screen.
import { hasText, t } from "./i18n.js";

/** A status or mark whose `label` is the text of `status.<code>` in the language on screen. */
const labelled = (code, look) => ({
  ...look,
  get label() {
    return t(`status.${code}`);
  },
});

export const STATUSES = {
  isolated: labelled("isolated", { shape: "square", color: "#ff6b5b", severity: 0 }),
  at_risk: labelled("at_risk", { shape: "triangle", color: "#f2b544", severity: 1 }),
  connected: labelled("connected", { shape: "circle", color: "#7dd3b0", severity: 2 }),
  no_data: labelled("no_data", { shape: "ring", color: "#5d6a86", severity: 3 }),
};

/** The statuses, most serious first. */
export const STATUS_ORDER = Object.keys(STATUSES).sort((a, b) => STATUSES[a].severity - STATUSES[b].severity);

/** The mark of a route lost on this pass only: at risk until the next pass confirms it, but told apart on screen. */
export const LOST_MARK = "lost";

/**
 * Everything drawn as a status: the statuses, and the loss still to confirm. That one is counted as at risk, as the
 * API does, but it found no route: it looks like isolated, hollow.
 */
export const MARKS = {
  ...STATUSES,
  [LOST_MARK]: labelled(LOST_MARK, { shape: "frame", color: STATUSES.isolated.color, severity: 0.5 }),
};

/** What a kind of place (the API's `kind`) is called; an unknown or missing kind is a community. */
export function kindLabel(kind) {
  return kind && hasText(`kind.${kind}`) ? t(`kind.${kind}`) : t("kind.other");
}

/** The status code of a community: its latest assessment's, or no_data if it was never assessed. */
export function statusOf(community) {
  return community.latest?.status ?? "no_data";
}

/** How an assessment is drawn: its status, or a loss still to confirm. */
export function markOfAssessment(assessment) {
  if (assessment?.status === "at_risk" && assessment.reason === "no_route_unconfirmed") return LOST_MARK;
  return STATUSES[assessment?.status] ? assessment.status : "no_data";
}

/** How a community is drawn: as its latest assessment. */
export const markOf = (community) => markOfAssessment(community.latest);

/** A route lost on this pass only: counted as at risk until the next pass confirms it. */
export const isUnconfirmedLoss = (community) => markOf(community) === LOST_MARK;

/** Whether an assessment found a route to the hub. A loss still to confirm counts as at risk, but found none. */
export const foundRoute = (assessment) => ["connected", "at_risk"].includes(markOfAssessment(assessment));

/**
 * The most serious first (isolated, at risk, connected, no data), then the narrowest route, then by name. A missing
 * width sorts before every width: within a status it means no route at all.
 */
export function bySeverity(communities) {
  const width = (community) => community.latest?.routeWidthM ?? -1;
  return [...communities].sort(
    (a, b) =>
      STATUSES[statusOf(a)].severity - STATUSES[statusOf(b)].severity ||
      width(a) - width(b) ||
      a.name.localeCompare(b.name),
  );
}

/** How many communities are in each status. */
export function countByStatus(communities) {
  const counts = Object.fromEntries(Object.keys(STATUSES).map((status) => [status, 0]));
  for (const community of communities) counts[statusOf(community)] += 1;
  return counts;
}

/** The latest assessment that saw the community (the backend's rule, for the demo data). */
export function latestKnown(assessments) {
  return [...assessments].reverse().find((item) => item.status !== "no_data") ?? assessments.at(-1) ?? null;
}
