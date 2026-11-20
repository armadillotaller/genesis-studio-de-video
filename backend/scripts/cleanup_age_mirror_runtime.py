"""Limpia caché temporal y estado colgado del espejo de edad / ComfyUI."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import age_mirror_batch_engine as amb
import comfyui_maintenance as cum
from local_store import LocalDB

COMFY_ROOT = Path(os.environ.get("GENESIS_COMFYUI_ROOT", r"D:\ComfyUI_Portable\ComfyUI"))
COMFY_BASE = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").strip().rstrip("/")
LOCAL_DB = ROOT / "data" / "local_genesis.json"
BACKEND_TMP = [
    ROOT / "_tmp_idx0.png",
    ROOT / "_tmp_idx1.png",
    ROOT / "_tmp_reactor_out.png",
]
COMFY_CLEAN_DIRS = [
    COMFY_ROOT / "temp",
    COMFY_ROOT / "input",
    COMFY_ROOT / "output",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _dir_stats(path: Path) -> tuple[int, int]:
    if not path.is_dir():
        return 0, 0
    files = list(path.rglob("*"))
    file_list = [p for p in files if p.is_file()]
    size = sum(p.stat().st_size for p in file_list)
    return len(file_list), size


def _clean_dir(path: Path) -> tuple[int, int]:
    removed = 0
    freed = 0
    if not path.is_dir():
        return removed, freed
    for item in path.iterdir():
        try:
            if item.is_file():
                freed += item.stat().st_size
                item.unlink()
                removed += 1
            elif item.is_dir():
                size = sum(p.stat().st_size for p in item.rglob("*") if p.is_file())
                shutil.rmtree(item, ignore_errors=True)
                freed += size
                removed += 1
        except OSError:
            continue
    return removed, freed


def _pause_active_batches(reason: str) -> list[str]:
    paused: list[str] = []
    for batch in amb.list_batches():
        status = (batch.get("status") or "").strip()
        if status not in {"generating", "queued"}:
            continue
        batch_id = str(batch["id"])
        for item in batch.get("items") or []:
            idx = int(item.get("index", 0))
            if (item.get("status") or "") == "completed":
                continue
            if (item.get("status") or "") in {"running", "queued"}:
                amb.update_item(
                    batch_id,
                    idx,
                    status="pending",
                    error=reason,
                    job_id=None,
                    image_url=None,
                )
        amb.update_batch(batch_id, status="paused")
        paused.append(batch_id)
    return paused


def _fail_stale_jobs(db: LocalDB, reason: str) -> list[str]:
    data = db._load()
    changed = False
    stopped: list[str] = []
    for job in data.get("jobs", []):
        if (job.get("status") or "") not in {"running", "queued"}:
            continue
        job["status"] = "failed"
        job["stage"] = "error"
        job["error"] = reason
        job["message"] = reason
        job["updated_at"] = _now()
        stopped.append(str(job.get("id", ""))[:8])
        changed = True
    if changed:
        db._save(data)
    return stopped


async def main() -> int:
    reason = "Limpieza de caché — reinicia la serie cuando quieras."
    report: dict = {"comfy_reachable": False, "paused_batches": [], "stopped_jobs": []}

    print("=== Génesis · limpieza espejo de edad / ComfyUI ===")

    if await cum.is_reachable(COMFY_BASE):
        report["comfy_reachable"] = True
        await cum.interrupt_running(COMFY_BASE)
        await cum.free_vram(COMFY_BASE, wait_sec=5.0)
        print("ComfyUI: interrupt + VRAM liberada")
    else:
        print("ComfyUI: no responde (se limpia disco igualmente)")

    for path in BACKEND_TMP:
        if path.is_file():
            try:
                path.unlink()
                print(f"backend tmp borrado: {path.name}")
            except OSError as exc:
                print(f"backend tmp fallo {path.name}: {exc}")

    total_removed = 0
    total_freed = 0
    for folder in COMFY_CLEAN_DIRS:
        before_files, before_size = _dir_stats(folder)
        removed, freed = _clean_dir(folder)
        total_removed += removed
        total_freed += freed
        print(
            f"{folder.name}: {before_files} archivos "
            f"({before_size / (1024 * 1024):.1f} MB) -> {removed} borrados"
        )

    report["comfy_files_removed"] = total_removed
    report["comfy_mb_freed"] = round(total_freed / (1024 * 1024), 1)

    if LOCAL_DB.is_file():
        db = LocalDB(LOCAL_DB)
        report["stopped_jobs"] = _fail_stale_jobs(db, reason)
        if report["stopped_jobs"]:
            print(f"jobs colgados marcados failed: {len(report['stopped_jobs'])}")

    report["paused_batches"] = _pause_active_batches(reason)
    if report["paused_batches"]:
        print(f"series pausadas: {len(report['paused_batches'])}")

    print(
        f"\nListo. ComfyUI libre ~{report['comfy_mb_freed']} MB. "
        "Arranca Abrir-Génesis.bat y prueba 1 foto en modo Rápido."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
