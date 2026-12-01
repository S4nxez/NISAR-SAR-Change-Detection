# Benchmark: sentinel1-channel-width-hold

Exam version 4 · area `tefe` · 2026-11-24T23:02:05Z · commit `237c681` (uncommitted changes to the method)

## Scorecard

| Metric | Value | Meaning |
|---|---|---|
| Synthetic correct | 0.800 | share of lane results that are right (higher is better) |
| Synthetic dangerous | 5 | lane results showing a route that does not exist or is too narrow |
| Water IoU vs reference | 0.930 | agreement of the water mask with the reference consensus |
| Narrow recall | 0.502 | share of reference channels under 60 m mapped as water |
| False water at shore | 0.094 | share of shoreline land mapped as water (lower is better) |
| Status agreement | 0.943 | community status equal to the one from the reference water |
| False routes | 10 | community shown with a route the reference water does not have (lower is better; not yet checked by a person) |
| False isolated | 9 | community shown isolated while the reference water links it |
| Gauge rho | -0.724 | rank correlation of lost routes with the river level (more negative is better) |
| Field checks | 1.000 | share of field and report checks the record gets right |
| Undecided | 39 | community-pass pairs the references cannot decide, left unscored |
| To review | 11 | disagreements a person has to check (see Manual review in the report) |
| Confirmed false routes | 0 | false routes a person confirmed in tools/benchmark/exam/reviews.json |
| NISAR-S1 agreement | 0.985 | share of the pixels both radars judged on which NISAR and Sentinel-1 agree (not scored) |
| NISAR-S1 places | 53 | places where the two radars give a community different statuses, to check by hand |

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
| 0.930 | 0.964 | 0.955 | 0.973 | 0.502 | 0.887 | 0.990 | 0.094 | 0.002 | 0.917 |

Community status against the status the worker's own route rule gives on the consensus water (452 decided community-pass pairs; inland places left out). Undecided: the status changes depending on whether the disputed pixels are water or land.

| Agreement | Mean kappa | False routes | Overconfident | False isolated | Undecided |
|---|---|---|---|---|---|
| 0.943 | 0.858 | 10 | 3 | 9 | 39 |

How often each source agrees with the consensus where it votes (a source that often disagrees is less trustworthy over this area):

| Source | Family | Passes | Votes (km²) | Agrees |
|---|---|---|---|---|
| sentinel2 | optical | 7 | 42884.540 | 0.997 |
| dswx_hls | optical | 7 | 36643.000 | 0.996 |

| Pass | Sentinel-2 | DSWx-HLS | Disputed km² | Both families | Level change cm | IoU | Agreement | False routes | Undecided | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-05 | 2025-11-06 | 5.361 | 0.000 | -7.000 | 0.927 | 1.000 | 0 | 5 | 0 |
| 2026-07-07_t161A | 2026-07-06 | 2026-07-06 | 45.798 | 0.000 | -2.000 | 0.956 | 0.935 | 2 | 9 | 2 |
| 2026-08-19_t097D | 2026-08-20 | 2026-08-20 | 19.625 | 0.000 | 17.500 | 0.948 | 0.861 | 1 | 1 | 11 |
| 2026-08-24_t161A | 2026-08-25 | 2026-08-25 | 25.978 | 0.000 | 14.500 | 0.948 | 0.961 | 3 | 13 | 4 |
| 2026-08-31_t097D | 2026-08-30 | 2026-08-30 | 29.106 | 0.000 | -23.000 | 0.933 | 0.955 | 3 | 10 | 7 |
| 2026-10-11_t161A | 2026-10-11 | 2026-10-09 | 5.699 | 0.000 | 0.000 | 0.902 | 0.949 | 1 | 1 | 2 |
| 2026-10-23_t161A | 2026-10-21 | 2026-10-25 | 5.925 | 0.000 | -14.000 | 0.833 | 1.000 | 0 | 0 | 0 |

## Disagreements and probable causes

Every pixel where the water mask and the consensus disagree gets the first cause whose rule it meets (commission: NISAR water on reference land; omission: reference water NISAR misses). The rules are evidence, not proof.

| Cause | Family | Commission km² | Omission km² | Meaning |
|---|---|---|---|---|
| cloud_edge | reference | 107.370 | 43.630 | near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong |
| shore_mixed_pixel | resolution | 41.070 | 32.560 | within one pixel of the shore: a 20 m pixel holds both water and land |
| threshold | processing | 39.030 | 3.690 | backscatter within the margin of the water threshold: a small change of threshold flips it |
| river_level_change | timing | 17.010 | 20.770 | seasonal ground, and the river level changed between the pass and the reference date |
| narrow_channel | resolution | 0.000 | 14.970 | reference channel narrower than 60 m |
| vegetation | radar_physics | 0.000 | 12.040 | plants on the water (NISAR vegetated class, DSWx-S1 inundated vegetation or a WorldCover wetland): L-band double bounce, not open water |
| smooth_ground | radar_physics | 5.620 | 0.000 | seasonal ground (bank, mud, sand) clearly dark in L-band |
| unexplained | unexplained | 3.820 | 1.590 | no rule explains it |
| swath_edge | processing | 5.130 | 0.130 | near the edge of the NISAR swath or a data gap |
| wind_roughness | radar_physics | 0.000 | 0.410 | permanent water clearly brighter than the threshold: wind or rain roughens it |

| Family | Commission km² | Omission km² | Meaning |
|---|---|---|---|
| reference | 107.370 | 43.630 | the reference itself may be wrong |
| timing | 17.010 | 20.770 | the river changed between the pass and the reference |
| processing | 44.160 | 3.820 | a step of our processing |
| resolution | 41.070 | 47.530 | the 20 m grid cannot resolve it |
| radar_physics | 5.620 | 12.450 | L-band radar sees the surface differently from optical sensors |
| unexplained | 3.820 | 1.590 | no rule explains it |

Cases: communities whose status differs from the decided reference. The culprit pixels are the fewest disputed pixels a route crosses between the hub and the community.

| Pass | Community | Kind | NISAR | Reference | Cause | Family | Culprit px | Lon, lat | Review | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-07-07_t161A | Jataua | false_route | at_risk | isolated | threshold | processing | 240 | -65.05099, -3.48803 | yes | – |
| 2026-07-07_t161A | Muquental | false_route | at_risk | isolated | cloud_edge | reference | 11 | -64.99051, -3.68675 | yes | – |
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
| 2026-08-24_t161A | Aldeia Indígena Nova Macedônia | underconfident | at_risk | connected | narrow_channel | resolution | 1 | -64.73329, -3.11921 | no | – |
| 2026-08-24_t161A | Castanheirinha | false_route | at_risk | isolated | cloud_edge | reference | 29 | -64.81285, -3.20795 | yes | – |
| 2026-08-24_t161A | Muquental | false_route | at_risk | isolated | threshold | processing | 8 | -64.98889, -3.68927 | yes | – |
| 2026-08-24_t161A | Preciosa | false_route | at_risk | isolated | cloud_edge | reference | 20 | -65.02183, -3.77423 | yes | – |
| 2026-08-31_t097D | Aldeia Indígena Nova Macedônia | underconfident | at_risk | connected | narrow_channel | resolution | 1 | -64.73329, -3.11939 | no | – |
| 2026-08-31_t097D | Alencar | overconfident | connected | at_risk | narrow_channel | resolution | 6 | -64.79845, -3.12803 | no | – |
| 2026-08-31_t097D | Canaman | overconfident | connected | at_risk | narrow_channel | resolution | 2 | -64.80745, -3.41693 | no | nisar |
| 2026-08-31_t097D | Caru | underconfident | at_risk | connected | narrow_channel | resolution | 2 | -64.98295, -3.56417 | no | – |
| 2026-08-31_t097D | Promessa | false_route | connected | isolated | cloud_edge | reference | 2 | -64.80997, -2.98889 | yes | – |
| 2026-08-31_t097D | Sapia | false_route | at_risk | isolated | cloud_edge | reference | 49 | -65.02669, -3.67217 | yes | – |
| 2026-08-31_t097D | Seu Ivan | false_route | at_risk | isolated | river_level_change | timing | 11 | -64.79395, -3.42341 | yes | – |
| 2026-10-11_t161A | Canaman | false_route | at_risk | isolated | cloud_edge | reference | 3 | -64.80745, -3.41585 | yes | – |
| 2026-10-11_t161A | São Jose do Madureira | overconfident | connected | at_risk | cloud_edge | reference | 25 | -64.79737, -3.41459 | yes | – |

| Kind | Cases | Confirmed | Rejected | Undecidable | Pending |
|---|---|---|---|---|---|
| false_route | 10 | 0 | 0 | 0 | 10 |
| false_isolated | 9 | 0 | 0 | 0 | 9 |
| underconfident | 4 | 0 | 0 | 0 | 4 |
| overconfident | 3 | 0 | 1 | 0 | 2 |

## Manual review

11 cases need a person (every false route, the dangerous error, and every case whose cause says the reference may be wrong, points at our processing or is unexplained). They come from 8 places, each named after the nearest community. How to check a place: docs/river-monitor-benchmark.md, "Manual review"; one verdict covers every community and pass of the place.

### 1. Near Nova Jerusalem: route the reference does not have; route wider than the reference's

- Where: 0.7 km from Nova Jerusalem (-64.80156, -3.4177); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Canaman, Seu Ivan, São Jose do Madureira
- Passes (4 cases): 2026-08-31_t097D, 2026-10-11_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42341&lng=-64.79395&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.42341&mlon=-64.79395#map=15/-3.42341/-64.79395) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42341&lng=-64.79395&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41459&lng=-64.79737&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41459&mlon=-64.79737#map=15/-3.41459/-64.79737) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41459&lng=-64.79737&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Reviewed: nisar
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A"], "community_ids": ["geo-6x3umx4c", "geo-6x3ut224", "geo-6x3ut9nd"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 2. Near Muquental: route the reference does not have

- Where: 1.2 km from Muquental (-64.9897, -3.68801); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Muquental
- Passes (2 cases): 2026-07-07_t161A, 2026-08-24_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68675&lng=-64.99051&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.68675&mlon=-64.99051#map=15/-3.68675/-64.99051) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68675&lng=-64.99051&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68927&lng=-64.98889&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.68927&mlon=-64.98889#map=15/-3.68927/-64.98889) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68927&lng=-64.98889&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A"], "community_ids": ["geo-6x3fcrg2"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 3. Near Tiririca: route the reference does not have

- Where: 0.6 km from Tiririca (-65.05099, -3.48803); the links open the map on that point.
- Probable cause: `threshold` (processing): backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jataua
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48803&lng=-65.05099&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48803&mlon=-65.05099#map=15/-3.48803/-65.05099) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48803&lng=-65.05099&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3sphep"], "verdict": "nisar | reference | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

### 4. Near Sapia: route the reference does not have

- Where: 1.8 km from Sapia (-64.99933, -3.72059); the links open the map on that point.
- Probable cause: `threshold` (processing): backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Sapia
- Passes (1 cases): 2026-08-19_t097D
  - 2026-08-19_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72059&lng=-64.99933&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-20T00%3A00%3A00.000Z&toTime=2026-08-20T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72059&mlon=-64.99933#map=15/-3.72059/-64.99933)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-19_t097D"], "community_ids": ["geo-6x3fc049"], "verdict": "nisar | reference | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

### 5. Near Alvarães: route the reference does not have

- Where: 1.0 km from Alvarães (-64.81285, -3.20795); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Castanheirinha
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20795&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20795&mlon=-64.81285#map=15/-3.20795/-64.81285) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20795&lng=-64.81285&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3vubp8"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 6. Near Preciosa: route the reference does not have

- Where: 2.2 km from Preciosa (-65.02183, -3.77423); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Preciosa
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.77423&lng=-65.02183&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.77423&mlon=-65.02183#map=15/-3.77423/-65.02183) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.77423&lng=-65.02183&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3f2jur"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 7. Near Promessa: route the reference does not have

- Where: 1.1 km from Promessa (-64.80997, -2.98889); the links open the map on that point.
- Probable cause: `cloud_edge` (reference): near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong
- Communities: Promessa
- Passes (1 cases): 2026-08-31_t097D
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98889&lng=-64.80997&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.98889&mlon=-64.80997#map=15/-2.98889/-64.80997) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.98889&lng=-64.80997&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/reviews.json`:

```json
{"passes": ["2026-08-31_t097D"], "community_ids": ["geo-6x3yuzpu"], "verdict": "nisar | reference | undecidable", "cause": "cloud_edge", "reviewer": "", "date": "", "note": ""}
```

### 8. Near São Jose do Tuiuca: route the reference does not have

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
| São João do Mulato | underconfident | narrow_channel |  | Caru | 2026-08-31_t097D |

## NISAR and Sentinel-1 (not scored)

Sentinel-1 is part of the method (ADR-007), so it is not a reference of the exam. Here the two radars check each other: where both see water or both see land the result is confirmed by two satellites; the places where they give a community different statuses are listed for a person to check. The verdicts (`tools/benchmark/exam/crosscheck_reviews.json`) count per zone type and tell which radar to trust where.

| Passes | Judged km² | Agreement | NISAR-only water km² | Sentinel-1-only water km² | Mud left out of routes km² | Status cases | Places |
|---|---|---|---|---|---|---|---|
| 6 | 43362.000 | 0.985 | 585.500 | 63.300 | 171.600 | 229 | 53 |

| Pass | Sentinel-1 dates | Agreement | Both water km² | NISAR only km² | Sentinel-1 only km² | Mud km² | Status cases |
|---|---|---|---|---|---|---|---|
| 2025-11-04_t097D | 2025-11-04 | 0.966 | 369.040 | 204.750 | 2.700 | 44.470 | 92 |
| 2026-07-07_t161A | 2026-07-09 | 0.986 | 578.510 | 69.060 | 10.950 | 0.000 | 61 |
| 2026-08-24_t161A | 2026-08-26 | 0.992 | 571.730 | 37.860 | 11.950 | 0.000 | 16 |
| 2026-08-31_t097D | 2026-09-02 | 0.993 | 621.250 | 33.040 | 10.510 | 0.000 | 11 |
| 2026-10-11_t161A | 2026-10-13, 2026-10-08 | 0.989 | 741.670 | 92.560 | 16.500 | 57.020 | 21 |
| 2026-10-23_t161A | 2026-10-25, 2026-10-20 | 0.983 | 678.480 | 148.180 | 10.650 | 70.080 | 28 |

Verdicts per zone type (the probable cause of each case):

| Zone | Cases | NISAR right | Sentinel-1 right | Undecidable | Pending |
|---|---|---|---|---|---|
| threshold | 83 | 0 | 0 | 0 | 83 |
| narrow_channel | 79 | 64 | 0 | 0 | 15 |
| shore_mixed_pixel | 38 | 18 | 0 | 0 | 20 |
| unexplained | 17 | 0 | 0 | 0 | 17 |
| wind_roughness | 12 | 12 | 0 | 0 | 0 |

Which radar the published status follows in those cases: neither 2, nisar 180, sentinel1 47.

### Places to check (44)

Open both links of a pass: the Sentinel-1 image (10 m, VV/VH) and the Sentinel-2 image of the nearest clear day. A verdict covers every community and pass of the place.

#### 1. Near Vila Nova: NISAR links it, Sentinel-1 does not

- Where: 2.3 km from Vila Nova (-64.69196, -3.34271)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Aldeia Indígena Kanata Aeitu, Alvarães, Assunção, Boara, Boara de Cima, Boarazinho, Caburinim de Cima, Canaria, Capucho, Cauaçu, Coadi, Comunidade São Francisco do Aratamã, Fazendinha, Fonte de Luz, Gloria, Inga, Juruama, Jurupari, Laranjal, Manixi, Marajá, Missão, Nossa Senhora de Fátima, Olaria, Parauari, Perseverança, Porto Natal, Porto Nazaré, Porto Vale, Promessa, Punã, Santa Clara, Santa Cruz, Santa Elena, Santa Maria, Santa Terezinha_, Sao Joaquim do Içe, São Francisco, São Francisco do Capivara, São Francisco do Piranhal, São Jorge, São Pedro, São Rafael, São Raimundo, Tapieira, Tupa Supe, Vila Basto, Vila Valente
- Passes (49 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34277&lng=-64.69189&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34277&mlon=-64.69189#map=15/-3.34277/-64.69189) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34277&lng=-64.69189&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3vqvmj", "geo-6x3vqwbn", "geo-6x3vqwt7", "geo-6x3vr718", "geo-6x3vrcnx", "geo-6x3vrgbq", "geo-6x3vrh6u", "geo-6x3vtfw8", "geo-6x3vtp52", "geo-6x3vtrh0", "geo-6x3vtsgz", "geo-6x3vuv3m", "geo-6x3vuxfr", "geo-6x3vw75k", "geo-6x3vw9pj", "geo-6x3vwcn8", "geo-6x3wzb3b", "geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y5t66", "geo-6x3y6s86", "geo-6x3y7171", "geo-6x3y7st7", "geo-6x3y8cw6", "geo-6x3y8mm5", "geo-6x3y8mp6", "geo-6x3yjcgh", "geo-6x3yqyuk", "geo-6x3yuzpu", "geo-6x3ywh8p", "geo-6x3zj2q5", "geo-6x6hbdbt", "geo-6x6hbdjc", "geo-6x6hbeby", "geo-6x6hbk4c", "geo-6x6hbrhw", "geo-6x6hbx1g", "geo-6x6hc5yk", "geo-6x6hchu2", "geo-6x6hcjch", "geo-6x6hcjd7", "geo-6x6j0d12", "geo-6x6j0jps", "geo-6x6j0pdu", "geo-6x6j0xwt", "geo-6x6j24jz", "geo-6x6j2t93", "geo-6x6j36vg", "geo-6x6j36y5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 2. Near São Jorge: NISAR's route is wider

- Where: 0.7 km from São Jorge (-64.66802, -3.35025)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Aldeia Indígena Nova Macedônia, Alencar, Alvarães, Boca do Mamiraua, Caburinim de Cima, Capucho, Fazendinha, Gloria, Jurupari, Laranjal, Manixi, Marajá, Missão, Olaria, Parauari, Perseverança, Porto Nazaré, Promessa, Santa Clara, Santa Elena, Santa Maria, Santa Terezinha_, São Jorge, São Rafael, São Raimundo, Tapieira
- Passes (26 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34979&lng=-64.66813&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.34979&mlon=-64.66813#map=15/-3.34979/-64.66813) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.34979&lng=-64.66813&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3vqvmj", "geo-6x3vqwbn", "geo-6x3vqwt7", "geo-6x3vr718", "geo-6x3vrcnx", "geo-6x3vrh6u", "geo-6x3vtfw8", "geo-6x3vtp52", "geo-6x3vtrh0", "geo-6x3vtsgz", "geo-6x3vuv3m", "geo-6x3vuxfr", "geo-6x3vw75k", "geo-6x3vw9pj", "geo-6x3vwcn8", "geo-6x3yjcgh", "geo-6x3yjjv3", "geo-6x3ym8dv", "geo-6x3yppk3", "geo-6x3yqyuk", "geo-6x3yuzpu", "geo-6x3ywh8p", "geo-6x3zj2q5", "geo-6x6hbdjc", "geo-6x6j0d12", "geo-6x6j0jps"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 3. Near Caiambé: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from Caiambé (-64.41791, -3.52595)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Acapu, Barreirinha, Cairara, Feliciana, Igarape Açu, Macedo, Miriti, Moura, Sacai
- Passes (23 cases): 2026-08-31_t097D, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52565&lng=-64.41775&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.52565&mlon=-64.41775#map=15/-3.52565/-64.41775) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52565&lng=-64.41775&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52565&lng=-64.41775&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.52565&mlon=-64.41775#map=15/-3.52565/-64.41775) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52565&lng=-64.41775&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52619&lng=-64.41811&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.52619&mlon=-64.41811#map=15/-3.52619/-64.41811) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.52619&lng=-64.41811&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-31_t097D", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x655p8b", "geo-6x655xuz", "geo-6x65731w", "geo-6x6576rm", "geo-6x65kkj0", "geo-6x65krs3", "geo-6x65sf0f", "geo-6x65t0jv", "geo-6x65vvch"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 4. Near Nogueira: NISAR links it, Sentinel-1 does not

- Where: 4.5 km from Nogueira (-64.78316, -3.34027)
- Zone: `wind_roughness`: permanent water clearly brighter than the threshold: wind or rain roughens it
- Communities: Bacuri, Canaman, Caru, Divino Estirito Santo, Fe Em Deus, Nova Jerusalem, Ponta da Castanha, São Antonio do Ipapucu, São Benedito, São Jose do Madureira, São Jose do Tuiuca, São João do Mulato, São Sebastião do Ture, Tauary, Vista Alegre
- Passes (15 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.33719&lng=-64.78225&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.33719&mlon=-64.78225#map=15/-3.33719/-64.78225) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.33719&lng=-64.78225&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3g0p27", "geo-6x3g3c95", "geo-6x3g8ywc", "geo-6x3g8zx3", "geo-6x3gct5s", "geo-6x3ukqkp", "geo-6x3ukxpz", "geo-6x3usb5w", "geo-6x3ut224", "geo-6x3ut32y", "geo-6x3ut4sg", "geo-6x3ut7h9", "geo-6x3ut9nd", "geo-6x3utxgb", "geo-6x3uv86s"], "verdict": "nisar | sentinel1 | undecidable", "cause": "wind_roughness", "reviewer": "", "date": "", "note": ""}
```

#### 5. Near Parauari: NISAR's route is wider

- Where: 0.5 km from Parauari (-64.83391, -3.16493)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Assunção, Canaria, Cauaçu, Coadi, Fonte de Luz, Inga, Juruama, Nossa Senhora de Fátima, Punã, Tupa Supe
- Passes (10 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.16493&lng=-64.83391&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.16493&mlon=-64.83391#map=15/-3.16493/-64.83391) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.16493&lng=-64.83391&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3wzb3b", "geo-6x3y3r7c", "geo-6x3y3w50", "geo-6x3y5t66", "geo-6x3y6s86", "geo-6x3y7171", "geo-6x3y7st7", "geo-6x3y8cw6", "geo-6x3y8mm5", "geo-6x3y8mp6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 6. Near Vila Sião: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.2 km from Vila Sião (-64.98281, -3.48529)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jauarituba, São Francisco do Bauana, Vila Sião
- Passes (9 cases): 2025-11-04_t097D, 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48245&mlon=-64.98115#map=15/-3.48245/-64.98115) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48245&lng=-64.98115&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48443&lng=-64.98601&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48443&mlon=-64.98601#map=15/-3.48443/-64.98601) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48443&lng=-64.98601&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49469&lng=-64.97773&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.49469&mlon=-64.97773#map=15/-3.49469/-64.97773) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.49469&lng=-64.97773&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48515&lng=-64.97161&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48515&mlon=-64.97161#map=15/-3.48515/-64.97161) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48515&lng=-64.97161&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3u0ex9", "geo-6x3u15v8", "geo-6x3u1pk2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 7. Near Itapiranema: NISAR's route is wider

- Where: 1.3 km from Itapiranema (-64.82005, -3.35573)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Arraia, Divino Espito do Catuiri, Monte Morea, Santa Luzia do Catuiri, São Raimundo de Baixo, São Raimundo de Cima, São Sebatião do Catuiri
- Passes (7 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35573&lng=-64.82005&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.35573&mlon=-64.82005#map=15/-3.35573/-64.82005) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.35573&lng=-64.82005&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3u4p6p", "geo-6x3u6059", "geo-6x3u63gp", "geo-6x3u6zq5", "geo-6x3ue1bd", "geo-6x3ue4f6", "geo-6x3uehu3"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 8. Near Sapia: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 2.7 km from Sapia (-65.0083, -3.71714)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo, Preciosa, Sapia
- Passes (7 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72599&lng=-64.99933&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72599&mlon=-64.99933#map=15/-3.72599/-64.99933) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72599&lng=-64.99933&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.71627&lng=-65.01445&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.71627&mlon=-65.01445#map=15/-3.71627/-65.01445) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.71627&lng=-65.01445&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72293&lng=-65.00023&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72293&mlon=-65.00023#map=15/-3.72293/-65.00023) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72293&lng=-65.00023&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72293&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.72293&mlon=-65.00005#map=15/-3.72293/-65.00005) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.72293&lng=-65.00005&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3f2jur", "geo-6x3f8hgn", "geo-6x3fc049"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 9. Near Santa Maria: NISAR links it, Sentinel-1 does not

- Where: 0.7 km from Santa Maria (-64.67425, -3.31775)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Aldeia Indígena Kanata Aeitu, Boara, Boara de Cima, Boarazinho
- Passes (4 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31775&lng=-64.67425&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.31775&mlon=-64.67425#map=15/-3.31775/-64.67425) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.31775&lng=-64.67425&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6hc5yk", "geo-6x6hchu2", "geo-6x6hcjch", "geo-6x6hcjd7"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 10. Near Belo Horizonte: NISAR links it, Sentinel-1 does not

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

#### 11. Near Ponta da Castanha: NISAR links it, Sentinel-1 does not

- Where: 2.9 km from Ponta da Castanha (-64.96045, -3.55625)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Campo Novo, Muquental, Sapia
- Passes (3 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.55625&mlon=-64.96045#map=15/-3.55625/-64.96045) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.55625&lng=-64.96045&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3f8hgn", "geo-6x3fc049", "geo-6x3fcrg2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 12. Near Boca do Mamiraua: NISAR links it, Sentinel-1 does not

- Where: 2.1 km from Boca do Mamiraua (-64.77919, -3.12875)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Alencar, Boca do Mamiraua, São Jose
- Passes (3 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.77919&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12875&mlon=-64.77919#map=15/-3.12875/-64.77919) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12875&lng=-64.77919&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3yjjv3", "geo-6x3ym8dv", "geo-6x3ys66k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 13. Near Tauary: NISAR links it, Sentinel-1 does not

- Where: 3.8 km from Tauary (-64.97683, -3.60827)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Sapia, São Jose do Tuiuca, Tauary
- Passes (3 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.60827&lng=-64.97683&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.60827&mlon=-64.97683#map=15/-3.60827/-64.97683) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.60827&lng=-64.97683&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3fc049", "geo-6x3g0p27", "geo-6x3g3c95"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 14. Near São Jose do Madureira: NISAR links it, Sentinel-1 does not

- Where: 0.6 km from São Jose do Madureira (-64.79371, -3.42317)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Nova Esperança, Seu Ivan
- Passes (3 cases): 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42341&lng=-64.79377&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.42341&mlon=-64.79377#map=15/-3.42341/-64.79377) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42341&lng=-64.79377&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42233&lng=-64.79359&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.42233&mlon=-64.79359#map=15/-3.42233/-64.79359) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.42233&lng=-64.79359&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3umx4c", "geo-6x3umxne"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 15. Near Jauarituba: NISAR links it, Sentinel-1 does not

- Where: 1.3 km from Jauarituba (-65.01109, -3.48545)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Felicidade
- Passes (3 cases): 2025-11-04_t097D, 2026-08-24_t161A, 2026-10-11_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48515&lng=-65.01085&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48515&mlon=-65.01085#map=15/-3.48515/-65.01085) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48515&lng=-65.01085&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48569&lng=-65.01139&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48569&mlon=-65.01139#map=15/-3.48569/-65.01139) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48569&lng=-65.01139&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48551&lng=-65.01103&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48551&mlon=-65.01103#map=15/-3.48551/-65.01103) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48551&lng=-65.01103&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-08-24_t161A", "2026-10-11_t161A"], "community_ids": ["geo-6x3u0799"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 16. Near Itapiranema: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 4.6 km from Itapiranema (-64.85173, -3.37547)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Monte Morea, São Raimundo de Cima, Vila Sião
- Passes (3 cases): 2025-11-04_t097D, 2026-10-23_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38255&lng=-64.85389&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.38255&mlon=-64.85389#map=15/-3.38255/-64.85389) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.38255&lng=-64.85389&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37193&lng=-64.85065&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.37193&mlon=-64.85065#map=15/-3.37193/-64.85065) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37193&lng=-64.85065&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x3u15v8", "geo-6x3u4p6p", "geo-6x3u6059"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 17. Near Abacatal: NISAR's route is wider

- Where: 0.8 km from Abacatal (-64.46353, -3.22205)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Filadelfia, Porto Alegre, Urcui
- Passes (3 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21965&lng=-64.46473&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.21965&mlon=-64.46473#map=15/-3.21965/-64.46473) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21965&lng=-64.46473&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x6jt396", "geo-6x6jt7jd", "geo-6x6jthrq"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 18. Near Nossa Senhora Perpetuo Socorro: NISAR links it, Sentinel-1 does not; NISAR's route is wider

- Where: 1.3 km from Nossa Senhora Perpetuo Socorro (-64.69441, -3.3254)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Nossa Senhora Perpetuo Socorro, Vila Nova
- Passes (2 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32315&lng=-64.69279&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.32315&mlon=-64.69279#map=15/-3.32315/-64.69279) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.32315&lng=-64.69279&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x6j04th", "geo-6x6j0h2k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 19. Near Acarazinho: NISAR links it, Sentinel-1 does not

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

#### 20. Near Comunidade Indígena São João do Copea: NISAR links it, Sentinel-1 does not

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

#### 21. Near Santa Tereza: NISAR links it, Sentinel-1 does not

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

#### 22. Near Sao Raimundo do Rio Cubua: NISAR links it, Sentinel-1 does not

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

#### 23. Near Santa Elena: NISAR links it, Sentinel-1 does not

- Where: 4.7 km from Santa Elena (-64.70071, -3.21893)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: São Francisco, São Francisco do Capivara
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21893&lng=-64.70071&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.21893&mlon=-64.70071#map=15/-3.21893/-64.70071) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.21893&lng=-64.70071&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j36vg", "geo-6x6j36y5"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 24. Near Sao Joaquim do Içe: NISAR's route is wider

- Where: 1.2 km from Sao Joaquim do Içe (-64.70737, -3.27023)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Sao Joaquim do Içe, São Francisco do Piranhal
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27023&lng=-64.70737&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27023&mlon=-64.70737#map=15/-3.27023/-64.70737) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27023&lng=-64.70737&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3vrgbq", "geo-6x6j24jz"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 25. Near Felicidade: NISAR links it, Sentinel-1 does not

- Where: 1.8 km from Felicidade (-65.0383, -3.48524)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: São João do Miriti, Tiririca
- Passes (2 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48569&lng=-65.04001&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48569&mlon=-65.04001#map=15/-3.48569/-65.04001) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48569&lng=-65.04001&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3spsk8", "geo-6x3spwu6"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 26. Near Alvarães: NISAR links it, Sentinel-1 does not

- Where: 0.9 km from Alvarães (-64.81204, -3.20894)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Castanheirinha
- Passes (2 cases): 2026-07-07_t161A, 2026-08-24_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81321&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20813&mlon=-64.81321#map=15/-3.20813/-64.81321) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20813&lng=-64.81321&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20975&lng=-64.81087&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.20975&mlon=-64.81087#map=15/-3.20975/-64.81087) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.20975&lng=-64.81087&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A"], "community_ids": ["geo-6x3vubp8"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 27. Near Boca do Mamiraua: NISAR's route is wider

- Where: 1.4 km from Boca do Mamiraua (-64.79836, -3.12794)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Alencar
- Passes (2 cases): 2026-08-24_t161A, 2026-08-31_t097D
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12785&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12785&mlon=-64.79845#map=15/-3.12785/-64.79845) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12785&lng=-64.79845&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-08-31_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12803&lng=-64.79827&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-30T00%3A00%3A00.000Z&toTime=2026-08-30T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.12803&mlon=-64.79827#map=15/-3.12803/-64.79827) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.12803&lng=-64.79827&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-09-02T00%3A00%3A00.000Z&toTime=2026-09-02T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A", "2026-08-31_t097D"], "community_ids": ["geo-6x3yjjv3"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 28. Near Muquental: NISAR links it, Sentinel-1 does not

- Where: 1.3 km from Muquental (-64.98979, -3.68783)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Muquental
- Passes (2 cases): 2026-07-07_t161A, 2026-10-11_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68657&lng=-64.99033&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.68657&mlon=-64.99033#map=15/-3.68657/-64.99033) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68657&lng=-64.99033&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68909&lng=-64.98925&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.68909&mlon=-64.98925#map=15/-3.68909/-64.98925) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.68909&lng=-64.98925&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-10-11_t161A"], "community_ids": ["geo-6x3fcrg2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 29. Near Preciosa: NISAR links it, Sentinel-1 does not

- Where: 1.5 km from Preciosa (-65.02039, -3.78467)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Preciosa
- Passes (2 cases): 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.78467&lng=-65.02039&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.78467&mlon=-65.02039#map=15/-3.78467/-65.02039) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.78467&lng=-65.02039&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.78467&lng=-65.02039&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.78467&mlon=-65.02039#map=15/-3.78467/-65.02039) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.78467&lng=-65.02039&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3f2jur"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 30. Near Santa Luzia do Curupira: NISAR links it, Sentinel-1 does not

- Where: 1.4 km from Santa Luzia do Curupira (-64.75876, -3.37013)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Santa Luzia do Curupira
- Passes (2 cases): 2025-11-04_t097D, 2026-10-23_t161A
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37265&lng=-64.75903&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.37265&mlon=-64.75903#map=15/-3.37265/-64.75903) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.37265&lng=-64.75903&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36761&lng=-64.75849&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.36761&mlon=-64.75849#map=15/-3.36761/-64.75849) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.36761&lng=-64.75849&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D", "2026-10-23_t161A"], "community_ids": ["geo-6x3uy25x"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 31. Near São Benedito: NISAR links it, Sentinel-1 does not

- Where: 0.2 km from São Benedito (-64.80421, -3.41135)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Canaman, São Jose do Madureira
- Passes (2 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41171&lng=-64.80205&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.41171&mlon=-64.80205#map=15/-3.41171/-64.80205) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.41171&lng=-64.80205&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x3ut224", "geo-6x3ut9nd"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 32. Near Itapiranema: NISAR's route is wider

- Where: 3.2 km from Itapiranema (-64.79899, -3.33017)
- Zone: `unexplained`: no rule explains it
- Communities: Itapiranema
- Passes (1 cases): 2025-11-04_t097D
  - 2025-11-04_t097D: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.33017&lng=-64.79899&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2025-11-05T00%3A00%3A00.000Z&toTime=2025-11-05T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.33017&mlon=-64.79899#map=15/-3.33017/-64.79899) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.33017&lng=-64.79899&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2025-11-04T00%3A00%3A00.000Z&toTime=2025-11-04T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2025-11-04_t097D"], "community_ids": ["geo-6x3uuzht"], "verdict": "nisar | sentinel1 | undecidable", "cause": "unexplained", "reviewer": "", "date": "", "note": ""}
```

#### 33. Near São Francisco do Piranhal: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from São Francisco do Piranhal (-64.67587, -3.27491)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Comunidade São Francisco do Aratamã
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.27491&mlon=-64.67587#map=15/-3.27491/-64.67587) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.27491&lng=-64.67587&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j0xwt"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 34. Near Tiririca: NISAR links it, Sentinel-1 does not

- Where: 0.4 km from Tiririca (-65.05531, -3.48839)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Jataua
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48839&lng=-65.05531&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.48839&mlon=-65.05531#map=15/-3.48839/-65.05531) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.48839&lng=-65.05531&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3sphep"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 35. Near Sao Joaquim do Içe: NISAR links it, Sentinel-1 does not

- Where: 2.3 km from Sao Joaquim do Içe (-64.68631, -3.25727)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Porto Natal
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25727&lng=-64.68631&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.25727&mlon=-64.68631#map=15/-3.25727/-64.68631) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.25727&lng=-64.68631&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j2t93"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 36. Near Santa Cruz: NISAR's route is wider

- Where: 1.2 km from Santa Cruz (-64.69207, -3.30497)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Santa Cruz
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30497&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.30497&mlon=-64.69207#map=15/-3.30497/-64.69207) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.30497&lng=-64.69207&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x6j0pdu"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 37. Near Tauary: NISAR's route is wider

- Where: 1.8 km from Tauary (-64.96459, -3.62339)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Tauary
- Passes (1 cases): 2026-07-07_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62339&lng=-64.96459&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.62339&mlon=-64.96459#map=15/-3.62339/-64.96459) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.62339&lng=-64.96459&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A"], "community_ids": ["geo-6x3g3c95"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 38. Near Tauary: NISAR links it, Sentinel-1 does not

- Where: 3.2 km from Tauary (-64.98853, -3.64697)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Muquental
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.64697&lng=-64.98853&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.64697&mlon=-64.98853#map=15/-3.64697/-64.98853) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.64697&lng=-64.98853&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3fcrg2"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 39. Near Promessa: NISAR links it, Sentinel-1 does not

- Where: 1.1 km from Promessa (-64.81015, -2.99105)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Promessa
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99105&lng=-64.81015&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.99105&mlon=-64.81015#map=15/-2.99105/-64.81015) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.99105&lng=-64.81015&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3yuzpu"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 40. Near São Jose: NISAR's route is wider

- Where: 2.3 km from São Jose (-64.82887, -3.06521)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: São Jose
- Passes (1 cases): 2026-08-24_t161A
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.06521&lng=-64.82887&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.06521&mlon=-64.82887#map=15/-3.06521/-64.82887) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.06521&lng=-64.82887&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-08-24_t161A"], "community_ids": ["geo-6x3ys66k"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

#### 41. Near Filadelfia: NISAR's route is wider

- Where: 8.5 km from Filadelfia (-64.38697, -3.28067)
- Zone: `narrow_channel`: reference channel narrower than 60 m
- Communities: Baca Lauriano
- Passes (1 cases): 2026-10-11_t161A
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28067&lng=-64.38697&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.28067&mlon=-64.38697#map=15/-3.28067/-64.38697) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.28067&lng=-64.38697&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-11_t161A"], "community_ids": ["geo-6x6m89h3"], "verdict": "nisar | sentinel1 | undecidable", "cause": "narrow_channel", "reviewer": "", "date": "", "note": ""}
```

#### 42. Near Igarape Açu: NISAR links it, Sentinel-1 does not

- Where: 1.0 km from Igarape Açu (-64.49803, -3.61727)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Cairara
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61727&lng=-64.49803&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.61727&mlon=-64.49803#map=15/-3.61727/-64.49803) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.61727&lng=-64.49803&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x65731w"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 43. Near Moura: NISAR links it, Sentinel-1 does not

- Where: 1.2 km from Moura (-64.45465, -3.59351)
- Zone: `threshold`: backscatter within the margin of the water threshold: a small change of threshold flips it
- Communities: Sacai
- Passes (1 cases): 2026-10-23_t161A
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.59351&lng=-64.45465&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-3.59351&mlon=-64.45465#map=15/-3.59351/-64.45465) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-3.59351&lng=-64.45465&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-10-23_t161A"], "community_ids": ["geo-6x6576rm"], "verdict": "nisar | sentinel1 | undecidable", "cause": "threshold", "reviewer": "", "date": "", "note": ""}
```

#### 44. Near Novo Amparo: Sentinel-1 links it, NISAR does not

- Where: 2.3 km from Novo Amparo (-64.80547, -2.90316)
- Zone: `shore_mixed_pixel`: within one pixel of the shore: a 20 m pixel holds both water and land
- Communities: Novo Amparo
- Passes (4 cases): 2026-07-07_t161A, 2026-08-24_t161A, 2026-10-11_t161A, 2026-10-23_t161A
  - 2026-07-07_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90303&lng=-64.80529&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-07-06T00%3A00%3A00.000Z&toTime=2026-07-06T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90303&mlon=-64.80529#map=15/-2.90303/-64.80529) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90303&lng=-64.80529&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-07-09T00%3A00%3A00.000Z&toTime=2026-07-09T23%3A59%3A59.999Z)
  - 2026-08-24_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-08-25T00%3A00%3A00.000Z&toTime=2026-08-25T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80565#map=15/-2.90321/-64.80565) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80565&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-08-26T00%3A00%3A00.000Z&toTime=2026-08-26T23%3A59%3A59.999Z)
  - 2026-10-11_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-11T00%3A00%3A00.000Z&toTime=2026-10-11T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80547#map=15/-2.90321/-64.80547) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-13T00%3A00%3A00.000Z&toTime=2026-10-13T23%3A59%3A59.999Z)
  - 2026-10-23_t161A: [Sentinel-2](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S2_L2A_CDAS&fromTime=2026-10-21T00%3A00%3A00.000Z&toTime=2026-10-21T23%3A59%3A59.999Z&layerId=1_TRUE_COLOR) · [map](https://www.openstreetmap.org/?mlat=-2.90321&mlon=-64.80547#map=15/-2.90321/-64.80547) · [Sentinel-1](https://browser.dataspace.copernicus.eu/?zoom=15&lat=-2.90321&lng=-64.80547&themeId=DEFAULT-THEME&datasetId=S1_CDAS_IW_VVVH&fromTime=2026-10-25T00%3A00%3A00.000Z&toTime=2026-10-25T23%3A59%3A59.999Z)
- Verdict to add to `tools/benchmark/exam/crosscheck_reviews.json`:

```json
{"passes": ["2026-07-07_t161A", "2026-08-24_t161A", "2026-10-11_t161A", "2026-10-23_t161A"], "community_ids": ["geo-6x3zmz35"], "verdict": "nisar | sentinel1 | undecidable", "cause": "shore_mixed_pixel", "reviewer": "", "date": "", "note": ""}
```

Places already checked:

| Near | Kinds | Zone | Verdicts | Passes |
|---|---|---|---|---|
| São João do Mulato | false_route, overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A, 2026-10-23_t161A |
| São Sebastião do Ture | false_route | shore_mixed_pixel | nisar | 2025-11-04_t097D |
| Santa Luzia do Catuiri | false_route | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São Sebatião do Catuiri | overconfident | shore_mixed_pixel | nisar | 2026-10-11_t161A |
| São Sebastião do Ture | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| Vista Alegre | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| Mutum | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| Ponta da Castanha | overconfident | shore_mixed_pixel | nisar | 2026-10-23_t161A |
| São Raimundo de Cima | false_route | shore_mixed_pixel | nisar | 2026-10-23_t161A |

## River gauge

ANA telemetry, station 12900001.

| Correlation | Spearman rho | Passes | Expected sign |
|---|---|---|---|
| water area vs level | 0.843 | 15 | + |
| lost routes vs level | -0.724 | 15 | - |

## Field and report checks

| Community | Expected | Kind | Found | Passes judged | Correct | Source |
|---|---|---|---|---|---|---|
| Caiambé | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): settlement on the Solimões main channel, used as the boat landing in the 2023 and 2024 droughts. Not an observation of 2026. |
| Alvarães | linked | sanity | True | 14 | 14 | Team plausibility check (docs/river-monitor.md): municipal seat reached through its port; no 2026 report of the town being cut off was found. Not an observation of 2026. |
