// The river level behind the early warning: what the gauge read, the median forecast and its 10-90 % range, against
// the levels below which the selected community is at risk or cut off. The river in the gauge's lavender, as on the
// map; the selected community's thresholds in the map's amber and red, with the levels between them (at risk) and
// below the lower one (cut off) shaded, so where the forecast enters each reads at a glance. The geometry
// (`forecastScene`) is plain numbers, kept apart from the markup so it can be checked on its own.
import { daysBetween, escapeHtml, formatMonthTick } from "../format.js";
import { MARKS } from "../status.js";
import { glyph } from "./glyph.js";

export const CHART_HEIGHT = 230;
const MARGIN = { left: 12, right: 56, top: 18, bottom: 24 };
const LEVEL_MARGIN_CM = 50;

const pathOf = (points) =>
  points.map(([x, y], index) => `${index ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join("");

/**
 * Everything the chart draws, in pixels, for a chart `width` px wide: the `observed` and `median` lines, the `band`
 * between p10 and p90, the selected community's `thresholds` and the `zones` they bound (`atRisk` between them,
 * `cutOff` below the lower one, each `{ top, bottom }` or null), the `radar` passes (`{ date, cm, mark, label }`) within
 * its days, the `issued` day, month `ticks` and the level `scale`. `height` px tall.
 */
export function forecastScene(report, community, width, { height = CHART_HEIGHT, radar = [] } = {}) {
  const observed = (report?.observed_level ?? []).filter((row) => row.level_cm != null);
  const forecast = report?.level_forecast ?? [];
  const thresholds = [
    { kind: "at-risk", label: "Narrow route below", cm: community?.at_risk_below_cm ?? null },
    { kind: "cut-off", label: "Cut off below", cm: community?.isolated_below_cm ?? null },
  ].filter((threshold) => threshold.cm != null);
  const days = [...new Set([...observed.map((row) => row.date), ...forecast.map((row) => row.date)])].sort();
  if (!days.length) return null;
  const levels = [
    ...observed.map((row) => row.level_cm),
    ...forecast.flatMap((row) => [row.p10_cm, row.p90_cm]),
    ...thresholds.map((threshold) => threshold.cm),
  ];
  const low = Math.floor((Math.min(...levels) - LEVEL_MARGIN_CM) / 100) * 100;
  const high = Math.ceil((Math.max(...levels) + LEVEL_MARGIN_CM) / 100) * 100;
  const start = days[0];
  const span = Math.max(1, daysBetween(start, days.at(-1)));
  const plotWidth = Math.max(1, width - MARGIN.left - MARGIN.right);
  const base = height - MARGIN.bottom;
  const x = (day) => MARGIN.left + (daysBetween(start, day) / span) * plotWidth;
  const y = (cm) => base - ((cm - low) / (high - low || 1)) * (base - MARGIN.top);

  const step = (high - low) / 100 > 8 ? 200 : 100;
  const scale = [];
  for (let cm = Math.ceil(low / step) * step; cm <= high; cm += step) scale.push({ cm, y: y(cm) });
  const ticks = days.filter((day) => day.endsWith("-01")).map((day) => ({ x: x(day), label: formatMonthTick(day) }));

  return {
    width,
    height,
    base,
    observed: observed.length ? pathOf(observed.map((row) => [x(row.date), y(row.level_cm)])) : null,
    median: forecast.length ? pathOf(forecast.map((row) => [x(row.date), y(row.p50_cm)])) : null,
    band: forecast.length
      ? [
          ...forecast.map((row) => [x(row.date), y(row.p90_cm)]),
          ...forecast
            .slice()
            .reverse()
            .map((row) => [x(row.date), y(row.p10_cm)]),
        ]
          .map(([px, py]) => `${px.toFixed(1)},${py.toFixed(1)}`)
          .join(" ")
      : null,
    thresholds: thresholds.map((threshold) => ({ ...threshold, y: y(threshold.cm) })),
    zones: thresholdZones(community, y, base),
    radar: radar
      .filter((pass) => pass.date >= start && pass.date <= days.at(-1))
      .map((pass) => ({ ...pass, x: x(pass.date), y: y(pass.cm) })),
    issued: report?.issued_at ? x(report.issued_at) : null,
    ticks,
    scale,
  };
}

/**
 * The levels the selected community's thresholds bound, in pixels: at risk between its two thresholds (when the
 * at-risk one is the higher), cut off from the lower one down to the base. Null for a zone without its thresholds.
 */
export function thresholdZones(community, y, base) {
  const atRisk = community?.at_risk_below_cm ?? null;
  const cutOff = community?.isolated_below_cm ?? null;
  return {
    atRisk: atRisk != null && cutOff != null && atRisk > cutOff ? { top: y(atRisk), bottom: y(cutOff) } : null,
    cutOff: cutOff != null ? { top: y(cutOff), bottom: base } : null,
  };
}

/** What the marks of the radar passes on the chart mean: only those on it, least serious first. */
const radarLegend = (radar) =>
  Object.keys(MARKS)
    .filter((mark) => radar.some((pass) => pass.mark === mark))
    .sort((a, b) => MARKS[b].severity - MARKS[a].severity)
    .map((mark, index) => `<li>${glyph(mark, 10)}${index ? "" : "Radar: "}${MARKS[mark].label}</li>`)
    .join("");

const legend = (radar) => `<ul class="log-legend telemetry">
  <li><i class="ew-swatch ew-swatch-observed"></i>River level (cm)</li>
  <li><i class="ew-swatch ew-swatch-median"></i>Forecast median</li>
  <li><i class="ew-swatch ew-swatch-band"></i>10-90 % range</li>
  <li><i class="ew-swatch ew-swatch-at-risk"></i>Narrow route below</li>
  <li><i class="ew-swatch ew-swatch-cut-off"></i>Cut off below</li>
  ${radarLegend(radar)}
</ul>`;

// What the legend under it takes of the box the chart has (px), on one line or, in a narrow chart, on two
const LEGEND_HEIGHT = 34;
const LEGEND_LINE = 26;
const LEGEND_WIDTH = 1400;
const RADAR_SIZE = 12;

/**
 * Draws the chart in `container`, to its size (its width alone while nothing sets its height), for `community` (no
 * thresholds without one), with what the `radar` saw of it on each pass.
 */
export function renderLevelForecastChart(container, report, { community = null, radar = [] } = {}) {
  const width = Math.round(container.clientWidth || 640);
  const height = Math.max(
    CHART_HEIGHT,
    Math.round(container.clientHeight || 0) - LEGEND_HEIGHT - (width < LEGEND_WIDTH ? LEGEND_LINE : 0),
  );
  const scene = forecastScene(report, community, width, { height, radar });
  if (!scene) {
    container.innerHTML = "";
    return null;
  }
  const right = width - MARGIN.right;
  const text = (x, y, content, anchor = "start", extra = "") =>
    `<text class="log-text${extra}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${anchor}">${content}</text>`;
  const scale = scene.scale
    .map(
      (mark) =>
        `<line class="ew-grid" x1="${MARGIN.left}" x2="${right}" y1="${mark.y.toFixed(1)}" y2="${mark.y.toFixed(1)}"/>${text(width - 8, mark.y + 3, mark.cm, "end")}`,
    )
    .join("");
  const ticks = scene.ticks
    .map(
      (tick) =>
        `<line class="log-tick" x1="${tick.x.toFixed(1)}" x2="${tick.x.toFixed(1)}" y1="${scene.base}" y2="${scene.base + 4}"/>${text(tick.x + 3, scene.base + 16, tick.label)}`,
    )
    .join("");
  // Two close thresholds: the lower one's label goes under its line, so the labels never overlap
  const close = scene.thresholds.length === 2 && Math.abs(scene.thresholds[1].y - scene.thresholds[0].y) < 14;
  const thresholds = scene.thresholds
    .map((threshold, index) => {
      const labelY = close && index === 1 ? threshold.y + 12 : threshold.y - 4;
      return `<g class="ew-threshold ew-threshold-${threshold.kind}"><line x1="${MARGIN.left}" x2="${right}" y1="${threshold.y.toFixed(1)}" y2="${threshold.y.toFixed(1)}"/>${text(MARGIN.left + 4, labelY, `${escapeHtml(threshold.label)} ${threshold.cm} cm`)}</g>`;
    })
    .join("");
  const zone = (kind, box) =>
    box && box.bottom > box.top
      ? `<rect class="ew-zone ew-zone-${kind}" x="${MARGIN.left}" y="${box.top.toFixed(1)}" width="${(right - MARGIN.left).toFixed(1)}" height="${(box.bottom - box.top).toFixed(1)}"/>`
      : "";
  const zones = zone("at-risk", scene.zones.atRisk) + zone("cut-off", scene.zones.cutOff);
  // The cut-off zone fades away below its line: told apart from the flat at-risk band, and never a block of red
  const fade = scene.zones.cutOff
    ? `<defs><linearGradient id="ew-cut-off-fade" x1="0" y1="0" x2="0" y2="1"><stop class="ew-fade-top" offset="0"/><stop class="ew-fade-bottom" offset="1"/></linearGradient></defs>`
    : "";
  const issued =
    scene.issued == null
      ? ""
      : `<line class="log-today" x1="${scene.issued.toFixed(1)}" x2="${scene.issued.toFixed(1)}" y1="${MARGIN.top}" y2="${scene.base}"/>${text(scene.issued + 4, MARGIN.top + 8, "forecast issued")}`;
  const passes = scene.radar
    .map(
      (pass) =>
        `<g class="ew-pass" transform="translate(${(pass.x - RADAR_SIZE / 2).toFixed(1)} ${(pass.y - RADAR_SIZE / 2).toFixed(1)})"><title>${escapeHtml(pass.label)}</title>${glyph(pass.mark, RADAR_SIZE, "glyph-outlined")}</g>`,
    )
    .join("");
  container.innerHTML = `<svg class="log-svg ew-chart" viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="River level: observed, forecast, the community's thresholds and the radar passes">
      ${fade}${zones}${scale}<line class="log-base" x1="${MARGIN.left}" x2="${right}" y1="${scene.base}" y2="${scene.base}"/>${ticks}
      ${scene.band ? `<polygon class="ew-band" points="${scene.band}"/>` : ""}
      ${scene.observed ? `<path class="ew-observed" d="${scene.observed}"/>` : ""}
      ${scene.median ? `<path class="ew-median" d="${scene.median}"/>` : ""}
      ${thresholds}${issued}${passes}
    </svg>${legend(scene.radar)}`;
  return scene;
}
