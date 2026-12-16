// How the page writes dates, widths, levels and changes, in the language on screen. Dates are UTC days, day first:
// "9 Sep 2026" in English (the British way), "9 set 2026" in Portuguese.
import { getLocale, t } from "./i18n.js";

// The number format of each language: "1,234.6" in English, "1.234,6" in Portuguese
const NUMBER_LOCALES = { en: "en-GB", "pt-BR": "pt-BR" };
const month = (number) => t(`month.${number}`);
const DAY_MS = 86_400_000;
// The typographic minus, for changes: "−3", not "-3"
const MINUS = "−";

/** "2026-09-09" -> "9 Sep 2026". Parsed by hand: no time zone can shift the day. */
export function formatDay(isoDate) {
  const [year, monthNumber, day] = isoDate.split("-").map(Number);
  return `${day} ${month(monthNumber)} ${year}`;
}

/** "2026-09-09" -> "9 Sep". */
export function formatShortDay(isoDate) {
  const [, monthNumber, day] = isoDate.split("-").map(Number);
  return `${day} ${month(monthNumber)}`;
}

/** The month label of a time axis: "Mar", or "Jan 2027" when a year starts. */
export function formatMonthTick(isoDate) {
  const [year, monthNumber] = isoDate.split("-").map(Number);
  return monthNumber === 1 ? `${month(1)} ${year}` : month(monthNumber);
}

/** Whole days from `fromDay` to `toDay` ("YYYY-MM-DD"), negative when `toDay` comes first. */
export function daysBetween(fromDay, toDay) {
  return Math.round((Date.parse(`${toDay}T00:00:00Z`) - Date.parse(`${fromDay}T00:00:00Z`)) / DAY_MS);
}

/** The day `days` after `isoDate` ("YYYY-MM-DD"). */
export function addDays(isoDate, days) {
  return new Date(Date.parse(`${isoDate}T00:00:00Z`) + days * DAY_MS).toISOString().slice(0, 10);
}

/** Numbers with the language's separators and at most one decimal: 1234.56 -> "1,234.6" ("1.234,6" in Portuguese). */
export function formatNumber(value) {
  return value.toLocaleString(NUMBER_LOCALES[getLocale()] ?? "en-GB", { maximumFractionDigits: 1 });
}

/** A change, signed with a typographic minus: "+3", "−132 cm", or "no change" when it rounds to nothing. */
export function formatChange(value, unit = "") {
  const rounded = Math.round(value * 10) / 10;
  if (rounded === 0) return t("format.noChange");
  const sign = rounded > 0 ? "+" : MINUS;
  return `${sign}${formatNumber(Math.abs(rounded))}${unit ? ` ${unit}` : ""}`;
}

/** River level in centimetres for display: 797 -> "797 cm". */
export function formatLevel(centimetres) {
  return centimetres == null ? "—" : `${formatNumber(centimetres)} cm`;
}

// Why a pass gives no width, by the API's reason codes: no route found, or a route it couldn't verify
const NO_ROUTE_REASONS = new Set(["no_route_confirmed", "no_route_unconfirmed"]);
const UNVERIFIED_REASONS = new Set(["route_unverified", "route_through_nodata"]);

/**
 * The width class of a route, from the narrowest width it still passes (`widthM`, one of the area's tested widths, or
 * 0 below the first) and the area's `classesM`: "< 40 m", "40–60 m", "≥ 400 m". Without a width it says why, from
 * the status and the API's `reason`: "no route", "not verified", or an em dash (not seen).
 */
export function widthClassLabel(widthM, status, classesM = [], reason = null) {
  if (widthM == null) {
    if (status === "isolated" || NO_ROUTE_REASONS.has(reason)) return t("format.noRoute");
    if (UNVERIFIED_REASONS.has(reason)) return t("format.notVerified");
    return "—";
  }
  const classes = [...classesM].sort((a, b) => a - b);
  if (classes.length === 0) return `${widthM} m`;
  if (widthM < classes[0]) return `< ${classes[0]} m`;
  const index = classes.indexOf(widthM);
  if (index === -1) return `${widthM} m`;
  return index === classes.length - 1 ? `≥ ${widthM} m` : `${widthM}–${classes[index + 1]} m`;
}

/** A compass direction from the hub ("N", "NE"...) in the language on screen. */
export const formatWind = (wind) => t(`wind.${wind}`);

/** Where a place is from the hub (`{ km, wind }`): "12 km NE". */
export function formatPlace(place) {
  return t("place.where", { km: Math.round(place.km), wind: formatWind(place.wind) });
}

/** Text from the data, safe to put in HTML. */
export function escapeHtml(text) {
  return String(text).replace(
    /[&<>"']/g,
    (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char],
  );
}
