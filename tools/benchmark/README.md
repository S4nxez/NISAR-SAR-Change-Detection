# Benchmark tool

The accuracy exam of the river monitor: it runs the worker of this checkout on a fixed set of NISAR passes and on
synthetic scenes, and scores the result against independent references, with a report of every disagreement and a
guide to check them by hand. What it measures and how to read and review a report:
[docs/river-monitor-benchmark.md](../../docs/river-monitor-benchmark.md).

It is an offline tool, not part of the running system: it fetches its own inputs (what the backend would stage for each
pass) into a local cache and calls the worker's `RadarPassAnalyzer` directly. Nothing here is deployed.

```
tools/benchmark/
  exam/       exam.json (passes, references, rules; versioned), ground_truth.json, reviews.json,
              crosscheck_reviews.json (the verdicts of the manual reviews)
  history/    one JSON + Markdown result per run, and the index README.md
  src/river_benchmark/
    area.py, inputs.py, rasters.py   the job of a pass, as the backend stages it
    sources/                         NISAR windows (ASF, Earthdata), Sentinel-1 tiles (Planetary Computer), ANA gauge
    references/                      Sentinel-2 MNDWI, OPERA DSWx, WorldCover and JRC occurrence
    synthetic.py                     the lanes with a known answer
    scoring.py, consensus.py, causes.py, reviews.py, crosscheck.py
    exam.py, report.py, cli.py
  tests/      pytest, no network
```

## Setup and run

```bash
cd tools/benchmark
python -m venv .venv && . .venv/bin/activate
pip install -e ../../worker          # the local worker first: it is not a PyPI dependency
pip install -e ".[dev]"
pytest                               # unit tests, no network
ruff format . && ruff check .
river-benchmark run --label my-change --cache-dir /path/to/cache     # or BENCHMARK_CACHE_DIR
river-benchmark run --label quick --skip-real                        # synthetic scenes only
```

`EARTHDATA_TOKEN` is needed only while the cache misses NISAR windows or OPERA tiles. To compare a branch with
`develop`, run the exam on each checkout with the same cache and exam version and compare the rows of
`history/README.md`.
