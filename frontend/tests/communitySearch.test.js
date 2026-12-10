// The forecast's search field: what it suggests and how it is picked.
import { test } from "node:test";
import assert from "node:assert/strict";
import "./helpers/english.js";
import { installDom } from "./helpers/browser.js";
import { matching, setUpCommunitySearch } from "../src/components/communitySearch.js";

const OPTIONS = [
  { id: "a", name: "Nova Esperança", where: "13 km SW", note: "Already cut off", mark: "isolated" },
  { id: "b", name: "Alvarães", where: "", note: "" },
  { id: "c", name: "Nova Jerusalem", where: "8 km N", note: "" },
  { id: "d", name: "Vila Nova", where: "3 km E", note: "" },
];
const names = (options) => options.map((option) => option.name);

test("it suggests the first ones until something is typed, then the names that match, accents aside", () => {
  assert.deepEqual(names(matching(OPTIONS, "", 2)), ["Nova Esperança", "Alvarães"]);
  assert.deepEqual(names(matching(OPTIONS, "ALVARAES")), ["Alvarães"]);
  assert.deepEqual(names(matching(OPTIONS, "nova")), ["Nova Esperança", "Nova Jerusalem", "Vila Nova"]);
  assert.deepEqual(matching(OPTIONS, "zzz"), []);
  assert.equal(matching(OPTIONS, "a", 2).length, 2);
});

function field() {
  const document = installDom(
    '<input id="i" role="combobox" /><ul id="l" role="listbox" hidden></ul><button>x</button>',
  );
  const [input, list] = [document.querySelector("#i"), document.querySelector("#l")];
  const picked = [];
  const search = setUpCommunitySearch({ input, list, options: () => OPTIONS, onPick: (id) => picked.push(id) });
  const type = (text) => {
    input.value = text;
    input.dispatchEvent(new window.Event("input"));
  };
  const key = (name) => {
    const event = new window.KeyboardEvent("keydown", { key: name, cancelable: true });
    input.dispatchEvent(event);
    return event;
  };
  const shown = () => [...list.querySelectorAll(".cf-option-name b")].map((name) => name.textContent);
  return { document, input, list, picked, search, type, key, shown };
}

test("it opens on focus with everything, even over a name already picked, and filters as you type", () => {
  const { input, list, search, type, shown } = field();
  search.show("Alvarães");
  input.focus();
  assert.equal(list.hidden, false);
  assert.equal(input.getAttribute("aria-expanded"), "true");
  assert.equal(shown().length, 4, "the name on screen is no search");
  assert.match(list.children[0].textContent, /Nova Esperança\s*13 km SW\s*Already cut off/);
  assert.ok(list.children[0].querySelector(".glyph-isolated"));

  type("vila");
  assert.deepEqual(shown(), ["Vila Nova"]);
  assert.equal(list.children[0].getAttribute("aria-selected"), "true", "the first match is ready for Enter");
  type("zzz");
  assert.match(list.textContent, /No community with that name/);
});

test("Enter picks the marked one; the arrows move through them, around", () => {
  const { input, list, picked, type, key } = field();
  type("nova");
  key("ArrowDown");
  assert.equal(input.getAttribute("aria-activedescendant"), "l-1");
  key("ArrowUp");
  key("ArrowUp");
  assert.equal(input.getAttribute("aria-activedescendant"), "l-2");
  assert.equal(key("Enter").defaultPrevented, true);
  assert.deepEqual(picked, ["d"]);
  assert.equal(input.value, "Vila Nova");
  assert.equal(list.hidden, true);

  assert.equal(key("Enter").defaultPrevented, false, "closed: nothing to pick");
  key("ArrowDown");
  assert.equal(list.hidden, false);
  key("Enter");
  assert.deepEqual(picked, ["d", "a"]);
});

test("a click picks; Escape and leaving the field put back the name on screen", () => {
  const { document, input, list, picked, search, type, key } = field();
  input.focus();
  list.children[2].querySelector("b").dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
  assert.deepEqual(picked, ["c"]);

  search.show("Alvarães");
  type("nov");
  key("Escape");
  assert.equal(input.value, "Alvarães");
  assert.equal(list.hidden, true);

  type("nov");
  input.focus();
  document.querySelector("button").focus();
  assert.equal(input.value, "Alvarães");
  assert.equal(list.hidden, true);
  const down = new window.MouseEvent("mousedown", { cancelable: true });
  list.dispatchEvent(down);
  assert.equal(down.defaultPrevented, true, "the list keeps the field's focus");
});

test("the names are escaped, and without the field nothing breaks", () => {
  const document = installDom('<input id="i" /><ul id="l" hidden></ul>');
  const [input, list] = [document.querySelector("#i"), document.querySelector("#l")];
  setUpCommunitySearch({ input, list, options: () => [{ id: "x", name: "<i>x</i>" }], onPick() {} });
  input.focus();
  assert.equal(list.querySelector("b i"), null);
  assert.doesNotThrow(() =>
    setUpCommunitySearch({ input: null, list: null, options: () => [], onPick() {} }).show("x"),
  );
});
