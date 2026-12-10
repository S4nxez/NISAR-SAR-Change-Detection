import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import {
  CATALOGS,
  DEFAULT_LOCALE,
  LOCALES,
  STORAGE_KEY,
  browserStorage,
  getLocale,
  hasText,
  saveLocale,
  setLocale,
  storedLocale,
  t,
  translatePage,
} from "../src/i18n.js";

/** A localStorage stand-in that records what it was asked to keep. */
function memoryStorage(initial = {}) {
  const items = new Map(Object.entries(initial));
  return {
    items,
    getItem: (key) => (items.has(key) ? items.get(key) : null),
    setItem: (key, value) => items.set(key, String(value)),
    removeItem: (key) => items.delete(key),
  };
}

/** Storage the browser refuses: every call throws, as in some privacy modes. */
const refusingStorage = {
  getItem() {
    throw new Error("SecurityError");
  },
  setItem() {
    throw new Error("QuotaExceededError");
  },
  removeItem() {
    throw new Error("SecurityError");
  },
};

afterEach(() => setLocale(DEFAULT_LOCALE));

test("the page is in Brazilian Portuguese until another language is set", () => {
  assert.equal(DEFAULT_LOCALE, "pt-BR");
  assert.equal(getLocale(), "pt-BR");
  assert.deepEqual(LOCALES, ["pt-BR", "en"]);
  assert.equal(t("page.tab.forecast"), "Previsão");
});

test("setting a language changes every text, and an unknown one falls back to Portuguese", () => {
  assert.equal(setLocale("en"), "en");
  assert.equal(t("page.tab.forecast"), "Forecast");
  assert.equal(setLocale("fr"), "pt-BR");
  assert.equal(t("page.tab.forecast"), "Previsão");
  assert.equal(setLocale(undefined), "pt-BR");
});

test("a visit starts in the language the browser remembers, else in Portuguese", () => {
  assert.equal(storedLocale(memoryStorage({ [STORAGE_KEY]: "en" })), "en");
  assert.equal(storedLocale(memoryStorage()), "pt-BR");
  assert.equal(storedLocale(memoryStorage({ [STORAGE_KEY]: "klingon" })), "pt-BR");
  assert.equal(storedLocale(null), "pt-BR");
  assert.equal(storedLocale(refusingStorage), "pt-BR");
});

test("only English is remembered: picking Portuguese again forgets the choice", () => {
  const storage = memoryStorage();
  saveLocale("en", storage);
  assert.equal(storage.items.get(STORAGE_KEY), "en");
  saveLocale("pt-BR", storage);
  assert.equal(storage.items.has(STORAGE_KEY), false);
  saveLocale("en", storage);
  saveLocale("fr", storage);
  assert.equal(storage.items.has(STORAGE_KEY), false);
});

test("a browser that refuses storage still gets the language, just not remembered", () => {
  assert.doesNotThrow(() => saveLocale("en", refusingStorage));
  assert.doesNotThrow(() => saveLocale("pt-BR", null));
});

test("the browser's storage is the window's localStorage, or none without a window", () => {
  const saved = globalThis.window;
  try {
    installDom();
    assert.equal(browserStorage(), window.localStorage);
    globalThis.window = undefined;
    assert.equal(browserStorage(), null);
    globalThis.window = {
      get localStorage() {
        throw new Error("SecurityError");
      },
    };
    assert.equal(browserStorage(), null);
  } finally {
    globalThis.window = saved;
  }
});

test("placeholders are filled in, and those without a value are left as they are", () => {
  setLocale("en");
  assert.equal(t("page.listCount", { shown: 3, total: 12 }), "3 of 12");
  assert.equal(t("page.listCount", { shown: 3 }), "3 of {total}");
  setLocale("pt-BR");
  assert.equal(t("page.listCount", { shown: 3, total: 12 }), "3 de 12");
});

test("an entry by count picks its form: zero when it has one, one for exactly 1, other for the rest", () => {
  setLocale("en");
  assert.equal(t("common.days", { count: 1 }), "1 day");
  assert.equal(t("common.days", { count: 0 }), "0 days");
  assert.equal(t("common.days", { count: 5 }), "5 days");
  assert.equal(t("headline.lost", { count: 0, hub: "Tefé" }), "communities have lost their water route to Tefé.");
  setLocale("pt-BR");
  assert.equal(t("common.days", { count: 1 }), "1 dia");
  assert.equal(t("common.days", { count: 2 }), "2 dias");
  assert.equal(t("headline.lost", { count: 1, hub: "Tefé" }), "comunidade perdeu a rota fluvial até Tefé.");
});

test("a text missing from a catalog is read in English, and an unknown key is shown as it is", () => {
  CATALOGS.en["test.onlyInEnglish"] = "Only in English";
  try {
    setLocale("pt-BR");
    assert.equal(t("test.onlyInEnglish"), "Only in English");
    assert.equal(hasText("test.onlyInEnglish"), true);
    assert.equal(t("test.nowhere"), "test.nowhere");
    assert.equal(hasText("test.nowhere"), false);
  } finally {
    delete CATALOGS.en["test.onlyInEnglish"];
  }
});

/** The `{placeholders}` of a text, sorted. */
const placeholders = (text) => [...text.matchAll(/\{(\w+)\}/g)].map((match) => match[1]).sort();

test("every catalog translates every English text, with the same placeholders and forms", () => {
  const source = CATALOGS.en;
  for (const locale of LOCALES) {
    const catalog = CATALOGS[locale];
    assert.deepEqual(Object.keys(catalog).sort(), Object.keys(source).sort(), `${locale} has other keys`);
    for (const [key, english] of Object.entries(source)) {
      const translated = catalog[key];
      if (typeof english === "string") {
        assert.equal(typeof translated, "string", `${locale} ${key}`);
        assert.ok(translated.trim(), `${locale} ${key} is empty`);
        assert.deepEqual(placeholders(translated), placeholders(english), `${locale} ${key}`);
      } else {
        assert.deepEqual(Object.keys(translated).sort(), Object.keys(english).sort(), `${locale} ${key} forms`);
        for (const form of Object.keys(english)) {
          assert.deepEqual(placeholders(translated[form]), placeholders(english[form]), `${locale} ${key}.${form}`);
        }
      }
    }
  }
});

test("the page's own markup is written in the language on screen: texts and attributes", () => {
  const document = installDom(`
    <button id="tab" data-i18n="page.tab.map">Map</button>
    <input id="search" placeholder="Find a community" aria-label="Find a community"
      data-i18n-attr="placeholder: page.findAnyCommunity; aria-label: page.findCommunity" />
    <div id="broken" data-i18n-attr="title;:nothing"></div>`);

  setLocale("pt-BR");
  translatePage(document);
  assert.equal(document.querySelector("#tab").textContent, "Mapa");
  assert.equal(document.querySelector("#search").getAttribute("placeholder"), "Buscar qualquer comunidade");
  assert.equal(document.querySelector("#search").getAttribute("aria-label"), "Buscar uma comunidade");
  // A malformed pair is skipped, not written
  assert.equal(document.querySelector("#broken").hasAttribute("title"), false);

  setLocale("en");
  translatePage(document);
  assert.equal(document.querySelector("#tab").textContent, "Map");
  assert.equal(document.querySelector("#search").getAttribute("placeholder"), "Find any community");
});
