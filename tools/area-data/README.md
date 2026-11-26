# area-data

The generator of each study area's community list, versioned so the list can always be built again and audited. It
builds `server/src/main/resources/areas/<id>_communities.geojson` from official Brazilian sources, satellite imagery
and OpenStreetMap, with no field work, and checks which communities have to travel to school.

It is not part of the running system: it writes the area files the backend ships.

## How a list is made

```
OpenStreetMap ──osm──▶ sources/<id>_osm_places.geojson ─┐
                                                        │
areas/<id>.json (paths, thresholds, decisions) ─────────┼──build──▶ server/.../areas/<id>_communities.geojson
                                                        │           docs/communities/<id>-rebuild.md   (report)
IBGE CNEFE 2022, Google Open Buildings v3 (downloaded) ─┘           docs/communities/<id>-id-map.csv   (old → new ids)
```

| Command | What it does |
|---|---|
| `area-data osm <id>` | Refreshes the OpenStreetMap snapshot: named places and landings from Overpass, each place with the pier or port people use (`osm.py`, the generator of the area's first list, recovered from `processing/` removed in #27) |
| `area-data build <id>` | Builds the list, its report and its id map from the config, the snapshot and the sources (`rebuild.py`, then `decisions.py`) |
| `area-data build <id> --check` | Builds in memory and fails if the committed files differ: the list is exactly what its config and sources give |
| `area-data check <id>` | Reports how the list matches the census and which communities have to travel to school (`out/<id>/`) |

`<id>` is an area id (its config is `areas/<id>.json`) or the path of a config. Each command is reproducible: the
same config, snapshot and sources always give byte-identical files (`build --check` proves it).

## Changing the list

Never edit the communities file by hand: change its config and build again, so every change is in git with its
reason and the next build keeps it.

- **A rule** (how far a point may be from its houses, how many satellite buildings rescue a point...): edit the
  `audit` or `rebuild` settings of `areas/<id>.json` (see `AuditParams` in `audit.py` and `RebuildParams` in
  `rebuild.py`).
- **One community**: add a decision to `decisions`, with its reason:

  ```json
  {"action": "keep", "osm_id": "osm3986860583", "why": "Pier in use, families moved back in 2025"}
  {"action": "add", "id": "manual-sao-jose-novo", "name": "São José Novo", "lon": -64.7, "lat": -3.5, "why": "..."}
  {"action": "drop", "id": "geo-6x3ukxpz", "why": "..."}
  {"action": "rename", "id": "geo-6x6h1p4w", "name": "Agrovila Km 13", "why": "..."}
  {"action": "move", "id": "geo-6x3utxgb", "lon": -64.792, "lat": -3.3855, "why": "..."}
  {"action": "place", "id": "geo-6x3utxgb", "place": "village", "why": "..."}
  ```

  `keep` restores an OSM place the rules dropped (`osm_id` from the report's suspicious points); `add` creates one
  with a `manual-` id. A decision that no longer matches anything stops the build instead of being ignored.
- **Newer OpenStreetMap data**: `area-data osm <id>`, then `area-data build <id>`.

Then run `area-data build <id>`, review the diff of the report, and commit the config with the files it wrote.
Changing the communities file changes the area's digest, so the backend evaluates every pass again with the new list.

## Sources, most reliable first

| Source | What it gives | Used for |
|---|---|---|
| IBGE CNEFE 2022 | Every address the census visited, with the enumerator's GPS point, the locality name the residents gave and its kind (dwelling, school...) | Whether a community exists and where; schools' points |
| Google Open Buildings v3 | Buildings detected in satellite imagery (CC BY 4.0 / ODbL) | Evidence of houses where the census has none; it misses many small houses under the canopy |
| OpenStreetMap (the snapshot) | Place points with names, piers and ports | Names (with accents), piers, the town kind |
| INEP Censo Escolar microdata | Every school: stages, enrolments, public transport | Which communities travel to school (`check`) |
| IBGE municipal mesh (API v3) | Municipality polygons | Which municipalities' census files to read |

The downloaded sources are cached in `tools/area-data/.cache/` (about 60 MB for Tefé); the OSM snapshot is committed,
because Overpass answers with today's data. The communities file records in `generator` the config's hash and the
sha256 of every input it was built from, and the report lists them.

## The list

Each community has these properties besides `id`, `name`, `place` and the pier `access` the backend reads:

| Property | Meaning |
|---|---|
| `confidence` | `high` the census has houses with its name; `medium` census houses under another name, or a census locality OSM lacks; `low` only OSM and buildings seen by satellite; `manual` restored or added by a decision |
| `evidence` | Sources that know it: `census`, `osm`, `satellite`, `decision` |
| `location_source` | Where its point comes from: `census` (middle of its dwellings), `satellite`, `osm`, `decision` |
| `dwellings` | Census dwellings of its locality (empty houses included: size, not population) |
| `census_locality`, `other_names`, `osm_ids` | The names and OSM points it comes from. `osm_ids` are the ids it had on the OSM list, the point kept first: the backend serves it the results stored under them until its passes are re-evaluated, and the benchmark matches its verdicts by them |
| `satellite_buildings` | Buildings within 300 m in Open Buildings |
| `decisions`, `renamed_from`, `moved_from` | Only when a decision changed it: its reasons, and its name or point before |

**Ids.** `geo-` and the 8-character geohash of where the community was first placed (a cell of about 38 m x 19 m),
e.g. `geo-6x3utxgb`: unique, readable as an approximate place, and neighbours share a prefix. Once given, an id never
changes: a build reuses the id of the community it finds in the current file (same OSM point, or same census
locality or name close to where it was built), even after a decision renamed or moved it. Two communities in one
cell get `-2`, `-3`. A community added by hand has a `manual-<slug>` id.

## Run

Standard library only, Python 3.12+:

```bash
cd tools/area-data
pip install -e ".[dev]"            # or prefix the commands with PYTHONPATH=src python -m area_data
area-data build tefe --check
pytest && ruff format --check . && ruff check .
```

`check` options: `--out` (default `out/<id>/`), `--school-year` (default 2024), `--local-m` (a school this close is
the community's own, default 1000). Its files:

| File | Content |
|---|---|
| `summary.md` | Counts and the main lists |
| `communities_check.csv` / `.geojson` | Each community: verdict, census locality and dwellings, offset, suggested point, possible duplicates |
| `unlisted_settlements.csv` / `.geojson` | Census settlements of 10+ dwellings no community stands for, with their distance to the hub |
| `schools.csv` / `.geojson` | Each INEP school with its stages, transport, and where and how it was placed |
| `school_access.csv` | Each community and stage: school nearby or not, nearest school, straight-line distance |

## Limits

- Names are matched after removing accents and words such as "Comunidade", "Vila" or "Aldeia". Saints' names are
  shared by many places, so they are never matched on their own. The `medium` and `low` communities, and the dropped
  ones, deserve a look on a map.
- Satellite footprints miss small houses under the canopy (17 of the communities the census confirms around Tefé show
  none within 300 m), so the satellite only rescues points; its absence alone never drops a census community.
- Distances are straight lines. Most trips are by boat along winding channels, so a real trip is longer.
- The state's upper secondary with *mediação tecnológica* and its indigenous education centres are one INEP school per
  municipality whose classes are given in many communities. They cannot be placed, so a community can have upper
  secondary classes of its own that `check` does not show.
