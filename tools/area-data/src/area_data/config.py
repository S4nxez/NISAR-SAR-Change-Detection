"""The config of an area's community list (areas/<id>.json): which files it builds from and into, the thresholds of
the rules, and the decisions people took. Versioned with the code, so the list can always be built again and audited:
changing a rule or a decision means editing this file and running `area-data build <id>`.
"""

import hashlib
import json
from dataclasses import dataclass, fields
from pathlib import Path

from area_data.access import AccessParams
from area_data.audit import AuditParams
from area_data.decisions import Decision, parse
from area_data.rebuild import RebuildParams

TOOL_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = TOOL_DIR.parents[1]
_KEYS = {"area_file", "osm_snapshot", "access_snapshot", "report", "id_map", "audit", "rebuild", "access", "decisions"}


@dataclass(frozen=True)
class Config:
    path: Path
    area_file: Path
    osm_snapshot: Path
    report: Path
    id_map: Path
    audit: AuditParams
    rebuild: RebuildParams
    decisions: list[Decision]
    raw: dict
    # OpenStreetMap paths and waterways (access.py); without it the list says nothing about access
    access_snapshot: Path | None = None
    access: AccessParams = AccessParams()

    @property
    def sha256(self) -> str:
        return canonical_sha256(self.raw)


def canonical_sha256(value) -> str:
    """Hash of a JSON value, the same on every system whatever the file's line ends, spacing or key order."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def repo_path(path: Path) -> str:
    """A path as the repository writes it (forward slashes, from its root), or as given outside it."""
    try:
        return path.resolve().relative_to(REPO_DIR).as_posix()
    except ValueError:
        return path.as_posix()


def resolve(area: str) -> Path:
    """The config of `area`: a path to one, or an area id with its config in areas/."""
    path = Path(area)
    return path if path.suffix == ".json" and path.exists() else TOOL_DIR / "areas" / f"{area}.json"


def _params(cls, values: dict, section: str):
    known = {f.name for f in fields(cls)}
    unknown = set(values) - known
    if unknown:
        raise SystemExit(f"Unknown {section} settings: {sorted(unknown)} (known: {sorted(known)})")
    return cls(**values)


def load(path: Path) -> Config:
    if not path.exists():
        raise SystemExit(f"No config at {path}: see tools/area-data/README.md")
    raw = json.loads(path.read_text(encoding="utf-8"))
    unknown = set(raw) - _KEYS
    if unknown:
        raise SystemExit(f"Unknown keys in {path}: {sorted(unknown)}")
    base = path.parent

    def at(key: str) -> Path:
        return (base / raw[key]).resolve()

    return Config(
        path=path,
        area_file=at("area_file"),
        osm_snapshot=at("osm_snapshot"),
        report=at("report"),
        id_map=at("id_map"),
        audit=_params(AuditParams, raw.get("audit", {}), "audit"),
        rebuild=_params(RebuildParams, raw.get("rebuild", {}), "rebuild"),
        decisions=parse(raw.get("decisions", [])),
        raw=raw,
        access_snapshot=at("access_snapshot") if raw.get("access_snapshot") else None,
        access=_params(AccessParams, raw.get("access", {}), "access"),
    )
