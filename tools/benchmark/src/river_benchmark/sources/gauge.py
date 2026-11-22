"""The river gauge of the area (ANA telemetry), daily median level, kept in the cache (`gauge_<area>.json`).

The backend sends every pass job the gauge days around the pass (JobFactory.gauge: the pass date plus or minus the
Sentinel-1 window and one day); the exam builds the same from the cached series. The series is downloaded only when
the cache has none or does not reach the last pass of the exam.
"""

import datetime as dt
import io
import os
import xml.etree.ElementTree as ET

import numpy as np
import requests
from worker.domain.passes import Gauge, GaugeDay

from river_benchmark.sources.cache import USER_AGENT, load_json, log, save_json

ANA_TELEMETRY = "http://telemetriaws1.ana.gov.br/ServiceANA.asmx/DadosHidrometeorologicos"
ROW_TAG = "DadosHidrometereologicos"  # sic: ANA's spelling
LOOKBACK_DAYS = 15


def parse(xml_bytes: bytes) -> dict[str, float]:
    """ANA DadosHidrometeorologicos XML -> {date: daily median level (cm)}."""
    days, when = {}, None
    for _, el in ET.iterparse(io.BytesIO(xml_bytes)):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "DataHora":
            when = (el.text or "").strip()[:10]
        elif tag == "Nivel" and when and (el.text or "").strip():
            days.setdefault(when, []).append(float(el.text))
        elif tag == ROW_TAG:
            el.clear()
    return {d: float(np.median(v)) for d, v in sorted(days.items())}


def fetch(code: str, name: str, first: dt.date, last: dt.date, get=requests.get) -> dict:
    params = {"codEstacao": code, "dataInicio": first.strftime("%d/%m/%Y"), "dataFim": last.strftime("%d/%m/%Y")}
    r = get(ANA_TELEMETRY, params=params, timeout=300, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    series = parse(r.content)
    return {
        "name": name,
        "source": f"ANA telemetry, station {code}",
        "unit": "cm",
        "series": [[d, round(v, 1)] for d, v in series.items()],
    }


def series_for(area_file: dict, cache_dir: str, first: dt.date, last: dt.date, get=requests.get) -> dict | None:
    """The cached gauge series of the area, refreshed when it does not cover [first, last]; None without a gauge
    (or when ANA does not answer and nothing is cached)."""
    g = area_file.get("gauge")
    if not g:
        return None
    path = os.path.join(cache_dir, f"gauge_{area_file['id']}.json")
    cached = load_json(path) if os.path.exists(path) else None
    if cached and cached["series"] and cached["series"][0][0] <= first.isoformat() <= last.isoformat():
        if cached["series"][-1][0] >= last.isoformat():
            return cached
    try:
        fresh = fetch(g["ana_code"], g.get("name", ""), first - dt.timedelta(days=LOOKBACK_DAYS), dt.date.today(), get)
    except (requests.RequestException, ValueError, ET.ParseError) as e:
        log.warning("river gauge not updated (%s); using the cached series", e)
        return cached
    if fresh["series"]:
        save_json(path, fresh)
        return fresh
    return cached


def level_on(series: dict | None, day: dt.date, max_days: int = 1) -> float | None:
    """Level on a day, else on the closest day within max_days (the earlier one on a tie)."""
    if not series:
        return None
    return Gauge("", tuple(GaugeDay(dt.date.fromisoformat(d), float(v)) for d, v in series["series"])).level_on(
        day, max_days
    )


def pass_gauge(series: dict | None, code: str | None, day: dt.date, around_days: int) -> Gauge | None:
    """The gauge a pass job carries (JobFactory.gauge): the days within around_days of the pass; None without any."""
    if not series or not code:
        return None
    lo, hi = (day - dt.timedelta(days=around_days)).isoformat(), (day + dt.timedelta(days=around_days)).isoformat()
    days = tuple(GaugeDay(dt.date.fromisoformat(d), float(v)) for d, v in series["series"] if lo <= d <= hi)
    return Gauge(code, days) if days else None
