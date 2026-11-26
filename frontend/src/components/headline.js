// The result of the day, written as a sentence: how many communities lost their water route, with the number in the
// stencil face. Built from the communities of the pass on screen.
import { escapeHtml, daysBetween, formatDay, formatShortDay } from "../format.js";
import { countByStatus } from "../status.js";

/** The telemetry line over the sentence: the pass day and, when it isn't the `day` asked for, how they relate. */
export function headlineMeta(pass, day = null) {
  const parts = [formatDay(pass.acquiredOn)];
  if (day && day !== pass.acquiredOn) {
    const gap = daysBetween(pass.acquiredOn, day);
    if (gap > 0) parts.push(`latest pass before ${formatShortDay(day)}, ${gap} ${gap === 1 ? "day" : "days"} earlier`);
    else
      parts.push(`no full pass before ${formatShortDay(day)}: first one ${-gap} ${gap === -1 ? "day" : "days"} later`);
  }
  return parts.join(" · ");
}

/** The sentence: "9 communities have lost the water route to Tefé." with its count apart, to be set in stencil. */
export function headlineSentence(isolated, hubName) {
  if (isolated === 0) return { count: 0, text: `communities have lost their water route to ${hubName}.` };
  return {
    count: isolated,
    text: `${isolated === 1 ? "community has" : "communities have"} lost the water route to ${hubName}.`,
  };
}

/**
 * Renders the headline band for `pass` (null: nothing to show yet). `day` is the day the user asked for, which may
 * have no pass of its own: only then does a line over the sentence say which one it shows, as the clock already does.
 */
export function renderHeadline(container, { pass, communities, hubName, day = null }) {
  if (!pass) {
    container.innerHTML = `<p class="headline-meta telemetry">No record yet</p>
      <h2 class="headline-title">No NISAR pass over the area yet.</h2>
      <p class="headline-sub">The record has no pass to show yet: the next pass is added once NASA publishes it.</p>`;
    return;
  }
  const meta = headlineMeta(pass, day);
  if (!pass.evaluated) {
    const share = pass.coverage == null ? "" : ` (${Math.round(pass.coverage * 100)} % covered)`;
    container.innerHTML = `<p class="headline-meta telemetry">${escapeHtml(meta)}</p>
      <h2 class="headline-title">This pass covers only part of the area.</h2>
      <p class="headline-sub">The radar image is shown, but communities are not evaluated${share}. Pick a full pass in the clock above.</p>`;
    return;
  }
  const { isolated } = countByStatus(communities);
  const sentence = headlineSentence(isolated, hubName);
  const tone = sentence.count > 0 ? "headline-count-alert" : "headline-count-clear";
  const asked = day && day !== pass.acquiredOn ? `<p class="headline-meta telemetry">${escapeHtml(meta)}</p>` : "";
  container.innerHTML = `${asked}
    <h2 class="headline-title"><span class="headline-count ${tone}">${sentence.count}</span> ${escapeHtml(sentence.text)}</h2>`;
}
