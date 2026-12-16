// Where the priorities are: an SVG map of the area, over the water the radar saw, with the number every community of the
// group on screen has in the list beside it. Ranks that would cover each other are spread apart, each tied to
// its place by a line. Not a Leaflet map: it has one scale and one message, and prints.
import { escapeHtml } from "../format.js";
import { t } from "../i18n.js";

export const MAP_HEIGHT = 1000;
// The marks' radius: smaller the more there are, so a crowd still shows where it is
const radiusFor = (count) => (count > 60 ? 17 : count > 30 ? 21 : 27);
// The least radius of a mark on screen, in CSS pixels, when the width the map is shown at is known (a phone)
const MIN_MARK_PX = 13;
const GAP = 4;
const KM_PER_DEGREE_LAT = 110.574;
const KM_PER_DEGREE_LNG = 111.32;
// Room left around the places when the map is framed on them, and how much wider than high the frame is at least
const FRAME_KM = 9;
const FRAME_ASPECT = 1.35;

/**
 * The part of the area's `bounds` that holds `places`, with some room around and wide enough for the space it has; all
 * of it without places.
 */
export function frameOf(bounds, places) {
  const known = places.filter((place) => place?.lat != null);
  if (!known.length) return bounds;
  const [[south, west], [north, east]] = bounds;
  const kmPerLng = KM_PER_DEGREE_LNG * Math.cos((((south + north) / 2) * Math.PI) / 180);
  const lats = known.map((place) => place.lat);
  const lngs = known.map((place) => place.lng);
  const dLat = FRAME_KM / KM_PER_DEGREE_LAT;
  const bottom = Math.max(south, Math.min(...lats) - dLat);
  const top = Math.min(north, Math.max(...lats) + dLat);
  const left = Math.min(...lngs) - FRAME_KM / kmPerLng;
  const right = Math.max(...lngs) + FRAME_KM / kmPerLng;
  const missing = ((top - bottom) * KM_PER_DEGREE_LAT * FRAME_ASPECT) / kmPerLng - (right - left);
  const widen = Math.max(0, missing) / 2;
  return [
    [bottom, Math.max(west, left - widen)],
    [top, Math.min(east, right + widen)],
  ];
}

/** The map of `bounds` (`[[south, west], [north, east]]`): its width and where a place falls on it. */
export function projection(bounds) {
  const [[south, west], [north, east]] = bounds;
  const kmWide = (east - west) * KM_PER_DEGREE_LNG * Math.cos((((south + north) / 2) * Math.PI) / 180);
  const kmHigh = (north - south) * KM_PER_DEGREE_LAT;
  const width = Math.round((MAP_HEIGHT * kmWide) / kmHigh);
  return {
    width,
    unitsPerKm: MAP_HEIGHT / kmHigh,
    at: ({ lat, lng }) => ({
      x: ((lng - west) / (east - west)) * width,
      y: ((north - lat) / (north - south)) * MAP_HEIGHT,
    }),
  };
}

/** Moves points apart until none is nearer than `distance` to another, staying as close to their places as it can. */
export function spread(points, distance, rounds = 200) {
  const moved = points.map((point) => ({ ...point }));
  for (let round = 0; round < rounds; round += 1) {
    let touched = false;
    for (let i = 0; i < moved.length; i += 1) {
      for (let j = i + 1; j < moved.length; j += 1) {
        let dx = moved[j].x - moved[i].x;
        let dy = moved[j].y - moved[i].y;
        let apart = Math.hypot(dx, dy);
        if (apart >= distance - 0.01) continue;
        touched = true;
        if (apart < 0.001) {
          // On the same spot: any direction will do, a different one for each
          dx = Math.cos(j);
          dy = Math.sin(j);
          apart = 1;
        }
        const push = (distance - Math.hypot(moved[j].x - moved[i].x, moved[j].y - moved[i].y)) / 2;
        moved[i].x -= (dx / apart) * push;
        moved[i].y -= (dy / apart) * push;
        moved[j].x += (dx / apart) * push;
        moved[j].y += (dy / apart) * push;
      }
    }
    if (!touched) break;
  }
  return moved;
}

/**
 * The map as SVG text, or "" without the area's bounds. `items` are the numbered communities, `others` the rest (faint
 * dots), `hub` the town and `water` the radar's water image (`{ url, bounds }`). Given `shownWidth`, the CSS pixels the
 * map is shown across, the marks, the town and the scale's words grow as needed to stay readable and easy to pick.
 */
export function priorityMap({ bounds, hub, items, others = [], water = null, selectedId = null, shownWidth = 0 }) {
  if (!bounds) return "";
  const { width, unitsPerKm, at } = projection(frameOf(bounds, [...items, hub]));
  const placed = items.filter((item) => item.lat != null).map((item) => ({ item, home: at(item) }));
  const grow = shownWidth > 0 ? Math.max(1, (MIN_MARK_PX * width) / (shownWidth * radiusFor(placed.length))) : 1;
  const radius = Math.round(radiusFor(placed.length) * grow);
  const spots = spread(
    placed.map(({ home }) => home),
    2 * radius + GAP,
  );
  let image = "";
  if (water) {
    const [[south, west], [north, east]] = water.bounds;
    const from = at({ lat: north, lng: west });
    const to = at({ lat: south, lng: east });
    image = `<image class="pr-water" href="${escapeHtml(water.url)}" x="${from.x.toFixed(1)}" y="${from.y.toFixed(1)}" width="${(to.x - from.x).toFixed(1)}" height="${(to.y - from.y).toFixed(1)}" preserveAspectRatio="none" />`;
  }
  const dots = others
    .filter((place) => place.lat != null)
    .map((place) => {
      const { x, y } = at(place);
      return `<circle class="pr-dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" />`;
    })
    .join("");
  const lines = placed
    .map(({ home }, index) =>
      Math.hypot(spots[index].x - home.x, spots[index].y - home.y) < 3
        ? ""
        : `<line class="pr-tie" x1="${home.x.toFixed(1)}" y1="${home.y.toFixed(1)}" x2="${spots[index].x.toFixed(1)}" y2="${spots[index].y.toFixed(1)}" /><circle class="pr-home" cx="${home.x.toFixed(1)}" cy="${home.y.toFixed(1)}" r="4" />`,
    )
    .join("");
  const marks = placed
    .map(({ item }, index) => {
      const classes = ["pr-mark", `pr-tier-${item.tier}`, item.id === selectedId ? "is-selected" : ""].filter(Boolean);
      const label = `${item.rank}. ${item.name}`;
      return `<g class="${classes.join(" ")}" data-priority="${escapeHtml(item.id)}" role="button" tabindex="0" aria-label="${escapeHtml(label)}" transform="translate(${spots[index].x.toFixed(1)} ${spots[index].y.toFixed(1)})"><title>${escapeHtml(label)}</title><circle r="${radius}" /><text y="${Math.round(radius * 0.37)}" font-size="${radius + 1}">${item.rank}</text></g>`;
    })
    .join("");
  const town = hub?.lat == null ? null : at(hub);
  const hubMark = town
    ? `<g class="pr-hub" transform="translate(${town.x.toFixed(1)} ${town.y.toFixed(1)})${grow > 1 ? ` scale(${grow.toFixed(2)})` : ""}"><rect x="-11" y="-11" width="22" height="22" transform="rotate(45)" /><text x="24" y="9">${escapeHtml(hub.name)}</text></g>`
    : "";
  const bar = 20 * unitsPerKm;
  return `<svg class="pr-map" viewBox="0 0 ${width} ${MAP_HEIGHT}" role="group" aria-label="${t("priorities.map")}">
    ${image}${dots}${lines}${hubMark}${marks}
    <g class="pr-scale" transform="translate(24 ${MAP_HEIGHT - 24})"><line x2="${bar.toFixed(1)}" /><text x="${(bar / 2).toFixed(1)}" y="${Math.round(-12 * grow)}"${grow > 1 ? ` style="font-size: ${Math.round(20 * grow)}px"` : ""}>20 km</text></g>
  </svg>`;
}
