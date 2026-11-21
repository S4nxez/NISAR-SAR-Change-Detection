# area-data

Builds and checks a study area's community list against official Brazilian sources and satellite imagery, with no
field work:

- **`rebuild`: the community list.** Builds `server/src/main/resources/areas/<id>_communities.geojson` from the most
  reliable source that knows each place, gives every community a stable id, and reports the points it dropped as
  suspicious ([`docs/communities/tefe-rebuild.md`](../../docs/communities/tefe-rebuild.md) for Tefé).
- **`check`: how the list matches the ground, and school access.** Compares each community with the settlements the
  2022 census found, and finds for each community and school stage the nearest school that teaches it
  ([`docs/community-audit.md`](../../docs/community-audit.md)).

It is not part of the running system: it writes the area files the backend ships.

## Sources, most reliable first

| Source | What it gives | Used for |
|---|---|---|
| IBGE CNEFE 2022 | Every address the census visited, with the enumerator's GPS point, the locality name the residents gave and its kind (dwelling, school...) | Whether a community exists and where; schools' points |
| Google Open Buildings v3 | Buildings detected in satellite imagery (CC BY 4.0 / ODbL) | Evidence of houses where the census has none; it misses many small houses under the canopy |
| OpenStreetMap, `sources/<id>_osm_places.geojson` | Place points with names, piers and ports | Names (with accents), piers, the town kind |
| INEP Censo Escolar microdata | Every school: stages, enrolments, public transport | Which communities travel to school (`check`) |
| IBGE municipal mesh (API v3) | Municipality polygons | Which municipalities' census files to read |

Everything but the OSM snapshot is downloaded once into `tools/area-data/.cache/` (about 60 MB for Tefé).

`sources/<id>_osm_places.geojson` is the OpenStreetMap snapshot the list was first built from (the area file as it
was before the rebuild). `rebuild` always starts from it, never from the area file: a rebuilt list has lost the OSM
points. Refresh it only on purpose, from OpenStreetMap.

## Run

Standard library only, Python 3.12+:

```bash
cd tools/area-data
pip install -e ".[dev]"
area-data rebuild ../../server/src/main/resources/areas/tefe.json            # writes out/tefe/ only
area-data rebuild ../../server/src/main/resources/areas/tefe.json --write    # replaces the area's communities file
area-data check ../../server/src/main/resources/areas/tefe.json
pytest && ruff format --check . && ruff check .
```

(`PYTHONPATH=src python -m area_data ...` without installing.) Options: `--out` (default `out/<area id>/`), `--osm`,
`--school-year` (default 2024), `--local-m` (a school this close is the community's own, default 1000), `--link-m`,
`--near-m`, `--search-m` (see `audit.py`). The rules and thresholds of `rebuild` are in `rebuild.py`.

## The rebuilt list

Each community of the area file gets these properties besides `id`, `name`, `place` and the pier `access` the backend
reads:

| Property | Meaning |
|---|---|
| `confidence` | `high` the census has houses with its name; `medium` census houses under another name, or a census locality OSM lacks; `low` only OSM and buildings seen by satellite |
| `evidence` | Sources that know it: `census`, `osm`, `satellite` |
| `location_source` | Where its point comes from: `census` (middle of its dwellings), `satellite` (middle of the buildings), `osm` |
| `dwellings` | Census dwellings of its locality (empty houses included: size, not population) |
| `census_locality`, `other_names`, `osm_ids` | The names and OSM points it comes from |
| `satellite_buildings` | Buildings within 300 m in Open Buildings |

**Ids.** `geo-` and the 8-character geohash of where the community was first placed (a cell of about 38 m x 19 m),
e.g. `geo-6x3utxgb`. Unique, readable as an approximate place, and neighbours share a prefix. Once given, an id never
changes: a rebuild reuses the id of the community it finds in the current area file (same OSM id, or same name within
300 m), even when the community moves. Two communities in one cell get `-2`, `-3`. `docs/communities/<id>-id-map.csv`
maps the old OSM ids to the new ones. A community added by hand takes a `manual-<slug>` id.

Running `rebuild` twice gives the same file. Changing the communities file changes the area's digest, so the backend
evaluates every pass again with the new list.

## `check` output (`out/<area id>/`, not committed)

| File | Content |
|---|---|
| `summary.md` | Counts and the main lists |
| `communities_check.csv` / `.geojson` | Each community: verdict, census locality and dwellings, offset, suggested point, possible duplicates |
| `unlisted_settlements.csv` / `.geojson` | Census settlements of 10+ dwellings no community stands for, with their distance to the hub |
| `schools.csv` / `.geojson` | Each INEP school with its stages, transport, and where and how it was placed |
| `school_access.csv` | Each community and stage: school nearby or not, nearest school, straight-line distance |

Verdicts: `confirmed` (same name within 500 m), `misplaced` (same name only further away, nothing nearer),
`ambiguous` (same name further away but another settlement at the point), `other_name` (houses at the point under
another name), `not_found` (no house within 500 m and no namesake within 3 km).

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
