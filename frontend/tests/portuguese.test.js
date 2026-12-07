// The page in its default language, Brazilian Portuguese: dates, figures and the texts built from the data. The other
// test files read it in English (helpers/english.js).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import { setLocale } from "../src/i18n.js";
import {
  formatChange,
  formatDay,
  formatMonthTick,
  formatNumber,
  formatPlace,
  formatShortDay,
  widthClassLabel,
} from "../src/format.js";
import { MARKS, STATUSES, kindLabel } from "../src/status.js";
import { TIERS } from "../src/priorities.js";
import { layerLabel } from "../src/imagery.js";
import { FILTERS, changeNote } from "../src/components/communityList.js";
import { headlineMeta, headlineSentence, renderHeadline } from "../src/components/headline.js";
import { boardingText } from "../src/components/dossier.js";
import { evidenceText, outlookText, rangeText, verdictOf } from "../src/components/communityForecast.js";
import { renderClock } from "../src/components/clock.js";
import { BASEMAP_CREDITS, hubTooltip, tooltipFor } from "../src/services/mapService.js";

beforeEach(() => setLocale("pt-BR"));

test("dates are day first with Portuguese months, and figures use the Brazilian separators", () => {
  assert.equal(formatDay("2026-09-09"), "9 set 2026");
  assert.equal(formatShortDay("2026-02-14"), "14 fev");
  assert.equal(formatMonthTick("2027-01-01"), "jan 2027");
  assert.equal(formatMonthTick("2026-05-01"), "mai");
  assert.equal(formatNumber(1234.56), "1.234,6");
  assert.equal(formatChange(0.02), "sem mudança");
  assert.equal(formatChange(-132, "cm"), "−132 cm");
});

test("widths, places and directions are written in Portuguese", () => {
  assert.equal(widthClassLabel(null, "isolated"), "sem rota");
  assert.equal(widthClassLabel(null, "at_risk", [], "route_unverified"), "não verificada");
  assert.equal(widthClassLabel(40, "at_risk", [40, 60]), "40–60 m");
  assert.equal(formatPlace({ km: 12.4, wind: "E" }), "12 km a L");
  assert.equal(formatPlace({ km: 3, wind: "SW" }), "3 km a SO");
});

test("statuses, kinds of place, groups and filters are named in Portuguese", () => {
  assert.deepEqual(
    Object.values(STATUSES).map((status) => status.label),
    ["Isolada", "Em risco", "Conectada", "Sem dados"],
  );
  assert.equal(MARKS.lost.label, "Perdida, a confirmar");
  assert.equal(kindLabel("indigenous_village"), "Aldeia indígena");
  assert.equal(kindLabel(undefined), "Comunidade");
  assert.equal(kindLabel("lighthouse"), "Comunidade");
  assert.deepEqual(
    TIERS.map((tier) => tier.label),
    ["Já isoladas", "Em até 7 dias", "De 8 a 14 dias", "De 15 a 30 dias"],
  );
  assert.deepEqual(
    FILTERS.map((filter) => filter.label),
    ["Todas", "Isoladas", "Em risco", "Mudaram"],
  );
});

test("a label follows the language on screen, so a switch needs no reload", () => {
  assert.equal(STATUSES.isolated.label, "Isolada");
  setLocale("en");
  assert.equal(STATUSES.isolated.label, "Isolated");
  assert.equal(TIERS[0].label, "Already cut off");
});

test("the layers the page knows are named by their id; any other keeps the API's label", () => {
  assert.equal(layerLabel({ id: "water", label: "Open water" }), "Água aberta");
  assert.equal(layerLabel({ id: "flooded_vegetation", label: "Water under vegetation" }), "Água sob a vegetação");
  assert.equal(layerLabel({ id: "soil_moisture", label: "Soil moisture" }), "Soil moisture");
  assert.equal(layerLabel({ id: "soil_moisture" }), "soil_moisture");
});

test("the day's sentence and its line over it, in Portuguese", () => {
  assert.deepEqual(headlineSentence(3, "Tefé"), { count: 3, text: "comunidades perderam a rota fluvial até Tefé." });
  assert.deepEqual(headlineSentence(0, "Tefé"), { count: 0, text: "comunidades perderam a rota fluvial até Tefé." });
  assert.equal(
    headlineMeta({ acquiredOn: "2026-09-09" }, "2026-09-10"),
    "9 set 2026 · última passagem antes de 10 set, 1 dia antes",
  );

  const document = installDom('<div id="headline"></div>');
  renderHeadline(document.querySelector("#headline"), { pass: null, communities: [], hubName: "Tefé" });
  assert.match(document.querySelector("#headline").textContent, /Ainda não há passagem do NISAR sobre a área\./);
});

test("the list's notes and the card's place of measure are written in Portuguese", () => {
  assert.equal(
    changeNote({ changed: true, previousStatus: "connected", latest: { status: "at_risk" } }),
    "estava conectada",
  );
  assert.equal(boardingText("osm_pier"), "um píer (OpenStreetMap)");
  assert.equal(boardingText("boarding_point"), "um ponto de embarque");
  assert.equal(boardingText("a_new_source"), "a_new_source");
  assert.equal(boardingText(null), "o próprio local");
  setLocale("en");
  assert.equal(boardingText("village_center"), "the village centre");
});

test("a community's forecast is told in Portuguese", () => {
  assert.equal(verdictOf({ tier: "week" }), "Isolamento previsto: em até 7 dias");
  assert.equal(verdictOf({ tier: "cut" }), "Isolada");
  assert.equal(verdictOf({ tier: null }), "Nenhum isolamento previsto");
  assert.equal(
    evidenceText({ nisar: 1, sentinel1: 12 }),
    "O gêmeo digital do rio, 1 passagem NISAR e 12 cenas Sentinel-1",
  );
  assert.equal(rangeText([820, 880]), "provavelmente 820–880 cm");
  assert.equal(
    outlookText(
      {
        tier: "week",
        cutOffCm: 820,
        marginCm: 40,
        cutoffDate: "2026-10-01",
        inDays: 10,
        radarStatus: "connected",
        radarRoute: true,
      },
      { issuedAt: "2026-09-21", radarDay: "2026-09-20" },
    ),
    "O rio precisa descer 40 cm até a sua cota de isolamento (820 cm), o que a previsão espera por volta de 1 out 2026, em 10 dias. O radar de 20 set 2026 ainda viu uma rota.",
  );
});

test("the clock's controls and the map's tooltips and credits are in Portuguese", () => {
  const document = installDom('<div id="clock"></div>');
  const passes = [
    { id: "a", acquiredOn: "2026-08-28", evaluated: true },
    { id: "b", acquiredOn: "2026-09-09", evaluated: true },
  ];
  renderClock(
    document.querySelector("#clock"),
    { passes, passId: "b", day: "2026-09-09", today: "2026-09-10", playing: false },
    { onDay() {}, onStep() {}, onPlay() {} },
  );
  assert.equal(document.querySelector(".clock-play").getAttribute("aria-label"), "Reproduzir o histórico");
  assert.equal(document.querySelector('[data-step="-1"]').getAttribute("aria-label"), "Passagem anterior");
  assert.equal(document.querySelector(".clock-date").selectedOptions[0].textContent, "9 set 2026");

  assert.equal(hubTooltip({ name: "Tefé" }), "<b>Tefé</b><br>Cidade polo: as rotas são traçadas até aqui");
  assert.equal(
    tooltipFor({ name: "Uarini", latest: { status: "at_risk", routeWidthM: 40 } }, [40, 60]),
    "<b>Uarini</b> · Em risco<br>Ponto mais estreito 40–60 m",
  );
  assert.match(BASEMAP_CREDITS.satellite, /Sentinel-2 cloudless<\/a> por <a [^>]*>EOX<\/a> \(dados Copernicus/);
});
