"""river-benchmark: the accuracy exam of the river monitor (docs/river-monitor-benchmark.md)."""

import argparse
import logging
import os
import re
import sys

from river_benchmark import exam


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="river-benchmark", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run the exam on the worker of this checkout and record the result")
    run.add_argument("--label", required=True, help="name of the run in the history, e.g. develop-baseline")
    run.add_argument(
        "--cache-dir",
        default=os.environ.get("BENCHMARK_CACHE_DIR"),
        help="folder of the downloaded inputs and references (default: BENCHMARK_CACHE_DIR)",
    )
    run.add_argument("--exam", help="exam definition (default: tools/benchmark/exam/exam.json)")
    run.add_argument("--history-dir", default=exam.HISTORY_DIR, help="where results are written")
    run.add_argument("--skip-real", action="store_true", help="synthetic scenes only (no cache, no network)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s", datefmt="%H:%M:%S")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", args.label):
        print("--label: letters, digits, '.', '_' and '-' only", file=sys.stderr)
        return 2
    if not args.skip_real and not args.cache_dir:
        print("set --cache-dir or BENCHMARK_CACHE_DIR (or run --skip-real)", file=sys.stderr)
        return 2
    result, json_path, md_path = exam.run(
        args.label, args.cache_dir or "", args.exam, args.history_dir, skip_real=args.skip_real
    )
    print(f"result: {md_path}\n        {json_path}")
    for key, value in result["scorecard"].items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
