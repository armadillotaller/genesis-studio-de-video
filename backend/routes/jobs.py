"""Rutas de jobs — listado, detalle, borrado."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

import comfyui_maintenance as cum
import comfyui_worker as cw
import job_reconcile as jr

router = APIRouter(tags=["jobs"])

_ACTIVE = {"running", "queued", "starting"}


def register_jobs_routes(api_router, *, db, job_out_model, fail_job, find_job, update_job=None, comfy_base_url=None):
    """Monta rutas en el router /api principal."""

    @api_router.get("/jobs", response_model=list[job_out_model])
    async def list_jobs(limit: int = 50):
        cursor = db.jobs.find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
        items = await cursor.to_list(length=limit)
        out: list[dict] = []
        for doc in items:
            if (doc.get("status") or "") in {"running", "queued"}:
                doc = await jr.reconcile_stale_job(doc, fail_job=fail_job, find_job=find_job)
            out.append(doc)
        return [job_out_model(**i) for i in out]

    @api_router.get("/jobs/{job_id}", response_model=job_out_model)
    async def get_job(job_id: str):
        job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
        if not job:
            raise HTTPException(404, "Job no encontrado")
        job = await jr.reconcile_stale_job(job, fail_job=fail_job, find_job=find_job)
        return job_out_model(**job)

    @api_router.post("/jobs/{job_id}/cancel")
    async def cancel_job(job_id: str):
        job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
        if not job:
            raise HTTPException(404, "Job no encontrado")
        if (job.get("status") or "") not in _ACTIVE:
            raise HTTPException(
                409,
                detail={"code": "job_not_active", "message": "Este trabajo ya terminó; no hay nada que cancelar."},
            )
        sid = ((job.get("params") or {}).get("_series_id") or "").strip()
        if sid:
            from series_batch_engine import request_series_cancel

            request_series_cancel(sid)
        where = cw.cancel(job_id)
        interrupted = False
        if comfy_base_url and (where == "running" or not cw.is_started()):
            base = comfy_base_url()
            if await cum.is_reachable(base, timeout=5.0):
                interrupted = bool(await cum.interrupt_running(base))
        fields = {"status": "cancelled", "stage": "cancelled", "message": "Cancelado por ti", "error": ""}
        if update_job:
            await update_job(job_id, **fields)
        else:
            await db.jobs.update_one({"id": job_id}, {"$set": fields})
        return {"cancelled": True, "was": where, "interrupted": interrupted}

    @api_router.delete("/jobs/{job_id}")
    async def delete_job(job_id: str):
        res = await db.jobs.delete_one({"id": job_id})
        if not res.deleted_count:
            raise HTTPException(404, "Job no encontrado")
        return {"deleted": True}
