"""Historial ligero de ediciones Foto-IA (sidecar JSON, sin DB)."""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_HISTORY_PATH = ROOT_DIR / "data" / "edit_history.json"

_lock = threading.Lock()
_MAX_ITEMS = 2000


def history_path() -> Path:
    custom = (os.environ.get("GENESIS_EDIT_HISTORY_PATH") or "").strip()
    return Path(custom).expanduser() if custom else DEFAULT_HISTORY_PATH


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_unlocked(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"items": []}
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise ValueError("invalid edit_history shape")
        return data
    except Exception:
        broken = path.with_suffix(path.suffix + ".broken")
        try:
            if path.exists():
                path.replace(broken)
        except OSError:
            pass
        return {"items": []}


def _save_unlocked(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def list_items(original_url: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    path = history_path()
    with _lock:
        data = _load_unlocked(path)
    items = data.get("items") or []
    if original_url:
        orig = original_url.strip()
        items = [i for i in items if i.get("original_url") == orig]
    items = sorted(items, key=lambda x: x.get("created_at") or "", reverse=True)
    return items[: max(1, min(limit, 500))]


def append_item(
    *,
    original_url: str,
    output_url: str,
    source: str,
    action: str | None = None,
    preset: str | None = None,
    params: dict[str, Any] | None = None,
    steps_applied: list[dict[str, Any]] | None = None,
    intent: str | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": uuid.uuid4().hex,
        "original_url": original_url,
        "output_url": output_url,
        "source": source,
        "action": action,
        "preset": preset,
        "params": params or {},
        "steps_applied": steps_applied or [],
        "intent": intent,
        "created_at": _utc_now(),
    }
    path = history_path()
    with _lock:
        data = _load_unlocked(path)
        items: list[dict[str, Any]] = data.setdefault("items", [])
        items.append(item)
        if len(items) > _MAX_ITEMS:
            data["items"] = items[-_MAX_ITEMS:]
        _save_unlocked(path, data)
    return item
