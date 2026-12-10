// The language switch in the tab bar: a button per language, the one on screen pressed. Each language is named in
// itself ("PT", "EN"), so it can be found whichever language the page is in.
import { LOCALES } from "../i18n.js";

/** How the switch names each language: its short mark and, in its tooltip, its full name. */
export const LANGUAGE_NAMES = {
  "pt-BR": { short: "PT", name: "Português (Brasil)" },
  en: { short: "EN", name: "English" },
};

/** Fills `container` with the switch for `current`; `onChange(locale)` hears a pick of another language. */
export function renderLanguageSwitch(container, current, onChange) {
  if (!container) return;
  container.innerHTML = LOCALES.map((locale) => {
    const { short, name } = LANGUAGE_NAMES[locale] ?? { short: locale, name: locale };
    return `<button type="button" class="lang-option" data-locale="${locale}" lang="${locale}" title="${name}" aria-pressed="${locale === current}">${short}</button>`;
  }).join("");
  container.querySelectorAll("[data-locale]").forEach((button) =>
    button.addEventListener("click", () => {
      if (button.dataset.locale !== current) onChange(button.dataset.locale);
    }),
  );
}
