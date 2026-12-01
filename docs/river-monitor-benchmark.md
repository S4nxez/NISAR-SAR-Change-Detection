# River monitor accuracy benchmark ("exam")

The exam measures how right the river monitor is, so every change to the method can be judged by numbers instead of
by eye. It runs **the worker of the current checkout** as a black box: every exam pass goes to the worker's
`RadarPassAnalyzer` as the `assess_pass` job the backend would stage for it (granule windows, Sentinel-1 tiles, river
gauge, water occurrence, with the area files of `server/src/main/resources/areas/`), and the exam scores what comes
out. The same exam run before and after a change tells whether the change helped. Every run is kept in
`tools/benchmark/history/`, with an index in its `README.md`.

The tool is `tools/benchmark/` (package `river_benchmark`, command `river-benchmark`). It is offline and not part of
the running system: it downloads its own inputs, never talks to the backend and is never deployed.

## Run it

```bash
cd tools/benchmark
python -m venv .venv && . .venv/bin/activate         # or a conda/micromamba env with Python 3.12
pip install -e ../../worker                           # the worker of this checkout, first
pip install -e ".[dev]"                               # rasterio and h5py, to read the COGs and the GCOV products
export BENCHMARK_CACHE_DIR=/path/with/space           # ~15 GB for the Tefé exam
export EARTHDATA_TOKEN=...                            # only while the cache still misses NISAR windows or OPERA tiles
river-benchmark run --label develop-baseline          # --skip-real: synthetic scenes only, no cache, no network
```

The first run downloads the area window of every exam pass (HH and HV), the Sentinel-1 tiles near each pass, the
Sentinel-2 scenes, the OPERA DSWx tiles, the static maps and the river gauge into the cache, and freezes every search
(`*search*.json`), so later runs read only the cache and see the same inputs. The cache of the former monitor's exam
(`MONITOR_CACHE_DIR`) can be used as it is: NISAR windows, Sentinel-2, OPERA, the static maps and the gauge keep the
same files. Its `sentinel1/` folder cannot: it holds VV already filtered on the area grid, and the worker filters the
tiles itself; the exam downloads them again into `sentinel1_tiles/` (Planetary Computer, no account).

Without a token the exam still runs on what the cache has: OPERA files missing from it are skipped and the report says
which references each pass had; a NISAR window missing from it stops the run.

A run takes about two to three minutes per pass. Commit the two files it writes to `tools/benchmark/history/`, and the
index, together with the change they measure. The pass images (water classes and filtered HH) are written to
`<cache>/runs/<area>/<label>/<pass>/` for the manual review.

All sources are free. Sentinel-1 (Planetary Computer), Sentinel-2 (Earth Search), WorldCover and JRC Global Surface
Water need no account; NISAR and OPERA need the free NASA Earthdata account the monitor already uses.

## What is fixed and what is measured

`tools/benchmark/exam/exam.json` fixes the area, the passes, the reference rules and the synthetic settings. Two
results are comparable only when they share the exam `version`; change any value of that file only together with the
version.

Exam version 4 has the passes, references and rules of exam 3 and runs them on the worker instead of the former
`processing/` package. The passes are frozen at ASF on the first run (`asf_passes_<area>.json`): later runs see the
same granules even when a newer product of the same frame appears. Results of exam 3 and earlier are in commit 5d6b4bc
and [river-monitor-exam-3-results.md](river-monitor-exam-3-results.md).

| Part | Question | Reference |
|---|---|---|
| Synthetic scenes | Does the method give the right answer where the answer is known? | Scenes built with known channels and obstacles |
| Real passes vs references | Is the water mask right, and does it lead to the right community status? | Consensus of Sentinel-2 MNDWI and OPERA DSWx-HLS (Sentinel-1 is part of the method) |
| Disagreements | What went wrong, why, and which cases must a person check? | Probable cause of every disagreeing pixel and community; verdicts in `tools/benchmark/exam/reviews.json` |
| NISAR vs Sentinel-1 (not scored) | Where do the two radars agree, and where should a person look? | Status each radar alone gives every community; verdicts in `tools/benchmark/exam/crosscheck_reviews.json` |
| River gauge | Does the record follow the river? | ANA telemetry, Tefé-Missões (12900001) |
| Field checks | Are named communities right? | `tools/benchmark/exam/ground_truth.json` |

### Synthetic scenes

Ten lanes on a 20 m UTM grid: a wide river with the hub on the west edge, and in every lane a channel to a lake with
one community. The scene goes to the worker as the granule window of an `assess_pass` job, on an area with the method
parameters of the real area file, so filter, threshold, classes and routes are all the checkout's own. Five speckle
draws (seeds) per run.

| Lane | Tests | Expected status |
|---|---|---|
| `channel_20m`, `channel_40m` | channels narrower than the safe width (60 m) | `narrow`: at risk or isolated are correct, connected is dangerous |
| `channel_60m`, `channel_100m`, `channel_200m`, `channel_400m` | resolvable channels | connected |
| `zigzag_100m` | a channel running at 45 degrees | connected |
| `vegetation_block` | 400 m of flooded vegetation across a 200 m channel | isolated (vegetated water is not a navigable route) |
| `mud_bar` | 300 m of smooth wet mud across a 200 m channel | isolated |
| `wind_stretch` | 800 m of wind-roughened water in a 200 m channel | connected |

Grades: **correct**; **conservative** (a route that exists is reported narrower or missing: the safe-side error the
project accepts); **dangerous** (a route is reported that does not exist or is narrower than the safe width).

Surface backscatter (mean, dB), chosen inside the L-band ranges reported for the central Amazon floodplain (Hess et
al. 1995, IEEE TGRS 33(4), SIR-C; Hess et al. 2003, Remote Sensing of Environment 87, JERS-1). They are assumptions
of the exam, not measurements of NISAR over Tefé:

| Surface | HH | HV |
|---|---|---|
| Forest (not flooded) | −7 | −12.5 |
| Calm open water | −23 | −30 |
| Wind-roughened water | −13 | −26 |
| Flooded vegetation (double bounce) | −1 | −9.5 |
| Smooth wet mud or sand | −17 | −27 |

Speckle is gamma distributed with the exam's number of looks (`synthetic.looks`), the equivalent number of looks
(ENL = (mean / standard deviation)² over homogeneous open water) measured on the real GCOV windows.

The scenes simulate NISAR only: the synthetic area has no gauge, no occurrence and no Sentinel-1, so the low-water
rule is off. The `mud_bar` lane therefore measures the bare L-band method, which the low-water rule completes with
Sentinel-1 on the real record (ADR-007, in commit 5d6b4bc).

### Real passes: references, consensus and where each one is trusted

Sentinel-2 alone is not the truth: it misses channels narrower than 20 to 40 m, cannot see water under plants or
clouds, and may be two days away from the pass. The exam uses several free references and trusts each one only where
it can see:

| Source | Family | Resolution | Strong where | Blind where |
|---|---|---|---|---|
| Sentinel-2 L2A MNDWI (Earth Search) | optical | 20 m | open water on clear days | clouds and shadows (masked with a 100 m margin), water under plants |
| OPERA DSWx-HLS (NASA/JPL; Landsat 8/9 and Sentinel-2) | optical | 30 m | its own cloud mask and classifier; more dates | same physics as Sentinel-2; partial-water pixels (mixed) |
| ESA WorldCover 2021 | static land cover | 10 m | marks herbaceous wetlands and mangroves | – |
| JRC Global Surface Water occurrence 1984-2021 | static | 30 m | tells seasonal banks from permanent water | – |

OPERA DSWx-S1 (Sentinel-1) was a reference of exam 2. The method itself uses Sentinel-1 since ADR-007, and a source
cannot grade a method built on it, so it is left out; NISAR and Sentinel-1 check each other in a section that is not
scored (below). Under clouds more pairs are undecided than with a radar reference: that is the price of a fair score,
not a worse method.

**Sentinel-2.** For every evaluated pass, the Sentinel-2 L2A date within `max_days` (2) with the largest clear share
of the area is used if at least `min_clear` (30 %) is clear. Reflectance = DN × scale + offset (from the scene
metadata; baseline 04.00 and later carry a −0.1 offset, not applied again when Earth Search already removed it).
MNDWI = (B03 − B11) / (B03 + B11) at 20 m; water = MNDWI above an Otsu threshold of the clear pixels, clamped to
[−0.2, 0.3]; clouds, cirrus and cloud shadows (SCL 3, 8, 9, 10) are masked with a 100 m margin.

**Consensus** (`river_benchmark/consensus.py`):

- Each source votes "water" or "land" per pixel; an optical "land" under WorldCover wetlands or mangroves is dropped
  (plants hide the water), and DSWx-HLS partial-water pixels do not vote.
- **Reference water**: some source says water and none says land; **reference land**: the opposite; **disputed**:
  they disagree. Disputed pixels are not scored. The report also gives how often each source agrees with the
  consensus.
- **Community status**: the worker's own route rule on the consensus, computed twice, with disputed pixels as land and
  as water. Where both give the same status it is the reference; otherwise the pair is **undecided** and left out of
  the status scores (counted in the scorecard).

**Scores**, on the pixels both cover, pooled over all passes:

- **IoU, F1, precision, recall** of water, and the IoU against Sentinel-2 alone.
- **Recall by width**: share of reference water in channels < 60 m, 60–200 m and ≥ 200 m (the worker's width rule)
  mapped as water.
- **False water** at the shore (land within 100 m of reference water) and far from it.
- **Community status**: agreement, Cohen's kappa, **false routes** (a route the reference water does not have: the
  dangerous error), **overconfident** (connected where the reference only finds a narrow route) and **false
  isolated** (the safe-side error). Places inland in both are left out.

SWOT is not used yet: its free water mask over Tefé is a 100 m raster (too coarse for these channels) and its pixel
cloud is sparse in time. Commercial imagery (PlanetScope, Maxar) is left out: the project cannot pay for it.

### Disagreements and probable causes

Every pixel where the water mask and the consensus disagree gets the first cause whose rule it meets, in this order
(`river_benchmark/causes.py`; thresholds in `exam.json`, `causes`):

| Cause | Family | Rule | Needs a person |
|---|---|---|---|
| `sentinel1_mud` | radar physics | NISAR water the low-water rule left out of the routes because Sentinel-1 saw mud (omission of a route) | yes |
| `cloud_edge` | reference may be wrong | within 500 m of a Sentinel-2 cloud or shadow | yes |
| `river_level_change` | timing | seasonal ground (JRC occurrence 5-90 %) and the gauge moved 20 cm or more between the pass and the Sentinel-2 date | no |
| `swath_edge` | processing | within 1 km of the edge of the NISAR data | yes |
| `narrow_channel` | resolution | omission in a reference channel under 60 m | no |
| `shore_mixed_pixel` | resolution | within one pixel of the reference shore | no |
| `vegetation` | radar physics | omission under plants (NISAR vegetated class, WorldCover wetland) | no |
| `threshold` | processing | NISAR HH within 1 dB of the water threshold of the pass | no |
| `smooth_ground` | radar physics | commission on seasonal ground clearly dark in L-band (mud, sand) | yes |
| `wind_roughness` | radar physics | omission on permanent water (occurrence 90 % or more) clearly brighter than the threshold | no |
| `unexplained` | – | none of the above | yes |

The HH the rules use is the worker's own filtered backscatter of the pass (its `radar` result, 2 × 2 pixels averaged,
brought back to the area grid).

**Cases.** Every community whose status differs from a decided reference is a case: a false route (the method shows a
route the reference does not have), an overconfident or underconfident width, or a false isolation. Its culprit pixels
are the fewest disputed pixels a route has to cross between the hub and the community (a breadth-first search where
agreed water costs nothing). The case takes their most common cause, their centre as its location and links to look
at it. A case needs a person when it is a false route (the dangerous error) or when its cause says so.

### Manual review

The report's "Manual review" section lists the **places** to check. Cases of the same side (a route shown that the
reference does not have, or a route missed) whose culprit pixels lie within 1.5 km of one another are one place, named
after the nearest community ("Near Itauba", with the distance), so it can be found by name on any map. Each place
lists the communities and passes it explains and has, for each pass, links that open the map on the culprit point:

- **Sentinel-2** and **Sentinel-1** in the [Copernicus Browser](https://browser.dataspace.copernicus.eu/) (free; an
  account, also free, unlocks more tools), opened on the place and on the reference date. If the layer does not show,
  pick it in the left panel: Sentinel-2 L2A "True color" and "False color (urban)" (water is dark blue or black, plants
  red), Sentinel-1 "VV" (water is black). Move the dates a few days around the pass to see clouds come and go and the
  river move.
- **OpenStreetMap** at the place, to see the community, the channels and the paths around it.
- The NISAR images of the pass, in the cache: `runs/<area>/<label>/<pass>/water.png` (dark green land, blue wide
  water, light blue narrow water, green water under vegetation, black no data) and `radar.png` (filtered HH, −25 to
  0 dB, at half resolution).

How to decide:

1. Find the culprit place (the case's location) on the Sentinel-2 true colour image of the reference date.
2. Clouds or haze over it, or a cloud shadow: the reference may be wrong; look at Sentinel-1 and other clear dates.
3. Green or brown texture (floating plants, grass, forest) where NISAR shows water: the route may be closed by plants;
   NISAR saw the water under them, but it is not a boat route.
4. A pale bank or sandbar: smooth ground that L-band sees dark; the reference is right.
5. A thin dark line of water that Sentinel-2 at 20 m blurs: NISAR may be right.
6. If the community or the place is not visible or the images contradict each other: undecidable.

Every place in the report ends with a verdict ready to paste: copy it into `tools/benchmark/exam/reviews.json`, fill
in the verdict, your initials, the date and a note, and commit it. One verdict covers every pass and community of the
place; the next exam attaches it to each case and counts confirmed and rejected errors:

```json
{"reviews": [
 {"passes": ["2025-11-04_t097D", "2026-08-19_t097D"], "community_ids": ["geo-6x3vrgbq", "geo-6x3utxgb"],
  "verdict": "reference", "cause": "smooth_ground", "reviewer": "initials", "date": "2026-11-12",
  "note": "sandbar across the channel on the Sentinel-2 image of 20 August"}
]}
```

`verdict`: `nisar` (the method was right), `reference` (the reference was right: a confirmed error) or `undecidable`.
`cause` is optional and replaces the cause the rules found. A single case can also be reviewed with `pass` and
`community_id`.

**Community ids across community lists.** When the community list of the area is rebuilt (for example from the census
and satellite imagery), the ids change. A verdict keeps the ids it was written with in `legacy_ids`, and a community
matches it by its own id or by any id of its `osm_ids` property, so verdicts recorded on one list keep counting on the
next. The verdicts of the 2026-11 reviews were written on the OpenStreetMap list (`osm<node>`): they carry those ids
in `legacy_ids` and the ids of the rebuilt list (`geo-…`) in `community_ids`. Thirteen of their communities are not in
the rebuilt list (`not_in_current_list`, among them Monte Sinai, Nazaré and Nova Esperança): on that list those
verdicts count only for the other communities of the place.

### NISAR and Sentinel-1 (not scored)

The section "NISAR and Sentinel-1" of the report takes the place of a radar reference:

- **Agreement**: share of the pixels both radars judged (Sentinel-1 water or land, NISAR valid) on which they agree,
  per pass and pooled, and the area each one alone calls water (the worker's own `sentinel1` agreement of the pass).
  Where they agree, the result is confirmed by two satellites with different wavelengths.
- **Places to check**: every community to which NISAR alone and Sentinel-1 alone give a different status, with the
  culprit pixels, the zone type (the cause rules with Sentinel-1 in the role of the reference: seasonal ground, narrow
  channel, vegetation, wind...), which radar the published status followed, and links. Each place ends with a verdict
  to paste into `tools/benchmark/exam/crosscheck_reviews.json`: `nisar`, `sentinel1` or `undecidable`.
- **Verdicts per zone type**: how often each radar was right in each kind of place, the evidence for weighing the two
  radars by zone type with measured weights instead of guessed ones. The first verdicts (2026-11-13) went to NISAR in
  every zone checked: narrow channels, mixed shore pixels and wind-roughened water, where C band reads open water as
  land.

In the scored part, a case caused by the low-water rule has the cause `sentinel1_mud` (NISAR water left out of the
routes because Sentinel-1 saw mud there) and is always sent to review.

### River gauge

Spearman rank correlation, over the evaluated passes, of the gauge level with the detected water area (expected
positive) and with the number of communities that lost their route (isolated with water within the access radius;
expected negative).

### Field checks

`ground_truth.json` holds dated checks: `field` (people on the ground: civil defence, Instituto Mamirauá, health or
school boats, community leaders), `report` (dated news or official report naming the community) and `sanity`
(plausibility checks of the team, **not** independent truth). A check names its community by `community_id` (any id
it was known by) or by name. The score is the share of evaluated passes inside each check's dates where the status
matches (`linked` = connected or at risk).

## Limitations

- **There is no independent field truth yet.** No per-community, dated list of isolated communities exists for the
  NISAR period (from late 2025). The two checks present are sanity checks. The most valuable addition is a dated list
  from Defesa Civil or the Instituto Mamirauá.
- **The references are not the truth either.** The consensus reduces the errors of each one by asking several and
  leaving disputed pixels out, but where all of them are wrong in the same way (for example a channel under 30 m that
  none resolves) the exam cannot tell. Only field checks and manual reviews give truth.
- **The cause rules are evidence, not proof**: a pixel near a cloud may still be a real error of the method.
- **The reference status uses the worker's own route rule**, so the exam scores the water mask's consequences, not the
  route rule itself.
- **The inputs are rebuilt by the exam**, not taken from the backend: `river_benchmark/area.py`, `inputs.py` and
  `sources/` mirror what the backend stages (`AreaFiles`, `AreaGrid`, `StagingService`, `GcovGranuleWindows`,
  `PlanetaryComputerSentinel1`, `JobFactory.gauge`). A change to how the backend builds a job must be mirrored there.
- **The synthetic scene is idealised**: uniform surfaces, straight channels, assumed backscatter. It catches
  regressions and known weak points (narrow channels, mud, vegetation, wind) but its numbers do not transfer to Tefé.
- Sanity checks and the gauge correlation cannot tell which community is wrong, only whether the record is coherent.
- NISAR data are provisional: a future reprocessing changes the inputs, and the exam version must change with them.
