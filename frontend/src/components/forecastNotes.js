// How the forecast works and what it cannot see, as published with it, in the "How it works" dialog.
import { escapeHtml } from "../format.js";

/** Fills `container` with the report's method and its numbered limits; hidden without either. */
export function renderNotes(container, report) {
  if (!container) return;
  const summary = report?.method?.summary;
  const limits = report?.method?.limitations ?? [];
  const items = limits.map((limit) => `<li>${escapeHtml(limit)}</li>`).join("");
  container.innerHTML = `${summary ? `<p>${escapeHtml(summary)}</p>` : ""}${
    items ? `<h4 class="method-limits-title">What it cannot see</h4><ol class="method-limits">${items}</ol>` : ""
  }`;
  container.parentElement.hidden = !summary && !items;
}
