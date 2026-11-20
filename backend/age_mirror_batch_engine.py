"""Cola por lotes — Espejo de edad (varias fotos, mismos parámetros, una a una)."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BATCH_DIR = Path(__file__).resolve().parent / "data" / "age_mirror_batches"
MAX_BATCH_SIZE = 50


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _batch_path(batch_id: str) -> Path:
    return BATCH_DIR / f"{batch_id}.json"


def save_batch(batch: dict[str, Any]) -> None:
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    batch["updated_at"] = _now_iso()
    _batch_path(batch["id"]).write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")


def load_batch(batch_id: str) -> dict[str, Any] | None:
    p = _batch_path(batch_id)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def list_batches() -> list[dict[str, Any]]:
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    out: list[dict[str, Any]] = []
    for p in sorted(BATCH_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            continue
    return out


_BATCH_STOPPED = frozenset({"paused", "cancelled"})


def list_resumable_batch_ids() -> list[str]:
    """Series interrumpidas (backend reiniciado) con fotos pendientes."""
    ids: list[str] = []
    for batch in list_batches():
        status = (batch.get("status") or "").strip()
        if status in _BATCH_STOPPED or status not in {"generating", "queued"}:
            continue
        items = batch.get("items") or []
        pending = any(
            (it.get("status") or "pending") in {None, "pending", "queued", "running"}
            for it in items
        )
        if pending:
            ids.append(str(batch["id"]))
    return ids


def create_batch(
    *,
    title: str,
    image_urls: list[str],
    settings: dict[str, Any],
) -> dict[str, Any]:
    batch_id = str(uuid.uuid4())
    items = [
        {
            "index": i,
            "source_url": url,
            "job_id": None,
            "status": "pending",
            "image_url": None,
            "error": None,
        }
        for i, url in enumerate(image_urls)
    ]
    batch = {
        "id": batch_id,
        "title": title or "Serie espejo de edad",
        "status": "queued",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "current_index": 0,
        "total": len(items),
        "settings": settings,
        "items": items,
        "job_ids": [],
    }
    save_batch(batch)
    return batch


def update_batch(batch_id: str, **fields: Any) -> dict[str, Any] | None:
    batch = load_batch(batch_id)
    if not batch:
        return None
    batch.update(fields)
    save_batch(batch)
    return batch


def update_item(batch_id: str, index: int, **fields: Any) -> dict[str, Any] | None:
    batch = load_batch(batch_id)
    if not batch:
        return None
    for item in batch.get("items") or []:
        if item.get("index") == index:
            item.update(fields)
            break
    save_batch(batch)
    return batch


def summarize_batch(batch: dict[str, Any]) -> dict[str, Any]:
    items = batch.get("items") or []
    done = sum(1 for it in items if it.get("status") == "completed")
    failed = sum(1 for it in items if it.get("status") == "failed")
    running = sum(1 for it in items if it.get("status") in {"running", "queued"})
    total = len(items) or batch.get("total") or 0
    if done + failed >= total and total > 0:
        status = "completed" if failed == 0 else ("partial" if done else "failed")
    elif (batch.get("status") or "") in _BATCH_STOPPED:
        status = batch.get("status")
    elif running or batch.get("status") == "generating":
        status = "generating"
    else:
        status = batch.get("status") or "queued"
    return {
        **batch,
        "status": status,
        "done_count": done,
        "failed_count": failed,
        "running_count": running,
        "progress_pct": round((done + failed) / total * 100) if total else 0,
    }
