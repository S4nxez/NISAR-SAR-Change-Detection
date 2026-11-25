import argparse
import json
import logging
import os
import signal
import sys
from datetime import date, timedelta
from pathlib import Path

from worker.adapters.backend.client import BackendClient
from worker.adapters.imaging.change import NumpyChangeMapper
from worker.adapters.imaging.pass_analyzer import RadarPassAnalyzer
from worker.adapters.imaging.scene_analyzer import Sentinel1SceneAnalyzer
from worker.application.dispatcher import Dispatcher
from worker.application.ports import DroughtModelAlgorithm, JobHandler, PassAnalyzer, SceneAnalyzer
from worker.application.use_cases.assess_pass import AssessPass, ReevaluatePass
from worker.application.use_cases.assess_scene import AssessScene
from worker.application.use_cases.classify_communities import ClassifyCommunities
from worker.application.use_cases.detect_change import DetectChange
from worker.application.use_cases.forecast_drought import ForecastDrought
from worker.application.use_cases.train_drought_model import TrainDroughtModel
from worker.application.worker import Worker
from worker.config import Settings
from worker.domain.jobs import JobType


def build_worker(
    settings: Settings,
    backend: BackendClient | None = None,
    pass_analyzer: PassAnalyzer | None = None,
    drought_model: DroughtModelAlgorithm | None = None,
    scene_analyzer: SceneAnalyzer | None = None,
) -> Worker:
    """Wires the adapters into the use cases. Swap an implementation here, nowhere else.

    The worker only announces the job types it can run: the backend never hands it the others. The drought model
    (`BaselineDroughtModel`) is not implemented yet, so its job types are left out until one is passed here.
    """
    backend = backend or BackendClient(settings.backend_url, settings.worker_token)
    pass_analyzer = pass_analyzer or RadarPassAnalyzer()
    scene_analyzer = scene_analyzer or Sentinel1SceneAnalyzer()
    handlers: dict[JobType, JobHandler] = {
        JobType.ASSESS_PASS: AssessPass(pass_analyzer, backend),
        JobType.ASSESS_SCENE: AssessScene(scene_analyzer, backend),
        JobType.REEVALUATE_PASS: ReevaluatePass(pass_analyzer, backend),
        JobType.DETECT_CHANGE: DetectChange(NumpyChangeMapper(), backend),
        JobType.CLASSIFY_COMMUNITIES: ClassifyCommunities(),
    }
    if drought_model is not None:
        handlers[JobType.TRAIN_DROUGHT_MODEL] = TrainDroughtModel(drought_model)
        handlers[JobType.FORECAST_DROUGHT] = ForecastDrought(drought_model)
    return Worker(backend, Dispatcher(handlers), settings.poll_interval_seconds)


EARLY_WARNING_SUMMARY = (
    "Each pixel is dry when the gauge is below the level it was dry at in 1984-2021 (JRC water occurrence against "
    "the gauge record); the routes of the method run on that water at every level, giving each community the level "
    "below which it is at risk or cut off. Those levels are the prior: every NISAR pass and Sentinel-1 scene that "
    "judged the community at a known gauge level updates them, leaving a most likely level and a range. The gauge "
    "forecast carries today's departure from the usual level forward, changed by how fast it is falling and by the "
    "fall already on its way at the gauges upstream; its spread comes from its own past errors in the same season "
    "and in years like this one, widened where they were too sure. It turns those levels into probabilities and an "
    "expected cut-off date."
)


def early_warning(argv: list[str]) -> Path:
    """`python -m worker early-warning ...`: builds aois/<id>/early_warning.json offline (docs/early-warning.md)."""
    from worker.adapters.files.early_warning_inputs import read_area, read_gauge, read_occurrence, read_passes
    from worker.adapters.forecast.anomaly_persistence import AnomalyPersistence
    from worker.adapters.forecast.recession_forecast import RecessionAwareForecaster
    from worker.adapters.imaging.river_twin import RiverTwin
    from worker.application.use_cases.build_early_warning import BuildEarlyWarning, EarlyWarningRequest

    ap = argparse.ArgumentParser(prog="worker early-warning", description=early_warning.__doc__)
    ap.add_argument("--area-file", required=True, type=Path, help="server/src/main/resources/areas/<id>.json")
    ap.add_argument("--occurrence", required=True, type=Path, help="the area's occurrence PNG")
    ap.add_argument("--gauge", required=True, type=Path, help="gauge history (scripts/fetch_gauge_history.py)")
    ap.add_argument(
        "--observations",
        "--passes",
        dest="observations",
        type=Path,
        help="classes, and the passes and scenes that judged the communities (JSON, see read_passes; "
        "`python -m worker observations` writes it from the backend)",
    )
    ap.add_argument("--out", required=True, type=Path, help="aois/<id>/early_warning.json to write")
    ap.add_argument("--issued-at", type=date.fromisoformat, help="forecast date (default: the last gauge day)")
    ap.add_argument("--hindcast", default="2026-08-01,2026-08-15,2026-09-01", help="hindcast issue dates")
    ap.add_argument("--record", default="1984-01-01,2021-12-31", help="gauge years the occurrence covers")
    ap.add_argument("--summary-note", default="", help="appended to method.summary")
    ap.add_argument(
        "--prior-sd-cm", type=float, help="spread of the prior around the twin's levels (default: learnt from the data)"
    )
    ap.add_argument("--upstream", default="", help="gauge histories of upstream stations, comma separated")
    ap.add_argument("--telemetry", type=Path, help=TELEMETRY_HELP)
    ap.add_argument(
        "--level-hindcast",
        default="1990-01-01,",
        help="first,last issue of the long hindcast of the level forecast (empty last: 30 days before the last gauge "
        "day; 'none': no hindcast)",
    )
    a = ap.parse_args(argv)

    area = read_area(a.area_file)
    levels, gauge = read_gauge(a.gauge)
    station = str(gauge.get("station_code") or "")
    levels, upstream = _with_telemetry(a.telemetry, station, levels, _upstream(a.upstream))
    first, last = (date.fromisoformat(d) for d in a.record.split(","))
    record = [v for d, v in levels.items() if first <= d <= last]
    occurrence = read_occurrence(a.occurrence, area.grid)
    classes, passes = read_passes(a.observations, area.grid)
    river = RiverTwin(area, occurrence, record)
    forecast_days = 120
    forecaster = RecessionAwareForecaster(levels, upstream, max_horizon_days=forecast_days)
    datum = "; ".join(c.get("note", "") for c in gauge.get("datum_changes", [])) or "levels as published"
    request = EarlyWarningRequest(
        aoi_id=area.id,
        station_code=station,
        datum_note=f"Current datum. {datum}",
        issued_at=a.issued_at or max(levels),
        hindcast_issues=tuple(date.fromisoformat(d) for d in a.hindcast.split(",") if d),
        classes=classes,
        passes=tuple(passes),
        record_min_cm=min(record),
        occurrence=occurrence,
        method_summary=f"{EARLY_WARNING_SUMMARY} {a.summary_note}".strip(),
        prior_sd_cm=a.prior_sd_cm,
        forecast_days=forecast_days,
        level_hindcast=_window(a.level_hindcast, levels),
    )
    baselines = {AnomalyPersistence.name: AnomalyPersistence(levels)}
    document = BuildEarlyWarning(river, forecaster, baselines=baselines).execute(request)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    return a.out


def _upstream(paths: str) -> dict[str, dict[date, float]]:
    """The daily levels of each upstream gauge history file (scripts/fetch_gauge_history.py), by station code."""
    from worker.adapters.files.early_warning_inputs import read_gauge

    out = {}
    for path in (p.strip() for p in paths.split(",") if p.strip()):
        levels, meta = read_gauge(Path(path))
        out[str(meta.get("station_code") or Path(path).stem)] = levels
    return out


TELEMETRY_HELP = (
    "the backend's telemetry of the gauge and the upstream gauges (`python -m worker gauges`): carries each history "
    "on to its last reading"
)


def _with_telemetry(
    path: Path | None, station: str, levels: dict[date, float], upstream: dict[str, dict[date, float]]
) -> tuple[dict[date, float], dict[str, dict[date, float]]]:
    """The gauge's and the upstream gauges' histories carried on to their last reading by the backend's telemetry
    (worker.domain.gauge_record): the long series is published months late, the telemetry is a day old."""
    if path is None:
        return levels, upstream
    from worker.adapters.files.early_warning_inputs import read_telemetry
    from worker.domain.gauge_record import extend

    telemetry = read_telemetry(path)
    log = logging.getLogger(__name__)

    def carried(code: str, history: dict[date, float]) -> dict[date, float]:
        if code not in telemetry:
            log.warning("gauge %s: no telemetry, its history ends on %s", code, max(history, default=None))
            return history
        out = extend(history, telemetry[code])
        offset = "none (too few shared days)" if out.offset_cm is None else f"{out.offset_cm:+.1f} cm"
        log.info(
            "gauge %s: history to %s, %d telemetry days added to %s; datum offset %s over %d shared days (spread %s)",
            code,
            out.history_until,
            out.added_days,
            out.until,
            offset,
            out.overlap_days,
            "-" if out.spread_cm is None else f"{out.spread_cm:.1f} cm",
        )
        return out.levels

    for code in sorted(set(telemetry) - {station} - set(upstream)):
        log.warning("gauge %s: telemetry without a history (--upstream) is left out", code)
    return carried(station, levels), {code: carried(code, history) for code, history in upstream.items()}


def _window(text: str, levels: dict[date, float]) -> tuple[date, date] | None:
    """`first,last` issue dates of the long hindcast; an empty last is 30 days before the last gauge day."""
    if not text or text.strip().lower() == "none":
        return None
    first, _, last = text.partition(",")
    end = date.fromisoformat(last) if last.strip() else max(levels) - timedelta(days=30)
    return date.fromisoformat(first.strip()), end


def level_hindcast(argv: list[str]) -> Path:
    """`python -m worker level-hindcast ...`: the long hindcast of the level forecast alone (no river twin, a minute
    or two), the recession-aware forecast against anomaly persistence (docs/early-warning.md)."""
    from worker.adapters.files.early_warning_inputs import read_gauge
    from worker.adapters.forecast.anomaly_persistence import AnomalyPersistence
    from worker.adapters.forecast.recession_forecast import RecessionAwareForecaster
    from worker.application.use_cases.assess_level_forecasts import AssessLevelForecasts, LevelHindcastRequest

    ap = argparse.ArgumentParser(prog="worker level-hindcast", description=level_hindcast.__doc__)
    ap.add_argument("--gauge", required=True, type=Path, help="gauge history (scripts/fetch_gauge_history.py)")
    ap.add_argument("--upstream", default="", help="gauge histories of upstream stations, comma separated")
    ap.add_argument("--telemetry", type=Path, help=TELEMETRY_HELP)
    ap.add_argument("--levels", required=True, help="levels (cm) a fall below which is an event, comma separated")
    ap.add_argument("--window", default="1990-01-01,", help="first,last issue (empty last: 30 days before the end)")
    ap.add_argument("--every-days", type=int, default=5, help="days between issues")
    ap.add_argument("--out", required=True, type=Path, help="the hindcast JSON to write")
    a = ap.parse_args(argv)

    levels, gauge = read_gauge(a.gauge)
    levels, upstream = _with_telemetry(a.telemetry, str(gauge.get("station_code") or ""), levels, _upstream(a.upstream))
    first, last = _window(a.window, levels)
    models = {
        RecessionAwareForecaster.name: RecessionAwareForecaster(levels, upstream, max_horizon_days=30),
        AnomalyPersistence.name: AnomalyPersistence(levels),
    }
    if upstream:
        models["recession_aware_without_upstream"] = RecessionAwareForecaster(levels, max_horizon_days=30)
    request = LevelHindcastRequest(
        first, last, tuple(float(x) for x in a.levels.split(",") if x.strip()), every_days=a.every_days
    )
    document = AssessLevelForecasts(models, levels).execute(request)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(document, indent=1), encoding="utf-8")
    return a.out


def observations(argv: list[str], backend: BackendClient | None = None) -> Path:
    """`python -m worker observations --area <id> --out <file>`: the classes and every pass and scene that judged the
    area's communities, from the backend (BACKEND_URL, WORKER_TOKEN), as the early warning's --observations file."""
    ap = argparse.ArgumentParser(prog="worker observations", description=observations.__doc__)
    ap.add_argument("--area", required=True, help="the area's id")
    ap.add_argument("--out", required=True, type=Path, help="the observations file to write")
    a = ap.parse_args(argv)
    if backend is None:
        settings = Settings.from_env(os.environ)
        backend = BackendClient(settings.backend_url, settings.worker_token)
    document = backend.observations(a.area)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    return a.out


def gauges(argv: list[str], backend: BackendClient | None = None) -> Path:
    """`python -m worker gauges --area <id> --out <file>`: every day the backend keeps of the area's gauge and its
    upstream gauges (ANA telemetry), from the backend (BACKEND_URL, WORKER_TOKEN), as the --telemetry file of
    `early-warning` and `level-hindcast`."""
    ap = argparse.ArgumentParser(prog="worker gauges", description=gauges.__doc__)
    ap.add_argument("--area", required=True, help="the area's id")
    ap.add_argument("--out", required=True, type=Path, help="the telemetry file to write")
    a = ap.parse_args(argv)
    if backend is None:
        settings = Settings.from_env(os.environ)
        backend = BackendClient(settings.backend_url, settings.worker_token)
    document = backend.gauges(a.area)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return a.out


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if sys.argv[1:2] == ["early-warning"]:
        logging.getLogger(__name__).info("early warning written to %s", early_warning(sys.argv[2:]))
        return
    if sys.argv[1:2] == ["observations"]:
        logging.getLogger(__name__).info("observations written to %s", observations(sys.argv[2:]))
        return
    if sys.argv[1:2] == ["gauges"]:
        logging.getLogger(__name__).info("gauges written to %s", gauges(sys.argv[2:]))
        return
    if sys.argv[1:2] == ["level-hindcast"]:
        logging.getLogger(__name__).info("level hindcast written to %s", level_hindcast(sys.argv[2:]))
        return
    worker = build_worker(Settings.from_env(os.environ))

    stopping = False

    def stop(signum: int, _frame: object) -> None:
        nonlocal stopping
        logging.getLogger(__name__).info("signal %s: stopping after the current job", signum)
        stopping = True

    # podman/docker stop sends SIGTERM: finish the job in progress instead of dropping it
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    worker.run_forever(should_stop=lambda: stopping)
