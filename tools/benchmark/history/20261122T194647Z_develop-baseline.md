# Benchmark: develop-baseline

Exam version 4 · area `tefe` · 2026-11-22T19:46:47Z · commit `c15b69a`

## Scorecard

| Metric | Value | Meaning |
|---|---|---|
| Synthetic correct | 0.800 | share of lane results that are right (higher is better) |
| Synthetic dangerous | 5 | lane results showing a route that does not exist or is too narrow |
| Water IoU vs reference | 0.929 | agreement of the water mask with the reference consensus |
| Narrow recall | 0.388 | share of reference channels under 60 m mapped as water |
| False water at shore | 0.074 | share of shoreline land mapped as water (lower is better) |
| Status agreement | 0.957 | community status equal to the one from the reference water |
| False routes | 1 | community shown with a route the reference water does not have (lower is better; not yet checked by a person) |
| False isolated | 14 | community shown isolated while the reference water links it |
| Gauge rho | -0.731 | rank correlation of lost routes with the river level (more negative is better) |
| Field checks | 1.000 | share of field and report checks the record gets right |
| Undecided | 47 | community-pass pairs the references cannot decide, left unscored |
| To review | 2 | disagreements a person has to check (see Manual review in the report) |
| Confirmed false routes | 0 | false routes a person confirmed in tools/benchmark/exam/reviews.json |
| NISAR-S1 agreement | 0.985 | share of the pixels both radars judged on which NISAR and Sentinel-1 agree (not scored) |
| NISAR-S1 places | 72 | places where the two radars give a community different statuses, to check by hand |

## Synthetic scenes

5 speckle draws with 9 looks. Expected status per lane and how often each grade came out.

| Lane | Expected | Correct | Conservative | Dangerous | No data |
|---|---|---|---|---|---|
| channel_20m | narrow | 5 | 0 | 0 | 0 |
| channel_40m | narrow | 5 | 0 | 0 | 0 |
| channel_60m | connected | 5 | 0 | 0 | 0 |
| channel_100m | connected | 5 | 0 | 0 | 0 |
| channel_200m | connected | 5 | 0 | 0 | 0 |
| zigzag_100m | connected | 5 | 0 | 0 | 0 |
| vegetation_block | isolated | 5 | 0 | 0 | 0 |
| mud_bar | isolated | 0 | 0 | 5 | 0 |
| wind_stretch | connected | 0 | 5 | 0 | 0 |
| channel_400m | connected | 5 | 0 | 0 | 0 |

| Surface | HH / HV (dB) | Mapped as water | Mapped as vegetated water |
|---|---|---|---|
| forest | -7 / -12.5 | 0.012 | 0.000 |
| water | -23 / -30 | 0.999 | 0.000 |
| wind | -13 / -26 | 0.016 | 0.000 |
| flooded_vegetation | -1 / -9.5 | 0.000 | 0.972 |
| mud | -17 / -27 | 0.996 | 0.000 |

## Passes not judged

| Pass | Reason |
|---|---|
| 2026-06-25_t169D | no HH granule reaches the area |
| 2026-07-07_t169D | no HH granule reaches the area |

## Real passes against the reference consensus

Anchor: the clearest Sentinel-2 L2A date within 2 days of the pass, at least 30% of the area clear (7 passes). Other references: dswx_hls (within 2 days). A pixel is reference water or land when the sources that can see it agree, and disputed (not scored) when they do not; optical "not water" under wetlands and mangroves is not trusted.

| IoU | F1 | Precision | Recall | Recall < 60 m | Recall 60-200 m | Recall >= 200 m | False water shore | False water far | IoU vs Sentinel-2 only |
|---|---|---|---|---|---|---|---|---|---|
| 0.929 | 0.963 | 0.961 | 0.966 | 0.388 | 0.856 | 0.987 | 0.074 | 0.002 | 0.922 |

Community status against the status the worker's own route rule gives on the consensus water (463 decided community-pass pairs; inland places left out). Undecided: the status changes depending on whether the disputed pixels are water or land.

| Agreement | Mean kappa | False routes | Overconfident | False isolated | Undecided |
|---|---|---|---|---|---|
| 0.957 | 0.910 | 1 | 3 | 14 | 47 |

How often each source agrees with the consensus where it votes (a source that often disagrees is less trustworthy over this area):

| Source | Family | Passes | Votes (km²) | Agrees |
|---|---|---|---|---|
| sentinel2 | optical | 7 | 42884.540 | 0.997 |
| dswx_hls | optical | 7 | 36643.000 | 0.996 |

| Pass | Sentinel-2 | DSWx-HLS | Disputed km² | Both families | Level change cm | IoU | Agreement | False routes | Undecided | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-05 | 2025-11-06 | 5.361 | 0.000 | -7.000 | 0.924 | 1.000 | 0 | 7 | 0 |
| 2026-07-07_t161A | 2026-07-06 | 2026-07-06 | 45.798 | 0.000 | -2.000 | 0.956 | 1.000 | 0 | 9 | 0 |
| 2026-08-19_t097D | 2026-08-20 | 2026-08-20 | 19.625 | 0.000 | 17.500 | 0.948 | 0.868 | 0 | 1 | 12 |
| 2026-08-24_t161A | 2026-08-25 | 2026-08-25 | 25.978 | 0.000 | 14.500 | 0.943 | 0.990 | 0 | 16 | 1 |
| 2026-08-31_t097D | 2026-08-30 | 2026-08-30 | 29.106 | 0.000 | -23.000 | 0.935 | 0.975 | 0 | 13 | 4 |
| 2026-10-11_t161A | 2026-10-11 | 2026-10-09 | 5.699 | 0.000 | 0.000 | 0.899 | 0.919 | 1 | 1 | 3 |
| 2026-10-23_t161A | 2026-10-21 | 2026-10-25 | 5.925 | 0.000 | -14.000 | 0.836 | 1.000 | 0 | 0 | 0 |

## Disagreements and probable causes

Every pixel where the water mask and the consensus disagree gets the first cause whose rule it meets (commission: NISAR water on reference land; omission: reference water NISAR misses). The rules are evidence, not proof.

| Cause | Family | Commission km² | Omission km² | Meaning |
|---|---|---|---|---|
| cloud_edge | reference | 98.530 | 56.850 | near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong |
| shore_mixed_pixel | resolution | 29.600 | 42.550 | within one pixel of the shore: a 20 m pixel holds both water and land |
| river_level_change | timing | 12.520 | 24.890 | seasonal ground, and the river level changed between the pass and the reference date |
| threshold | processing | 31.940 | 4.620 | backscatter within the margin of the water threshold: a small change of threshold flips it |
| narrow_channel | resolution | 0.000 | 18.730 | reference channel narrower than 60 m |
| vegetation | radar_physics | 0.000 | 14.020 | plants on the water (NISAR vegetated class, DSWx-S1 inundated vegetation or a WorldCover wetland): L-band double bounce, not open water |
| unexplained | unexplained | 3.820 | 1.990 | no rule explains it |
| smooth_ground | radar_physics | 5.620 | 0.000 | seasonal ground (bank, mud, sand) clearly dark in L-band |
| swath_edge | processing | 4.810 | 0.140 | near the edge of the NISAR swath or a data gap |
| wind_roughness | radar_physics | 0.000 | 0.550 | permanent water clearly brighter than the threshold: wind or rain roughens it |

| Family | Commission km² | Omission km² | Meaning |
|---|---|---|---|
| reference | 98.530 | 56.850 | the reference itself may be wrong |
| timing | 12.520 | 24.890 | the river changed between the pass and the reference |
| processing | 36.750 | 4.760 | a step of our processing |
| resolution | 29.600 | 61.280 | the 20 m grid cannot resolve it |
| radar_physics | 5.620 | 14.580 | L-band radar sees the surface differently from optical sensors |
| unexplained | 3.820 | 1.990 | no rule explains it |

Cases: communities whose status differs from the decided reference. The culprit pixels are the fewest disputed pixels a route crosses between the hub and the community.

| Pass | Community | Kind | NISAR | Reference | Cause | Family | Culprit px | Lon, lat | Review | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-08-19_t097D | Acapu | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Barreirinha | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Cacai | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Cairara | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Feliciana | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Jaguarí | false_isolated | isolated | at_risk | shore_mixed_pixel | resolution | 37 | -64.88143, -3.09635 | no | – |
| 2026-08-19_t097D | Macedo | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Marajo | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Miriti | false_isolated | isolated | at_risk | narrow_channel | resolution | 7 | -64.41793, -3.52601 | no | – |
| 2026-08-19_t097D | Moura | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | São Jose | false_isolated | isolated | at_risk | shore_mixed_pixel | resolution | 1 | -64.84111, -3.05567 | no | – |
| 2026-08-19_t097D | Uirapuru | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-24_t161A | Jaguarí | false_isolated | isolated | at_risk | narrow_channel | resolution | 20 | -64.88251, -3.09743 | no | – |
| 2026-08-31_t097D | Alencar | overconfident | connected | at_risk | narrow_channel | resolution | 6 | -64.79845, -3.12803 | no | – |
| 2026-08-31_t097D | Canaman | overconfident | connected | at_risk | narrow_channel | resolution | 3 | -64.80745, -3.41711 | no | nisar |
| 2026-08-31_t097D | Caru | underconfident | at_risk | connected | narrow_channel | resolution | 2 | -64.98295, -3.56417 | no | – |
| 2026-08-31_t097D | Jaguarí | false_isolated | isolated | at_risk | river_level_change | timing | 40 | -64.88125, -3.09617 | no | – |
| 2026-10-11_t161A | Canaman | false_route | at_risk | isolated | cloud_edge | reference | 4 | -64.80745, -3.41603 | yes | – |
| 2026-10-11_t161A | Nova Esperança | underconfident | at_risk | connected | sentinel1_mud | radar_physics | 2 | -64.88215, -3.47435 | no | reference |
| 2026-10-11_t161A | São Jose do Madureira | overconfident | connected | at_risk | cloud_edge | reference | 14 | -64.79719, -3.41531 | yes | – |

| Kind | Cases | Confirmed | Rejected | Undecidable | Pending |
|---|---|---|---|---|---|
| false_isolated | 14 | 0 | 0 | 0 | 14 |
| overconfident | 3 | 0 | 1 | 0 | 2 |
| underconfident | 2 | 1 | 0 | 0 | 1 |
| false_route | 1 | 0 | 0 | 0 | 1 |

## Manual review

2 cases need a person (every false route, the dangerous error, and every case whose cause says the reference may be wrong, points at our processing or is unexplained). They come from 1 places, each named after the nearest community. How to check a place: docs/river-monitor-benchmark.md, "Manual review"; one verdict covers every community and pass of the place.

### 1. Near Nova Jerusalem: route the reference does not have; route wider than the reference's

- Where: 0.4 km from Nova Jerusalem (-64.80403, -3.41615); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Canaman, São Jose do Madureira
- Passes (3 cases): 2026-08-31_t097D, 2026-10-11_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41711&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41711&mlon=-64.80745#map=15/-3.41711/-64.80745) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41711&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41531&lng=-64.79719&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41531&mlon=-64.79719#map=15/-3.41531/-64.79719) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41531&lng=-64.79719&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Reviewed: nisar
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A"], "community_ids": ["osm3986860562", "osm3986860636"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

Other places with disagreements (cause known or already reviewed):

| Near | Kinds | Cause | Verdicts | Communities | Passes |
|---|---|---|---|---|---|
| Boca do Mamiraua | overconfident | narrow_channel |  | Alencar | 2026-08-31_t097D |
| Caiambé | false_isolated | narrow_channel |  | Acapu, Barreirinha, Cacai, Cairara, Feliciana, Macedo, Marajo, Miriti, Moura, Uirapuru | 2026-08-19_t097D |
| Jaquiri | false_isolated | river_level_change |  | Jaguarí | 2026-08-19_t097D, 2026-08-24_t161A, 2026-08-31_t097D |
| São Jose | false_isolated | shore_mixed_pixel |  | São Jose | 2026-08-19_t097D |
| São João do Mulato | underconfident | narrow_channel |  | Caru | 2026-08-31_t097D |
| Nova Esperança | underconfident | sentinel1_mud | reference | Nova Esperança | 2026-10-11_t161A |

## NISAR and Sentinel-1 (not scored)

Sentinel-1 is part of the method (ADR-007), so it is not a reference of the exam. Here the two radars check each other: where both see water or both see land the result is confirmed by two satellites; the places where they give a community different statuses are listed for a person to check. The verdicts (`tools/benchmark/exam/crosscheck_reviews.json`) count per zone type and tell which radar to trust where.

| Passes | Judged km² | Agreement | NISAR-only water km² | Sentinel-1-only water km² | Mud left out of routes km² | Status cases | Places |
|---|---|---|---|---|---|---|---|
| 6 | 43182.600 | 0.985 | 591.300 | 61.100 | 164.100 | 435 | 72 |

| Pass | Sentinel-1 dates | Agreement | Both water km² | NISAR only km² | Sentinel-1 only km² | Mud km² | Status cases |
|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-04 | 0.966 | 362.350 | 205.340 | 2.340 | 42.570 | 92 |
| 2026-07-07_t161A | 2026-07-09 | 0.986 | 573.350 | 70.440 | 10.140 | 0.000 | 83 |
| 2026-08-24_t161A | 2026-08-26 | 0.992 | 566.680 | 39.720 | 11.590 | 0.000 | 74 |
| 2026-08-31_t097D | 2026-09-02 | 0.993 | 618.060 | 32.930 | 10.430 | 0.000 | 88 |
| 2026-10-11_t161A | 2026-10-13, 2026-10-08 | 0.989 | 738.840 | 93.150 | 15.730 | 53.210 | 52 |
| 2026-10-23_t161A | 2026-10-25, 2026-10-20 | 0.983 | 674.440 | 149.730 | 10.920 | 68.340 | 46 |

Verdicts per zone type (the probable cause of each case):

| Zone | Cases | NISAR right | Sentinel-1 right | Undecidable | Pending |
|---|---|---|---|---|---|
| unexplained | 201 | 0 | 0 | 0 | 201 |
| narrow_channel | 93 | 91 | 0 | 0 | 2 |
| threshold | 75 | 0 | 0 | 0 | 75 |
| shore_mixed_pixel | 28 | 18 | 0 | 0 | 10 |
| smooth_ground | 25 | 0 | 0 | 0 | 25 |
| wind_roughness | 13 | 13 | 0 | 0 | 0 |

Which radar the published status follows in those cases: nisar 421, sentinel1 14.

### Places to check (58)

Open both links of a pass: the Sentinel-1 image (10 m, VV/VH) and the Sentinel-2 image of the nearest clear day. A verdict covers every community and pass of the place.

#### 1. Near Santa Maria: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.7 km from Santa Maria (-64.68277, -3.30865)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho, Boara de Cima, Boara do Meio, Boarazinho, Boca do Atapi, Bom Jardim, Caburinim de Baixo, Cardoso, Comunidade São Francisco do Aratamã, Fazendinha, Gloria, Igarape do Grilo, Laranjal, Manixi, Monte Sinai, Nazaré, Nogueira, Perseverança, Porto Natal, Santa Clara, Santa Cruz, Santa Elena, Santa Maria, Santa Rosa do Repartimento, Santa Tereza do Rio Cubua, Santa Terezinha_, Sao Joaquim do Içe, São Francisco, São Francisco do Piranhal, São Jorge, São Jose, São João, São João do Capivara, São Luis do Macari, São Rafael
- Passes (56 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30065&lng=-64.69693&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30065&mlon=-64.69693#map=15/-3.30065/-64.69693) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30065&lng=-64.69693&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31253&lng=-64.67767&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.31253&mlon=-64.67767#map=15/-3.31253/-64.67767) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31253&lng=-64.67767&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30605&lng=-64.68073&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30605&mlon=-64.68073#map=15/-3.30605/-64.68073) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30605&lng=-64.68073&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["osm10300290342", "osm3924302372", "osm3924302373", "osm3924302374", "osm3924302375", "osm3924302377", "osm3924302383", "osm3924302386", "osm3924302389", "osm3924302390", "osm3924302392", "osm3924302393", "osm3924302394", "osm3924302395", "osm3984833619", "osm3984833629", "osm3984833630", "osm3984833636", "osm3984833640", "osm3984833643", "osm3984833646", "osm3984833647", "osm3984833650", "osm3984833656", "osm3986858853", "osm3986858854", "osm3986860573", "osm3986860614", "osm3986860615", "osm3986860619", "osm3986860632", "osm3986860640", "osm416757398", "osm9755637967", "osm9829129139"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 2. Near Vila Nova: NISAR links it, Sentinel-1 does not

- Where: 2.3 km from Vila Nova (-64.6921, -3.34239)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Alvarães, Assunção, Boara de Cima, Boara do Meio, Boarazinho, Buna, Caburinim de Baixo, Caburinim de Cima, Canaria, Cauaçu de Baixo, Coadi, Comunidade São Francisco do Aratamã, Fazendinha, Fonte da Luz, Fonte de Luz, Gloria, Jaquiri, Juruama, Juruari, Laranjal, Manixi, Marajá, Missão, Olaria, Parauari, Pau Rosa, Perseverança, Porto Natal, Porto Vale, Punã, Rio Grande, Santa Clara, Santa Cruz, Santa Elena, Santa Maria, Santa Terezinha_, Sao Joaquim do Içe, São Francisco, São Francisco do Piranhal, São Jorge, São Jose, São Pedro, São Rafael, São Raimundo, Tapieira, Tupa Supe, Vila Valente
- Passes (48 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34241&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34241&mlon=-64.69207#map=15/-3.34241/-64.69207) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34241&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["osm2661355762", "osm3924267828", "osm3924267833", "osm3924302375", "osm3924302376", "osm3924302380", "osm3924302384", "osm3924302386", "osm3924302388", "osm3924302392", "osm3984712000", "osm3984712003", "osm3984712006", "osm3984712016", "osm3984712024", "osm3984712038", "osm3984833608", "osm3984833614", "osm3984833619", "osm3984833621", "osm3984833628", "osm3984833629", "osm3984833630", "osm3984833631", "osm3984833637", "osm3984833638", "osm3984833640", "osm3984833643", "osm3984833646", "osm3984833647", "osm3984833650", "osm3984833653", "osm3984833656", "osm3986858853", "osm3986858854", "osm3986860573", "osm3986860589", "osm3986860610", "osm3986860614", "osm3986860615", "osm3986860619", "osm3986860632", "osm3986860634", "osm3986860641", "osm3986860651", "osm415524054", "osm9755637967", "osm9829129139"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 3. Near São Rafael: NISAR's route is wider

- Where: 1.1 km from São Rafael (-64.71098, -3.27702)
- Zone: `unexplained`: no rule explains it
- Communities: Alvarães, Caburinim de Cima, Juruari, Marajá, Olaria, Parauari, Perseverança, Rio Grande, Sao Raimundo do Rio Cubua, São Jose
- Passes (20 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.26969&lng=-64.71637&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.26969&mlon=-64.71637#map=15/-3.26969/-64.71637) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.26969&lng=-64.71637&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28535&lng=-64.70665&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.28535&mlon=-64.70665#map=15/-3.28535/-64.70665) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28535&lng=-64.70665&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27887&lng=-64.71043&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27887&mlon=-64.71043#map=15/-3.27887/-64.71043) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27887&lng=-64.71043&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["osm3924302376", "osm3924302380", "osm3924302388", "osm3924302391", "osm3984833631", "osm3984833637", "osm3984833638", "osm3984833640", "osm3984833653", "osm415524054"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 4. Near Vila Valente: NISAR's route is wider

- Where: 1.0 km from Vila Valente (-64.67361, -3.35518)
- Zone: `unexplained`: no rule explains it
- Communities: Boara de Cima, Boara do Meio, Boarazinho, Kokama, Missão, Porto Vale, Santa Clara, Santo Isidoro, São Conrado, São Jorge, São João, São Pedro, São Rafael, Vila Valente
- Passes (20 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36509&lng=-64.66255&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.36509&mlon=-64.66255#map=15/-3.36509/-64.66255) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36509&lng=-64.66255&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35069&lng=-64.68055&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35069&mlon=-64.68055#map=15/-3.35069/-64.68055) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35069&lng=-64.68055&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35735&lng=-64.66957&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35735&mlon=-64.66957#map=15/-3.35735/-64.66957) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35735&lng=-64.66957&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["osm3984833656", "osm3986858853", "osm3986858854", "osm3986860576", "osm3986860589", "osm3986860610", "osm3986860614", "osm3986860622", "osm3986860629", "osm3986860634", "osm3986860639", "osm3986860641", "osm3986860651", "osm9829129139"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 5. Near Santa Elena: NISAR's route is wider

- Where: 0.4 km from Santa Elena (-64.73536, -3.2504)
- Zone: `unexplained`: no rule explains it
- Communities: Alencar, Boca do Mamiraua, Juruama, Juruari, Parauari, Pau Rosa, Rio Grande, São Jose, Tapieira
- Passes (18 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24269&lng=-64.74589&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24269&mlon=-64.74589#map=15/-3.24269/-64.74589) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24269&lng=-64.74589&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25529&lng=-64.72861&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.25529&mlon=-64.72861#map=15/-3.25529/-64.72861) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25529&lng=-64.72861&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24971&lng=-64.73563&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24971&mlon=-64.73563#map=15/-3.24971/-64.73563) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24971&lng=-64.73563&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["osm3924267833", "osm3924302380", "osm3924302384", "osm3924302388", "osm3984711996", "osm3984711997", "osm3984833628", "osm3984833638", "osm3984833653"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 6. Near Monte Sinai: NISAR's route is wider

- Where: 1.3 km from Monte Sinai (-64.55889, -3.17867)
- Zone: `unexplained`: no rule explains it
- Communities: Abacatal, Boca do Atapi, Cardoso, Girassol, Liocadio, Mangueal, Monte Sinai, Nazaré, Renascer, Urcui
- Passes (15 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18185&lng=-64.55887&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.18185&mlon=-64.55887#map=15/-3.18185/-64.55887) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18185&lng=-64.55887&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17375&lng=-64.54771&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17375&mlon=-64.54771#map=15/-3.17375/-64.54771) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17375&lng=-64.54771&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm3924302370", "osm3924302373", "osm3924302377", "osm3924302379", "osm3924302381", "osm3924302382", "osm3924302383", "osm3924302387", "osm3924302396", "osm416757398"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 7. Near São Antonio do Ipapucu: NISAR's route is wider

- Where: 6.4 km from São Antonio do Ipapucu (-64.74211, -3.35434)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Arraia, Bacuri, Canaman, Divino Estirito Santo, Fe Em Deus, Nova Esperança, Nova Jerusalem, São Benedito, São Jose do Madureira, São Raimundo de Baixo, São Sebastião do Ture, Vila Sião, Vista Alegre
- Passes (14 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35429&lng=-64.74211&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35429&mlon=-64.74211#map=15/-3.35429/-64.74211) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35429&lng=-64.74211&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm3984833607", "osm3984835457", "osm3984835463", "osm3986858845", "osm3986860562", "osm3986860568", "osm3986860569", "osm3986860602", "osm3986860627", "osm3986860636", "osm3986860644", "osm3986860652", "osm3986860653", "osm8583554431"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 8. Near Santa Rosa do Repartimento: NISAR's route is wider

- Where: 1.3 km from Santa Rosa do Repartimento (-64.58767, -3.20471)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho, Belo Horizonte, Boca do Atapi, Cardoso, Cupuacu, Monte Sinai, Nazaré, Santa Tereza do Rio Cubua, Sao Raimundo do Rio Cubua, Sitio Luiz, São Francisco do Mapitirini, São João, São Sebastião
- Passes (13 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20471&lng=-64.58767&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20471&mlon=-64.58767#map=15/-3.20471/-64.58767) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20471&lng=-64.58767&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3924267758", "osm3924267772", "osm3924267813", "osm3924267817", "osm3924267831", "osm3924302372", "osm3924302373", "osm3924302377", "osm3924302383", "osm3924302390", "osm3924302391", "osm3924302395", "osm416757398"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 9. Near Vista Alegre: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.3 km from Vista Alegre (-64.80911, -3.40659)
- Zone: `unexplained`: no rule explains it
- Communities: Canaman, Nova Esperança, Nova Jerusalem, Seu Ivan, São Benedito, São Jose do Madureira, Vista Alegre
- Passes (13 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41387&lng=-64.79935&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41387&mlon=-64.79935#map=15/-3.41387/-64.79935) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41387&lng=-64.79935&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40037&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40037&mlon=-64.81285#map=15/-3.40037/-64.81285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40037&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41081&lng=-64.81159&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41081&mlon=-64.81159#map=15/-3.41081/-64.81159) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41081&lng=-64.81159&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41171&lng=-64.80205&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41171&mlon=-64.80205#map=15/-3.41171/-64.80205) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41171&lng=-64.80205&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["osm3986860562", "osm3986860600", "osm3986860602", "osm3986860623", "osm3986860627", "osm3986860636", "osm3986860652", "osm3986860653"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 10. Near Bom Jardim: NISAR's route is wider

- Where: 1.0 km from Bom Jardim (-64.58379, -3.23649)
- Zone: `unexplained`: no rule explains it
- Communities: Abacatal, Acaizau, Bom Jardim, Filadelfia, Girassol, Liocadio, Mangueal, Porto Alegre, Renascer, Santa Rosa do Repartimento, Urcui
- Passes (11 cases): 2026-08-31_t097D, 2026-10-11_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23567&lng=-64.58389&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.23567&mlon=-64.58389#map=15/-3.23567/-64.58389) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23567&lng=-64.58389&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24017&lng=-64.58335&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24017&mlon=-64.58335#map=15/-3.24017/-64.58335) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24017&lng=-64.58335&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A"], "community_ids": ["osm3924302370", "osm3924302371", "osm3924302374", "osm3924302378", "osm3924302379", "osm3924302381", "osm3924302382", "osm3924302385", "osm3924302387", "osm3924302389", "osm3924302396"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 11. Near Vista Alegre: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.7 km from Vista Alegre (-64.82815, -3.40994)
- Zone: `unexplained`: no rule explains it
- Communities: Divino Estirito Santo, Fe Em Deus, Mutum, Nova Esperança, São Raimundo de Baixo, São Sebastião do Ture, Vila Sião
- Passes (11 cases): 2026-08-24_t161A, 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40667&lng=-64.82869&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40667&mlon=-64.82869#map=15/-3.40667/-64.82869) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40667&lng=-64.82869&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.82689&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41693&mlon=-64.82689#map=15/-3.41693/-64.82689) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.82689&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41153&lng=-64.82815&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41153&mlon=-64.82815#map=15/-3.41153/-64.82815) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41153&lng=-64.82815&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["osm3984835457", "osm3984835463", "osm3986860568", "osm3986860569", "osm3986860596", "osm3986860644", "osm8583554431"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 12. Near Jaquiri: NISAR's route is wider

- Where: 1.0 km from Jaquiri (-64.88107, -3.10299)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Canaria, Coadi, Fonte da Luz, Fonte de Luz, Tupa Supe
- Passes (10 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10301&lng=-64.88125&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.10301&mlon=-64.88125#map=15/-3.10301/-64.88125) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10301&lng=-64.88125&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10283&lng=-64.88089&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.10283&mlon=-64.88089#map=15/-3.10283/-64.88089) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10283&lng=-64.88089&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm3984712003", "osm3984712006", "osm3984712038", "osm3984833614", "osm3984833621"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 13. Near São Sebastião do Ture: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 3.4 km from São Sebastião do Ture (-64.87591, -3.44187)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Caru, Felicidade, Jauarituba, Mutum, Nova Esperança, São Francisco do Bauana, São João do Mulato
- Passes (9 cases): 2025-11-04_t097D, 2026-07-07_t161A, 2026-08-31_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43169&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43169&mlon=-64.87171#map=15/-3.43169/-64.87171) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43169&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44537&lng=-64.87711&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.44537&mlon=-64.87711#map=15/-3.44537/-64.87711) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44537&lng=-64.87711&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43637&lng=-64.87441&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43637&mlon=-64.87441#map=15/-3.43637/-64.87441) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43637&lng=-64.87441&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A", "2026-08-31_t097D"], "community_ids": ["osm3984833616", "osm3984833620", "osm3984833626", "osm3984833648", "osm3984833655", "osm3986860596", "osm8583554431"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 14. Near Manixi: NISAR's route is wider

- Where: 1.1 km from Manixi (-64.76911, -3.23234)
- Zone: `unexplained`: no rule explains it
- Communities: Alencar, Assunção, Canaria, Fonte da Luz, Fonte de Luz, Jaquiri, São Raimundo, Tupa Supe
- Passes (8 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23225&lng=-64.76911&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.23225&mlon=-64.76911#map=15/-3.23225/-64.76911) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23225&lng=-64.76911&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["osm3924267828", "osm3984711996", "osm3984712006", "osm3984712016", "osm3984712038", "osm3984833608", "osm3984833614", "osm3984833621"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 15. Near Curubaru: NISAR's route is wider

- Where: 3.4 km from Curubaru (-64.48197, -3.40613)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Bibiana, Caiambé, Genipaua, Meu Paraiso, Senipauá, São Francisco, São João Curia
- Passes (8 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48183&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40613&mlon=-64.48183#map=15/-3.40613/-64.48183) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48183&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48219&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40613&mlon=-64.48219#map=15/-3.40613/-64.48219) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48219&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["osm3675584335", "osm3675584336", "osm3986858849", "osm3986860572", "osm3986860585", "osm3986860637", "osm416652595", "osm416757401"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 16. Near Boara de Cima: NISAR's route is wider

- Where: 1.1 km from Boara de Cima (-64.64995, -3.3447)
- Zone: `unexplained`: no rule explains it
- Communities: Gloria, Santa Clara, Santa Cruz, Santa Maria
- Passes (7 cases): 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34133&lng=-64.65319&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34133&mlon=-64.65319#map=15/-3.34133/-64.65319) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34133&lng=-64.65319&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34943&lng=-64.64563&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34943&mlon=-64.64563#map=15/-3.34943/-64.64563) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34943&lng=-64.64563&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["osm3986860573", "osm3986860614", "osm3986860615", "osm3986860619"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 17. Near Porto São Francisco: NISAR's route is wider

- Where: 4.8 km from Porto São Francisco (-64.45681, -3.41657)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Bibiana, Caiambé, Meu Paraiso, Senipauá, São Francisco, São João Curia
- Passes (7 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41657&lng=-64.45681&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41657&mlon=-64.45681#map=15/-3.41657/-64.45681) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41657&lng=-64.45681&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3675584335", "osm3675584336", "osm3986858849", "osm3986860585", "osm3986860637", "osm416652595", "osm416757401"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 18. Near São Antonio do Ipapucu: NISAR links it, Sentinel-1 does not

- Where: 0.9 km from São Antonio do Ipapucu (-64.7962, -3.37499)
- Zone: `wind_roughness`: permanent water clearly brighter than the threshold: wind or rain roughens it
- Communities: Caru, Nova Esperança, São Jose do Tuiuca, São João do Mulato, São Sebastião do Ture, Tauary
- Passes (6 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37877&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.37877&mlon=-64.79845#map=15/-3.37877/-64.79845) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37877&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["osm3984833616", "osm3984833652", "osm3984833655", "osm3986860644", "osm3986860646", "osm8583554431"], "verdict": "nisar | sentinel1 | undecidable", "cause": "wind_roughness", "reviewer": "", "date": "", "note": ""}
```

#### 19. Near São João: NISAR's route is wider

- Where: 0.7 km from São João (-64.54399, -3.38912)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Curubaru, Genipaua, Maranhao, Novo Porto, Senipauá, São João Curia
- Passes (6 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54393&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38921&mlon=-64.54393#map=15/-3.38921/-64.54393) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54393&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38903&lng=-64.54411&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38903&mlon=-64.54411#map=15/-3.38903/-64.54411) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38903&lng=-64.54411&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["osm3675584335", "osm3986860565", "osm3986860572", "osm3986860583", "osm3986860637", "osm8632395939"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 20. Near Jaquiri: NISAR's route is wider

- Where: 3.7 km from Jaquiri (-64.90339, -3.07349)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Buna, Cauaçu de Baixo, Punã
- Passes (6 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07367&lng=-64.90393&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.07367&mlon=-64.90393#map=15/-3.07367/-64.90393) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07367&lng=-64.90393&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07331&lng=-64.90285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.07331&mlon=-64.90285#map=15/-3.07331/-64.90285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07331&lng=-64.90285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm2661355762", "osm3984712000", "osm3984712024"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 21. Near São Rafael: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.8 km from São Rafael (-64.72634, -3.29219)
- Zone: `unexplained`: no rule explains it
- Communities: Igarape do Grilo, Itapiranema, Nogueira
- Passes (5 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72663&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.29237&mlon=-64.72663#map=15/-3.29237/-64.72663) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72663&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72627&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.29237&mlon=-64.72627#map=15/-3.29237/-64.72627) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72627&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["osm10300290342", "osm3984833624", "osm3984833636"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 22. Near São João: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.8 km from São João (-64.60067, -3.17083)
- Zone: `unexplained`: no rule explains it
- Communities: Cupuacu, Sitio Luiz, São João, São Sebastião
- Passes (5 cases): 2025-11-04_t097D, 2026-07-07_t161A, 2026-08-31_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17652&lng=-64.59615&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17652&mlon=-64.59615#map=15/-3.17652/-64.59615) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17652&lng=-64.59615&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17652&lng=-64.59615&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17652&mlon=-64.59615#map=15/-3.17652/-64.59615) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17652&lng=-64.59615&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.16691&lng=-64.60369&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.16691&mlon=-64.60369#map=15/-3.16691/-64.60369) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.16691&lng=-64.60369&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A", "2026-08-31_t097D"], "community_ids": ["osm3924267772", "osm3924267813", "osm3924267831", "osm3924302395"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 23. Near São Francisco do Mapitirini: NISAR links it, Sentinel-1 does not

- Where: 0.5 km from São Francisco do Mapitirini (-64.74137, -2.95555)
- Zone: `unexplained`: no rule explains it
- Communities: Belo Horizonte, São Francisco do Mapitirini
- Passes (4 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95951&lng=-64.73840&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.95951&mlon=-64.73840#map=15/-2.95951/-64.73840) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95951&lng=-64.73840&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95951&lng=-64.73840&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.95951&mlon=-64.73840#map=15/-2.95951/-64.73840) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95951&lng=-64.73840&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924267758", "osm3924267817"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 24. Near Sitio Luiz: NISAR links it, Sentinel-1 does not

- Where: 0.7 km from Sitio Luiz (-64.67588, -2.989)
- Zone: `unexplained`: no rule explains it
- Communities: Sitio Luiz, São Sebastião
- Passes (4 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98638&lng=-64.67014&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98638&mlon=-64.67014#map=15/-2.98638/-64.67014) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98638&lng=-64.67014&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98638&lng=-64.67014&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98638&mlon=-64.67014#map=15/-2.98638/-64.67014) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98638&lng=-64.67014&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924267813", "osm3924267831"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 25. Near Olaria: NISAR's route is wider

- Where: 1.9 km from Olaria (-64.78819, -3.20156)
- Zone: `unexplained`: no rule explains it
- Communities: Buna, Cauaçu de Baixo, Coadi, Punã
- Passes (4 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20147&lng=-64.78819&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20147&mlon=-64.78819#map=15/-3.20147/-64.78819) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20147&lng=-64.78819&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["osm2661355762", "osm3984712000", "osm3984712003", "osm3984712024"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 26. Near São Francisco do Bauana: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from São Francisco do Bauana (-64.98484, -3.48245)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jauarituba, São Francisco do Bauana
- Passes (4 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48245&mlon=-64.98115#map=15/-3.48245/-64.98115) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48119&lng=-64.98259&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48119&mlon=-64.98259#map=15/-3.48119/-64.98259) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48119&lng=-64.98259&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["osm3984833626", "osm3984833648"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 27. Near Juruama: NISAR's route is wider

- Where: 2.6 km from Juruama (-64.85731, -3.13235)
- Zone: `unexplained`: no rule explains it
- Communities: Assunção, Jaquiri
- Passes (4 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13235&mlon=-64.85731#map=15/-3.13235/-64.85731) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13235&mlon=-64.85731#map=15/-3.13235/-64.85731) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm3984712016", "osm3984833608"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 28. Near Porto São Francisco: NISAR's route is wider

- Where: 4.0 km from Porto São Francisco (-64.44921, -3.43259)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Caiambé, Mamuriá, São Francisco
- Passes (4 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44907&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43259&mlon=-64.44907#map=15/-3.43259/-64.44907) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44907&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44925&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43259&mlon=-64.44925#map=15/-3.43259/-64.44925) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44925&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["osm3675578808", "osm3675584336", "osm416652595", "osm416757401"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 29. Near Boca do Mamiraua: NISAR links it, Sentinel-1 does not

- Where: 1.9 km from Boca do Mamiraua (-64.77955, -3.12875)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Alencar, Boca do Mamiraua, São Jose
- Passes (3 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.78027&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12875&mlon=-64.78027#map=15/-3.12875/-64.78027) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.78027&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["osm3984711996", "osm3984711997", "osm3984712031"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 30. Near Boa Vista: NISAR's route is wider

- Where: 3.9 km from Boa Vista (-64.72117, -3.32789)
- Zone: `unexplained`: no rule explains it
- Communities: Boa Vista, Itapiranema
- Passes (3 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32837&lng=-64.72285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32837&mlon=-64.72285#map=15/-3.32837/-64.72285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32837&lng=-64.72285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32765&lng=-64.72033&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32765&mlon=-64.72033#map=15/-3.32765/-64.72033) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32765&lng=-64.72033&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["osm3984833624", "osm3986858851"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 31. Near Vila Nova: NISAR's route is wider

- Where: 1.5 km from Vila Nova (-64.69381, -3.32741)
- Zone: `unexplained`: no rule explains it
- Communities: Nossa Senhora Perpetuo Socorro, Vila Nova
- Passes (3 cases): 2025-11-04_t097D, 2026-08-31_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.69603&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32729&mlon=-64.69603#map=15/-3.32729/-64.69603) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.69603&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.68937&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32729&mlon=-64.68937#map=15/-3.32729/-64.68937) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.68937&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-31_t097D"], "community_ids": ["osm3986860598", "osm3986860650"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 32. Near Kokama: NISAR's route is wider

- Where: 0.8 km from Kokama (-64.61791, -3.39533)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Maranhao, Santo Isidoro, São João
- Passes (3 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39533&lng=-64.61791&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.39533&mlon=-64.61791#map=15/-3.39533/-64.61791) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39533&lng=-64.61791&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3986860583", "osm3986860622", "osm3986860639"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 33. Near Genipaua: NISAR's route is wider

- Where: 3.8 km from Genipaua (-64.43809, -3.46535)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Bibiana, Mamuriá, Meu Paraiso
- Passes (3 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46535&lng=-64.43809&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.46535&mlon=-64.43809#map=15/-3.46535/-64.43809) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46535&lng=-64.43809&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["osm3675578808", "osm3986858849", "osm3986860585"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 34. Near Nova Esperança: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.6 km from Nova Esperança (-64.88635, -3.47093)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Nova Esperança, São João do Mulato
- Passes (3 cases): 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47165&lng=-64.89295&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.47165&mlon=-64.89295#map=15/-3.47165/-64.89295) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47165&lng=-64.89295&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47435&lng=-64.88215&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.47435&mlon=-64.88215#map=15/-3.47435/-64.88215) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47435&lng=-64.88215&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46679&lng=-64.88395&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.46679&mlon=-64.88395#map=15/-3.46679/-64.88395) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46679&lng=-64.88395&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm3984833655", "osm8583554431"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 35. Near Tauary: NISAR links it, Sentinel-1 does not

- Where: 2.8 km from Tauary (-64.96729, -3.61565)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: São Jose do Tuiuca, Tauary
- Passes (3 cases): 2026-08-24_t161A, 2026-10-23_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61403&lng=-64.96729&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.61403&mlon=-64.96729#map=15/-3.61403/-64.96729) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61403&lng=-64.96729&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62357&lng=-64.96567&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.62357&mlon=-64.96567#map=15/-3.62357/-64.96567) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62357&lng=-64.96567&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-10-23_t161A"], "community_ids": ["osm3984833652", "osm3986860646"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 36. Near Acarazinho: NISAR links it, Sentinel-1 does not

- Where: at Acarazinho (-64.61394, -3.17941)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17941&lng=-64.61394&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17941&mlon=-64.61394#map=15/-3.17941/-64.61394) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17941&lng=-64.61394&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17941&lng=-64.61394&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17941&mlon=-64.61394#map=15/-3.17941/-64.61394) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17941&lng=-64.61394&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924302372"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 37. Near Cupuacu: NISAR links it, Sentinel-1 does not

- Where: at Cupuacu (-64.6956, -2.98229)
- Zone: `unexplained`: no rule explains it
- Communities: Cupuacu
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98229&lng=-64.69560&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98229&mlon=-64.69560#map=15/-2.98229/-64.69560) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98229&lng=-64.69560&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98229&lng=-64.69560&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98229&mlon=-64.69560#map=15/-2.98229/-64.69560) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98229&lng=-64.69560&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924267772"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 38. Near Santa Tereza do Rio Cubua: NISAR links it, Sentinel-1 does not

- Where: at Santa Tereza do Rio Cubua (-64.59994, -3.15162)
- Zone: `unexplained`: no rule explains it
- Communities: Santa Tereza do Rio Cubua
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15162&lng=-64.59994&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.15162&mlon=-64.59994#map=15/-3.15162/-64.59994) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15162&lng=-64.59994&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15162&lng=-64.59994&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.15162&mlon=-64.59994#map=15/-3.15162/-64.59994) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15162&lng=-64.59994&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924302390"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 39. Near Sao Raimundo do Rio Cubua: NISAR links it, Sentinel-1 does not

- Where: at Sao Raimundo do Rio Cubua (-64.59192, -3.08329)
- Zone: `unexplained`: no rule explains it
- Communities: Sao Raimundo do Rio Cubua
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08329&lng=-64.59192&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.08329&mlon=-64.59192#map=15/-3.08329/-64.59192) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08329&lng=-64.59192&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08329&lng=-64.59192&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.08329&mlon=-64.59192#map=15/-3.08329/-64.59192) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08329&lng=-64.59192&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["osm3924302391"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 40. Near Rio Grande: NISAR links it, Sentinel-1 does not

- Where: 3.0 km from Rio Grande (-64.70755, -3.2138)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Caburinim de Baixo, São Francisco
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21713&lng=-64.70287&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.21713&mlon=-64.70287#map=15/-3.21713/-64.70287) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21713&lng=-64.70287&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm3924302375", "osm3924302392"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 41. Near Mutum: NISAR's route is wider

- Where: 2.8 km from Mutum (-64.91239, -3.49883)
- Zone: `unexplained`: no rule explains it
- Communities: São Jose do Tuiuca, Tauary
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49883&lng=-64.91239&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.49883&mlon=-64.91239#map=15/-3.49883/-64.91239) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49883&lng=-64.91239&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm3984833652", "osm3986860646"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 42. Near São Conrado: NISAR's route is wider

- Where: 0.8 km from São Conrado (-64.63213, -3.38147)
- Zone: `unexplained`: no rule explains it
- Communities: Curubaru, Maranhao
- Passes (2 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38147&lng=-64.63213&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38147&mlon=-64.63213#map=15/-3.38147/-64.63213) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38147&lng=-64.63213&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["osm3986860565", "osm3986860583"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 43. Near Porto Alegre: NISAR's route is wider

- Where: 0.6 km from Porto Alegre (-64.45879, -3.24773)
- Zone: `unexplained`: no rule explains it
- Communities: Baca Lauriano, Picanço
- Passes (2 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24773&lng=-64.45879&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24773&mlon=-64.45879#map=15/-3.24773/-64.45879) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24773&lng=-64.45879&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["osm3924265055", "osm3924267797"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 44. Near Santa Tereza do Rio Cubua: NISAR's route is wider

- Where: 2.5 km from Santa Tereza do Rio Cubua (-64.61053, -3.13199)
- Zone: `unexplained`: no rule explains it
- Communities: Belo Horizonte, São Francisco do Mapitirini
- Passes (2 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13199&lng=-64.61053&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13199&mlon=-64.61053#map=15/-3.13199/-64.61053) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13199&lng=-64.61053&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["osm3924267758", "osm3924267817"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 45. Near Curubaru: NISAR's route is wider

- Where: 2.6 km from Curubaru (-64.50199, -3.39407)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Curubaru, Genipaua
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39407&lng=-64.50199&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.39407&mlon=-64.50199#map=15/-3.39407/-64.50199) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39407&lng=-64.50199&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3986860565", "osm3986860572"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 46. Near Porto São Francisco: NISAR's route is wider

- Where: 3.7 km from Porto São Francisco (-64.44493, -3.44951)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Mamuriá, Marajó
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44951&lng=-64.44493&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.44951&mlon=-64.44493#map=15/-3.44951/-64.44493) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44951&lng=-64.44493&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3675578808", "osm3986860580"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 47. Near São Luis do Macari: NISAR's route is wider

- Where: 4.7 km from São Luis do Macari (-64.56085, -3.30686)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Novo Porto, São Luis do Macari
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30677&lng=-64.56085&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30677&mlon=-64.56085#map=15/-3.30677/-64.56085) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30677&lng=-64.56085&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3986860640", "osm8632395939"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 48. Near São João do Mulato: NISAR links it, Sentinel-1 does not

- Where: 4.0 km from São João do Mulato (-64.96045, -3.55625)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo
- Passes (1 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.55625&mlon=-64.96045#map=15/-3.55625/-64.96045) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["osm3984833612"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 49. Near Alvarães: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from Alvarães (-64.81285, -3.20813)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Castanheirinha
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20813&mlon=-64.81285#map=15/-3.20813/-64.81285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm3984833617"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 50. Near São Francisco do Piranhal: NISAR links it, Sentinel-1 does not

- Where: 1.1 km from São Francisco do Piranhal (-64.67587, -3.27491)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Comunidade São Francisco do Aratamã
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27491&mlon=-64.67587#map=15/-3.27491/-64.67587) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm9755637967"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 51. Near Sao Joaquim do Içe: NISAR links it, Sentinel-1 does not

- Where: 2.3 km from Sao Joaquim do Içe (-64.68559, -3.25889)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Porto Natal
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25889&lng=-64.68559&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.25889&mlon=-64.68559#map=15/-3.25889/-64.68559) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25889&lng=-64.68559&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["osm3924302386"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 52. Near São Raimundo: NISAR links it, Sentinel-1 does not

- Where: 1.1 km from São Raimundo (-64.81069, -2.99285)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Promessa
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99285&lng=-64.81069&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.99285&mlon=-64.81069#map=15/-2.99285/-64.81069) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99285&lng=-64.81069&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["osm3984712023"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 53. Near Liocadio: NISAR's route is wider

- Where: 1.6 km from Liocadio (-64.47985, -3.17177)
- Zone: `unexplained`: no rule explains it
- Communities: Urcui
- Passes (1 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17177&lng=-64.47985&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17177&mlon=-64.47985#map=15/-3.17177/-64.47985) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17177&lng=-64.47985&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["osm3924302396"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 54. Near São Raimundo do Sapia: NISAR links it, Sentinel-1 does not

- Where: 4.6 km from São Raimundo do Sapia (-65.01877, -3.70961)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.70961&lng=-65.01877&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.70961&mlon=-65.01877#map=15/-3.70961/-65.01877) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.70961&lng=-65.01877&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["osm3984833612"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 55. Near Juruama: NISAR's route is wider

- Where: 1.0 km from Juruama (-64.87171, -3.13811)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Juruama
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13811&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13811&mlon=-64.87171#map=15/-3.13811/-64.87171) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13811&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["osm3984833628"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 56. Near Caiambé: NISAR's route is wider

- Where: 4.7 km from Caiambé (-64.40101, -3.49055)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Marajó
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49055&lng=-64.40101&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.49055&mlon=-64.40101#map=15/-3.49055/-64.40101) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49055&lng=-64.40101&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["osm3986860580"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 57. Near Novo Porto: NISAR's route is wider

- Where: 4.1 km from Novo Porto (-64.53349, -3.31649)
- Zone: `unexplained`: no rule explains it
- Communities: Novo Porto
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31649&lng=-64.53349&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.31649&mlon=-64.53349#map=15/-3.31649/-64.53349) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31649&lng=-64.53349&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["osm8632395939"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 58. Near Novo Amparo: Sentinel-1 links it, NISAR does not

- Where: 2.2 km from Novo Amparo (-64.80633, -2.90334)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Novo Amparo
- Passes (4 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80619&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80619#map=15/-2.90321/-64.80619) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80619&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80655&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90339&mlon=-64.80655#map=15/-2.90339/-64.80655) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80655&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80637&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90339&mlon=-64.80637#map=15/-2.90339/-64.80637) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80637&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80619&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90339&mlon=-64.80619#map=15/-2.90339/-64.80619) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90339&lng=-64.80619&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["osm3924267794"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

Places already checked:

| Near | Kinds | Zone | Verdicts | Passes |
|---|---|---|---|---|
| São Antonio do Ipapucu | false_route | wind_roughness | nisar | 2025-11-04_t097D |
| Olaria | overconfident | narrow_channel | nisar | 2026-07-07_t161A |
| Nogueira | false_route | shore_mixed_pixel | nisar | 2025-11-04_t097D |
| Perseverança | overconfident | narrow_channel | nisar | 2026-07-07_t161A |
| São Jose | overconfident | narrow_channel | nisar | 2026-07-07_t161A |
| Juruari | overconfident | narrow_channel | nisar | 2026-07-07_t161A |
| Santa Luzia do Catuiri | false_route | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São Sebatião do Catuiri | overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| Vila Sião | overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São João do Mulato | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Sebastião do Ture | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São João do Mulato | overconfident | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Raimundo de Baixo | overconfident | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| Vila Sião | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |

## River gauge

ANA telemetry, station 12900001.

| Correlation | Spearman rho | Passes | Expected sign |
|---|---|---|---|
| water area vs level | 0.968 | 15 | + |
| lost routes vs level | -0.731 | 15 | - |

## Field and report checks

| Community | Expected | Kind | Found | Passes judged | Correct | Source |
|---|---|---|---|---|---|---|
| Caiambé | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): settlement on the Solimões main channel, used as the boat landing in the 2023 and 2024 droughts. Not an observation of 2026. |
| Alvarães | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): municipal seat reached through its port; no 2026 report of the town being cut off was found. Not an observation of 2026. |
