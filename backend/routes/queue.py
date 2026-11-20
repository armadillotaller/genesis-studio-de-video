"""Dashboard operativo de cola — jobs Génesis + ComfyUI + VRAM."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from fastapi import HTTPException

import comfyui_maintenance as cum
import comfyui_queue as cq
import engines
import job_reconcile as jr


def _job_duration_sec(doc: dict) -> int | None:
    start_raw = (doc.get("created_at") or doc.get("started_at") or "").strip()
    end_raw = (doc.get("completed_at") or doc.get("updated_at") or "").strip()
    if not start_raw or not end_raw:
        return None
    try:
        start = datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_raw.replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        sec = int((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds())
        return sec if sec >= 0 else None
    except ValueError:
        return None


def _is_stale_candidate(doc: dict) -> bool:
    if (doc.get("status") or "") not in {"running", "queued"}:
        return False
    updated = jr.parse_job_updated_at(doc)
    if not updated:
        return False
    now = datetime.now(timezone.utc)
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    age_sec = (now - updated.astimezone(timezone.utc)).total_seconds()
    return age_sec >= jr.stale_job_limit_sec(doc) * 0.85


def register_queue_routes(
    api_router,
    *,
    db,
    job_out_model,
    reconcile_stale_job: Callable[..., Awaitable[dict]],
    comfy_base_url: Callable[[], str],
) -> None:
    """Monta /queue/* en el router /api."""

    @api_router.get("/queue/dashboard")
    async def queue_dashboard(limit: int = 50):
        """Estado unificado: cola Génesis, ComfyUI, VRAM y jobs recientes."""
        limit = max(5, min(100, int(limit)))
        base = comfy_base_url()
        comfy_ok = await cum.is_reachable(base, timeout=5.0)

        vram = await cum.get_vram_stats(base) if comfy_ok else {"available": False}
        comfy_queue = await cum.get_comfyui_queue_counts(base) if comfy_ok else {"reachable": False}
        genesis_queue = cq.queue_status()
        engine = await engines.check_connection()

        cursor = db.jobs.find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
        raw_jobs = await cursor.to_list(length=limit)
        jobs: list[dict] = []
        for doc in raw_jobs:
            if (doc.get("status") or "") in {"running", "queued"}:
                doc = await reconcile_stale_job(doc)
            jobs.append(doc)

        running = [j for j in jobs if (j.get("status") or "") in {"running", "queued", "starting"}]
        failed = [j for j in jobs if (j.get("status") or "") == "failed"]
        completed = [j for j in jobs if (j.get("status") or "") == "completed"]
        stale_ids = [j["id"] for j in jobs if _is_stale_candidate(j)]

        durations = [d for d in (_job_duration_sec(j) for j in completed) if d is not None]
        avg_duration_sec = int(sum(durations) / len(durations)) if durations else None

        age_batches: list[dict[str, Any]] = []
        try:
            import age_mirror_batch_engine as amb

            active_status = {"generating", "queued", "paused"}
            for batch in amb.list_batches()[:12]:
                st = (batch.get("status") or "").strip()
                if st not in active_status:
                    continue
                summary = amb.summarize_batch(batch)
                age_batches.append(
                    {
                        "id": summary.get("id"),
                        "title": summary.get("title"),
                        "status": summary.get("status"),
                        "done": summary.get("done_count"),
                        "total": summary.get("total"),
                        "failed": summary.get("failed_count"),
                    }
                )
        except Exception:
            age_batches = []

        recent_failures = [
            {
                "id": j.get("id"),
                "type": j.get("type"),
                "error": (j.get("error") or j.get("message") or "")[:200],
                "created_at": j.get("created_at"),
            }
            for j in failed[:8]
        ]

        import comfyui_worker as cw

        return {
            "ts": datetime.now(timezone.utc).isoformat(),
            "engine": engine,
            "comfyui": {
                "reachable": comfy_ok,
                "url": base,
                "queue": comfy_queue,
                "vram": vram,
            },
            "genesis_queue": genesis_queue,
            "comfyui_worker": cw.worker_status(),
            "summary": {
                "jobs_running": len(running),
                "jobs_queued": sum(1 for j in running if (j.get("status") or "") == "queued"),
                "jobs_failed_recent": len(failed),
                "jobs_completed_recent": len(completed),
                "stale_suspects": len(stale_ids),
                "avg_duration_sec": avg_duration_sec,
            },
            "age_mirror_batches": age_batches,
            "recent_failures": recent_failures,
            "jobs": [job_out_model(**j).model_dump() for j in jobs],
        }

    @api_router.post("/queue/free-vram")
    async def queue_free_vram():
        """Descarga modelos en ComfyUI y libera VRAM."""
        base = comfy_base_url()
        if not await cum.is_reachable(base, timeout=5.0):
            raise HTTPException(
                422,
                detail={"code": "comfyui_unreachable", "message": "ComfyUI no responde."},
            )
        ok = await cum.free_vram(base, wait_sec=4.0)
        vram = await cum.get_vram_stats(base)
        return {"ok": ok, "vram": vram}

    @api_router.post("/queue/interrupt-comfy")
    async def queue_interrupt_comfy():
        """Interrumpe el prompt en curso en ComfyUI (cola atascada)."""
        base = comfy_base_url()
        if not await cum.is_reachable(base, timeout=5.0):
            raise HTTPException(
                422,
                detail={"code": "comfyui_unreachable", "message": "ComfyUI no responde."},
            )
        ok = await cum.interrupt_running(base)
        queue = await cum.get_comfyui_queue_counts(base)
        return {"ok": ok, "queue": queue}
