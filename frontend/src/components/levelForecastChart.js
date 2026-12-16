// The river level behind the early warning: what the gauge read, the median forecast and its 10-90 % range, against
// the level below which the selected community is cut off. The river in the gauge's lavender, as on the map; the
// cut-off level in red, with the levels below it shaded, so when the forecast leaves them reads at a glance. The
// geometry (`forecastScene`) is plain numbers, kept apart from the markup so it can be checked on its own.
import { daysBetween, escapeHtml, formatMonthTick } from "../format.js";
import { t } from "../i18n.js";
import { MARKS } from "../status.js";
import { glyph } from "./glyph.js";

export const CHART_HEIGHT = 230;
const MARGIN = { left: 12, right: 56, top: 18, bottom: 24 };
const LEVEL_MARGIN_CM = 50;

const pathOf = (points) =>
  points.map(([x, y], index) => `${index ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join("");

/**
 * Everything the chart draws, in pixels, for a chart `width` px wide: the `observed` and `median` lines, the `band`
 * between p10 and p90, the level below which the selected community is cut off (`cutOff`, `{ cm, y }` or null), the
 * `radar` passes (`{ date, cm, mark, label }`) within its days, the `issued` day, month `ticks` and the level `scale`. `height` px tall.
 */
export function forecastScene(report, community, width, { height = CHART_HEIGHT, radar = [] } = {}) {
  const observed = (report?.observed_level ?? []).filter((row) => row.level_cm != null);
  const forecast = report?.level_forecast ?? [];
  const cutOffCm = community?.isolated_below_cm ?? null;
  const days = [...new Set([...observed.map((row) => row.date), ...forecast.map((row) => row.date)])].sort();
  if (!days.length) return null;
  const levels = [
    ...observed.map((row) => row.level_cm),
    ...forecast.flatMap((row) => [row.p10_cm, row.p90_cm]),
    ...(cutOffCm == null ? [] : [cutOffCm]),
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
    cutOff: cutOffCm == null ? null : { cm: cutOffCm, y: y(cutOffCm) },
    radar: radar
      .filter((pass) => pass.date >= start && pass.date <= days.at(-1))
      .map((pass) => ({ ...pass, x: x(pass.date), y: y(pass.cm) })),
    issued: report?.issued_at ? x(report.issued_at) : null,
    ticks,
    scale,
  };
}

/** What the marks of the radar passes on the chart mean: only those on it, least serious first. */
const radarLegend = (radar) =>
  Object.keys(MARKS)
    .filter((mark) => radar.some((pass) => pass.mark === mark))
    .sort((a, b) => MARKS[b].severity - MARKS[a].severity)
    .map((mark, index) => `<li>${glyph(mark, 10)}${index ? "" : t("chart.radar")}${MARKS[mark].label}</li>`)
    .join("");

const legend = (radar) => `<ul class="log-legend telemetry">
  <li><i class="ew-swatch ew-swatch-observed"></i>${t("chart.observed")}</li>
  <li><i class="ew-swatch ew-swatch-median"></i>${t("chart.median")}</li>
  <li><i class="ew-swatch ew-swatch-band"></i>${t("chart.band")}</li>
  <li><i class="ew-swatch ew-swatch-cut-off"></i>${t("chart.cutOff")}</li>
  ${radarLegend(radar)}
</ul>`;

// What the legend under it takes of the box the chart has (px), on one line or, in a narrow chart, on two
const LEGEND_HEIGHT = 34;
const LEGEND_LINE = 26;
const LEGEND_WIDTH = 1240;
const RADAR_SIZE = 12;

/**
 * Draws the chart in `container`, to its size (its width alone while nothing sets its height), for `community` (no
 * cut-off level without one), with what the `radar` saw of it on each pass.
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
  const { cutOff } = scene;
  const threshold = cutOff
    ? `<g class="ew-threshold"><line x1="${MARGIN.left}" x2="${right}" y1="${cutOff.y.toFixed(1)}" y2="${cutOff.y.toFixed(1)}"/>${text(MARGIN.left + 4, cutOff.y - 4, t("chart.threshold", { cutOff: cutOff.cm }))}</g>`
    : "";
  // The zone under it fades away below its line, so it is never a block of red
  const zone = cutOff
    ? `<defs><linearGradient id="ew-cut-off-fade" x1="0" y1="0" x2="0" y2="1"><stop class="ew-fade-top" offset="0"/><stop class="ew-fade-bottom" offset="1"/></linearGradient></defs><rect class="ew-zone" x="${MARGIN.left}" y="${cutOff.y.toFixed(1)}" width="${(right - MARGIN.left).toFixed(1)}" height="${(scene.base - cutOff.y).toFixed(1)}"/>`
    : "";
  const issued =
    scene.issued == null
      ? ""
      : `<line class="log-today" x1="${scene.issued.toFixed(1)}" x2="${scene.issued.toFixed(1)}" y1="${MARGIN.top}" y2="${scene.base}"/>${text(scene.issued + 4, MARGIN.top + 8, t("chart.issued"))}`;
  const passes = scene.radar
    .map(
      (pass) =>
        `<g class="ew-pass" transform="translate(${(pass.x - RADAR_SIZE / 2).toFixed(1)} ${(pass.y - RADAR_SIZE / 2).toFixed(1)})"><title>${escapeHtml(pass.label)}</title>${glyph(pass.mark, RADAR_SIZE, "glyph-outlined")}</g>`,
    )
    .join("");
  container.innerHTML = `<svg class="log-svg ew-chart" viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="${t("chart.label")}">
      ${zone}${scale}<line class="log-base" x1="${MARGIN.left}" x2="${right}" y1="${scene.base}" y2="${scene.base}"/>${ticks}
      ${scene.band ? `<polygon class="ew-band" points="${scene.band}"/>` : ""}
      ${scene.observed ? `<path class="ew-observed" d="${scene.observed}"/>` : ""}
      ${scene.median ? `<path class="ew-median" d="${scene.median}"/>` : ""}
      ${threshold}${issued}${passes}
    </svg>${legend(scene.radar)}`;
  return scene;
}
