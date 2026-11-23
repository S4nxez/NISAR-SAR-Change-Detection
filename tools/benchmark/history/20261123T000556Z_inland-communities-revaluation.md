# Benchmark: inland-communities-revaluation

Exam version 4 · area `tefe` · 2026-11-23T00:05:56Z · commit `28631aa`

## Scorecard

| Metric | Value | Meaning |
|---|---|---|
| Synthetic correct | 0.800 | share of lane results that are right (higher is better) |
| Synthetic dangerous | 5 | lane results showing a route that does not exist or is too narrow |
| Water IoU vs reference | 0.929 | agreement of the water mask with the reference consensus |
| Narrow recall | 0.388 | share of reference channels under 60 m mapped as water |
| False water at shore | 0.074 | share of shoreline land mapped as water (lower is better) |
| Status agreement | 0.956 | community status equal to the one from the reference water |
| False routes | 4 | community shown with a route the reference water does not have (lower is better; not yet checked by a person) |
| False isolated | 10 | community shown isolated while the reference water links it |
| Gauge rho | -0.638 | rank correlation of lost routes with the river level (more negative is better) |
| Field checks | 1.000 | share of field and report checks the record gets right |
| Undecided | 38 | community-pass pairs the references cannot decide, left unscored |
| To review | 4 | disagreements a person has to check (see Manual review in the report) |
| Confirmed false routes | 0 | false routes a person confirmed in tools/benchmark/exam/reviews.json |
| NISAR-S1 agreement | 0.985 | share of the pixels both radars judged on which NISAR and Sentinel-1 agree (not scored) |
| NISAR-S1 places | 73 | places where the two radars give a community different statuses, to check by hand |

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

Community status against the status the worker's own route rule gives on the consensus water (451 decided community-pass pairs; inland places left out). Undecided: the status changes depending on whether the disputed pixels are water or land.

| Agreement | Mean kappa | False routes | Overconfident | False isolated | Undecided |
|---|---|---|---|---|---|
| 0.956 | 0.909 | 4 | 2 | 10 | 38 |

How often each source agrees with the consensus where it votes (a source that often disagrees is less trustworthy over this area):

| Source | Family | Passes | Votes (km²) | Agrees |
|---|---|---|---|---|
| sentinel2 | optical | 7 | 42884.540 | 0.997 |
| dswx_hls | optical | 7 | 36643.000 | 0.996 |

| Pass | Sentinel-2 | DSWx-HLS | Disputed km² | Both families | Level change cm | IoU | Agreement | False routes | Undecided | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-05 | 2025-11-06 | 5.361 | 0.000 | -7.000 | 0.924 | 1.000 | 0 | 5 | 0 |
| 2026-07-07_t161A | 2026-07-06 | 2026-07-06 | 45.798 | 0.000 | -2.000 | 0.956 | 1.000 | 0 | 8 | 0 |
| 2026-08-19_t097D | 2026-08-20 | 2026-08-20 | 19.625 | 0.000 | 17.500 | 0.948 | 0.861 | 1 | 1 | 11 |
| 2026-08-24_t161A | 2026-08-25 | 2026-08-25 | 25.978 | 0.000 | 14.500 | 0.943 | 0.980 | 0 | 13 | 2 |
| 2026-08-31_t097D | 2026-08-30 | 2026-08-30 | 29.106 | 0.000 | -23.000 | 0.935 | 0.961 | 2 | 10 | 6 |
| 2026-10-11_t161A | 2026-10-11 | 2026-10-09 | 5.699 | 0.000 | 0.000 | 0.899 | 0.974 | 1 | 1 | 1 |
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
| 2026-08-19_t097D | Aldeia Indígena Nova Macedônia | underconfident | at_risk | connected | narrow_channel | resolution | 1 | -64.73365, -3.12029 | no | – |
| 2026-08-19_t097D | Barreirinha | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Cairara | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Feliciana | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Macedo | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Miriti | false_isolated | isolated | at_risk | narrow_channel | resolution | 7 | -64.41793, -3.52601 | no | – |
| 2026-08-19_t097D | Moura | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Sacai | false_isolated | isolated | at_risk | narrow_channel | resolution | 6 | -64.41757, -3.52583 | no | – |
| 2026-08-19_t097D | Sapia | false_route | at_risk | isolated | threshold | processing | 7 | -64.99933, -3.72059 | yes | – |
| 2026-08-19_t097D | São Jose | false_isolated | isolated | at_risk | shore_mixed_pixel | resolution | 1 | -64.84111, -3.05567 | no | – |
| 2026-08-24_t161A | Aldeia Indígena Nova Macedônia | underconfident | at_risk | connected | narrow_channel | resolution | 1 | -64.73365, -3.12029 | no | – |
| 2026-08-24_t161A | Sapia | false_isolated | isolated | at_risk | shore_mixed_pixel | resolution | 4 | -64.99663, -3.72581 | no | – |
| 2026-08-31_t097D | Aldeia Indígena Nova Macedônia | underconfident | at_risk | connected | narrow_channel | resolution | 1 | -64.73329, -3.11939 | no | – |
| 2026-08-31_t097D | Alencar | overconfident | connected | at_risk | narrow_channel | resolution | 6 | -64.79845, -3.12803 | no | – |
| 2026-08-31_t097D | Canaman | overconfident | connected | at_risk | narrow_channel | resolution | 2 | -64.80745, -3.41693 | no | nisar |
| 2026-08-31_t097D | Caru | underconfident | at_risk | connected | narrow_channel | resolution | 2 | -64.98295, -3.56417 | no | – |
| 2026-08-31_t097D | Promessa | false_route | connected | isolated | cloud_edge | reference | 2 | -64.80997, -2.98889 | yes | – |
| 2026-08-31_t097D | Sapia | false_route | at_risk | isolated | cloud_edge | reference | 49 | -65.02669, -3.67217 | yes | – |
| 2026-10-11_t161A | Canaman | false_route | at_risk | isolated | cloud_edge | reference | 3 | -64.80745, -3.41603 | yes | – |

| Kind | Cases | Confirmed | Rejected | Undecidable | Pending |
|---|---|---|---|---|---|
| false_isolated | 10 | 0 | 0 | 0 | 10 |
| underconfident | 4 | 0 | 0 | 0 | 4 |
| false_route | 4 | 0 | 0 | 0 | 4 |
| overconfident | 2 | 0 | 1 | 0 | 1 |

## Manual review

4 cases need a person (every false route, the dangerous error, and every case whose cause says the reference may be wrong, points at our processing or is unexplained). They come from 4 places, each named after the nearest community. How to check a place: docs/river-monitor-benchmark.md, "Manual review"; one verdict covers every community and pass of the place.

### 1. Near Nova Jerusalem: route the reference does not have; route wider than the reference's

- Where: 0.4 km from Nova Jerusalem (-64.80745, -3.41648); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Canaman
- Passes (2 cases): 2026-08-31_t097D, 2026-10-11_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41693&mlon=-64.80745#map=15/-3.41693/-64.80745) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41603&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41603&mlon=-64.80745#map=15/-3.41603/-64.80745) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41603&lng=-64.80745&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Reviewed: nisar
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A"], "community_ids": ["geo-6x3ut224"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 2. Near Sapia: route the reference does not have

- Where: 1.8 km from Sapia (-64.99933, -3.72059); the links open the map on that point.
- Probable cause: `threshold` (processing): backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Sapia
- Passes (1 cases): 2026-08-19_t097D
  - 2026-08-19_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72059&lng=-64.99933&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-20T00%3A00%3A00.000Z&toTime=2026-08-20T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72059&mlon=-64.99933#map=15/-3.72059/-64.99933)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-19_t097D"], "community_ids": ["geo-6x3fc049"], "verdict": "nisar | reference | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

### 3. Near Promessa: route the reference does not have

- Where: 1.1 km from Promessa (-64.80997, -2.98889); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Promessa
- Passes (1 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98889&lng=-64.80997&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98889&mlon=-64.80997#map=15/-2.98889/-64.80997) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98889&lng=-64.80997&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x3yuzpu"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 4. Near São Jose do Tuiuca: route the reference does not have

- Where: 2.7 km from São Jose do Tuiuca (-65.02669, -3.67217); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Sapia
- Passes (1 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.67217&lng=-65.02669&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.67217&mlon=-65.02669#map=15/-3.67217/-65.02669) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.67217&lng=-65.02669&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x3fc049"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

Other places with disagreements (cause known or already reviewed):

| Near | Kinds | Cause | Verdicts | Communities | Passes |
|---|---|---|---|---|---|
| Boca do Mamiraua | overconfident | narrow_channel |  | Alencar | 2026-08-31_t097D |
| Caiambé | false_isolated | narrow_channel |  | Acapu, Barreirinha, Cairara, Feliciana, Macedo, Miriti, Moura, Sacai | 2026-08-19_t097D |
| Aldeia Indígena Nova Macedônia | underconfident | narrow_channel |  | Aldeia Indígena Nova Macedônia | 2026-08-19_t097D, 2026-08-24_t161A, 2026-08-31_t097D |
| São Jose | false_isolated | shore_mixed_pixel |  | São Jose | 2026-08-19_t097D |
| Sapia | false_isolated | shore_mixed_pixel |  | Sapia | 2026-08-24_t161A |
| São João do Mulato | underconfident | narrow_channel |  | Caru | 2026-08-31_t097D |

## NISAR and Sentinel-1 (not scored)

Sentinel-1 is part of the method (ADR-007), so it is not a reference of the exam. Here the two radars check each other: where both see water or both see land the result is confirmed by two satellites; the places where they give a community different statuses are listed for a person to check. The verdicts (`tools/benchmark/exam/crosscheck_reviews.json`) count per zone type and tell which radar to trust where.

| Passes | Judged km² | Agreement | NISAR-only water km² | Sentinel-1-only water km² | Mud left out of routes km² | Status cases | Places |
|---|---|---|---|---|---|---|---|
| 6 | 43182.600 | 0.985 | 591.300 | 61.100 | 164.100 | 404 | 73 |

| Pass | Sentinel-1 dates | Agreement | Both water km² | NISAR only km² | Sentinel-1 only km² | Mud km² | Status cases |
|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-04 | 0.966 | 362.350 | 205.340 | 2.340 | 42.570 | 92 |
| 2026-07-07_t161A | 2026-07-09 | 0.986 | 573.350 | 70.440 | 10.140 | 0.000 | 82 |
| 2026-08-24_t161A | 2026-08-26 | 0.992 | 566.680 | 39.720 | 11.590 | 0.000 | 74 |
| 2026-08-31_t097D | 2026-09-02 | 0.993 | 618.060 | 32.930 | 10.430 | 0.000 | 77 |
| 2026-10-11_t161A | 2026-10-13, 2026-10-08 | 0.989 | 738.840 | 93.150 | 15.730 | 53.210 | 39 |
| 2026-10-23_t161A | 2026-10-25, 2026-10-20 | 0.983 | 674.440 | 149.730 | 10.920 | 68.340 | 40 |

Verdicts per zone type (the probable cause of each case):

| Zone | Cases | NISAR right | Sentinel-1 right | Undecidable | Pending |
|---|---|---|---|---|---|
| unexplained | 190 | 0 | 0 | 0 | 190 |
| threshold | 82 | 0 | 0 | 0 | 82 |
| narrow_channel | 72 | 71 | 0 | 0 | 1 |
| shore_mixed_pixel | 32 | 19 | 0 | 0 | 13 |
| smooth_ground | 16 | 0 | 0 | 0 | 16 |
| wind_roughness | 12 | 12 | 0 | 0 | 0 |

Which radar the published status follows in those cases: nisar 388, sentinel1 16.

### Places to check (64)

Open both links of a pass: the Sentinel-1 image (10 m, VV/VH) and the Sentinel-2 image of the nearest clear day. A verdict covers every community and pass of the place.

#### 1. Near Vila Nova: NISAR links it, Sentinel-1 does not

- Where: 2.3 km from Vila Nova (-64.69214, -3.34237)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Aldeia Indígena Kanata Aeitu, Alvarães, Assunção, Boara, Boara de Cima, Boarazinho, Caburinim de Cima, Canaria, Capucho, Cauaçu, Coadi, Comunidade São Francisco do Aratamã, Fazendinha, Fonte de Luz, Gloria, Inga, Juruama, Jurupari, Laranjal, Manixi, Marajá, Missão, Nossa Senhora de Fátima, Olaria, Parauari, Perseverança, Porto Natal, Porto Nazaré, Porto Vale, Promessa, Punã, Santa Clara, Santa Cruz, Santa Elena, Santa Maria, Santa Terezinha_, Sao Joaquim do Içe, São Francisco, São Francisco do Capivara, São Francisco do Piranhal, São Jorge, São Pedro, São Rafael, São Raimundo, Tapieira, Tupa Supe, Vila Basto, Vila Valente
- Passes (49 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34241&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34241&mlon=-64.69207#map=15/-3.34241/-64.69207) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34241&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3vqvmj", "geo-6x3vqwbn", "geo-6x3vqwt7", "geo-6x3vr718", "geo-6x3vrcnx", "geo-6x3vrgbq", "geo-6x3vrh6u", "geo-6x3vtfw8", "geo-6x3vtp52", "geo-6x3vtrh0", "geo-6x3vtsgz", "geo-6x3vuv3m", "geo-6x3vuxfr", "geo-6x3vw75k", "geo-6x3vw9pj", "geo-6x3vwcn8", "geo-6x3wzb3b", "geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y5t66", "geo-6x3y6s86", "geo-6x3y7171", "geo-6x3y7st7", "geo-6x3y8cw6", "geo-6x3y8mm5", "geo-6x3y8mp6", "geo-6x3yjcgh", "geo-6x3yqyuk", "geo-6x3yuzpu", "geo-6x3ywh8p", "geo-6x3zj2q5", "geo-6x6hbdbt", "geo-6x6hbdjc", "geo-6x6hbeby", "geo-6x6hbk4c", "geo-6x6hbrhw", "geo-6x6hbx1g", "geo-6x6hc5yk", "geo-6x6hchu2", "geo-6x6hcjch", "geo-6x6hcjd7", "geo-6x6j0d12", "geo-6x6j0jps", "geo-6x6j0pdu", "geo-6x6j0xwt", "geo-6x6j24jz", "geo-6x6j2t93", "geo-6x6j36vg", "geo-6x6j36y5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 2. Near Santa Maria: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.2 km from Santa Maria (-64.67844, -3.31126)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho, Aldeia Indígena Kanata Aeitu, Boara, Boara de Cima, Boarazinho, Boca do Atapi, Bom Jardim, Capucho, Cardoso, Comunidade Indígena São João do Copea, Comunidade São Francisco do Aratamã, Fazendinha, Laranjal, Manixi, Porto Natal, Porto Nazaré, Santa Clara, Santa Cruz, Santa Elena, Santa Maria, Santa Marta do Atapi, Santa Rosa do Repartimento, Santa Tereza, Santa Terezinha_, Sao Joaquim do Içe, São Francisco, São Francisco do Capivara, São Francisco do Piranhal, São Jorge, São Jose, São João do Capivara, São Luis do Macari, São Rafael
- Passes (49 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32909&lng=-64.67263&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32909&mlon=-64.67263#map=15/-3.32909/-64.67263) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32909&lng=-64.67263&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31253&lng=-64.67767&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.31253&mlon=-64.67767#map=15/-3.31253/-64.67767) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31253&lng=-64.67767&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30605&lng=-64.68073&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30605&mlon=-64.68073#map=15/-3.30605/-64.68073) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30605&lng=-64.68073&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3vqvmj", "geo-6x3vqwbn", "geo-6x3vqwt7", "geo-6x3vr718", "geo-6x3vrcnx", "geo-6x3vrgbq", "geo-6x3vrh6u", "geo-6x3vtfw8", "geo-6x3vw75k", "geo-6x3vw9pj", "geo-6x3vwcn8", "geo-6x6hc5yk", "geo-6x6hchu2", "geo-6x6hcjch", "geo-6x6hcjd7", "geo-6x6j0jps", "geo-6x6j0pdu", "geo-6x6j0xwt", "geo-6x6j24jz", "geo-6x6j2t93", "geo-6x6j36vg", "geo-6x6j36y5", "geo-6x6j3c8m", "geo-6x6j41dd", "geo-6x6j6pnd", "geo-6x6jctm1", "geo-6x6jd5zw", "geo-6x6jdnww", "geo-6x6jfjdt", "geo-6x6n1frh", "geo-6x6n599w", "geo-6x6n5d1g", "geo-6x6n5f77"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 3. Near Vila Basto: NISAR's route is wider

- Where: 0.7 km from Vila Basto (-64.67347, -3.35526)
- Zone: `unexplained`: no rule explains it
- Communities: Aldeia Indígena Barreira da Missão do Meio, Aldeia Indígena Betel, Aldeia Indígena Kanata Aeitu, Aldeia Indígena da Barreirinha de Cima, Boara, Boara de Cima, Boarazinho, Kokama, Missão, Nova Esperança, Porto Vale, Santa Clara, Santa Cruz, Santo Isidoro, São Conrado, São Jorge, São Pedro, São Rafael, Vila Basto, Vila Valente
- Passes (27 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36401&lng=-64.66507&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.36401&mlon=-64.66507#map=15/-3.36401/-64.66507) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36401&lng=-64.66507&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35069&lng=-64.68055&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35069&mlon=-64.68055#map=15/-3.35069/-64.68055) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35069&lng=-64.68055&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35753&lng=-64.66957&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35753&mlon=-64.66957#map=15/-3.35753/-64.66957) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35753&lng=-64.66957&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3vr718", "geo-6x3vrcnx", "geo-6x6h9kzh", "geo-6x6h9m8d", "geo-6x6h9mjd", "geo-6x6h9njr", "geo-6x6h9r7q", "geo-6x6h9seb", "geo-6x6hbdbt", "geo-6x6hbdjc", "geo-6x6hbeby", "geo-6x6hbk4c", "geo-6x6hbrhw", "geo-6x6hbx1g", "geo-6x6hc5yk", "geo-6x6hchu2", "geo-6x6hcjch", "geo-6x6hcjd7", "geo-6x6hdhq6", "geo-6x6j0pdu"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 4. Near Nogueira: NISAR links it, Sentinel-1 does not

- Where: 4.2 km from Nogueira (-64.7811, -3.33808)
- Zone: `wind_roughness`: permanent water clearly brighter than the threshold: wind or rain roughens it
- Communities: Arraia, Bacuri, Canaman, Divino Espito do Catuiri, Divino Estirito Santo, Fe Em Deus, Monte Morea, Nova Jerusalem, Ponta da Castanha, Santa Luzia do Catuiri, São Antonio do Ipapucu, São Benedito, São Jose do Madureira, São Raimundo de Baixo, São Raimundo de Cima, São Sebatião do Catuiri, Vila Sião, Vista Alegre
- Passes (18 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34997&lng=-64.78783&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34997&mlon=-64.78783#map=15/-3.34997/-64.78783) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34997&lng=-64.78783&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3gct5s", "geo-6x3u15v8", "geo-6x3u4p6p", "geo-6x3u6059", "geo-6x3u63gp", "geo-6x3u6zq5", "geo-6x3ue1bd", "geo-6x3ue4f6", "geo-6x3uehu3", "geo-6x3ukxpz", "geo-6x3usb5w", "geo-6x3ut224", "geo-6x3ut32y", "geo-6x3ut4sg", "geo-6x3ut7h9", "geo-6x3ut9nd", "geo-6x3utxgb", "geo-6x3uv86s"], "verdict": "nisar | sentinel1 | undecidable", "cause": "wind_roughness", "reviewer": "", "date": "", "note": ""}
```

#### 5. Near Santa Luzia do Curupira: NISAR's route is wider

- Where: 3.7 km from Santa Luzia do Curupira (-64.74211, -3.35434)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Arraia, Bacuri, Canaman, Divino Estirito Santo, Fe Em Deus, Monte Morea, Nova Jerusalem, Ponta da Castanha, Santa Luzia do Curupira, São Benedito, São Jose do Madureira, São Raimundo de Baixo, São Raimundo de Cima, São Sebastião do Ture, Vila Sião, Vista Alegre
- Passes (16 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35429&lng=-64.74211&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35429&mlon=-64.74211#map=15/-3.35429/-64.74211) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35429&lng=-64.74211&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3gct5s", "geo-6x3u15v8", "geo-6x3u4p6p", "geo-6x3u6059", "geo-6x3u63gp", "geo-6x3u6zq5", "geo-6x3ukqkp", "geo-6x3ukxpz", "geo-6x3usb5w", "geo-6x3ut224", "geo-6x3ut32y", "geo-6x3ut4sg", "geo-6x3ut7h9", "geo-6x3ut9nd", "geo-6x3utxgb", "geo-6x3uy25x"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 6. Near São Rafael: NISAR's route is wider

- Where: 0.9 km from São Rafael (-64.71037, -3.27773)
- Zone: `unexplained`: no rule explains it
- Communities: Alvarães, Caburinim de Cima, Marajá, Olaria, Parauari, Perseverança, Sao Raimundo do Rio Cubua
- Passes (16 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.26969&lng=-64.71637&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.26969&mlon=-64.71637#map=15/-3.26969/-64.71637) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.26969&lng=-64.71637&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28535&lng=-64.70665&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.28535&mlon=-64.70665#map=15/-3.28535/-64.70665) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28535&lng=-64.70665&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27419&lng=-64.69873&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27419&mlon=-64.69873#map=15/-3.27419/-64.69873) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27419&lng=-64.69873&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3vtp52", "geo-6x3vtrh0", "geo-6x3vtsgz", "geo-6x3vuv3m", "geo-6x3vuxfr", "geo-6x3yjcgh", "geo-6x6n6nv4"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 7. Near Santa Elena: NISAR's route is wider

- Where: 0.5 km from Santa Elena (-64.73679, -3.2493)
- Zone: `unexplained`: no rule explains it
- Communities: Aldeia Indígena Nova Macedônia, Alencar, Boca do Mamiraua, Juruama, Jurupari, Parauari, Tapieira
- Passes (14 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24269&lng=-64.74589&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24269&mlon=-64.74589#map=15/-3.24269/-64.74589) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24269&lng=-64.74589&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25529&lng=-64.72861&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.25529&mlon=-64.72861#map=15/-3.25529/-64.72861) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25529&lng=-64.72861&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24971&lng=-64.73563&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24971&mlon=-64.73563#map=15/-3.24971/-64.73563) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24971&lng=-64.73563&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3vuxfr", "geo-6x3y5t66", "geo-6x3yjjv3", "geo-6x3ym8dv", "geo-6x3yppk3", "geo-6x3yqyuk", "geo-6x3ywh8p"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 8. Near Vista Alegre: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.8 km from Vista Alegre (-64.82823, -3.40944)
- Zone: `unexplained`: no rule explains it
- Communities: Divino Estirito Santo, Fe Em Deus, Monte Morea, Mutum, Ponta da Castanha, São Raimundo de Baixo, São Raimundo de Cima, São Sebastião do Ture, Vila Sião
- Passes (13 cases): 2026-08-24_t161A, 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40667&lng=-64.82869&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40667&mlon=-64.82869#map=15/-3.40667/-64.82869) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40667&lng=-64.82869&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.82689&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41693&mlon=-64.82689#map=15/-3.41693/-64.82689) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41693&lng=-64.82689&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41153&lng=-64.82815&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41153&mlon=-64.82815#map=15/-3.41153/-64.82815) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41153&lng=-64.82815&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x3gct5s", "geo-6x3gfynz", "geo-6x3u15v8", "geo-6x3u4p6p", "geo-6x3u6059", "geo-6x3u63gp", "geo-6x3ukqkp", "geo-6x3ukxpz", "geo-6x3usb5w"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 9. Near São Benedito: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.7 km from São Benedito (-64.8077, -3.40771)
- Zone: `unexplained`: no rule explains it
- Communities: Canaman, Nova Esperança, Nova Jerusalem, Seu Ivan, São Benedito, São Jose do Madureira, Vista Alegre
- Passes (13 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-08-31_t097D, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41387&lng=-64.79935&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41387&mlon=-64.79935#map=15/-3.41387/-64.79935) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41387&lng=-64.79935&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40037&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40037&mlon=-64.81285#map=15/-3.40037/-64.81285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40037&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41081&lng=-64.81159&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41081&mlon=-64.81159#map=15/-3.41081/-64.81159) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41081&lng=-64.81159&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41495&lng=-64.79449&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41495&mlon=-64.79449#map=15/-3.41495/-64.79449) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41495&lng=-64.79449&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41207&lng=-64.80169&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41207&mlon=-64.80169#map=15/-3.41207/-64.80169) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41207&lng=-64.80169&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-08-31_t097D", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3umx4c", "geo-6x3umxne", "geo-6x3ut224", "geo-6x3ut32y", "geo-6x3ut4sg", "geo-6x3ut7h9", "geo-6x3ut9nd"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 10. Near Boa Vista: NISAR's route is wider

- Where: 0.8 km from Boa Vista (-64.69885, -3.30116)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Boa Vista, Capucho, Fazendinha, Laranjal, Manixi, Nogueira, Perseverança, Porto Nazaré, Santa Elena, Santa Terezinha_, Sao Joaquim do Içe, São Francisco do Piranhal
- Passes (12 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30029&lng=-64.69693&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30029&mlon=-64.69693#map=15/-3.30029/-64.69693) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30029&lng=-64.69693&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3vjz78", "geo-6x3vqvmj", "geo-6x3vqwbn", "geo-6x3vqwt7", "geo-6x3vr8hd", "geo-6x3vrgbq", "geo-6x3vtfw8", "geo-6x3vtsgz", "geo-6x3vw75k", "geo-6x3vw9pj", "geo-6x3vwcn8", "geo-6x6j24jz"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 11. Near Olaria: NISAR's route is wider

- Where: 3.0 km from Olaria (-64.79467, -3.18515)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Assunção, Canaria, Cauaçu, Coadi, Fonte de Luz, Inga, Juruama, Nossa Senhora de Fátima, Tupa Supe
- Passes (9 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18527&lng=-64.79467&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.18527&mlon=-64.79467#map=15/-3.18527/-64.79467) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18527&lng=-64.79467&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y5t66", "geo-6x3y6s86", "geo-6x3y7171", "geo-6x3y7st7", "geo-6x3y8cw6", "geo-6x3y8mm5", "geo-6x3y8mp6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 12. Near São Sebastião do Ture: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 3.4 km from São Sebastião do Ture (-64.87657, -3.44337)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Caru, Felicidade, Jauarituba, Mutum, Sapia, São Francisco do Bauana, São João do Mulato
- Passes (9 cases): 2025-11-04_t097D, 2026-07-07_t161A, 2026-08-31_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43169&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43169&mlon=-64.87171#map=15/-3.43169/-64.87171) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43169&lng=-64.87171&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44537&lng=-64.87711&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.44537&mlon=-64.87711#map=15/-3.44537/-64.87711) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44537&lng=-64.87711&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43655&lng=-64.87441&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43655&mlon=-64.87441#map=15/-3.43655/-64.87441) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43655&lng=-64.87441&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3fc049", "geo-6x3g8ywc", "geo-6x3g8zx3", "geo-6x3gfynz", "geo-6x3u0799", "geo-6x3u0ex9", "geo-6x3u1pk2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 13. Near Santa Rosa do Repartimento: NISAR's route is wider

- Where: 1.2 km from Santa Rosa do Repartimento (-64.58767, -3.20471)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho, Belo Horizonte, Boca do Atapi, Cardoso, Comunidade Indígena São João do Copea, Santa Marta do Atapi, Santa Tereza, Sao Raimundo do Rio Cubua, São Francisco do Mapitirini
- Passes (9 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20471&lng=-64.58767&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20471&mlon=-64.58767#map=15/-3.20471/-64.58767) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20471&lng=-64.58767&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x3znv71", "geo-6x3znwwk", "geo-6x6jctm1", "geo-6x6jfjdt", "geo-6x6n1frh", "geo-6x6n599w", "geo-6x6n5d1g", "geo-6x6n5f77", "geo-6x6n6nv4"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 14. Near Cauaçu: NISAR's route is wider

- Where: 1.0 km from Cauaçu (-64.88107, -3.10301)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Canaria, Fonte de Luz, Inga, Tupa Supe
- Passes (8 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10301&lng=-64.88125&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.10301&mlon=-64.88125#map=15/-3.10301/-64.88125) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10301&lng=-64.88125&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10283&lng=-64.88089&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.10283&mlon=-64.88089#map=15/-3.10283/-64.88089) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.10283&lng=-64.88089&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y6s86", "geo-6x3y8cw6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 15. Near Manixi: NISAR's route is wider

- Where: 1.1 km from Manixi (-64.76911, -3.23235)
- Zone: `unexplained`: no rule explains it
- Communities: Alencar, Assunção, Canaria, Cauaçu, Fonte de Luz, São Raimundo, Tupa Supe
- Passes (7 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23225&lng=-64.76911&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.23225&mlon=-64.76911#map=15/-3.23225/-64.76911) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23225&lng=-64.76911&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y6s86", "geo-6x3y7171", "geo-6x3y7st7", "geo-6x3yjjv3", "geo-6x3zj2q5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 16. Near Boara de Cima: NISAR's route is wider

- Where: 1.1 km from Boara de Cima (-64.64995, -3.3447)
- Zone: `unexplained`: no rule explains it
- Communities: Gloria, Santa Clara, Santa Cruz, Santa Maria, São Pedro
- Passes (7 cases): 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34133&lng=-64.65319&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34133&mlon=-64.65319#map=15/-3.34133/-64.65319) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34133&lng=-64.65319&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34943&lng=-64.64563&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34943&mlon=-64.64563#map=15/-3.34943/-64.64563) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34943&lng=-64.64563&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3vrcnx", "geo-6x6hbx1g", "geo-6x6j0d12", "geo-6x6j0jps", "geo-6x6j0pdu"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 17. Near Bom Jardim: NISAR's route is wider

- Where: 1.0 km from Bom Jardim (-64.58371, -3.23717)
- Zone: `unexplained`: no rule explains it
- Communities: Abacatal, Bom Jardim, Filadelfia, Porto Alegre, Santa Rosa do Repartimento, Urcui
- Passes (6 cases): 2026-08-31_t097D, 2026-10-11_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23567&lng=-64.58389&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.23567&mlon=-64.58389#map=15/-3.23567/-64.58389) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.23567&lng=-64.58389&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24017&lng=-64.58335&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24017&mlon=-64.58335#map=15/-3.24017/-64.58335) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24017&lng=-64.58335&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A"], "community_ids": ["geo-6x6jd5zw", "geo-6x6jdnww", "geo-6x6jt396", "geo-6x6jt7jd", "geo-6x6jthrq", "geo-6x6jtnw1"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 18. Near Juruama: NISAR's route is wider

- Where: 2.8 km from Juruama (-64.85731, -3.13235)
- Zone: `unexplained`: no rule explains it
- Communities: Assunção, Cauaçu, Juruama
- Passes (6 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13235&mlon=-64.85731#map=15/-3.13235/-64.85731) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13235&mlon=-64.85731#map=15/-3.13235/-64.85731) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13235&lng=-64.85731&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3y5t66", "geo-6x3y7171", "geo-6x3y7st7"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 19. Near Cauaçu: NISAR's route is wider

- Where: 3.7 km from Cauaçu (-64.90339, -3.07349)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Coadi, Nossa Senhora de Fátima, Punã
- Passes (6 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07367&lng=-64.90393&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.07367&mlon=-64.90393#map=15/-3.07367/-64.90393) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07367&lng=-64.90393&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07331&lng=-64.90285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.07331&mlon=-64.90285#map=15/-3.07331/-64.90285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.07331&lng=-64.90285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3wzb3b", "geo-6x3y8mm5", "geo-6x3y8mp6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 20. Near São Antonio do Ipapucu: NISAR links it, Sentinel-1 does not

- Where: 0.8 km from São Antonio do Ipapucu (-64.79647, -3.37459)
- Zone: `wind_roughness`: permanent water clearly brighter than the threshold: wind or rain roughens it
- Communities: Caru, São Jose do Tuiuca, São João do Mulato, São Sebastião do Ture, Tauary
- Passes (5 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37877&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.37877&mlon=-64.79845#map=15/-3.37877/-64.79845) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37877&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3g0p27", "geo-6x3g3c95", "geo-6x3g8ywc", "geo-6x3g8zx3", "geo-6x3ukqkp"], "verdict": "nisar | sentinel1 | undecidable", "cause": "wind_roughness", "reviewer": "", "date": "", "note": ""}
```

#### 21. Near Curubaru: NISAR's route is wider

- Where: 3.6 km from Curubaru (-64.48197, -3.40613)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Aldeia Indígena São José do Jenipaua, Bibiana, Caiambé, Meu Paraiso, São João Curia
- Passes (5 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48183&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40613&mlon=-64.48183#map=15/-3.40613/-64.48183) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48183&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48219&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.40613&mlon=-64.48219#map=15/-3.40613/-64.48219) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.40613&lng=-64.48219&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x65ykbe", "geo-6x65z5dk", "geo-6x65z71y", "geo-6x6hj7d4", "geo-6x6hjd0k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 22. Near Belo Horizonte: NISAR links it, Sentinel-1 does not

- Where: 0.5 km from Belo Horizonte (-64.74147, -2.95547)
- Zone: `unexplained`: no rule explains it
- Communities: Belo Horizonte, São Francisco do Mapitirini
- Passes (4 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95919&lng=-64.73824&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.95919&mlon=-64.73824#map=15/-2.95919/-64.73824) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95919&lng=-64.73824&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95919&lng=-64.73824&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.95919&mlon=-64.73824#map=15/-2.95919/-64.73824) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.95919&lng=-64.73824&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["geo-6x3znv71", "geo-6x3znwwk"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 23. Near Olaria: NISAR's route is wider

- Where: 1.9 km from Olaria (-64.78819, -3.20156)
- Zone: `unexplained`: no rule explains it
- Communities: Coadi, Inga, Nossa Senhora de Fátima, Punã
- Passes (4 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20147&lng=-64.78819&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20147&mlon=-64.78819#map=15/-3.20147/-64.78819) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20147&lng=-64.78819&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3wzb3b", "geo-6x3y8cw6", "geo-6x3y8mm5", "geo-6x3y8mp6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 24. Near São Francisco do Bauana: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 0.9 km from São Francisco do Bauana (-64.98561, -3.48335)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jauarituba, São Francisco do Bauana
- Passes (4 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48245&mlon=-64.98115#map=15/-3.48245/-64.98115) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48479&lng=-64.98565&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48479&mlon=-64.98565#map=15/-3.48479/-64.98565) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48479&lng=-64.98565&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["geo-6x3u0ex9", "geo-6x3u1pk2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 25. Near Deus e Pai: NISAR's route is wider

- Where: 5.5 km from Deus e Pai (-64.45681, -3.41657)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Bibiana, Caiambé, Meu Paraiso, São João Curia
- Passes (4 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41657&lng=-64.45681&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41657&mlon=-64.45681#map=15/-3.41657/-64.45681) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41657&lng=-64.45681&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x65ykbe", "geo-6x65z5dk", "geo-6x65z71y", "geo-6x6hjd0k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 26. Near Nova Esperança do Arauiri: NISAR's route is wider

- Where: 3.4 km from Nova Esperança do Arauiri (-64.54398, -3.38912)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Aldeia Indígena São José do Jenipaua, Curubaru, Novo Porto, São João Curia
- Passes (4 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54393&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38921&mlon=-64.54393#map=15/-3.38921/-64.54393) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54393&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54411&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38921&mlon=-64.54411#map=15/-3.38921/-64.54411) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38921&lng=-64.54411&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x6heczx", "geo-6x6hgtet", "geo-6x6hj7d4", "geo-6x6hjd0k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 27. Near Comunidade Indígena São João do Copea: NISAR's route is wider

- Where: 3.1 km from Comunidade Indígena São João do Copea (-64.56886, -3.18118)
- Zone: `unexplained`: no rule explains it
- Communities: Abacatal, Boca do Atapi, Cardoso, Santa Marta do Atapi
- Passes (4 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18185&lng=-64.55887&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.18185&mlon=-64.55887#map=15/-3.18185/-64.55887) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18185&lng=-64.55887&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18095&lng=-64.57219&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.18095&mlon=-64.57219#map=15/-3.18095/-64.57219) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.18095&lng=-64.57219&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x6jtnw1", "geo-6x6n599w", "geo-6x6n5d1g", "geo-6x6n5f77"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 28. Near Boca do Mamiraua: NISAR links it, Sentinel-1 does not

- Where: 2.1 km from Boca do Mamiraua (-64.77955, -3.12875)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Alencar, Boca do Mamiraua, São Jose
- Passes (3 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.78027&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12875&mlon=-64.78027#map=15/-3.12875/-64.78027) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.78027&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3yjjv3", "geo-6x3ym8dv", "geo-6x3ys66k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 29. Near Nossa Senhora Perpetuo Socorro: NISAR's route is wider

- Where: 4.0 km from Nossa Senhora Perpetuo Socorro (-64.72117, -3.32789)
- Zone: `unexplained`: no rule explains it
- Communities: Boa Vista, Itapiranema
- Passes (3 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32837&lng=-64.72285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32837&mlon=-64.72285#map=15/-3.32837/-64.72285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32837&lng=-64.72285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32765&lng=-64.72033&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32765&mlon=-64.72033#map=15/-3.32765/-64.72033) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32765&lng=-64.72033&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["geo-6x3uuzht", "geo-6x3vr8hd"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 30. Near São Rafael: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.7 km from São Rafael (-64.72627, -3.29207)
- Zone: `unexplained`: no rule explains it
- Communities: Itapiranema, Nogueira
- Passes (3 cases): 2025-11-04_t097D, 2026-08-24_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72663&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.29237&mlon=-64.72663#map=15/-3.29237/-64.72663) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72663&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72627&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.29237&mlon=-64.72627#map=15/-3.29237/-64.72627) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.29237&lng=-64.72627&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A"], "community_ids": ["geo-6x3uuzht", "geo-6x3vjz78"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 31. Near Nossa Senhora Perpetuo Socorro: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.3 km from Nossa Senhora Perpetuo Socorro (-64.69273, -3.32603)
- Zone: `unexplained`: no rule explains it
- Communities: Nossa Senhora Perpetuo Socorro, Vila Nova
- Passes (3 cases): 2025-11-04_t097D, 2026-08-31_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32315&lng=-64.69279&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32315&mlon=-64.69279#map=15/-3.32315/-64.69279) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32315&lng=-64.69279&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.68937&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32729&mlon=-64.68937#map=15/-3.32729/-64.68937) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32729&lng=-64.68937&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-31_t097D"], "community_ids": ["geo-6x6j04th", "geo-6x6j0h2k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 32. Near Aldeia Indígena São José do Jenipaua: NISAR's route is wider

- Where: 3.8 km from Aldeia Indígena São José do Jenipaua (-64.43809, -3.46535)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Bibiana, Mamuriá, Meu Paraiso
- Passes (3 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46535&lng=-64.43809&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.46535&mlon=-64.43809#map=15/-3.46535/-64.43809) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.46535&lng=-64.43809&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x65z5dk", "geo-6x65z71y", "geo-6x678m8c"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 33. Near Mutum: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 2.8 km from Mutum (-64.91167, -3.50021)
- Zone: `unexplained`: no rule explains it
- Communities: Mutum, São Jose do Tuiuca, Tauary
- Passes (3 cases): 2026-07-07_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49883&lng=-64.91239&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.49883&mlon=-64.91239#map=15/-3.49883/-64.91239) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49883&lng=-64.91239&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.50297&lng=-64.91023&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.50297&mlon=-64.91023#map=15/-3.50297/-64.91023) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.50297&lng=-64.91023&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3g0p27", "geo-6x3g3c95", "geo-6x3gfynz"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 34. Near Tauary: NISAR links it, Sentinel-1 does not

- Where: 2.7 km from Tauary (-64.96729, -3.61565)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: São Jose do Tuiuca, Tauary
- Passes (3 cases): 2026-08-24_t161A, 2026-10-23_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61403&lng=-64.96729&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.61403&mlon=-64.96729#map=15/-3.61403/-64.96729) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61403&lng=-64.96729&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62357&lng=-64.96567&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.62357&mlon=-64.96567#map=15/-3.62357/-64.96567) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62357&lng=-64.96567&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3g0p27", "geo-6x3g3c95"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 35. Near Acarazinho: NISAR links it, Sentinel-1 does not

- Where: at Acarazinho (-64.61439, -3.17895)
- Zone: `unexplained`: no rule explains it
- Communities: Acarazinho
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17895&lng=-64.61439&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17895&mlon=-64.61439#map=15/-3.17895/-64.61439) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17895&lng=-64.61439&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17895&lng=-64.61439&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17895&mlon=-64.61439#map=15/-3.17895/-64.61439) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17895&lng=-64.61439&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["geo-6x6jctm1"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 36. Near Comunidade Indígena São João do Copea: NISAR links it, Sentinel-1 does not

- Where: at Comunidade Indígena São João do Copea (-64.59605, -3.17679)
- Zone: `unexplained`: no rule explains it
- Communities: Comunidade Indígena São João do Copea
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17679&lng=-64.59605&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17679&mlon=-64.59605#map=15/-3.17679/-64.59605) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17679&lng=-64.59605&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17679&lng=-64.59605&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17679&mlon=-64.59605#map=15/-3.17679/-64.59605) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17679&lng=-64.59605&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["geo-6x6jfjdt"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 37. Near Santa Tereza: NISAR links it, Sentinel-1 does not

- Where: at Santa Tereza (-64.60095, -3.1509)
- Zone: `unexplained`: no rule explains it
- Communities: Santa Tereza
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15090&lng=-64.60095&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.15090&mlon=-64.60095#map=15/-3.15090/-64.60095) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15090&lng=-64.60095&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15090&lng=-64.60095&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.15090&mlon=-64.60095#map=15/-3.15090/-64.60095) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.15090&lng=-64.60095&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["geo-6x6n1frh"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 38. Near Sao Raimundo do Rio Cubua: NISAR links it, Sentinel-1 does not

- Where: at Sao Raimundo do Rio Cubua (-64.59255, -3.08254)
- Zone: `unexplained`: no rule explains it
- Communities: Sao Raimundo do Rio Cubua
- Passes (2 cases): 2025-11-04_t097D, 2026-07-07_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08254&lng=-64.59255&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.08254&mlon=-64.59255#map=15/-3.08254/-64.59255) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08254&lng=-64.59255&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08254&lng=-64.59255&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.08254&mlon=-64.59255#map=15/-3.08254/-64.59255) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.08254&lng=-64.59255&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-07-07_t161A"], "community_ids": ["geo-6x6n6nv4"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 39. Near Santa Elena: NISAR links it, Sentinel-1 does not

- Where: 4.7 km from Santa Elena (-64.70287, -3.21713)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: São Francisco, São Francisco do Capivara
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21713&lng=-64.70287&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.21713&mlon=-64.70287#map=15/-3.21713/-64.70287) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21713&lng=-64.70287&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j36vg", "geo-6x6j36y5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 40. Near Aldeia Indígena Nova Macedônia: NISAR's route is wider

- Where: 1.5 km from Aldeia Indígena Nova Macedônia (-64.73833, -3.12749)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Promessa, São Raimundo
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12749&lng=-64.73833&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12749&mlon=-64.73833#map=15/-3.12749/-64.73833) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12749&lng=-64.73833&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3yuzpu", "geo-6x3zj2q5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 41. Near Santa Tereza: NISAR's route is wider

- Where: 2.3 km from Santa Tereza (-64.61053, -3.13199)
- Zone: `unexplained`: no rule explains it
- Communities: Belo Horizonte, São Francisco do Mapitirini
- Passes (2 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13199&lng=-64.61053&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.13199&mlon=-64.61053#map=15/-3.13199/-64.61053) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.13199&lng=-64.61053&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x3znv71", "geo-6x3znwwk"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 42. Near Curubaru: NISAR's route is wider

- Where: 2.8 km from Curubaru (-64.50199, -3.39407)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Aldeia Indígena São José do Jenipaua, Curubaru
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39407&lng=-64.50199&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.39407&mlon=-64.50199#map=15/-3.39407/-64.50199) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39407&lng=-64.50199&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x6heczx", "geo-6x6hj7d4"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 43. Near Aldeia Vila Nova: NISAR's route is wider

- Where: 4.8 km from Aldeia Vila Nova (-64.44493, -3.44951)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jutica, Mamuriá
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44951&lng=-64.44493&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.44951&mlon=-64.44493#map=15/-3.44951/-64.44493) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.44951&lng=-64.44493&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x678d7e", "geo-6x678m8c"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 44. Near São Luis do Macari: NISAR's route is wider

- Where: 4.8 km from São Luis do Macari (-64.56085, -3.30686)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Novo Porto, São Luis do Macari
- Passes (2 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30677&lng=-64.56085&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30677&mlon=-64.56085#map=15/-3.30677/-64.56085) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30677&lng=-64.56085&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x6hgtet", "geo-6x6j41dd"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 45. Near Aldeia Vila Nova: NISAR's route is wider

- Where: 5.1 km from Aldeia Vila Nova (-64.44916, -3.43259)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Caiambé, Mamuriá
- Passes (2 cases): 2026-08-31_t097D, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44907&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43259&mlon=-64.44907#map=15/-3.43259/-64.44907) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44907&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44925&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.43259&mlon=-64.44925#map=15/-3.43259/-64.44925) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.43259&lng=-64.44925&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x65ykbe", "geo-6x678m8c"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 46. Near Santa Luzia do Curupira: NISAR links it, Sentinel-1 does not

- Where: 1.4 km from Santa Luzia do Curupira (-64.75876, -3.37022)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Santa Luzia do Curupira
- Passes (2 cases): 2025-11-04_t097D, 2026-10-23_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37265&lng=-64.75885&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.37265&mlon=-64.75885#map=15/-3.37265/-64.75885) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37265&lng=-64.75885&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36779&lng=-64.75867&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.36779&mlon=-64.75867#map=15/-3.36779/-64.75867) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36779&lng=-64.75867&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x3uy25x"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 47. Near Sapia: NISAR links it, Sentinel-1 does not

- Where: 1.6 km from Sapia (-65.00005, -3.72293)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Sapia
- Passes (2 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72311&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72311&mlon=-65.00005#map=15/-3.72311/-65.00005) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72311&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72275&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72275&mlon=-65.00005#map=15/-3.72275/-65.00005) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72275&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3fc049"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 48. Near Ponta da Castanha: NISAR links it, Sentinel-1 does not

- Where: 2.9 km from Ponta da Castanha (-64.96045, -3.55625)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo
- Passes (1 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.55625&mlon=-64.96045#map=15/-3.55625/-64.96045) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3f8hgn"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 49. Near Alvarães: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from Alvarães (-64.81285, -3.20813)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Castanheirinha
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20813&mlon=-64.81285#map=15/-3.20813/-64.81285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3vubp8"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 50. Near São Francisco do Piranhal: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from São Francisco do Piranhal (-64.67587, -3.27491)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Comunidade São Francisco do Aratamã
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27491&mlon=-64.67587#map=15/-3.27491/-64.67587) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j0xwt"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 51. Near Sao Joaquim do Içe: NISAR links it, Sentinel-1 does not

- Where: 2.2 km from Sao Joaquim do Içe (-64.68559, -3.25889)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Porto Natal
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25889&lng=-64.68559&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.25889&mlon=-64.68559#map=15/-3.25889/-64.68559) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25889&lng=-64.68559&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j2t93"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 52. Near Promessa: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from Promessa (-64.81051, -2.99249)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Promessa
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99249&lng=-64.81051&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.99249&mlon=-64.81051#map=15/-2.99249/-64.81051) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99249&lng=-64.81051&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3yuzpu"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 53. Near Ananas: NISAR's route is wider

- Where: 4.1 km from Ananas (-64.89295, -3.47165)
- Zone: `unexplained`: no rule explains it
- Communities: São João do Mulato
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47165&lng=-64.89295&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.47165&mlon=-64.89295#map=15/-3.47165/-64.89295) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47165&lng=-64.89295&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3g8zx3"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 54. Near Porto Alegre: NISAR's route is wider

- Where: 0.7 km from Porto Alegre (-64.45879, -3.24773)
- Zone: `unexplained`: no rule explains it
- Communities: Baca Lauriano
- Passes (1 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24773&lng=-64.45879&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.24773&mlon=-64.45879#map=15/-3.24773/-64.45879) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.24773&lng=-64.45879&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x6m89h3"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 55. Near São Conrado: NISAR's route is wider

- Where: 0.7 km from São Conrado (-64.63213, -3.38147)
- Zone: `unexplained`: no rule explains it
- Communities: Curubaru
- Passes (1 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38147&lng=-64.63213&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38147&mlon=-64.63213#map=15/-3.38147/-64.63213) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38147&lng=-64.63213&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x6heczx"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 56. Near Kokama: NISAR's route is wider

- Where: 0.8 km from Kokama (-64.61791, -3.39533)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Santo Isidoro
- Passes (1 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39533&lng=-64.61791&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.39533&mlon=-64.61791#map=15/-3.39533/-64.61791) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.39533&lng=-64.61791&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x6hdhq6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 57. Near Santa Marta do Atapi: NISAR's route is wider

- Where: 2.8 km from Santa Marta do Atapi (-64.54771, -3.17375)
- Zone: `unexplained`: no rule explains it
- Communities: Abacatal
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17375&lng=-64.54771&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17375&mlon=-64.54771#map=15/-3.17375/-64.54771) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17375&lng=-64.54771&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x6jtnw1"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 58. Near Sapia: NISAR links it, Sentinel-1 does not

- Where: 4.1 km from Sapia (-65.01877, -3.70961)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.70961&lng=-65.01877&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.70961&mlon=-65.01877#map=15/-3.70961/-65.01877) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.70961&lng=-65.01877&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x3f8hgn"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 59. Near Caiambé: NISAR's route is wider

- Where: 4.8 km from Caiambé (-64.40101, -3.49055)
- Zone: `smooth_ground`: seasonal ground (bank, mud, sand) clearly dark in L-band
- Communities: Jutica
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49055&lng=-64.40101&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.49055&mlon=-64.40101#map=15/-3.49055/-64.40101) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49055&lng=-64.40101&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x678d7e"], "verdict": "nisar | sentinel1 | undecidable", "cause": "smooth_ground", "reviewer": "", "date": "", "note": ""}
```

#### 60. Near Monte Morea: NISAR's route is wider

- Where: 1.0 km from Monte Morea (-64.93723, -3.47435)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Monte Morea
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47435&lng=-64.93723&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.47435&mlon=-64.93723#map=15/-3.47435/-64.93723) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.47435&lng=-64.93723&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x3u6059"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 61. Near Novo Porto: NISAR's route is wider

- Where: 4.0 km from Novo Porto (-64.53349, -3.31649)
- Zone: `unexplained`: no rule explains it
- Communities: Novo Porto
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31649&lng=-64.53349&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.31649&mlon=-64.53349#map=15/-3.31649/-64.53349) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31649&lng=-64.53349&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x6hgtet"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 62. Near Ponta da Castanha: NISAR's route is wider

- Where: 1.2 km from Ponta da Castanha (-64.95919, -3.53717)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Ponta da Castanha
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.53717&lng=-64.95919&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.53717&mlon=-64.95919#map=15/-3.53717/-64.95919) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.53717&lng=-64.95919&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x3gct5s"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 63. Near Santa Marta do Atapi: NISAR's route is wider

- Where: 1.8 km from Santa Marta do Atapi (-64.52611, -3.17015)
- Zone: `unexplained`: no rule explains it
- Communities: Urcui
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17015&lng=-64.52611&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.17015&mlon=-64.52611#map=15/-3.17015/-64.52611) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.17015&lng=-64.52611&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x6jthrq"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 64. Near Novo Amparo: Sentinel-1 links it, NISAR does not

- Where: 2.3 km from Novo Amparo (-64.80556, -2.90316)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Novo Amparo
- Passes (4 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80565#map=15/-2.90321/-64.80565) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90303&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90303&mlon=-64.80547#map=15/-2.90303/-64.80547) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90303&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80565#map=15/-2.90321/-64.80565) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80547#map=15/-2.90321/-64.80547) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3zmz35"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

Places already checked:

| Near | Kinds | Zone | Verdicts | Passes |
|---|---|---|---|---|
| Parauari | overconfident | narrow_channel | nisar | 2026-07-07_t161A |
| Santa Luzia do Catuiri | false_route | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São Sebatião do Catuiri | overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| Vila Sião | overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São João do Mulato | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Sebastião do Ture | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| Ponta da Castanha | overconfident | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Raimundo de Baixo | overconfident | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Raimundo de Cima | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |

## River gauge

ANA telemetry, station 12900001.

| Correlation | Spearman rho | Passes | Expected sign |
|---|---|---|---|
| water area vs level | 0.968 | 15 | + |
| lost routes vs level | -0.638 | 15 | - |

## Field and report checks

| Community | Expected | Kind | Found | Passes judged | Correct | Source |
|---|---|---|---|---|---|---|
| Caiambé | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): settlement on the Solimões main channel, used as the boat landing in the 2023 and 2024 droughts. Not an observation of 2026. |
| Alvarães | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): municipal seat reached through its port; no 2026 report of the town being cut off was found. Not an observation of 2026. |
