# Community audit: Tefé

How well the communities of `server/src/main/resources/areas/tefe_communities.geojson` match the ground, and which of
them have to travel to school, checked without field work against the 2022 census and the school census. Produced
with [`tools/area-data`](../tools/area-data/README.md) (`area-data check server/src/main/resources/areas/tefe.json`),
run on 2026-11-21 with CNEFE 2022 and INEP Censo Escolar 2024, on the OpenStreetMap list the area file had then (now
`tools/area-data/sources/tefe_osm_places.geojson`).

**The list has since been rebuilt** from these findings (`area-data build tefe`, config `tools/area-data/areas/tefe.json`): 209 communities with `geo-` ids, placed
at their census dwellings, 33 suspicious OSM points dropped. What changed, point by point:
[`docs/communities/tefe-rebuild.md`](communities/tefe-rebuild.md); old to new ids:
[`docs/communities/tefe-id-map.csv`](communities/tefe-id-map.csv).

## Why these sources

The area file has 204 OpenStreetMap place points: 185 hamlets, one with a population. An OSM place point is where a
mapper put the label, not necessarily where the houses are, and OSM is thin in the rural Amazon.

The **CNEFE 2022** has the GPS point the census enumerator took at every address in the area's four municipalities
(Tefé, Alvarães, Uarini, Maraã): 34,455 addresses within the area plus a margin, 97% with the original coordinate,
each with the locality name people gave and its kind (dwelling, school, health post, church...). Grouping dwellings
no more than 300 m apart gives the settlements as they are, with their size in dwellings.

The **INEP school census** has every school with its stages, enrolments and how many pupils ride public school
transport, but no coordinates; the CNEFE school points place them.

## Where the communities are

| Verdict | Communities | Meaning |
|---|---|---|
| confirmed | 119 | Houses with the same name within 500 m (median offset 98 m, 90% within 330 m) |
| misplaced | 10 | Same name only 0.5-2 km away and nothing at the point: move it |
| ambiguous | 4 | Same name further away, another settlement at the point |
| other_name | 29 | Houses at the point under another census name |
| not_found | 42 | No house within 500 m and no namesake within 3 km |

- **Misplaced** (move to the census settlement): Boara de Cima, Boarazinho, Bom Jesus, Caburinim de Cima, Capucho
  (2.2 km), Itauba, Pavão, São Joaquim do Içé, Vila Nova, Zé Belo (1.9 km).
- **Duplicates** (the same place twice): Fonte da Luz / Fonte de Luz, Genipaua / Senipauá, Méria / Méria II, and two
  Vista Alegre points 100 m apart.
- **Other name**: often an alias or a part of a larger settlement (Igarapé do Grilo is in Vila de Nogueira, Mirini in
  Nova Sião), but some look like labels shifted to a neighbour: the OSM "Buna" sits on the houses of Comunidade Coadi,
  and the OSM "Coadi" on those of Comunidade Ingá.
- **Not found** (42, all hamlets but one): abandoned or seasonal places, points far off, or places that are not
  settlements. They cannot be told apart from here; they should not count as monitored communities until checked.

**Missing from the file**: 32 census settlements of 10 or more dwellings (1,577 dwellings) that no community stands
for. About half of those dwellings are Tefé's outskirts along roads (Vila Militar, Ramal do Pavão, Estrada da
Agrovila, Estrada da Emade, Estrada das Missões). The rest are riverside and indigenous communities, among them
Porto Praia (96 dwellings), Nova Jerusalém (49), Nova Sião (29), Aldeia Nova Macedônia (27), Deus é Pai (26), Ponta
da Castanha (24), Jurupari (22) and Tuiuca (20).

## Who has to travel to school

Of 334 active schools in the four municipalities, 137 were placed inside the area (117 at a census school point).

Counting the 158 communities whose houses the census confirms (`confirmed`, `misplaced`, `other_name`), with "nearby"
meaning a school with that stage within 1 km:

- **Primary (1st-5th year)**: 70 have no school nearby; the nearest is a median 2.8 km away in a straight line (up
  to 16 km). They hold 737 of the 7,412 dwellings of those communities.
- **Lower secondary (6th-9th year)**: 101 have none nearby; median 3.7 km, up to 34 km.
- **Upper secondary**: only two communities have an in-person school nearby: Caiambé, and Punã with a state school in
  the Mamirauá reserve. But the state teaches upper secondary in the communities by satellite (*mediação
  tecnológica*) and in indigenous villages: 1,125 pupils in four municipality-wide INEP records with no location, so
  the report cannot say which communities have those classes.

Public school transport backs this up: the rural school of Bacuri has 199 pupils and all 199 ride public transport;
Monte Sião 177 of 185, Cairara 139 of 140. Those schools gather pupils from the communities around them by boat
(or by road along the ramais near Tefé).

The largest communities with no primary school nearby are Canaman / Nova Jerusalém (48 dwellings, 4.1 km to the
Bacuri school), Vila Valente (47), Glória (34), Méria (27) and Caburinim de Cima (26).

## Limits

- Name matching cannot be perfect: every verdict other than `confirmed` needs a look on a map (the GeoJSON files of
  the report open in any GIS) before the area file changes.
- Dwellings include empty houses: they measure size, not population.
- Distances are straight lines; boat routes along the channels are longer, and in the dry season some are cut, which
  is what the monitor measures.
- The school census is 2024 and the CNEFE 2022; schools open and close.

## Next steps

1. ~~Fix the misplaced, duplicate and ambiguous communities, decide on the `not_found` ones, add the missing
   settlements and record the census dwellings of each community~~: done by the rebuild (see above).
2. Review on a map the communities the rebuild left at medium or low confidence, and the dropped points.
3. Keep the school access per community as an input for the connectivity criteria: a community that sends its
   children to another community's school depends on that route.
