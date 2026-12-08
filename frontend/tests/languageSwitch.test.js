import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./helpers/browser.js";
import { LANGUAGE_NAMES, renderLanguageSwitch } from "../src/components/languageSwitch.js";

test("offers Portuguese first, then English, each named in itself, the one on screen pressed", () => {
  const document = installDom('<div id="switch"></div>');
  const container = document.querySelector("#switch");

  renderLanguageSwitch(container, "pt-BR", () => {});

  const buttons = [...container.querySelectorAll("button")];
  assert.deepEqual(
    buttons.map((button) => [button.textContent, button.lang, button.title, button.getAttribute("aria-pressed")]),
    [
      ["PT", "pt-BR", "Português (Brasil)", "true"],
      ["EN", "en", "English", "false"],
    ],
  );
  assert.equal(LANGUAGE_NAMES.en.short, "EN");
});

test("a click on the other language asks for it; one on the language on screen asks for nothing", () => {
  const document = installDom('<div id="switch"></div>');
  const container = document.querySelector("#switch");
  const asked = [];

  renderLanguageSwitch(container, "pt-BR", (locale) => asked.push(locale));
  container.querySelector('[data-locale="pt-BR"]').click();
  container.querySelector('[data-locale="en"]').click();

  assert.deepEqual(asked, ["en"]);
});

test("a page without the switch is left alone", () => {
  assert.doesNotThrow(() => renderLanguageSwitch(null, "en", () => {}));
});
