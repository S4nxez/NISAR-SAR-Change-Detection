"""Files of the exam's cache, written atomically so an interrupted run never leaves half a file behind."""

import json
import logging
import os
from collections.abc import Callable

import numpy as np

log = logging.getLogger("river_benchmark")

USER_AGENT = "river-benchmark (offline accuracy exam of an open-source river monitor)"


def load_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, path)


def cached_json(path: str, build: Callable[[], object]):
    """The JSON stored at path, else build() stored there first."""
    if os.path.exists(path):
        return load_json(path)
    data = build()
    save_json(path, data)
    return data


def save_npz(path: str, compressed: bool = True, **arrays: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp.npz"
    (np.savez_compressed if compressed else np.savez)(tmp, **arrays)
    os.replace(tmp, path)


def cached_npz(path: str, build: Callable[[], dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    """The arrays stored at path, else build() stored there first."""
    if os.path.exists(path):
        with np.load(path) as z:
            return {k: z[k] for k in z.files}
    arrays = build()
    save_npz(path, **arrays)
    return arrays


def earthdata_token(environ=os.environ) -> str | None:
    """NASA Earthdata user token from EARTHDATA_TOKEN (on Windows the user-level variable is also read from the
    registry, so no restart is needed); None when it is not set."""
    token = environ.get("EARTHDATA_TOKEN", "").strip()
    if not token and os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                token = str(winreg.QueryValueEx(key, "EARTHDATA_TOKEN")[0]).strip()
        except OSError:
            token = ""
    return token or None
