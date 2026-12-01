# Benchmark history

One row per run of `river-benchmark run` (see docs/river-monitor-benchmark.md). Compare rows of the same exam version only. `*` after a commit: the run had uncommitted changes to the method.

| Result | Date | Exam | Commit | Synthetic correct | Synthetic dangerous | Water IoU vs reference | Narrow recall | False water at shore | Status agreement | False routes | False isolated | Gauge rho | Field checks | Undecided | To review | Confirmed false routes | NISAR-S1 agreement | NISAR-S1 places |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [develop-baseline](20261122T194647Z_develop-baseline.md) | 2026-11-22 | 4 | `c15b69a` | 0.800 | 5 | 0.929 | 0.388 | 0.074 | 0.957 | 1 | 14 | -0.731 | 1.000 | 47 | 2 | 0 | 0.985 | 72 |
| [sentinel1-resample-gaps](20261122T210449Z_sentinel1-resample-gaps.md) | 2026-11-22 | 4 | `73e4682` | 0.800 | 5 | 0.929 | 0.388 | 0.074 | 0.957 | 1 | 14 | -0.731 | 1.000 | 47 | 2 | 0 | 0.985 | 42 |
| [community-location-audit](20261123T000556Z_community-location-audit.md) | 2026-11-23 | 4 | `1895e0d` | 0.800 | 5 | 0.929 | 0.388 | 0.074 | 0.956 | 4 | 10 | -0.638 | 1.000 | 38 | 4 | 0 | 0.985 | 73 |
| [community-location-audit-s1fix](20261123T170545Z_community-location-audit-s1fix.md) | 2026-11-23 | 4 | `a87ff66` | 0.800 | 5 | 0.929 | 0.388 | 0.074 | 0.956 | 4 | 10 | -0.638 | 1.000 | 38 | 4 | 0 | 0.985 | 45 |
| [sentinel1-10m-water](20261123T201633Z_sentinel1-10m-water.md) | 2026-11-23 | 4 | `b415669`* | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 11 | 0 | 0.985 | 53 |
| [sentinel1-10m-water-hold](20261124T230205Z_sentinel1-10m-water-hold.md) | 2026-11-24 | 4 | `dde887a`* | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 11 | 0 | 0.985 | 53 |
| [sentinel1-channel-width](20261123T181201Z_sentinel1-channel-width.md) | 2026-11-23 | 4 | `cb83280`* | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 11 | 0 | 0.985 | 53 |
| [sentinel1-channel-width-hold](20261124T230205Z_sentinel1-channel-width-hold.md) | 2026-11-24 | 4 | `237c681`* | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 11 | 0 | 0.985 | 53 |
| [sentinel1-10m-water-rebased](20261126T150025Z_sentinel1-10m-water-rebased.md) | 2026-11-26 | 4 | `779ff1e` | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 7 | 2 | 0.985 | 53 |
| [sentinel1-10m-water-rebased](20261126T174858Z_sentinel1-10m-water-rebased.md) | 2026-11-26 | 4 | `779ff1e` | 0.800 | 5 | 0.930 | 0.502 | 0.094 | 0.943 | 10 | 9 | -0.724 | 1.000 | 39 | 7 | 2 | 0.985 | 53 |

Columns:

- **Synthetic correct**: share of lane results that are right (higher is better).
- **Synthetic dangerous**: lane results showing a route that does not exist or is too narrow.
- **Water IoU vs reference**: agreement of the water mask with the reference consensus.
- **Narrow recall**: share of reference channels under 60 m mapped as water.
- **False water at shore**: share of shoreline land mapped as water (lower is better).
- **Status agreement**: community status equal to the one from the reference water.
- **False routes**: community shown with a route the reference water does not have (lower is better; not yet checked by a person).
- **False isolated**: community shown isolated while the reference water links it.
- **Gauge rho**: rank correlation of lost routes with the river level (more negative is better).
- **Field checks**: share of field and report checks the record gets right.
- **Undecided**: community-pass pairs the references cannot decide, left unscored.
- **To review**: disagreements a person has to check (see Manual review in the report).
- **Confirmed false routes**: false routes a person confirmed in tools/benchmark/exam/reviews.json.
- **NISAR-S1 agreement**: share of the pixels both radars judged on which NISAR and Sentinel-1 agree (not scored).
- **NISAR-S1 places**: places where the two radars give a community different statuses, to check by hand.
