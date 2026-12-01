# Contracts

The contract between the backend and the worker is [`api/worker-api.md`](api/worker-api.md)
([`api/worker-api.yaml`](api/worker-api.yaml)). This file keeps the other documents the layers exchange.

## Pass list: `layer_ids`

Every item of `GET /api/v1/aois/{aoi}/passes` (and the pass detail, which repeats the item) lists the ids of the layers
the pass has, e.g. `["radar_hh", "sentinel1_vv", "water", "change", "nodata"]`, the same ids as the detail's
`layers[].id`. The page's clock offers only the evaluated passes that have both `radar_hh` and `sentinel1_vv`.

## Communities: classes, `exclusion_reason`, `depends_on` and reasons

How a community is classed and judged is in [`docs/community-classes.md`](docs/community-classes.md). In
`GET /api/v1/aois/{aoi}/communities/{id}` (and the files mode's `communities.geojson` properties):

| Field | Meaning |
|---|---|
| `monitored` | `true` for `monitored` and `dependent` communities (counted on every pass) |
| `exclusion_reason` | Why a community is not monitored: `terra_firme` (`inland`: no water seen nor mapped nearby, no mapped path to the hub or a monitored community), `never_navigable` (`unresolved`, narrow channels only), `unseen_channel` (`unresolved`, a mapped waterway the radar never saw), `road_served` (`road`, a mapped path to the hub), `no_boarding_point`; null when monitored |
| `depends_on` | Ids of the monitored communities a `dependent` one reaches the river through by land, nearest first; `[]` otherwise (optional in the files mode) |

A dependent community's status on a pass comes from its anchors', with the reasons `via_land_connected`,
`via_land_at_risk`, `via_land_cut` (isolated, confirmed), `via_land_no_data`, or `no_route_unconfirmed` for a first
isolation. `GET /api/v1/meta` lists every reason with its status and label.

## Early warning (experimental): `aois/<id>/early_warning.json`

Written offline by the worker's CLI (`python -m worker early-warning`, [`docs/early-warning.md`](docs/early-warning.md)),
served as published by `GET /api/v1/aois/{aoi}/early-warning`: from the data folder in the files mode
(`RIVER_SOURCE=files`), from `RIVER_EARLY_WARNING_DIR` in the pipeline mode; `404` when the area has none. It is a separate, experimental product:
nothing in it changes a status, a count or a colour of the main record. In the pipeline mode, a report written before
the area's communities were rebuilt is served with each community under its current id (found by its former ids, the
`osm_ids` of the area's communities file; a merged community keeps the entry of the point kept) and without the
communities no longer in the area.

`schema_version` `1.2.0` (1.1 adds the thresholds' ranges and what they rest on, `method.thresholds` and
`validation.threshold_confusion`; 1.2 adds the 5 and 95 % quantiles of the level forecast, `method.level_forecast` and
`level_hindcast`; an older reader ignores them). A reader refuses another major version. Required: `schema_version`, `aoi_id` (the area's id),
`experimental` (always `true`), `method`, `issued_at`, `communities`, `hindcast`.

| Field | Meaning |
|---|---|
| `generated_at` | When the file was written (UTC) |
| `method.summary`, `method.limitations[]` | The method in plain words, and its limits, shown with it |
| `method.level_step_cm`, `method.levels_swept_cm` | The 10 cm grid of gauge levels swept, `[lowest, highest]` |
| `method.occurrence_no_data_share` | Share of the area without water occurrence (treated as never water) |
| `method.thresholds` | How the levels were reached: `prior` (`river_twin`), `prior_sd_cm` (spread of the prior around the twin's levels) and `prior_sd_learnt`, `error_rates` (`{nisar, sentinel1}`: chance an observation is read wrong), `levels_cm` (`[lowest, highest]` candidate level) and `observations` (`{nisar, sentinel1}` counted before `issued_at`) |
| `gauge.station_code`, `gauge.datum_note` | The gauge, and how its record was put on the current datum |
| `issued_at` | Date of the forecast: only data available on that day was used |
| `level_forecast[]` | `{date, p05_cm?, p10_cm, p50_cm, p90_cm, p95_cm?}` for each day after `issued_at` (120 days) |
| `method.level_forecast` | `{model, upstream_stations?, upstream_on_issue?}`: the forecast (`recession_aware` or `anomaly_persistence`), the upstream gauges it reads and whether it could on `issued_at` |
| `observed_level[]` | `{date, level_cm}` around `issued_at` (120 days either side) |
| `communities[]` | One per community of the area file, sorted by `expected_cutoff_date` (none last) |
| `communities[].class` | Whole-record class (`monitored`, `dependent`, `unresolved`, `road`, `inland`, `no_data`, [`docs/community-classes.md`](docs/community-classes.md)); only `monitored` ones get thresholds and warnings |
| `communities[].at_risk_below_cm`, `isolated_below_cm` | Gauge level at or below which the community is at risk (route under the safe width) or cut off: the median of the belief the twin's level and the observations before `issued_at` leave (the at-risk one never below the cut-off one); null when it most likely never is within the gauge record |
| `communities[].at_risk_below_range_cm`, `isolated_below_range_cm` | `[p10, p90]` of that belief; a null end stands for "never" (below every level of the record). Null for a community without levels |
| `communities[].twin` | `{at_risk_below_cm, isolated_below_cm}` of the river twin alone (the prior); null for a community without levels |
| `communities[].observations` | `{nisar, sentinel1}`: the passes and scenes before `issued_at` that judged the community; null for a community without levels |
| `communities[].bottleneck` | `{location: [lon, lat], width_class_m}`: approximate point where its safe-width water ends closest to the hub, and the width level of its route, at the at-risk level; null without one |
| `communities[].warnings[]` | `{horizon_days (7, 14, 30), p_at_risk, p_isolated}`: chance the level is below each threshold at that horizon, the threshold's uncertainty included (`p_at_risk` never below `p_isolated`) |
| `communities[].expected_cutoff_date` | First day the median forecast falls below `isolated_below_cm`; null if it never does |
| `hindcast.issues[]` | Past issue dates (each forecast used only the data of its day) |
| `hindcast.communities[]` | `{community_id, observed_isolated_on, first_warned_on, lead_days}` for every monitored community the radar saw isolated after the first issue |
| `hindcast.misses[]`, `false_alarms[]` | Seen isolated but never warned in time; warned, judged by the radar, never seen isolated |
| `hindcast.summary` | `{median_lead_days, warned, observed, false_alarms, passes}` |
| `hindcast.predicted_cutoffs` | Each issue's expected cut-off date by community |
| `validation.mask_iou` | Mean IoU of the synthetic water against the radar's, `{area, permanent_water, seasonal_ground}`; null without masks |
| `validation.status_confusion` | `{observed_vs_synthetic: {observed: {synthetic: count}}, agreement, agreement_by_sensor}`: every observation of a monitored community against the twin's status |
| `validation.threshold_confusion` | `{observed_vs_predicted: {observed: {predicted: count}}, agreement, agreement_by_sensor, held_out}`: every observation against the status the thresholds give once it is left out of them |
| `validation.passes[]` | `{pass_id, date, sensor, level_cm, mask_iou?}`, NISAR passes and Sentinel-1 scenes |
| `level_hindcast` | The long hindcast of the level forecast, or null: `issues {first, last, every_days, count}`, `levels_cm` (the communities' cut-off levels), `horizons_days`, `lead_days`, `probabilities` and per forecast in `models`: `issues` used, `quantile_coverage[h].{all, falling}` (`n`, `below_p05`, `below_p10`, `above_p90`, `above_p95`), `median_abs_error_cm[h]`, `events[h]` (`n`, `base_rate`, `brier`, `reliability[] {p_from, p_to, n, forecast, observed}`, `by_probability[] {p, hits, misses, false_alarms, correct_negatives, pod, far}`) and `falls` (`count`, `by_probability[] {p, warned, pod, median_lead_days, warned_7_days_ahead}`) |
