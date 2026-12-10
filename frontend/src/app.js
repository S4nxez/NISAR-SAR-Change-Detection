// The page: one area, one NISAR pass at a time. It loads the overview, keeps the user's choices in `state` and
// redraws the parts that depend on them. Every part reads from `state`; the map is driven through its controls.
// Two tabs: the map of the pass on screen (the main view) and the forecast (the experimental early warning). Every text
// is in the language picked in the tab bar (i18n.js): Brazilian Portuguese unless English was picked on this browser.
import { neighbourPass, passForDay, renderClock, selectablePasses } from "./components/clock.js";
import { filterCommunities, renderCommunityList, renderListFilters } from "./components/communityList.js";
import { renderDossier } from "./components/dossier.js";
import { renderCommunityForecast } from "./components/communityForecast.js";
import { setUpCommunitySearch } from "./components/communitySearch.js";
import { renderHeadline } from "./components/headline.js";
import { renderLanguageSwitch } from "./components/languageSwitch.js";
import { renderLayerControls } from "./components/layerControls.js";
import { renderMapKey } from "./components/mapKey.js";
import { renderPriorities } from "./components/prioritiesPanel.js";
import { setUpMastScroll } from "./components/mastScroll.js";
import { setUpTabs } from "./components/tabs.js";
import { escapeHtml, formatPlace, formatShortDay } from "./format.js";
import { browserStorage, getLocale, saveLocale, setLocale, storedLocale, t, translatePage } from "./i18n.js";
import { readHash, writeHash } from "./hashState.js";
import { imageryChoices, layersToShow } from "./imagery.js";
import { exportUrl, loadEarlyWarning, loadHistory, loadOverview, loadPass } from "./services/api.js";
import { BASEMAP_CREDITS, createMap } from "./services/mapService.js";
import { TIERS, prioritiesOf } from "./priorities.js";
import { bySeverity } from "./status.js";

const PLAY_STEP_MS = 1300;
// The tab a page opens on, left out of the URL so a link to the main view stays as it was
const MAIN_TAB = "map";
// The forecast's view it opens on, left out of the URL too, and its other: one community in detail
const MAIN_SECTION = "priorities";
const SECTIONS = [MAIN_SECTION, "communities"];

const $ = (selector) => document.querySelector(selector);

// Everything the page shows comes from here: the area's overview, the pass on screen and the user's choices
const state = {
  overview: null,
  live: false,
  passId: null,
  day: null,
  passFailed: false,
  communities: [],
  imagery: [],
  choices: { radar: null, opacity: 1, overlays: {} },
  basemap: "map",
  filter: "all",
  query: "",
  unavailable: new Set(),
  selectedId: null,
  history: null,
  playing: false,
  tab: MAIN_TAB,
};
let mapControls;
// Leaflet cannot lay a map out in a hidden tab: it is created the first time the map tab shows
let mapStarted = false;
// The early warning: the forecast tab, never read by the rest of the page. `loaded` once the API answered; `radar` is the
// last pass up to the forecast, `tier` and `page` what is picked in the priorities, `selectedId` the community seen in
// detail, with the `histories` loaded so far, and `section` the view on screen.
const earlyWarning = {
  report: null,
  selectedId: null,
  loaded: false,
  histories: new Map(),
  radar: null,
  tier: "week",
  page: 0,
  section: MAIN_SECTION,
};
let viewTabs = null;
// While the page follows the browser's Back or Forward to a view, the URL already shows it: nothing is written
let restoring = false;
let communitySearch = null;
let playTimer = null;
// The content of the card on the map: one element, redrawn in place as the pass and the selection change
let dossier = null;
let mast = null;

const today = () => new Date().toISOString().slice(0, 10);
const area = () => state.overview?.area ?? null;
const hubName = () => state.overview?.hub?.name ?? area()?.name ?? t("page.hubFallback");
const passes = () => state.overview?.passes ?? [];
const classes = () => area()?.widthClassesM ?? [];

/** The pass on screen; when the pass list couldn't be loaded, what the communities say about it. */
function currentPass() {
  const listed = passes().find((pass) => pass.id === state.passId);
  if (listed) return listed;
  const day = state.communities.find((community) => community.latest?.acquiredOn)?.latest.acquiredOn;
  return day ? { id: state.passId, acquiredOn: day, evaluated: true, counts: null, riverLevelCm: null } : null;
}

const previousPass = () => neighbourPass(passes(), state.passId, -1);
const shownCommunities = () => filterCommunities(state.communities, { filter: state.filter, query: state.query });
const selectedCommunity = () => state.communities.find((community) => community.id === state.selectedId) ?? null;

function renderHeadlineBand() {
  renderHeadline($("#headline"), {
    pass: currentPass(),
    communities: state.communities,
    hubName: hubName(),
    day: state.day,
  });
}

function renderTimeControls() {
  renderClock(
    $("#clock"),
    { passes: passes(), passId: state.passId, day: state.day ?? today(), today: today(), playing: state.playing },
    {
      onDay: (day) => {
        stopPlaying();
        showDay(day);
      },
      onStep: (step) => {
        stopPlaying();
        const next = neighbourPass(passes(), state.passId, step);
        if (next) changePass(next.id);
      },
      onPlay: togglePlay,
    },
  );
}

function renderList() {
  const shown = shownCommunities();
  const pass = currentPass();
  renderCommunityList(
    $("#community-list"),
    {
      communities: shown,
      selectedId: state.selectedId,
      classesM: classes(),
      dayLabel: pass ? formatShortDay(pass.acquiredOn) : "",
    },
    select,
  );
  $("#list-count").textContent = t("page.listCount", { shown: shown.length, total: state.communities.length });
  const filtering = state.filter !== "all" || state.query.trim() !== "";
  mapControls?.setVisibleIds(filtering ? shown.map((community) => community.id) : null);
}

function renderFilters() {
  renderListFilters($("#list-filters"), state.filter, (filter) => {
    state.filter = filter;
    renderFilters();
    renderList();
  });
}

/** "Download this day": the backend writes the file of the pass on screen. Live data only. */
function renderDownload() {
  const block = $("#list-download");
  if (!block) return;
  block.hidden = !state.live || !state.passId;
  if (block.hidden) return;
  for (const format of ["csv", "geojson"]) {
    const link = block.querySelector(`[data-format="${format}"]`);
    if (link) link.href = exportUrl(state.passId, format);
  }
}

/** The map key, with the figures of the pass on screen. */
function renderKey() {
  renderMapKey($("#map-key"), {
    pass: currentPass(),
    previous: previousPass(),
    communities: state.communities,
    gaugeName: area()?.gauge?.name ?? null,
  });
}

/** The card of the selected community, on the map next to it; none without a selection. */
function renderCard() {
  const community = selectedCommunity();
  if (!community) {
    mapControls?.hideCard();
    return;
  }
  if (!dossier) {
    dossier = document.createElement("div");
    dossier.className = "dossier";
    dossier.setAttribute("aria-live", "polite");
    // Its content is redrawn in place: one listener for the way to the forecast, whichever community it is for
    dossier.addEventListener("click", (event) => {
      const button = event.target.closest("[data-forecast]");
      if (button) openForecast(button.dataset.forecast);
    });
  }
  renderDossier(dossier, {
    community,
    history: state.history?.id === state.selectedId ? state.history : null,
    passId: state.passId,
    hubName: hubName(),
    classesM: classes(),
    forecast: inForecast(community.id),
  });
  mapControls?.showCard(community.id, dossier);
}

/** Whether the early warning has a forecast of a community: only the monitored ones get one. */
function inForecast(id) {
  return (
    earlyWarning.report?.communities.some((item) => item.community_id === id && item.class === "monitored") ?? false
  );
}

/** The early warning read as priorities, with the radar before it and the places of the map; null without a report. */
function currentPriorities() {
  const { report, radar } = earlyWarning;
  if (!report) return null;
  const hub = state.overview?.hub ?? null;
  return prioritiesOf(report, { communities: state.communities, hub, radar, today: today() });
}

const noWarning = () => `<p class="ew-empty">${t("page.noWarning")}</p>`;

/** The forecast's second view: one community in detail, the first of the priorities until one is picked. */
function renderCommunityView() {
  const container = $("#community-forecast");
  if (!container) return;
  const { report } = earlyWarning;
  const priorities = currentPriorities();
  if (!priorities) {
    if (earlyWarning.loaded) container.innerHTML = noWarning();
    return;
  }
  // The chart is drawn to its size, which a hidden tab doesn't have: it is drawn when the tab shows
  if ($("#panel-forecast")?.hidden || $("#section-communities")?.hidden) return;
  const item = priorities.all.find((one) => one.id === earlyWarning.selectedId) ?? priorities.all[0] ?? null;
  if (item && item.id !== earlyWarning.selectedId) earlyWarning.selectedId = item.id;
  communitySearch?.show(item?.name ?? "");
  renderCommunityForecast(
    container,
    item,
    {
      report,
      priorities,
      history: earlyWarning.histories.get(item?.id) ?? null,
      levels: passLevels(),
      hubName: hubName(),
    },
    { onMap: showOnMap },
  );
  if (item && !earlyWarning.histories.has(item.id)) loadForecastHistory(item.id);
}

/** The river level on the day of every pass, the latest pass of a day winning. */
function passLevels() {
  const levels = new Map((earlyWarning.report?.observed_level ?? []).map((row) => [row.date, row.level_cm]));
  for (const pass of passes()) if (pass.riverLevelCm != null) levels.set(pass.acquiredOn, pass.riverLevelCm);
  return levels;
}

/** What the radar saw of a community on every pass, once; its view is drawn again if it is still the one on screen. */
async function loadForecastHistory(id) {
  earlyWarning.histories.set(id, null);
  const history = await loadHistory(id, state.live);
  earlyWarning.histories.set(id, history);
  if (history && earlyWarning.selectedId === id) renderCommunityView();
}

function pickForecast(id) {
  earlyWarning.selectedId = id;
  renderCommunityView();
}

/** The forecast of one community in detail, from wherever it was picked: the priorities or the map's card. */
function openForecast(id) {
  earlyWarning.selectedId = id;
  // Coming from the map, the forecast tab shows on its priorities first, then on the detail
  if (state.tab !== "forecast") viewTabs?.show("forecast");
  showSection("communities");
  renderForecast();
  saveView();
}

/** One of the forecast's two views, the other hidden: they have no navigation of their own (SECTIONS). */
function showSection(wanted) {
  const section = SECTIONS.includes(wanted) ? wanted : MAIN_SECTION;
  earlyWarning.section = section;
  for (const name of SECTIONS) {
    const element = $(`#section-${name}`);
    if (element) element.hidden = name !== section;
  }
  applyView();
}

/** The detail's way back to the priorities, where the forecast opens. */
function setUpBackToPriorities() {
  $("#back-to-priorities")?.addEventListener("click", () => {
    showSection(MAIN_SECTION);
    renderForecast();
    saveView();
  });
}

function showOnMap(id) {
  viewTabs?.show(MAIN_TAB);
  select(id);
}

/** The search of the second view: every monitored community, the priorities first. */
function setUpForecastSearch() {
  communitySearch = setUpCommunitySearch({
    input: $("#community-search"),
    list: $("#community-options"),
    options: () =>
      (currentPriorities()?.all ?? []).map((item) => ({
        id: item.id,
        name: item.name,
        where: item.place ? formatPlace(item.place) : "",
        note: TIERS.find((tier) => tier.id === item.tier)?.label ?? "",
        mark: item.radarMark,
      })),
    onPick: pickForecast,
  });
}

/** The forecast's first view: where to look first, from the report, the radar before it and the places of the map. */
function renderPrioritiesView() {
  const container = $("#priorities");
  if (!container) return;
  const priorities = currentPriorities();
  if (!priorities) {
    if (earlyWarning.loaded) container.innerHTML = noWarning();
    return;
  }
  renderPriorities(
    container,
    priorities,
    {
      view: { tier: earlyWarning.tier, page: earlyWarning.page, selectedId: earlyWarning.selectedId },
      map: {
        bounds: area()?.bounds ?? null,
        hub: state.overview?.hub ?? null,
        places: state.communities,
        water: earlyWarning.radar?.water ?? null,
      },
      hubName: hubName(),
    },
    {
      onTier: (tier) => {
        Object.assign(earlyWarning, { tier, page: 0 });
        renderPrioritiesView();
      },
      onPage: (page) => {
        earlyWarning.page = page;
        renderPrioritiesView();
      },
      onSelect: openForecast,
    },
  );
}

/** What the radar saw on the last pass up to the forecast: its statuses, and the water under the priorities' map. */
async function loadForecastRadar(report) {
  const pass = passes()
    .filter((item) => item.evaluated && item.acquiredOn <= report.issued_at)
    .at(-1);
  const loaded = pass ? await loadPass(pass.id, state.live, state.overview.layerCatalog) : null;
  if (!loaded) return null;
  const water = loaded.imagery.find((layer) => layer.id === "water") ?? null;
  return { day: pass.acquiredOn, communities: loaded.communities, water };
}

/** Whichever view of the forecast is on screen. */
function renderForecast() {
  renderPrioritiesView();
  renderCommunityView();
}

/** Fills the forecast tab with the API's early warning, or says there is none; nothing else depends on it. */
async function setUpEarlyWarning() {
  if (!$("#early-warning")) return;
  const report = await loadEarlyWarning();
  earlyWarning.report = report;
  earlyWarning.loaded = true;
  renderForecast();
  // The card on the map gets its way to the forecast
  renderCard();
  if (!report) return;
  earlyWarning.radar = await loadForecastRadar(report);
  renderForecast();
}

function applyImagery() {
  mapControls?.showImagery(layersToShow(state.choices, state.imagery));
}

function renderControls() {
  renderLayerControls(
    $("#layer-controls"),
    {
      passes: passes(),
      passId: state.passId,
      basemap: state.basemap,
      credits: credits(),
      imagery: state.imagery,
      choices: state.choices,
      unavailable: state.unavailable,
      live: state.live,
      failed: state.passFailed,
    },
    {
      onBasemap: (basemap) => {
        state.basemap = basemap;
        mapControls?.setBasemap(basemap);
        renderControls();
      },
      onRadar: (radar) => {
        state.choices = { ...state.choices, radar };
        applyImagery();
        renderControls();
      },
      // No redraw of the panel: the slider keeps its grip while it is dragged
      onOpacity: (opacity) => {
        state.choices = { ...state.choices, opacity };
        applyImagery();
      },
      onOverlay: (id, visible) => {
        state.choices = { ...state.choices, overlays: { ...state.choices.overlays, [id]: visible } };
        applyImagery();
      },
    },
  );
}

/** An image the API failed to serve: the panel says so, the rest of the map carries on. */
function imageFailed(layerId) {
  if (state.unavailable.has(layerId)) return;
  state.unavailable = new Set([...state.unavailable, layerId]);
  renderControls();
}

function saveView() {
  if (restoring) return;
  const onForecast = state.tab !== MAIN_TAB;
  writeHash({
    day: state.day,
    communityId: state.selectedId,
    tab: onForecast ? state.tab : null,
    section: onForecast && earlyWarning.section !== MAIN_SECTION ? earlyWarning.section : null,
  });
}

/** Everything that depends on the pass on screen. */
function renderPassViews() {
  renderHeadlineBand();
  renderTimeControls();
  renderList();
  renderDownload();
  renderKey();
  renderCard();
  renderControls();
}

/** Picks a community: the list and the map follow, its card opens there and its history loads into it. */
async function select(id, { fly = true } = {}) {
  if (!state.communities.some((community) => community.id === id)) return;
  state.selectedId = id;
  showList(false);
  renderList();
  if (earlyWarning.report?.communities.some((item) => item.community_id === id && item.class === "monitored")) {
    earlyWarning.selectedId = id;
  }
  mapControls?.selectCommunity(id, { fly });
  renderCard();
  saveView();

  const history = await loadHistory(id, state.live);
  // The user may have picked another community while this one loaded
  if (state.selectedId === id) {
    state.history = history ? { ...history, id } : null;
    renderCard();
  }
}

/** Nothing picked any more: the card was closed on the map. */
function deselect() {
  state.selectedId = null;
  state.history = null;
  mapControls?.selectCommunity(null, { fly: false });
  renderList();
  saveView();
}

/** Shows another pass: its communities, figures and imagery, keeping the user's layer choices and selection. */
async function changePass(passId, { day = null } = {}) {
  state.passId = passId;
  const pass = passes().find((item) => item.id === passId);
  state.day = day ?? pass?.acquiredOn ?? state.day;
  renderTimeControls();
  const loaded = await loadPass(passId, state.live, state.overview.layerCatalog);
  // The user may have picked another pass while this one loaded
  if (state.passId !== passId) return;
  state.passFailed = !loaded;
  if (loaded) {
    state.communities = bySeverity(loaded.communities);
    state.imagery = loaded.imagery;
    state.unavailable = new Set();
    state.choices = imageryChoices(state.imagery, state.choices);
    mapControls?.setCommunities(state.communities);
    mapControls?.selectCommunity(state.selectedId, { fly: false });
    applyImagery();
  }
  renderPassViews();
  saveView();
}

/** Shows the pass a day falls on (the latest one on or before it). */
function showDay(day) {
  const pass = passForDay(passes(), day);
  if (pass) changePass(pass.id, { day });
}

function stopPlaying() {
  if (playTimer) clearInterval(playTimer);
  playTimer = null;
  if (state.playing) {
    state.playing = false;
    renderTimeControls();
  }
}

/** Play record: one pass every 1.3 s from the one on screen (from the first, if it is the last), until the last. */
function togglePlay() {
  if (state.playing) {
    stopPlaying();
    return;
  }
  if (!neighbourPass(passes(), state.passId, 1)) {
    const first = selectablePasses(passes())[0];
    if (first) changePass(first.id);
  }
  state.playing = true;
  renderTimeControls();
  playTimer = setInterval(() => {
    const next = neighbourPass(passes(), state.passId, 1);
    if (next) changePass(next.id);
    if (!next || !neighbourPass(passes(), next.id, 1)) stopPlaying();
  }, PLAY_STEP_MS);
}

/** What the page says of the area and its data. */
function applyArea() {
  if (area()?.name) document.title = `Pulso dos Rios | ${area().name}`;
  // Only said when it isn't the live record, so the demo data is never taken for it
  const notice = $("#demo-notice");
  if (notice) notice.hidden = state.live;
}

/** Whose the basemap on screen and the data are, as their licences ask to say: at the foot of the layers panel (HTML). */
function credits() {
  const gauge = [area()?.gauge?.provider, area()?.gauge?.name].filter(Boolean).join(", ");
  return [
    BASEMAP_CREDITS[state.basemap],
    t("credits.radar"),
    t("credits.places"),
    gauge && t("credits.gauge", { gauge: escapeHtml(gauge) }),
  ]
    .filter(Boolean)
    .join("<br />");
}

/** The map and the forecast tabs: each one catches up when it shows, and the URL keeps the one on screen. */
function setUpViewTabs(wanted) {
  const tabs = setUpTabs($(".tabs-list") ?? $('[role="tablist"]'), {
    initial: wanted,
    indicator: $(".tab-indicator"),
    onChange: (tab) => {
      state.tab = tab;
      applyView();
      if (tab === MAIN_TAB) {
        if (mapStarted) mapControls?.refreshSize();
        else startMap();
      } else {
        // The forecast always opens on its priorities
        showSection(MAIN_SECTION);
        renderForecast();
      }
      saveView();
    },
  });
  viewTabs = tabs;
  state.tab = tabs.current() ?? MAIN_TAB;
  applyView();
  // The tabs change width when the window does and when the web fonts replace the fallback one
  globalThis.addEventListener?.("resize", tabs.refresh);
  document.fonts?.ready.then(tabs.refresh);
}

/** Back and Forward between the pages (tabs and the forecast's views): the page shows the one the URL now names. */
function setUpHistory() {
  globalThis.window?.addEventListener("popstate", () => {
    const asked = readHash();
    restoring = true;
    try {
      viewTabs?.show(asked.tab ?? MAIN_TAB);
      if (state.tab !== MAIN_TAB) {
        showSection(asked.section);
        renderForecast();
      }
    } finally {
      restoring = false;
    }
  });
}

/** The tab on screen and the forecast's view, for the CSS (some fit the window) and the masthead's layout. */
function applyView() {
  document.body.dataset.view = state.tab;
  if (state.tab === MAIN_TAB) delete document.body.dataset.section;
  else document.body.dataset.section = earlyWarning.section;
  mast?.measure();
}

/** Draws the map once; it then catches up with whatever the user changed while it was being laid out. */
function startMap() {
  if (mapStarted || !state.overview) return;
  mapStarted = true;
  const { overview } = state;
  createMap({
    area: overview.area,
    hub: overview.hub,
    communities: state.communities,
    onSelect: (id) => select(id, { fly: false }),
    onImageError: imageFailed,
    onCardClose: deselect,
  })
    .then((controls) => {
      mapControls = controls;
      controls.setCommunities(state.communities);
      controls.setBasemap(state.basemap);
      renderList();
      if (state.selectedId) controls.selectCommunity(state.selectedId, { fly: false });
      renderCard();
      applyImagery();
    })
    .catch((error) => {
      $("#map").innerHTML = `<p class="map-error">${t("page.mapFailed")}</p>`;
      console.error("Map initialisation failed:", error);
    });
}

/** A button that shows and hides the panel body it controls (`aria-controls`). */
function setUpPanelToggle(button, open) {
  const body = button && document.getElementById(button.getAttribute("aria-controls"));
  if (!body) return;
  const show = (visible) => {
    button.setAttribute("aria-expanded", String(visible));
    body.hidden = !visible;
  };
  show(open);
  button.addEventListener("click", () => show(button.getAttribute("aria-expanded") !== "true"));
}

/** On a phone the community list is a drawer over the map; on a wider page it is always there (one-screen.css). */
function showList(open) {
  const toggle = $("#roster-toggle");
  if (!toggle) return;
  toggle.setAttribute("aria-expanded", String(open));
  toggle.closest(".scene")?.classList.toggle("is-list-open", open);
}

function setUpListDrawer() {
  const toggle = $("#roster-toggle");
  showList(false);
  toggle?.addEventListener("click", () => showList(toggle.getAttribute("aria-expanded") !== "true"));
}

function setUpSearch() {
  const field = $("#list-search");
  field?.addEventListener("input", () => {
    state.query = field.value;
    renderList();
  });
}

/** The early warning's chart and lists are drawn to their size: redraw them when the window settles on a new one. */
function setUpResize() {
  let timer = null;
  globalThis.addEventListener?.("resize", () => {
    clearTimeout(timer);
    timer = setTimeout(renderForecast, 150);
  });
}

/** Writes the page's own markup and the language switch in the language on screen. */
function applyLanguage() {
  document.documentElement.lang = getLocale();
  translatePage(document);
  renderLanguageSwitch($("#language-switch"), getLocale(), changeLanguage);
}

/** Another language picked: remembered for the next visits (English only), and everything on screen redrawn in it. */
function changeLanguage(locale) {
  setLocale(locale);
  saveLocale(locale, browserStorage());
  applyLanguage();
  // The tabs' names changed width
  viewTabs?.refresh();
  // Still loading: the first drawing will be in the new language
  if (!state.overview) return;
  renderFilters();
  renderPassViews();
  // The markers' titles and tooltips
  mapControls?.setCommunities(state.communities);
  mapControls?.selectCommunity(state.selectedId, { fly: false });
  renderForecast();
}

async function init() {
  // The language first, so nothing shows in another: the one this browser remembers, else Portuguese
  setLocale(storedLocale(browserStorage()));
  applyLanguage();
  // A shared link opens the same view: its tab, its day, then its community
  const asked = readHash();
  setUpViewTabs(asked.tab);
  showSection(asked.section);
  setUpHistory();
  mast = setUpMastScroll();
  // The layers start folded, so the map shows first; a soft periodic nudge on their toggle (CSS) invites a click
  setUpPanelToggle($("#layers-toggle"), false);
  setUpListDrawer();
  setUpForecastSearch();
  setUpBackToPriorities();
  setUpSearch();
  setUpResize();

  const { overview, live } = await loadOverview();
  state.overview = overview;
  state.live = live;
  state.passId = overview.passId;
  state.communities = bySeverity(overview.communities);
  state.imagery = overview.imagery;
  state.choices = imageryChoices(overview.imagery);
  state.day = currentPass()?.acquiredOn ?? null;
  applyArea();
  renderFilters();
  renderPassViews();
  setUpEarlyWarning();
  if (state.tab === MAIN_TAB) startMap();

  // The link's day (or, without one, the latest complete pass: the latest pass may lack an image)
  const wanted = asked.day ?? state.day;
  const pass = wanted ? passForDay(passes(), wanted) : null;
  if (pass && pass.id !== state.passId) await changePass(pass.id, asked.day ? { day: asked.day } : {});
  if (asked.communityId) select(asked.communityId);
}

init();
