# area-data

Offline checks of a study area's communities against official Brazilian sources, with no field work:

- **Where the communities are.** Each community of the area file (`server/src/main/resources/areas/<id>.json` and
  its communities GeoJSON, OpenStreetMap place points) is compared with the settlements the 2022 census found on the
  ground. The census also lists the settlements the file is missing.
- **Which communities have to travel to school.** INEP's school census gives every school's stages and how many
  pupils ride public school transport. The tool places each school, then finds for each community and stage the
  nearest school that teaches it.

It is not part of the running system. Its reports help a person decide what to change in the area files (see
[`docs/community-audit.md`](../../docs/community-audit.md) for what it found for Tefé).

## Sources

| Source | What it gives | How it is read |
|---|---|---|
| IBGE municipal mesh (API v3) | Municipality polygons | Which municipalities the area's circle touches |
| IBGE CNEFE 2022 | Every address the census visited, with the enumerator's GPS point, locality name and kind (dwelling, school...) | Dwellings → settlements; school points → where schools are |
| INEP Censo Escolar microdata | Every school: stages, enrolments, public transport, state or municipal, indigenous | Stages offered; no coordinates |

Everything is downloaded once into `tools/area-data/.cache/` (about 40 MB for Tefé) and is public data.

## Run

Standard library only, Python 3.12+:

```bash
cd tools/area-data
pip install -e ".[dev]"
area-data check ../../server/src/main/resources/areas/tefe.json      # or: PYTHONPATH=src python -m area_data check ...
pytest && ruff format --check . && ruff check .
```

Options: `--out` (default `out/<area id>/`), `--school-year` (default 2024), `--local-m` (a school this close counts
as the community's own, default 1000), `--link-m`, `--near-m`, `--search-m` (see `audit.py`).

## Output (`out/<area id>/`, not committed)

| File | Content |
|---|---|
| `summary.md` | Counts and the main lists |
| `communities_check.csv` / `.geojson` | Each community: verdict, census locality and dwellings, offset, suggested point, possible duplicates |
| `unlisted_settlements.csv` / `.geojson` | Census settlements of 10+ dwellings no community stands for, with their distance to the hub |
| `schools.csv` / `.geojson` | Each INEP school with its stages, transport, and where and how it was placed |
| `school_access.csv` | Each community and stage: school nearby or not, nearest school, straight-line distance |

Verdicts: `confirmed` (same name within 500 m), `misplaced` (same name only further away, nothing nearer: move the
point), `ambiguous` (same name further away but another settlement at the point), `other_name` (houses at the point
under another name), `not_found` (no house within 500 m and no namesake within 3 km).

## Limits

- Names are matched after removing accents and words such as "Comunidade", "Vila" or "Aldeia". Saints' names are
  shared by many places, so they are never matched on their own. Every verdict other than `confirmed` needs a look on
  a map before the area file changes.
- CNEFE dwellings include empty houses: they measure a settlement's size, not its population.
- Distances are straight lines. Most trips are by boat along winding channels, so a real trip is longer.
- The state's upper secondary with *mediação tecnológica* and its indigenous education centres are one INEP school per
  municipality whose classes are given in many communities. They cannot be placed, so a community can have upper
  secondary classes of its own that the report does not show.
