# River Lifeline — frontend

Vanilla JavaScript page (ES modules, no build step) that shows which riverside communities around Tefé can still
reach the town by water, on every NISAR pass, with the Sentinel-1 image of the pass to compare against.

It looks like the river seen from orbit: Lake Tefé drawn at night on the masthead, the black water of
the lake as the page and the sediment of the Solimões as its one accent, in IBM Plex (Sans for the words, Mono for the
figures, Condensed for the name and the counts). Night only: there is no day theme. The day's result is written as a
sentence. Everything is drawn with SVG and CSS: no chart or UI library, only Leaflet for the map.

It only talks to the backend, with relative URLs (the app is served under a path prefix):

| Request                                             | Used for                                                          |
| --------------------------------------------------- | ----------------------------------------------------------------- |
| `GET ./api/v1/meta`                                 | The layer catalog: each layer's name, default visibility, opacity |
| `GET ./api/v1/aois/{aoi}`                           | The area: name, circle, bounds, width classes, gauge and the hub  |
| `GET ./api/v1/aois/{aoi}/summary`                   | The latest evaluated pass and when the record was last updated    |
| `GET ./api/v1/aois/{aoi}/passes`                    | Every pass, with its orbit and counts: the clock and the pass log |
| `GET ./api/v1/aois/{aoi}/passes/{pass}`             | A pass's images (`layers`)                                        |
| `GET ./api/v1/aois/{aoi}/passes/{pass}/communities` | Every monitored community's status on that pass (`latest` first)  |
| `GET ./api/v1/aois/{aoi}/passes/{pass}/layers/*`    | The images themselves, through the `url` of each layer            |
| `GET ./api/v1/aois/{aoi}/communities/{id}`          | One community's card: monitored or not, its route on every pass   |
| `GET ./api/v1/aois/{aoi}/river-level`               | The gauge's daily readings: the line behind the pass log          |
| `GET ./api/v1/aois/{aoi}/passes/{pass}/export`      | "Download this day" (CSV or GeoJSON, written by the backend)      |

The area comes from the page URL (`?aoi=...`, default `tefe`). `src/services/api.js` maps the responses (contract 2
of CONTRACTS.md) into the page's own view model. When the API can't be reached, or has no communities yet, the page
shows the demo data of `src/data/demo.js` and says so in the header. Nothing about the area is written in the page:
its name, circle, bounds, width classes and gauge all come from the API, and what the API doesn't give (water area,
population, distance to water...) is simply not shown.

## The page

- **Mast:** the name, centred on the drawing of Lake Tefé and the Solimões from orbit. Over the map, the mission clock: "‹ day ›" (a day shows the
  latest evaluated pass on or before it) and Play record (one pass every 1.3 s). The day and the selected community
  live in the URL hash (`#d=2026-10-23&c=<id>`), so a link opens the same view.
- **Scene:** the day's sentence above the map, and the community list beside it (search, filters, download). The
  filters narrow the map too.
- **Key:** the band under the map: its key, with the pass in figures (how many communities are in each status
  and how that moved since the pass before, how many changed, and the river level).
- **Community card:** picking a community, on the map or in the list, opens its dossier on the map next to it: its
  status, its route and its history, and, for a community the forecast covers, the way to its forecast in detail.
  Closing the card leaves nothing picked.

The forecast tab has two views (`#t=forecast&s=<view>`), with no navigation of their own: it always opens on the
priorities, a community picked in them or on the map's card opens its detail, and the detail has its way back. Only
losing the route counts in them: a narrow one shows as the radar's mark of at risk, with no forecast of its own.

- **Priorities** (the first): where to put the focus and the resources, without scrolling. How many communities need
  attention and by when, then one group at a time (it opens on the next 7 days): the ones already cut off, by how long
  the river is forecast to keep them so, and the ones expected to be, the likeliest first, with what the radar last saw,
  their distance and direction from the hub and a map of their numbers. A click on one, in the list or on the map,
  opens its detail. A group too big to fit goes in columns, then in pages. `src/priorities.js` sorts them; a forecast older than 10 days is flagged as a test on past data.
- **Community by community** (the detail): its forecast: what is expected of it in a sentence, the river against its
  cut-off level with every radar pass on it, its chances and what the radar saw, with a search for any other monitored
  community and the way back to the priorities.

The map tab fits the window, without page scroll (`src/styles/one-screen.css`): the masthead shrinks with the window's
height and docks into the tab bar when it is short, and on a phone the layers fold over the map and the list is a
drawer. A window under 560 px tall scrolls instead.

On a phone (`src/styles/responsive.css`): the map tab goes without the masthead at any height, and the forecast tab
too when the phone is held upright, so the figures start on the first screen; the tab bar takes two rows only under
641 px wide. The priorities, on a page that scrolls, stack each row on three lines (who; what, where and what the radar
saw; when and the chances), saying all a full row does, and their map grows its marks to at least 13 px. On a touch
screen every control is about 40 px a side or more and the text fields use 16 px, under which iOS zooms in on focus.

## The map

On it: the communities as status glyphs (a shape per status, never colour alone; a route lost on this pass only, which
counts as at risk until the next one confirms it, is a red square, white inside) that shrink as you zoom out, the hub as a white diamond, the watched area's circle, the layers panel (folded at first). The layers panel picks the basemap (map or satellite photo), the radar image and its opacity, and the
analysis overlays the pass serves (water, change...), named and defaulted from `/meta`.

- **Radar:** one image at a time, Off, NISAR or Sentinel-1, to compare by switching between them. NISAR is the
  contract's `radar_hh` layer; the Sentinel-1 image is expected as a layer `sentinel1_vv` (`src/imagery.js`), and its
  button stays disabled while no pass serves it.
- **Images the API can't serve** are flagged in the panel; the rest of the map carries on. A layer's `url` is read
  relative to the page (`/api/v1/...` becomes `./api/v1/...`), since the app lives under a path prefix.
- **Basemaps** are the only map content not from the backend: CARTO (map) and EOX's Sentinel-2 cloudless mosaic
  (satellite, free with attribution for non-commercial use). The monitor's own images always come from the API.

## Languages

The page speaks Brazilian Portuguese by default and English on request, from the switch at the right of the tab bar
("PT | EN"). Picking English is remembered in the browser's `localStorage` (`river-lifeline.locale`); picking
Portuguese again clears it, so a browser that never picked English, or one that has forgotten it, always opens in
Portuguese. The page's language is never guessed from the browser's.

Every text the page shows is looked up by key in `src/locales/`: `en.js` is the source, `pt-BR.js` its translation,
with the same keys, `{placeholders}` and, for a text that depends on a count, the same forms (`one`, `other` and, in a
few, `zero`). `t(key, params)` (`src/i18n.js`) reads them in the language on screen. `index.html` is written in English
and marks its texts with `data-i18n="key"` (an element's text) and `data-i18n-attr="attribute: key"` (attributes), which
`translatePage` writes in that language. Switching redraws the page in place, without a reload.

The data stays as the API sends it: statuses, kinds of place, layers, compass directions and boarding points are codes
the page names in its language (`status.*`, `kind.*`, `layer.*`, `wind.*`, `boarding.*`). A layer the page has no name
for keeps the API's `label`. Dates are written day first ("9 Sep 2026", "9 set 2026") and numbers with the language's
separators. Place names (Tefé, Alvarães...) and the name River Lifeline are never translated.

To add a text, add its key to both catalogs; `tests/i18n.test.js` fails when they differ. The tests read the page in
English (`tests/helpers/english.js`), except `tests/i18n.test.js`, `tests/portuguese.test.js` and the language cases of
`tests/app.test.js`.

## Structure

- `index.html`: page shell.
- `src/app.js`: entry point; loads the overview, keeps the selection, wires the components.
- `src/i18n.js`: the language on screen, `t()` and the `data-i18n` markup; `src/locales/`: the texts of each language.
- `src/status.js`: what each status and mark means (labels, shapes, colours, severity order).
- `src/format.js`: dates, width classes, levels, changes and places for display, in the language on screen.
- `src/hashState.js`: the day and community kept in the URL hash.
- `src/imagery.js`: which images the map draws (radar sources, overlays, the user's choices).
- `src/services/api.js`: the backend calls and the demo fallback. `src/services/mapService.js`: Leaflet map.
- `src/components/`: the headline, the mission clock, the community list, the layers panel, the map
  key, the dossier, the early warning, the language switch, and the status glyphs they share.
- `tests/`: `node:test` + jsdom, with Leaflet and `fetch` faked.

## Run

Locally, `docker compose -f compose.dev.yml up -d` at the repository root serves this folder on
http://localhost:5500 with `/api` proxied to the backend (see `docs/devops.md`). Tests: `npm test`.

The map tiles (CARTO), Leaflet and the fonts (Google Fonts: IBM Plex Sans, Sans Condensed and Mono) load from CDNs.
The masthead ships with the app, `public/images/lake-tefe.svg`: a vector drawing of Lake Tefé and the Solimões at
night in the page's colours (the tokens of `src/styles/main.css`), after the course of the river on NASA's photograph
ISS052-E-39475.

The CARTO basemaps API key is a constant in `src/services/mapService.js`: it is public by design (every tile URL
carries it), so it is protected on CARTO's side instead, restricted to our domains, to basemaps and to a quota.
Without a key CARTO watermarks the tiles with "API key required".

The basemap is CARTO's night map, Dark Matter. Where CARTO refuses the key, such as on localhost if it isn't allowed
there, the map falls back to OpenStreetMap's tiles, darkened to match, instead of showing no background.
