// A search field that suggests communities as you type (WAI-ARIA combobox with a list box): the first ones to look at
// before anything is typed, then the names that match, those that start with it first. The arrow keys move through the
// suggestions, Enter picks one, Escape closes them. Accents and capitals don't matter.
import { escapeHtml } from "../format.js";
import { t } from "../i18n.js";
import { glyph } from "./glyph.js";

export const MAX_OPTIONS = 8;

/** Lower case, without accents: "Alvarães" and "alvaraes" match. */
const plain = (text) => String(text).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** The `options` (`{ id, name }`) a search keeps, at most `most`: the names that start with it, then those with it. */
export function matching(options, query, most = MAX_OPTIONS) {
  const wanted = plain(query.trim());
  if (!wanted) return options.slice(0, most);
  const starts = options.filter((option) => plain(option.name).startsWith(wanted));
  const within = options.filter(
    (option) => plain(option.name).includes(wanted) && !plain(option.name).startsWith(wanted),
  );
  return [...starts, ...within].slice(0, most);
}

/**
 * Wires the field `input` to the list box `list`. `options()` gives every option (`{ id, name, where, note, mark }`)
 * in the order they matter; `onPick(id)` hears of a pick. Returns `{ show(name) }`, which writes the name on screen.
 */
export function setUpCommunitySearch({ input, list, options, onPick }) {
  if (!input || !list) return { show() {} };
  let shown = [];
  let current = -1;
  // What the field says is a name already picked until something is typed over it
  let typed = false;
  let name = "";

  const optionId = (index) => `${list.id}-${index}`;

  function close() {
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    current = -1;
  }

  function mark(index) {
    current = index;
    [...list.children].forEach((item, position) => item.setAttribute("aria-selected", String(position === index)));
    if (index >= 0) input.setAttribute("aria-activedescendant", optionId(index));
    else input.removeAttribute("aria-activedescendant");
  }

  function open() {
    shown = matching(options(), typed ? input.value : "");
    list.innerHTML = shown.length
      ? shown
          .map(
            (option, index) =>
              `<li id="${optionId(index)}" class="cf-option" role="option" aria-selected="false" data-index="${index}">
                ${option.mark ? glyph(option.mark, 11) : "<i></i>"}
                <span class="cf-option-name"><b>${escapeHtml(option.name)}</b> <small>${escapeHtml(option.where ?? "")}</small></span>
                <small class="cf-option-note">${escapeHtml(option.note ?? "")}</small>
              </li>`,
          )
          .join("")
      : `<li class="cf-option cf-option-none" role="option" aria-disabled="true">${t("search.none")}</li>`;
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
    mark(typed && shown.length ? 0 : -1);
  }

  function pick(index) {
    const option = shown[index];
    if (!option) return;
    close();
    show(option.name);
    onPick(option.id);
  }

  function show(next) {
    name = next;
    typed = false;
    input.value = next;
  }

  input.addEventListener("focus", () => {
    input.select?.();
    open();
  });
  input.addEventListener("click", () => {
    if (list.hidden) open();
  });
  input.addEventListener("input", () => {
    typed = true;
    open();
  });
  input.addEventListener("blur", () => {
    close();
    // Left half typed: back to the one on screen
    show(name);
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (list.hidden) open();
      if (!shown.length) return;
      const step = event.key === "ArrowDown" ? 1 : -1;
      mark(current < 0 ? (step > 0 ? 0 : shown.length - 1) : (current + step + shown.length) % shown.length);
    } else if (event.key === "Enter") {
      if (list.hidden) return;
      event.preventDefault();
      pick(current);
    } else if (event.key === "Escape") {
      close();
      show(name);
    }
  });
  // Before the field loses the focus, which would close the list under the pointer
  list.addEventListener("mousedown", (event) => event.preventDefault());
  list.addEventListener("click", (event) => {
    const item = event.target.closest("[data-index]");
    if (item) pick(Number(item.dataset.index));
  });

  return { show };
}
