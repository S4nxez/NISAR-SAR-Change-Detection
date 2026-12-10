# Plan: a forecast for every community the map judges

Status on 2026-12-10, Tefé, production data. This is a plan: nothing in it has changed the method yet.

## The problem

The map shows each community's route status as the last NISAR pass saw it. The early warning
([`docs/early-warning.md`](early-warning.md)) forecasts only the **monitored** ones: the communities a pass linked
to Tefé through a channel at least as wide as the narrowest width level (40 m). The other classes
(`worker/src/worker/domain/connectivity.py`) get no forecast:

| Class | Communities | What it means | Forecast |
|---|---|---|---|
| monitored | 122 | linked to the hub through ≥ 40 m on at least one pass | yes |
| unresolved | 40 | water within the access radius (1 km), never linked through ≥ 40 m | no |
| inland | 47 | no water within the access radius on any pass | no |

On the pass of 2026-11-23 the map showed 10 communities isolated and the forecast tab 3: the 3 monitored ones whose
cut-off level was above the gauge. The other 7 were unresolved or inland. Both numbers are right, but the page does
not say so, and the map calls an unresolved community "isolated" although the classification exists precisely
because that call would be a false alarm.

## Diagnostic of the 40 unresolved communities

The route analysis of every evaluated pass (18 passes, 2025-11-04 to 2026-11-23, gauge 795–1869 cm, so both the dry
season and the flood) was run again from the stored water rasters with the worker's own functions
(`connectivity`, `hold_sentinel1`, `classify`), as stored and with two variants. Run as stored, it gives the
production class of all 209 communities, so the variants are compared on the same footing. The low-water rule was
left out; it only removes routes, and no class changed without it.

| Variant | monitored | unresolved | inland | Unresolved that become monitored |
|---|---|---|---|---|
| As stored (production) | 122 | 40 | 47 | |
| A 20 m width level (`widths_m` 20, 40, 60, 100, 200, 400) | 134 | 28 | 47 | 12 |
| Water under vegetation as a route (at most at risk) | 122 | 47 | 40 | 0 |

- **12 are linked by one-pixel channels.** Every pass that linked them did so only at the "any water" level (one
  20 m pixel, corners counted). A 20 m width level makes them monitored; their routes stay at most at risk, since the
  safe width (60 m) does not change. They are: Campo Novo, Sapia, Castanheirinha, São Jose, Barreirinha, Cairara,
  Sacai, Igarape Açu, Acapu, Feliciana, Moura, Macedo.
- **Water under vegetation links none of them.** L band flagged flooded forest on 12 of the 18 passes (366 km² at
  the 2026-06-25 flood), and no unresolved community is linked through it. It only brings 7 inland communities
  within 1 km of some water (they become unresolved). This hypothesis is rejected.
- **28 are never linked at all,** at any width, on any pass, flood included. The water near them is a lake or creek
  that the radar never sees reach Tefé's water. The distance from each one's point to the nearest water that is
  linked to the hub (any width, 8 neighbours), at 1869, 1254 and 840 cm:
  - **10 are at the edge of the area** (49–55 km from the centre of a 55 km circle): Buiu, Cate Espera, Itauba,
    Marajó, Mari Mari, Novo Amparo, Paxiubinha, Peixe Boi, Prainha, Preciosa. Pixels outside the circle are never
    water (`area_mask`), and a 1 km band at the edge of the data is dropped (`edge_margin_m`): their channel to the
    river very likely runs outside the area.
  - **16 have hub-linked water 1.4 to 6 km away** (most about 2 km): Bau, Betel, Jataua, Maranata, Miriti,
    Muquental, Nova Ineja, Nova Sião (two), Piraruaia, Ramal do Bacuri, Sapia, São João do Miriti, São Raimundo do
    Sapia, Tiririca, Tuiuca. Their points are the census dwellings
    ([`community-audit.md`](community-audit.md)), and only 3 of the 209 communities have a pier (`access`): routes
    start at the houses, not where the boats leave. Some are not reached by boat at all ("Ramal" is a road;
    Maranata is 4 km from Tefé).
  - **2 are 11 km from it** (Felicidade, Ze Belo): inland lakes; they do not depend on the river.

Sentinel-1 is no way out of this: 15 of the 18 passes already added the channels Sentinel-1 sees at 10 m, and an
own water occurrence from the Sentinel-1 archive (hundreds of dates, about 85 GB, 6–12 hours on the Pi, a new
gauge record period and a new validation of the 122 monitored) would give the river twin channels the radar never
confirms.

## Plan

Steps in order. Each is its own pull request against `develop` with its tests (AGENTS.md); the steps that change
the area files make the backend re-judge every pass on its next pass search (`reevaluate_pass`, about 1 minute a
pass) and the early warning is rebuilt the next day (`build_early_warning`, PR #66).

### 1. Say what the forecast covers (frontend)

- The map: an unresolved community is shown as "route unresolved" (its channels are narrower than the radar
  resolves), never as isolated; an inland one as "not on the river".
- The forecast tab: "N of the M communities the radar sees isolated have a forecast", and a community without one
  says why (its class).
- Outcome: the map and the forecast never contradict each other. No method change.
- Tests: the status and count rules in `frontend/src` modules (`node:test`).

### 2. A 20 m width level, shown for what it is

- `widths_m` of `tefe.json` gets 20. The rule for monitored and the safe width do not change.
- Preview (the early warning issued on 2026-12-09, run offline twice on the same 18 passes and telemetry, as stored
  and with the 20 m level):

  | | As stored | With 20 m |
  |---|---|---|
  | Monitored | 122 | 134 |
  | Below their cut-off level on the issue day (860 cm) | 10 | 21 |
  | Hindcast: cut-offs warned / observed | 13 / 13 | 25 / 25 |
  | Hindcast: median lead | 35 days | 18 days |
  | Hindcast: false alarms | 95 | 95 |

  The 12 new cut-off levels (median, 10–90 % range):

  | Community | Passes linked | Isolated below |
  |---|---|---|
  | Sapia | 14 of 16 | 610 cm (–, 760) |
  | São Jose | 7 of 18 | 1080 cm (1060, 1260) |
  | Castanheirinha | 3 of 18 | 1650 cm (1540, 1780) |
  | Campo Novo | 6 of 15 | 1700 cm (1550, 2000) |
  | Acapu, Feliciana, Moura, Macedo | 2 of 17 | 1720 cm (1550, 2050) |
  | Barreirinha, Cairara, Sacai, Igarape Açu | 1 of 16 | 1970 cm (1760, 2100) |

- Reading: Sapia and São Jose get a real forecast. The other 10 are linked only near the top of the flood, so the
  forecast calls them isolated almost all year (all 10 at a 99–100 % chance within 7 days today). That is what the
  radar sees, but a one-pixel creek seen once is weak evidence, and the class exists to avoid exactly these alarms.
- So: ship the 20 m level, and show a community whose cut-off is above the gauge's 90th percentile as "reached by
  boat only at high water (above X m)" instead of an isolation warning, until step 5 confirms it. Outcome: 2
  communities with a normal forecast and 10 with a stated seasonal access.
- Check before merging: the diagnostic again with the new area file (it must give 134/28/47) and the early warning
  for the 122 monitored today unchanged.

### 3. Routes beyond the edge of the area

- Route analysis needs the water outside the circle: either a routing margin (the grid covers the circle plus some
  km, judged for routes only, not for counts or coverage) or a larger circle. NISAR frames already reach beyond the
  circle; the grid grows by the margin squared (10 km: about 40 % more pixels, memory and time per pass).
- Outcome: up to 10 more communities forecast, the ones at the edge.
- Check: the diagnostic on the enlarged grid; the communities that stay unlinked keep their class.

### 4. Piers: where the boats leave

- Each community without a pier gets one from local knowledge, OpenStreetMap paths and piers, or the nearest
  hub-linked water reachable by a path (`tools/area-data`, `access` in the communities file). A community reached by
  road is marked so (a new property) and leaves the river classes.
- Outcome: most of the 16 communities with hub-linked water 1.4–6 km away become monitored or are marked as reached
  by land; the same review on the 47 inland communities.
- Check: every new pier has a source in the communities file; the diagnostic before and after.

### 5. Cut-off levels from the people who travel the routes

- For the communities that stay unresolved, and to check the others: the gauge level (Tefé ruler) at which the route
  closes, from the communities and local partners. Stored per community with its source and date; the early warning
  takes it as the prior of the threshold instead of the river twin's (`observed_thresholds` already combines a prior
  with the observations).
- Outcome: a forecast for communities the radar cannot resolve, and an independent check of the radar's thresholds.

### 6. The Sentinel-1 archive, driest years first

- Turn on `SCENE_ARCHIVE_FROM` in production and judge the dates nearest the thresholds first (the 2023 and 2024
  droughts) instead of the newest first: a new ordering option of the scene staging.
- Outcome: no new community, but narrower cut-off ranges for the monitored ones (today they rest on 18 NISAR passes).
  Run overnight: 1–2 minutes and about 120 MB a date, a few days for the whole archive.

### 7. Review the hindcast's false alarms

- Both previews count 95 false alarms against 13 (or 25) cut-offs observed over 14 passes. The hindcast counts a
  warning without a cut-off on the next pass as false; with the river falling most of the dry season and passes 5 to
  12 days apart, a warning may be early rather than false. Check how they are counted (lead window, per community or
  per pass) before trusting either column.
- Outcome: a hindcast number that tells whether a change to the method made the warnings better or worse.

### Not pursued

- Water under vegetation as a route: no community gained (diagnostic above).
- An own water occurrence from Sentinel-1: high cost on the Pi, and the radar already sees at 10 m on most passes
  without linking these communities.

## Done when

- Every community the map shows has either a forecast or a stated reason for not having one.
- The communities with a forecast or a stated seasonal access go from 122 to about 150 (steps 2–4), each with its
  source (radar, pier, local knowledge).
- The early warning's hindcast is no worse for the 122 monitored today, and is reported for the new ones.
