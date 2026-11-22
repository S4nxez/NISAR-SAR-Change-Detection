// Where to look first: the early warning (CONTRACTS.md, early_warning.json) read as priorities. Every monitored community
// is put in the first tier it meets: already cut off (the radar saw it so on the last pass before the forecast), then
// likely to be within 7, 8 to 14 or 15 to 30 days, then likely to be left with a narrow route only. Plain data, no DOM.
import { addDays, daysBetween } from "./format.js";
import { foundRoute, statusOf } from "./status.js";

/** From this chance on a community is expected to be cut off (or at risk) within a horizon. */
export const LIKELY = 0.5;
/** Below LIKELY and from this chance on it is possible: counted, not listed. */
export const POSSIBLE = 0.2;
/** A forecast older than this no longer says anything about the coming days. */
export const STALE_AFTER_DAYS = 10;

export const HORIZONS = [7, 14, 30];

/** The tiers, most urgent first. `days` is the horizon a tier is read at; `focus` ones are ranked and mapped. */
export const TIERS = [
  { id: "cut", label: "Already cut off", days: 0, focus: true },
  { id: "week", label: "Within 7 days", days: 7, focus: true },
  { id: "fortnight", label: "8 to 14 days", days: 14, focus: true },
  { id: "month", label: "15 to 30 days", days: 30, focus: true },
  { id: "narrowing", label: "Route narrowing", days: 30, focus: false },
];

const EARTH_RADIUS_KM = 6371;
const WINDS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const radians = (degrees) => (degrees * Math.PI) / 180;

const chance = (community, days, field) =>
  (community.warnings ?? []).find((warning) => warning.horizon_days === days)?.[field] ?? null;

/** The highest of a community's chances over the horizons: a rising river makes the first one the worst. */
const worst = (community, field) => Math.max(...HORIZONS.map((days) => chance(community, days, field) ?? 0));

/** The tier of a community, or null when nothing is expected of it within 30 days. */
export function tierOf(community, radarStatus = null) {
  if (radarStatus === "isolated") return "cut";
  for (const tier of TIERS) {
    if (tier.days > 0 && tier.focus && (chance(community, tier.days, "p_isolated") ?? 0) >= LIKELY) return tier.id;
  }
  return worst(community, "p_at_risk") >= LIKELY ? "narrowing" : null;
}

/** Straight-line distance (km) and compass direction of `place` from `hub`; null without both. */
export function placeFrom(hub, place) {
  if (hub?.lat == null || place?.lat == null) return null;
  const dLat = radians(place.lat - hub.lat);
  const dLng = radians(place.lng - hub.lng);
  const a =
    Math.sin(dLat / 2) ** 2 + Math.cos(radians(hub.lat)) * Math.cos(radians(place.lat)) * Math.sin(dLng / 2) ** 2;
  const km = 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(a));
  const bearing = (Math.atan2(dLng * Math.cos(radians(hub.lat)), dLat) * 180) / Math.PI;
  return { km, wind: WINDS[Math.round(((bearing + 360) % 360) / 45) % 8] };
}

/** A chance as it can honestly be told: never 0 or 100 %. */
export function chanceText(p) {
  if (p == null) return "—";
  if (p >= 0.95) return "> 95 %";
  if (p < 0.05) return "< 5 %";
  return `${Math.round(p * 100)} %`;
}

/** The level read on `day` or on the last day before it, in centimetres; null without one. */
function levelOn(report, day) {
  const read = (report.observed_level ?? []).filter((item) => item.date <= day && item.level_cm != null);
  return read.reduce((latest, item) => (!latest || item.date > latest.date ? item : latest), null)?.level_cm ?? null;
}

/** How many of `items` lie in each direction from the hub, most first, with how far they are. */
export function sectorsOf(items) {
  const sectors = new Map();
  for (const { place } of items) {
    if (!place) continue;
    const sector = sectors.get(place.wind) ?? { wind: place.wind, count: 0, nearKm: Infinity, farKm: 0 };
    sector.count += 1;
    sector.nearKm = Math.min(sector.nearKm, place.km);
    sector.farKm = Math.max(sector.farKm, place.km);
    sectors.set(place.wind, sector);
  }
  return [...sectors.values()].sort((a, b) => b.count - a.count || a.nearKm - b.nearKm);
}

const bySoonest = (a, b) =>
  (a.cutoffDate ?? "9999").localeCompare(b.cutoffDate ?? "9999") ||
  b.chances.reduce((sum, item) => sum + (item.isolated ?? 0), 0) -
    a.chances.reduce((sum, item) => sum + (item.isolated ?? 0), 0) ||
  a.name.localeCompare(b.name);

/**
 * The priorities of `report`. `communities` are the main view's (their names and places), `hub` the town routes lead to
 * and `radar` the last pass up to the forecast (`{ day, communities }`), or null. `today` tells whether it is stale.
 */
export function prioritiesOf(report, { communities = [], hub = null, radar = null, today = null } = {}) {
  const issuedAt = report.issued_at;
  const known = new Map(communities.map((community) => [community.id, community]));
  const seen = new Map((radar?.communities ?? []).map((community) => [community.id, community]));
  const levelCm = levelOn(report, issuedAt);
  const tiers = Object.fromEntries(TIERS.map((tier) => [tier.id, []]));
  let possible = 0;

  for (const community of report.communities ?? []) {
    if (community.class !== "monitored") continue;
    const id = community.community_id;
    const onRadar = seen.get(id) ?? null;
    const radarStatus = onRadar ? statusOf(onRadar) : null;
    const tier = tierOf(community, radarStatus);
    const ranked = TIERS.some((item) => item.focus && item.id === tier);
    if (!ranked && worst(community, "p_isolated") >= POSSIBLE) possible += 1;
    if (!tier) continue;
    const place = known.get(id) ?? null;
    const cutOffCm = community.isolated_below_cm ?? null;
    tiers[tier].push({
      id,
      tier,
      name: place?.name ?? id,
      kind: place?.kind ?? null,
      lat: place?.lat ?? null,
      lng: place?.lng ?? null,
      place: placeFrom(hub, place),
      chances: HORIZONS.map((days) => ({
        days,
        isolated: chance(community, days, "p_isolated"),
        atRisk: chance(community, days, "p_at_risk"),
      })),
      cutoffDate: community.expected_cutoff_date ?? null,
      inDays: community.expected_cutoff_date ? daysBetween(issuedAt, community.expected_cutoff_date) : null,
      cutOffCm,
      marginCm: levelCm != null && cutOffCm != null ? Math.round(levelCm - cutOffCm) : null,
      radarStatus,
      radarRoute: onRadar ? foundRoute(onRadar.latest) : null,
    });
  }

  let rank = 0;
  const focus = [];
  for (const tier of TIERS) {
    tiers[tier.id].sort(bySoonest);
    if (!tier.focus) continue;
    for (const item of tiers[tier.id]) {
      item.rank = ++rank;
      focus.push(item);
    }
  }
  const age = today ? daysBetween(issuedAt, today) : 0;
  return {
    issuedAt,
    age,
    stale: age > STALE_AFTER_DAYS,
    radarDay: radar?.day ?? null,
    levelCm,
    horizons: HORIZONS.map((days) => {
      const date = addDays(issuedAt, days);
      return { days, date, levelCm: (report.level_forecast ?? []).find((item) => item.date === date)?.p50_cm ?? null };
    }),
    tiers,
    focus,
    possible,
    sectors: sectorsOf(focus),
  };
}
