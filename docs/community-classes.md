# Community classes and statuses

How the monitor decides, for each community of an area, whether it depends on the river, whether its status can be
measured, and what its status is on each pass. The rules live in the worker (`worker/src/worker/domain/connectivity.py`,
job `classify_communities`); this page is their reference.

Two sources feed them:

- **The radar**, pass by pass (`assess_pass`): for each community, the distance from its water access to the nearest
  water the radar saw (`distanceToWaterM`) and whether that water links it to the hub through a channel at least as
  wide as the narrowest width level (`widths_m` of the area file).
- **The maps**, once per community list (`tools/area-data`, from the OpenStreetMap snapshot
  `tools/area-data/sources/<id>_osm_access.geojson`), stored on each community of the area's communities file:
  - `mapped_water_m`: distance to the nearest mapped waterway (river, stream, canal), when there is one within
    `water_search_m` (2 km);
  - `land_links`: the hub (`"hub"`) and the other communities it reaches along mapped land paths (roads, tracks,
    paths), with the length of the way there, nearest first, up to `max_path_km` (30 km). A community joins the paths
    when one passes within `snap_m` (300 m); the hub when a path enters its `radius_m`.

The thresholds are those of the area file (`access_radius_m`, `widths_m`) and of the area's `access` settings in
`tools/area-data/areas/<id>.json`; nothing here is specific to one area.

## Whole-record class

Decided from every evaluated pass with data on the community, and recomputed after every pass. The first rule that
matches gives the class.

"Seen near water" means that on at least one pass with data the radar found water within `access_radius_m` of the
community.

| # | Class | Condition | Counted on each pass | Public API |
|---|---|---|---|---|
| 1 | `no_data` | No evaluated pass has data on it | No | `monitored: false` |
| 2 | `road` | Never seen near water, and a mapped land path links it to the hub | No | `exclusion_reason: road_served` |
| 3 | `unresolved` (`unseen_channel`) | Never seen near water, and a waterway is mapped within `access_radius_m` | No | `exclusion_reason: unseen_channel` |
| 4 | `dependent` | Never seen near water, no waterway mapped within `access_radius_m`, and a mapped land path links it to at least one `monitored` community (its *anchors*) | Yes | `monitored: true`, `depends_on: [anchors]` |
| 5 | `inland` | Never seen near water, no waterway mapped within `access_radius_m`, and no mapped land path to the hub or to a `monitored` community | No | `exclusion_reason: terra_firme` |
| 6 | `unresolved` (`narrow_channel`) | Seen near water, but no pass linked it to the hub through a channel at least as wide as the narrowest width level | No | `exclusion_reason: never_navigable` |
| 7 | `monitored` | Some pass linked it to the hub through a channel at least as wide as the narrowest width level | Yes | `monitored: true` |

Why each rule:

- **`road` before anything else.** A community the radar never saw near water and a road joins to the hub town gets
  its supplies by road; its own creek, if any, does not change that.
- **`unseen_channel` before `dependent`.** A community on a mapped creek has a water access of its own that the radar
  cannot see (too narrow, or under the forest). Making it depend on a neighbour would call it isolated when the
  neighbour is, although its own creek may still be open: a false alarm. Calling it `inland` would be a false
  comfort. Its status would be a guess, so it is left out of the counts, like `narrow_channel`.
- **`dependent` only through `monitored` anchors.** A community that reaches the river through a neighbour depends on
  that neighbour's route, which only a monitored community has. The land links already follow chains (a path through
  another inland community to a riverside one is one link), so no further propagation is needed.
- **`inland` is what is left**: neither the radar nor the maps tie it to the river. It is not proof that it does not
  depend on it: trails under the canopy are seldom mapped.

## Status on a pass

Over the communities that are counted (`monitored` and `dependent`). The statuses are those of
[`api/worker-api.md`](../api/worker-api.md): `connected`, `at_risk`, `isolated`, `no_data`.

**Monitored community**: its own route on the pass.

| Status | Condition (from `assess_pass`) | Public reason |
|---|---|---|
| `connected` | Route to the hub at least `safe_width_m` wide | `route_ge_60m` |
| `at_risk` | Route narrower than `safe_width_m`, or only through unverified low-water ground | `narrow_route`, `route_unverified` |
| `isolated` | No route, or no water within `access_radius_m` | `no_route_confirmed` |
| `no_data` | Not covered, or its route could run through an image gap | `outside_coverage`, `route_through_nodata` |

**Dependent community**: the best status among its anchors on the pass, in this order: `connected`, `at_risk`,
`no_data`, `isolated`. It is `isolated` only when every anchor is; one anchor without data leaves it `no_data`, never
`isolated`.

| Status | Condition | Public reason |
|---|---|---|
| `connected` | At least one anchor connected | `via_land_connected` |
| `at_risk` | No anchor connected, at least one at risk | `via_land_at_risk` |
| `no_data` | No anchor connected or at risk, at least one without data | `via_land_no_data` |
| `isolated` | Every anchor isolated | `via_land_cut` |

**Confirmation, for both.** An `isolated` status is *unconfirmed* when the community was not isolated on its previous
pass with data (or has none): it counts as `at_risk` (public reason `no_route_unconfirmed`) until a second pass
confirms it. For a dependent community, "isolated" is its own derived status, so a single pass cutting all its
anchors is not enough either.

The per-pass counts (`connected`, `at_risk`, `isolated`, `no_data`) cover monitored and dependent communities, so
"isolated" always means a lost route.

## Effect on Tefé

Applied to the classes of the published early warning (issued 2026-09-01, on the OpenStreetMap list) carried over to
the rebuilt list, the 28 communities that were `inland` become (the next classification on the new list decides):

| New class | Communities | Census dwellings | Examples |
|---|---|---|---|
| `unresolved` (`unseen_channel`) | 17 | 123 | Arara, Julia, Pataua and Saia on the Rio Bauanas; Méria, Igarapé Grande, Muguba, Tucumã |
| `road` | 6 | 247 | Agrovila Flora Agrícola, Boa Vontade, Andiroba, Agrovila da Emade, Pavão, Bom Jesus |
| `dependent` | 1 | 3 | Campo do Edmundo, through Alvarães and Nogueira |
| `inland` | 4 | 32 | Aldeia Indígena São José do Mari, Miriti, Ananas, Surucucu |

## Limits

- **OpenStreetMap is thin in the rural Amazon.** Forest trails (*varadouros*) are seldom mapped: a missing path proves
  nothing, so `inland` stays possible for communities that do depend on a neighbour. A mapped path is evidence of a
  way, not of supplies travelling along it.
- **Mapped waterways can be dry or blocked.** An OSM `stream` near a community may be seasonal; it only says the
  radar cannot judge the place, never that it is connected.
- **Distances are along the mapped geometry.** A link is measured to the first mapped point inside the hub's radius,
  and links stop at `max_path_km`, a cut-off, not a travel time.
- **Seasons.** In the várzea some paths flood at high water; in a drought, when the monitor matters, they are the
  most usable.
- **The early warning** (experimental, [`early-warning.md`](early-warning.md)) gives thresholds only to `monitored`
  communities; dependent ones are listed with their class.

## Changing the rules

- The thresholds of the maps: the `access` settings of `tools/area-data/areas/<id>.json`, then
  `area-data build <id>` ([`tools/area-data/README.md`](../tools/area-data/README.md)).
- Newer paths and waterways: `area-data osm <id> --only access`, then `area-data build <id>`.
- The order of the rules and the statuses: `worker/src/worker/domain/connectivity.py`, with its tests, and this page.

Changing the communities file changes the area's digest: the backend evaluates every stored pass again and
classifies the communities with the new data.
