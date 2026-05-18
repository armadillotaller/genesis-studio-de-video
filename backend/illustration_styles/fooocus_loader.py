"""Carga fooocus_styles.json desde ComfyUI-Easy-Use (repo real, no presets inventados)."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

_CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"

_DEFAULT_FOOOCUS_PATHS = [
    Path(r"D:\ComfyUI_Portable\ComfyUI\custom_nodes\ComfyUI-Easy-Use\resources\fooocus_styles.json"),
    Path(__file__).resolve().parents[2]
    / "comfyui_workflows"
    / "illustration_styles"
    / "fooocus_styles.snapshot.json",
]


def catalog_path() -> Path:
    return _CATALOG_PATH


def load_catalog() -> dict[str, Any]:
    return json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))


def resolve_fooocus_json_path() -> Path | None:
    env = (os.environ.get("GENESIS_FOOOCUS_STYLES_JSON") or "").strip()
    if env:
        p = Path(env)
        if p.is_file():
            return p
    for p in _DEFAULT_FOOOCUS_PATHS:
        if p.is_file():
            return p
    return None


@lru_cache(maxsize=1)
def load_fooocus_styles_by_name() -> dict[str, dict[str, Any]]:
    path = resolve_fooocus_json_path()
    if not path:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for entry in data:
        name = (entry.get("name") or "").strip()
        if name:
            out[name] = entry
    return out


def get_style_entry(style_id: str) -> dict[str, Any] | None:
    cat = load_catalog()
    for s in cat.get("styles") or []:
        if s.get("id") == style_id:
            return s
    return None
