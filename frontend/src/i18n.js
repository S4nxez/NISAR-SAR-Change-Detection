// The page's languages: Brazilian Portuguese, the default, and English. Every text the page shows is looked up here by
// key, in the catalogs of src/locales/; the code, its keys and the English catalog are the source, the other catalogs
// translate them. Only a choice of English is remembered (the browser's localStorage): without it, or once the browser
// forgets it, the page is in Portuguese again.
import en from "./locales/en.js";
import ptBR from "./locales/pt-BR.js";

export const DEFAULT_LOCALE = "pt-BR";
/** The catalogs, by BCP 47 tag, in the order the language switch offers them. */
export const CATALOGS = { "pt-BR": ptBR, en };
export const LOCALES = Object.keys(CATALOGS);
/** Where the browser keeps a choice other than the default. */
export const STORAGE_KEY = "river-lifeline.locale";

let current = DEFAULT_LOCALE;

/** The language on screen. */
export const getLocale = () => current;

/** Puts the page in `locale`, or in the default one when it isn't a known language; returns the one set. */
export function setLocale(locale) {
  current = CATALOGS[locale] ? locale : DEFAULT_LOCALE;
  return current;
}

/** The language a visit starts in: the one `storage` remembers, if it is a known one, else the default. */
export function storedLocale(storage) {
  try {
    const saved = storage?.getItem(STORAGE_KEY);
    return CATALOGS[saved] ? saved : DEFAULT_LOCALE;
  } catch {
    // Storage the browser refuses (privacy settings, a sandboxed frame) is no storage
    return DEFAULT_LOCALE;
  }
}

/** Remembers `locale` in `storage` for the next visits; the default needs no remembering, so it clears the choice. */
export function saveLocale(locale, storage) {
  try {
    if (CATALOGS[locale] && locale !== DEFAULT_LOCALE) storage?.setItem(STORAGE_KEY, locale);
    else storage?.removeItem(STORAGE_KEY);
  } catch {
    // Not remembered: the next visit starts in the default language, as it would once the browser forgets it
  }
}

/** The browser's localStorage, or null where there is none or it can't be reached. */
export function browserStorage() {
  try {
    return globalThis.window?.localStorage ?? null;
  } catch {
    return null;
  }
}

/** The plural form of `count` in both languages: one for exactly 1, other for anything else (0 included). */
const pluralOf = (count) => (count === 1 ? "one" : "other");

function entryOf(key) {
  return CATALOGS[current][key] ?? en[key];
}

/** Whether a text has a key in the catalogs. */
export const hasText = (key) => entryOf(key) != null;

/**
 * The text of `key` in the language on screen (English when its catalog lacks it, the key itself when none has it),
 * with every `{name}` replaced by `params.name`. An entry of plural forms (`{ zero?, one, other }`) is picked by
 * `params.count`.
 */
export function t(key, params = {}) {
  const entry = entryOf(key);
  if (entry == null) return key;
  const text =
    typeof entry === "string"
      ? entry
      : params.count === 0 && entry.zero != null
        ? entry.zero
        : entry[pluralOf(params.count)];
  return text.replace(/\{(\w+)\}/g, (placeholder, name) => (name in params ? String(params[name]) : placeholder));
}

/**
 * Writes the texts of the page's own markup in the language on screen: an element's text from `data-i18n="key"`, and
 * its attributes from `data-i18n-attr="attribute:key; other:key"`.
 */
export function translatePage(root) {
  root.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  root.querySelectorAll("[data-i18n-attr]").forEach((element) => {
    for (const pair of element.dataset.i18nAttr.split(";")) {
      const [attribute, key] = pair.split(":").map((part) => part.trim());
      if (attribute && key) element.setAttribute(attribute, t(key));
    }
  });
}
