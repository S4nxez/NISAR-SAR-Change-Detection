// The early warning (CONTRACTS.md, early_warning.json): a hindcast of how many days ahead the river twin would have
// warned which communities lose their route. When a community is expected to be cut off is told by a window (within a
// week, two weeks, a month, later, not expected), coloured like the map (red, amber, grey, green) so both tabs speak
// the same language; its words stay its own, since a probability is not an observed status.
import { escapeHtml, formatDay, formatShortDay } from "../format.js";

export const HORIZONS = [7, 14, 30];

/** "Median warning: N days before ...; X of Y communities warned; Z false alarms", or what the hindcast lacks. */
export function headline(hindcast) {
  const summary = hindcast?.summary ?? {};
  const observed = summary.observed ?? 0;
  const alarms = summary.false_alarms ?? hindcast?.false_alarms?.length ?? 0;
  const alarmsText = `${alarms} false alarm${alarms === 1 ? "" : "s"}`;
  if (!observed) return `No community was seen cut off by the radar in the hindcast; ${alarmsText}.`;
  const lead = summary.median_lead_days;
  const leadText =
    lead == null
      ? "No community was warned before the radar saw its cut-off"
      : `Median warning: ${Math.round(lead)} days before the radar saw the cut-off`;
  return `${leadText}; ${summary.warned ?? 0} of ${observed} communities warned; ${alarmsText}.`;
}

/** Monitored communities, the soonest expected cut-off first; those the median path never cuts off after them. */
export function sortedCommunities(report) {
  return (report?.communities ?? [])
    .filter((community) => community.class === "monitored")
    .slice()
    .sort((a, b) => {
      const da = a.expected_cutoff_date ?? "9999-12-31";
      const db = b.expected_cutoff_date ?? "9999-12-31";
      return da === db ? a.community_id.localeCompare(b.community_id) : da.localeCompare(db);
    });
}

/** The windows an expected cut-off falls in, counted in days from the forecast; the sooner, the hotter its colour. */
export const WINDOWS = [
  { id: "week", label: "≤ 7 d", title: "Cut off expected within 7 days", maxDays: 7 },
  { id: "fortnight", label: "8–14 d", title: "Cut off expected in 8 to 14 days", maxDays: 14 },
  { id: "month", label: "15–30 d", title: "Cut off expected in 15 to 30 days", maxDays: 30 },
  { id: "later", label: "> 30 d", title: "Cut off expected after 30 days", maxDays: Infinity },
  { id: "none", label: "None", title: "No cut-off expected", maxDays: null },
];

const DAY_MS = 86_400_000;

/** Whole days from one ISO date to another; null when either is missing. */
export function daysBetween(from, to) {
  if (!from || !to) return null;
  return Math.round((Date.parse(to) - Date.parse(from)) / DAY_MS);
}

/** The window of a community's expected cut-off: "none" without one, "later" when the forecast day is unknown. */
export function cutoffWindow(report, community) {
  if (!community?.expected_cutoff_date) return "none";
  const days = daysBetween(report?.issued_at, community.expected_cutoff_date);
  if (days == null) return "later";
  return WINDOWS.find((item) => item.maxDays != null && days <= item.maxDays).id;
}

/** "in 6 days", "in 1 day", "on the forecast day" (or before it); null without a number of days. */
export function cutoffIn(days) {
  if (days == null) return null;
  if (days <= 0) return "on the forecast day";
  return `in ${days} day${days === 1 ? "" : "s"}`;
}

/** How many monitored communities fall in each window, and in all of them. */
export function windowCounts(report) {
  const counts = Object.fromEntries([["all", 0], ...WINDOWS.map((item) => [item.id, 0])]);
  for (const community of sortedCommunities(report)) {
    counts.all += 1;
    counts[cutoffWindow(report, community)] += 1;
  }
  return counts;
}

/** p(isolated) at a horizon as a percentage, or a dash. */
export function isolationChance(community, horizon) {
  const warning = (community.warnings ?? []).find((item) => item.horizon_days === horizon);
  return warning?.p_isolated == null ? "—" : `${Math.round(warning.p_isolated * 100)} %`;
}

/** The share of communities in each window, as one bar of coloured segments (the filters give the numbers). */
function spreadBar(counts) {
  const segments = WINDOWS.filter((item) => counts[item.id] > 0)
    .map((item) => `<span class="ew-seg ew-when-${item.id}" style="flex-grow: ${counts[item.id]}"></span>`)
    .join("");
  return segments ? `<div class="ew-spread" aria-hidden="true">${segments}</div>` : "";
}

/**
 * The filters, one segment of a single bar per window with communities in it, underlined in its colour and with its
 * count; "All" first. Empty windows are left out, so the bar holds only what can be picked.
 */
function windowFilters(counts, active) {
  const segment = (id, label, title, coloured) =>
    `<button type="button" class="ew-filter${coloured ? ` ew-when-${id}` : ""}" data-window="${id}"
      aria-pressed="${id === active}" title="${title}">${label}<b class="ew-filter-count">${counts[id]}</b></button>`;
  const windows = WINDOWS.filter((item) => counts[item.id] > 0)
    .map((item) => segment(item.id, item.label, item.title, true))
    .join("");
  return `<div class="ew-filters" role="group" aria-label="Show the communities expected to be cut off">
    ${segment("all", "All", "Every monitored community", false)}${windows}</div>`;
}

/** A community's row: its name and when it is expected to be cut off, in its window's colour, then its chances. */
function row(report, community, { name, selected }) {
  const id = community.community_id;
  const windowId = cutoffWindow(report, community);
  const when = community.expected_cutoff_date
    ? (cutoffIn(daysBetween(report?.issued_at, community.expected_cutoff_date)) ?? "expected")
    : "not expected";
  const date = community.expected_cutoff_date ? `~ ${formatDay(community.expected_cutoff_date)}` : "";
  const chips = HORIZONS.map((h) => {
    const warning = (community.warnings ?? []).find((item) => item.horizon_days === h);
    const likely = (warning?.p_isolated ?? 0) >= 0.5;
    return `<span class="ew-chip${likely ? " is-likely" : ""}" title="Chance of being cut off within ${h} days">${h} d ${isolationChance(community, h)}</span>`;
  }).join("");
  return `<li><button type="button" class="ew-row ew-when-${windowId}${selected ? " is-selected" : ""}"
      aria-pressed="${selected}" data-community="${escapeHtml(id)}">
      <span class="ew-name">${escapeHtml(name)}</span>
      <span class="ew-when">${community.expected_cutoff_date ? "Cut off " : "Cut-off "}${when}</span>
      <span class="ew-chips">${chips}</span>
      <span class="ew-date telemetry">${date}</span></button></li>`;
}

/**
 * Fills `container` with the hindcast headline, how the communities spread over the cut-off windows, a filter per
 * window and the communities of the window picked (`windowId`, "all" by default), soonest cut-off first. `names` maps
 * community ids to names (from the main view); `onSelect(id)` and `onWindow(id)` are called on a pick. Returns the
 * rows listed.
 */
export function renderEarlyWarningPanel(
  container,
  report,
  { names = {}, selectedId = null, onSelect = () => {}, windowId = "all", onWindow = () => {} } = {},
) {
  const communities = sortedCommunities(report);
  const counts = windowCounts(report);
  const shown =
    windowId === "all" ? communities : communities.filter((community) => cutoffWindow(report, community) === windowId);
  const rows = shown
    .map((community) =>
      row(report, community, {
        name: names[community.community_id] ?? community.community_id,
        selected: community.community_id === selectedId,
      }),
    )
    .join("");
  const empty = communities.length ? "No community in this window." : "No monitored community.";
  container.innerHTML = `
    <p class="ew-headline">${escapeHtml(headline(report?.hindcast))}</p>
    <p class="ew-issued telemetry">Forecast of ${formatDay(report?.issued_at)} · when each community is expected to
      lose its route</p>
    ${spreadBar(counts)}
    ${communities.length ? windowFilters(counts, windowId) : ""}
    <ol class="ew-list">${rows || `<li class="ew-empty">${empty}</li>`}</ol>`;
  container
    .querySelectorAll("[data-community]")
    .forEach((button) => button.addEventListener("click", () => onSelect(button.dataset.community)));
  container
    .querySelectorAll("[data-window]")
    .forEach((button) => button.addEventListener("click", () => onWindow(button.dataset.window)));
  return shown;
}

/** The river level read on `day`, or on the last day before it with a reading; null without one. */
export function levelOn(report, day) {
  if (!day) return null;
  const before = (report?.observed_level ?? []).filter((item) => item.date <= day && item.level_cm != null);
  return before.reduce((latest, item) => (!latest || item.date > latest.date ? item : latest), null);
}

/**
 * What the card says about a community: its expected cut-off, its thresholds and their likely ranges, the radar
 * observations they rest on, the level on the forecast day and how far above the cut-off that was (negative: already
 * below it), and its chances at every horizon (null when unknown).
 */
export function communityOutlook(report, community) {
  const reading = levelOn(report, report?.issued_at);
  const cutOffCm = community?.isolated_below_cm ?? null;
  return {
    cutoffDate: community?.expected_cutoff_date ?? null,
    atRiskCm: community?.at_risk_below_cm ?? null,
    cutOffCm,
    atRiskRange: community?.at_risk_below_range_cm ?? null,
    cutOffRange: community?.isolated_below_range_cm ?? null,
    observations: community?.observations ?? null,
    levelCm: reading?.level_cm ?? null,
    levelDate: reading?.date ?? null,
    marginCm: reading && cutOffCm != null ? Math.round(reading.level_cm - cutOffCm) : null,
    chances: HORIZONS.map((horizon) => {
      const warning = (community?.warnings ?? []).find((item) => item.horizon_days === horizon);
      return { horizon, atRisk: warning?.p_at_risk ?? null, isolated: warning?.p_isolated ?? null };
    }),
  };
}

const centimetres = (cm) => (cm == null ? "—" : `${Math.round(cm)} cm`);
const percent = (p) => (p == null ? "—" : `${Math.round(p * 100)} %`);
const barWidth = (p) => `${Math.round(Math.max(0, Math.min(1, p ?? 0)) * 100)}%`;

/**
 * The likely range of a threshold (its 10-90 % range): "likely 820–880 cm", or "likely up to 880 cm" when the low end
 * is "never" (below every level of the record); null without a range, or when it is never reached at all.
 */
export function rangeText(range) {
  const [low, high] = Array.isArray(range) ? range : [null, null];
  if (high == null) return null;
  if (low == null) return `likely up to ${Math.round(high)} cm`;
  if (Math.round(low) === Math.round(high)) return `likely ${Math.round(high)} cm`;
  return `likely ${Math.round(low)}–${Math.round(high)} cm`;
}

const counted = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/**
 * What the thresholds rest on: "From 3 NISAR passes and 12 Sentinel-1 scenes"; the river twin alone when no radar
 * observation judged the community; null for a report without the counts.
 */
export function evidenceText(observations) {
  if (!observations) return null;
  const nisar = observations.nisar ?? 0;
  const sentinel1 = observations.sentinel1 ?? 0;
  if (!nisar && !sentinel1) return "From the river twin alone: no radar observation of it yet";
  const parts = [];
  if (nisar) parts.push(counted(nisar, "NISAR pass", "NISAR passes"));
  if (sentinel1) parts.push(counted(sentinel1, "Sentinel-1 scene", "Sentinel-1 scenes"));
  return `From the river twin and ${parts.join(" and ")}`;
}

/** "40 cm above the cut-off", "15 cm below the cut-off", "at the cut-off"; null without both levels. */
export function marginText(marginCm) {
  if (marginCm == null) return null;
  if (marginCm === 0) return "at the cut-off";
  return `${Math.abs(marginCm)} cm ${marginCm > 0 ? "above" : "below"} the cut-off`;
}

/** The card of the community picked in the list, under the chart; a prompt when none is picked. */
export function renderCommunityCard(container, report, community, { name = null } = {}) {
  if (!community) {
    container.innerHTML = '<p class="ew-empty">Pick a community in the list to see its thresholds and chances.</p>';
    return;
  }
  const outlook = communityOutlook(report, community);
  const days = cutoffIn(daysBetween(report?.issued_at, outlook.cutoffDate));
  const cutoff = outlook.cutoffDate
    ? `Cut off expected around <b>${formatDay(outlook.cutoffDate)}</b>${days ? ` <span class="ew-when">${days}</span>` : ""}`
    : "No cut-off expected on the forecast's median path";
  const margin = marginText(outlook.marginCm);
  const likely = (range) => {
    const text = rangeText(range);
    return text ? `<small>${text}</small>` : "";
  };
  const evidence = evidenceText(outlook.observations);
  const chances = outlook.chances
    .map(
      ({ horizon, atRisk, isolated }) => `<li class="ew-chance">
        <span class="ew-chance-horizon telemetry">${horizon} d</span>
        <span class="ew-chance-bar" role="img" aria-label="Within ${horizon} days: ${percent(isolated)} cut off, ${percent(atRisk)} at risk">
          <i class="ew-chance-risk" style="width: ${barWidth(atRisk)}"></i><i class="ew-chance-cut" style="width: ${barWidth(isolated)}"></i>
        </span>
        <span class="ew-chance-value">${percent(isolated)}</span>
      </li>`,
    )
    .join("");
  container.innerHTML = `
    <article class="ew-card ew-when-${cutoffWindow(report, community)}">
      <div class="ew-card-main">
      <p class="telemetry">Selected community</p>
      <h3 class="ew-card-name">${escapeHtml(name ?? community.community_id)}</h3>
      <p class="ew-card-cutoff">${cutoff}</p>
      <dl class="ew-card-levels">
        <div><dt class="telemetry">At risk below</dt><dd>${centimetres(outlook.atRiskCm)}${likely(outlook.atRiskRange)}</dd></div>
        <div><dt class="telemetry">Cut off below</dt><dd>${centimetres(outlook.cutOffCm)}${likely(outlook.cutOffRange)}</dd></div>
        <div><dt class="telemetry">Level on ${outlook.levelDate ? formatShortDay(outlook.levelDate) : "forecast day"}</dt>
          <dd>${centimetres(outlook.levelCm)}${margin ? `<small>${margin}</small>` : ""}</dd></div>
      </dl>
      ${evidence ? `<p class="ew-card-evidence">${escapeHtml(evidence)}</p>` : ""}
      </div>
      <div class="ew-card-chances">
        <p class="telemetry">Chance of being cut off within</p>
        <ol class="ew-chance-list">${chances}</ol>
        <p class="ew-chance-key telemetry"><i class="ew-key-cut"></i>Cut off <i class="ew-key-risk"></i>At risk</p>
      </div>
    </article>`;
}

/** How it works and what it cannot see, as published with it: a readable paragraph and numbered limits. */
export function renderLimits(container, report) {
  const summary = report?.method?.summary;
  const limits = report?.method?.limitations ?? [];
  const method = summary
    ? `<div class="ew-notes-method">
        <h3 class="section-title">How it works</h3>
        <p class="ew-notes-text">${escapeHtml(summary)}</p>
      </div>`
    : "";
  const cards = limits
    .map(
      (limit, index) =>
        `<li class="ew-limit"><span class="ew-limit-index" aria-hidden="true">${String(index + 1).padStart(2, "0")}</span><p>${escapeHtml(limit)}</p></li>`,
    )
    .join("");
  const list = limits.length
    ? `<div class="ew-notes-limits">
        <h3 class="section-title">What it cannot see</h3>
        <ol class="ew-limits-list">${cards}</ol>
      </div>`
    : "";
  container.innerHTML = method + list;
  container.hidden = !method && !list;
}
