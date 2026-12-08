// Where to look first: the early warning (CONTRACTS.md, early_warning.json) read as priorities. Every monitored community
// is put in the first tier it meets: already cut off (the radar saw it so on the last pass before the forecast), then
// likely to be within 7, 8 to 14 or 15 to 30 days. Only losing the route counts: a narrow one is a route. Plain data, no
// DOM.
import { addDays, daysBetween } from "./format.js";
import { t } from "./i18n.js";
import { foundRoute, markOf, statusOf } from "./status.js";

/** From this chance on a community is expected to be cut off within a horizon. */
export const LIKELY = 0.5;
/** Below LIKELY and from this chance on it is possible: counted, not listed. */
export const POSSIBLE = 0.2;
/** A forecast older than this no longer says anything about the coming days. */
export const STALE_AFTER_DAYS = 10;

export const HORIZONS = [7, 14, 30];

/** A tier whose `label` is read in the language on screen. */
const labelledTier = (id, days) => ({
  id,
  days,
  get label() {
    return t(`tier.${id}`);
  },
});

/** The tiers, most urgent first. `days` is the horizon a tier is read at. */
export const TIERS = [
  labelledTier("cut", 0),
  labelledTier("week", 7),
  labelledTier("fortnight", 14),
  labelledTier("month", 30),
];

const EARTH_RADIUS_KM = 6371;
// The compass directions, as codes: the page writes them in its language (formatWind)
const WINDS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const radians = (degrees) => (degrees * Math.PI) / 180;

const chance = (community, days) =>
  (community.warnings ?? []).find((warning) => warning.horizon_days === days)?.p_isolated ?? null;

/** The highest of a community's chances over the horizons: a rising river makes the first one the worst. */
const worst = (community) => Math.max(...HORIZONS.map((days) => chance(community, days) ?? 0));

/** The tier of a community, or null when nothing is expected of it within 30 days. */
export function tierOf(community, radarStatus = null) {
  if (radarStatus === "isolated") return "cut";
  for (const tier of TIERS) {
    if (tier.days > 0 && (chance(community, tier.days) ?? 0) >= LIKELY) return tier.id;
  }
  return null;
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

const chanceAt = (item, days) => item.chances.find((value) => value.days === days)?.isolated ?? 0;
const byName = (a, b) => a.name.localeCompare(b.name);

/** Cut off already: the one expected to stay so the longest first. Without a cut-off level, nobody knows: last. */
function byLongest(a, b) {
  const known = (item) => Number(item.untilBeyond || item.untilDate != null);
  return (
    known(b) - known(a) ||
    Number(b.untilBeyond) - Number(a.untilBeyond) ||
    (b.untilDate ?? "").localeCompare(a.untilDate ?? "") ||
    (b.cutOffCm ?? 0) - (a.cutOffCm ?? 0) ||
    byName(a, b)
  );
}

/** Expected: the likeliest at the tier's own horizon first, then at the others, then the highest cut-off level. */
const byLikeliest = (days) => (a, b) => {
  for (const horizon of [days, ...HORIZONS.filter((other) => other !== days)]) {
    const difference = chanceAt(b, horizon) - chanceAt(a, horizon);
    if (difference) return difference;
  }
  return (b.cutOffCm ?? 0) - (a.cutOffCm ?? 0) || byName(a, b);
};

const ORDERS = {
  cut: byLongest,
  week: byLikeliest(7),
  fortnight: byLikeliest(14),
  month: byLikeliest(30),
};

/**
 * Until when a river below `cutOffCm` is forecast to stay so: the first day its median path is above it (`untilDate`,
 * `untilDays` from `issuedAt`), or `untilBeyond` when it isn't within the forecast. Nothing without a level.
 */
export function untilOf(report, cutOffCm) {
  const path = [...(report.level_forecast ?? [])].sort((a, b) => a.date.localeCompare(b.date));
  if (cutOffCm == null || !path.length) return { untilDate: null, untilDays: null, untilBeyond: false };
  const back = path.find((item) => item.p50_cm != null && item.p50_cm > cutOffCm);
  if (!back) return { untilDate: null, untilDays: null, untilBeyond: true };
  return { untilDate: back.date, untilDays: daysBetween(report.issued_at, back.date), untilBeyond: false };
}

/**
 * The priorities of `report`: every tier sorted and numbered on its own, and `all` its monitored communities, those of
 * the tiers first. `communities` are the main view's (their names and places), `hub` the town routes lead to and `radar`
 * the last pass up to the forecast (`{ day, communities }`), or null. `today` tells whether it is stale.
 */
export function prioritiesOf(report, { communities = [], hub = null, radar = null, today = null } = {}) {
  const issuedAt = report.issued_at;
  const known = new Map(communities.map((community) => [community.id, community]));
  const seen = new Map((radar?.communities ?? []).map((community) => [community.id, community]));
  const levelCm = levelOn(report, issuedAt);
  const tiers = Object.fromEntries(TIERS.map((tier) => [tier.id, []]));
  const rest = [];
  let possible = 0;

  for (const community of report.communities ?? []) {
    if (community.class !== "monitored") continue;
    const id = community.community_id;
    const onRadar = seen.get(id) ?? null;
    const radarStatus = onRadar ? statusOf(onRadar) : null;
    const tier = tierOf(community, radarStatus);
    if (!tier && worst(community) >= POSSIBLE) possible += 1;
    const place = known.get(id) ?? null;
    const cutOffCm = community.isolated_below_cm ?? null;
    (tier ? tiers[tier] : rest).push({
      id,
      tier,
      name: place?.name ?? id,
      kind: place?.kind ?? null,
      lat: place?.lat ?? null,
      lng: place?.lng ?? null,
      place: placeFrom(hub, place),
      chances: HORIZONS.map((days) => ({ days, isolated: chance(community, days) })),
      cutoffDate: community.expected_cutoff_date ?? null,
      inDays: community.expected_cutoff_date ? daysBetween(issuedAt, community.expected_cutoff_date) : null,
      cutOffCm,
      // Its likely range (10-90 %) and the radar observations it rests on
      cutOffRange: community.isolated_below_range_cm ?? null,
      observations: community.observations ?? null,
      ...untilOf(report, cutOffCm),
      marginCm: levelCm != null && cutOffCm != null ? Math.round(levelCm - cutOffCm) : null,
      radarStatus,
      radarMark: onRadar ? markOf(onRadar) : null,
      // Unknown, not lost, where the pass didn't see it
      radarRoute: onRadar && radarStatus !== "no_data" ? foundRoute(onRadar.latest) : null,
    });
  }

  for (const tier of TIERS) {
    tiers[tier.id].sort(ORDERS[tier.id]);
    tiers[tier.id].forEach((item, index) => (item.rank = index + 1));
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
    forecastEnd:
      (report.level_forecast ?? [])
        .map((item) => item.date)
        .sort()
        .at(-1) ?? null,
    tiers,
    all: [...Object.values(tiers).flat(), ...rest.sort(byName)],
    possible,
    sectors: Object.fromEntries(TIERS.map((tier) => [tier.id, sectorsOf(tiers[tier.id])])),
  };
}
