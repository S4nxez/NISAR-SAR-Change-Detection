# Early warning (experimental)

**Question.** Had this existed during the 2026 dry season, how many days in advance would it have warned the people
running the drought response in Tefé which communities were going to lose their water route?

It is a proof of concept, kept apart from the main record: it never changes a status, a count or a colour of the main
view, and the page shows it in its own **Forecast** tab next to the map's (`#t=forecast` links to it), marked
"Experimental · hindcast". Without a published file the tab says so.

## Method

1. **River twin.** For every pixel, the JRC Global Surface Water occurrence (Pekel et al., 2016) says in what share of
   the observations of 1984–2021 it was water. Over the same years the Tefé gauge (ANA 12900001) gives the distribution
   of the river level. A pixel with occurrence `o` is taken to dry out below the level that was exceeded `o` % of the
   time: `drying_level = quantile(levels, 1 - o/100)`. The water at any gauge level `L` is then the pixels with
   `drying_level < L`.
2. **Thresholds per community.** At every level from the record's low to the issue day's level, in 10 cm steps, the
   same route analysis the worker runs on a radar pass (connectivity to the hub and narrowest width) is run on the
   synthetic water. A community's `at_risk_below_cm` is the highest level at which its route is no longer safe, and
   `isolated_below_cm` the highest at which it has no route at all. Only the 101 distinct drying levels change the water,
   so each distinct mask is analysed once.
3. **Thresholds from observations.** The twin's levels are the prior, not the answer: the occurrence ages, lakes lag
   the gauge and rain-fed ground breaks the assumption behind the drying levels. Every NISAR pass of the record and
   every Sentinel-1 scene of the archive (since 2015, judged one by one by the pipeline's `assess_scene`) that judged a
   community at a known gauge level is an observation of it: seen cut off at level `x`, the community's cut-off level is
   at or above `x`; seen connected, its at-risk level is below `x`. The belief over each level is a distribution over
   the levels of the gauge record every 10 cm, plus "never" (the community keeps that route down to the lowest one).
   The prior is a normal around the twin's level (a step below the levels swept when the twin never sees the route
   lost). Each observation is read right with probability `1 - error`: 0.05 for NISAR, the method's own radar, and 0.15
   for Sentinel-1, which sees little under trees and reads wind-roughened water as land. The spread of the prior is
   learnt from every community's observations at once (empirical Bayes over 25, 50, 100, 200 and 400 cm, 100 cm
   without observations): the further the twin is from what the radar sees, the less it is trusted. Each level is
   reported as the median of its belief (the at-risk level never below the cut-off one) with its 10–90 % range and the
   number of observations of each sensor behind it. Every new pass or scene moves the belief: run the early warning
   again (`domain/observed_thresholds.py`).
4. **Level forecast.** The gauge anomaly against the day-of-year climatology persists: the forecast for day `t + h` is
   the climatology of that day plus the anomaly of day `t`. Its 10/50/90 % range comes from the errors of the same
   forecast issued every 5 days over the whole record, using only data before each issue date. This is a baseline, not
   a hydrological model: an ensemble forecast (Pappenberger et al., 2015; Chevuturi et al., 2022, 2023) would replace it.
5. **Warnings.** For each monitored community and horizon (7, 14, 30 days), the chance the level falls below each
   threshold, from the forecast quantiles, each candidate level of the threshold weighed by its probability: an
   uncertain threshold spreads the chance. `expected_cutoff_date` is the first day the median falls below
   `isolated_below_cm`.
6. **Hindcast.** The forecast is issued on 1 August, 15 August and 1 September 2026, each time with only the data of
   that day: the gauge up to it and the observations made before it. A community is warned when a forecast before the
   radar saw it isolated expected its cut-off; the lead time is the days between the first such forecast and the radar
   pass. A false alarm is a community expected to be cut off that the radar judged and never saw isolated. The radar
   truth is the NISAR passes of the main record; Sentinel-1 scenes only inform the thresholds.
7. **Validation.** For every evaluated NISAR pass, the synthetic water at the pass day's level is compared with the
   radar water (IoU over the area, over permanent water and over seasonal ground). Every observation's status is
   compared with the twin's (`status_confusion`) and with the one the thresholds give once that observation is left
   out of them (`threshold_confusion`, leave-one-out), overall and by sensor.

Only communities the whole record classes as `monitored` get thresholds; `unresolved`, `inland` and `no_data` ones are
listed with their class only.

## Data

| Input | Source |
|---|---|
| Water occurrence | JRC Global Surface Water v1.4, occurrence 1984–2021 (Pekel et al., 2016), the area's `<id>_occurrence.png` |
| Gauge record | ANA HidroWeb, station 12900001 (Tefé), daily levels, plus the project's own telemetry since 2025 (`fixtures/data/aois/tefe/gauge_history.json`, built by `scripts/fetch_gauge_history.py`) |
| Radar truth | The evaluated NISAR passes of the main pipeline (water masks and community statuses) |
| Sentinel-1 archive | Sentinel-1 RTC (Planetary Computer) since `SCENE_ARCHIVE_FROM`, every date judged on its own by `assess_scene` (community statuses only, no raster kept) |

The gauge changed datum in 2024: the levels up to 2024-08-13 are moved to the current datum (+497 cm), and the days
from 2024-08-14 to 2024-12-31, whose datum is inconsistent, are left out. The current datum matches the telemetry
(1071.5 cm on 2025-10-20 in both).

## Running it

```sh
cd worker
# The record's observations: the classes, the evaluated NISAR passes and the judged Sentinel-1 scenes
BACKEND_URL=http://localhost:8080 WORKER_TOKEN=... python -m worker observations --area tefe --out observations.json
python -m worker early-warning \
  --area-file ../server/src/main/resources/areas/tefe.json \
  --occurrence ../server/src/main/resources/areas/tefe_occurrence.png \
  --gauge ../fixtures/data/aois/tefe/gauge_history.json \
  --observations observations.json \
  --issued-at 2026-09-01 \
  --out ../fixtures/data/aois/tefe/early_warning.json
```

The observations file lists the record's `classes` and its passes and scenes: per entry its `pass_id`, `date`,
`sensor` (`nisar`, the default, or `sentinel1`), `statuses` and optionally a `water` mask file (`.npy` or `.npz` with
the 0/1/2/255 codes, for the IoU of the validation). `python -m worker observations` writes it from the backend
(`GET /internal/worker/areas/{aoi}/observations`, the worker's token); it can also be written by hand (`--passes` is
the old name of the option). `--prior-sd-cm` fixes the spread of the prior instead of learning it. It takes about half
an hour on a laptop for Tefé, nearly all of it the twin's sweep. The output format is in
[CONTRACTS.md](../CONTRACTS.md); the backend serves it at `GET /api/v1/aois/{aoi}/early-warning`.

**The Sentinel-1 archive.** The backend judges it with its recurring work (`PIPELINE_SCHEDULE`, production only) once
`SCENE_ARCHIVE_FROM` (`river.pipeline.scene-archive.from`) gives the archive's first day, e.g. `2015-01-01`. It is off
by default: the archive is hundreds of dates of about 120 MB each to read. The backend searches the archive once a day,
then stages one date at a time (`river.pipeline.scene-archive.staged-jobs`), the newest first; the worker judges each
in a minute or two. A date judged with an earlier version of the area files is judged again. To turn it on in a stack,
add `SCENE_ARCHIVE_FROM: ${SCENE_ARCHIVE_FROM:-}` to the backend's environment in `podman-compose.yml` and the
variable to the stack's `.env` (every variable the compose file reads must be there, `docs/devops.md`).

**Publishing it in production** (`RIVER_SOURCE=pipeline`): copy the file to `<folder>/aois/<id>/early_warning.json` on
the server, outside the checkout, set `RIVER_EARLY_WARNING_HOST_DIR=<folder>` in the `.env` and recreate the backend
(`podman-compose up -d backend`). The backend checks the file at most once a minute, so a new version needs no restart.
Without the variable the backend mounts the empty `early-warning/` folder of the repository and answers 404.

The fixture `fixtures/data/aois/tefe/early_warning.json` was generated by this command with **hand-made passes**
(`fixtures/data/aois/tefe/early_warning_passes.json`): its hindcast numbers exercise the page, they are not results.
The results on the real passes are in the pull request that introduced this section.

## Limits

- Width is not depth: a wide channel can be too shallow for a boat, and the occurrence map cannot tell.
- Sentinel-1 (C band) sees little under trees and reads wind-roughened water as land. Its scenes weigh less than NISAR
  passes, but many scenes wrong the same way still move a threshold. A community never seen near its threshold keeps
  roughly the twin's level and a wide range.
- The range of a threshold takes every observation's error as independent of the others'. Errors that repeat (a lake
  lagging the gauge every dry season) make it narrower than it should be.
- The river twin assumes the water at a given gauge level is the same every year; sandbanks and channels move.
- The forecast persists today's anomaly: it cannot see a rain event coming, and its range comes from past errors.
- One gauge stands for the whole area; lakes and side channels can lag behind or lead the main river.
- The hindcast covers one dry season and a few radar passes: its numbers are an illustration, not a skill score.

## References

- Pekel, J.-F., Cottam, A., Gorelick, N., Belward, A. S. (2016). High-resolution mapping of global surface water and
  its long-term changes. *Nature* 540, 418–422.
- Pappenberger, F., Ramos, M. H., Cloke, H. L., et al. (2015). How do I know if my forecasts are better? Using
  benchmarks in hydrological ensemble prediction. *Journal of Hydrology* 522, 697–713.
- Chevuturi, A., Klingaman, N. P., Woolnough, S. J., et al. (2022, 2023). Forecasting annual maximum and minimum water
  levels of the Amazon river with statistical and seasonal forecast models.
- Santos de Lima, L., et al. (2024). Severe droughts reduce river navigability and isolate communities and
  businesses in the Brazilian Amazon. *Communications Earth & Environment* 5.
- Bangor University river navigability dataset for the Amazon, Zenodo, doi:10.5281/zenodo.19099190.
- Instituto de Desenvolvimento Sustentável Mamirauá: community knowledge of the Tefé lake and Middle Solimões.
