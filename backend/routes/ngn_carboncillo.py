"""Rutas del menú NGN-01 (carboncillo / grafito): perfiles, referencias maestras y tanda de fotos."""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

from fastapi import File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import ngn_carboncillo as ngn

logger = logging.getLogger(__name__)

_TERMINAL = {"completed", "done", "failed", "error", "cancelled"}
_BATCHES: dict[str, dict] = {}
_WATCHERS: set[asyncio.Task] = set()


class ProfileBody(BaseModel):
    name: str
    params: dict[str, Any] = Field(default_factory=dict)
    tonal: dict[str, Any] = Field(default_factory=dict)
    tone_map: bool = True


class GenerateBody(BaseModel):
    photos: list[str]
    params: dict[str, Any] = Field(default_factory=dict)
    tonal: dict[str, Any] = Field(default_factory=dict)
    tone_map: bool = True
    profile_id: str = ngn.BUILTIN_ID


def _batch_file(batch_id: str) -> Path:
    return ngn.STYLES_DIR / "ngn_batches" / f"{batch_id}.json"


def _save_batch(batch: dict) -> None:
    try:
        path = _batch_file(batch["id"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf-8")
    except OSError:
        logger.warning("No pude guardar la tanda NGN %s", batch.get("id"), exc_info=True)


def _summary(batch: dict) -> dict:
    items = batch["items"]
    done = sum(1 for i in items if i["status"] == "done")
    failed = sum(1 for i in items if i["status"] == "failed")
    batch["done"] = done
    batch["failed"] = failed
    batch["status"] = "done" if done + failed == len(items) else "running"
    return batch


def register_ngn_routes(
    api_router,
    *,
    upload_dir: Path,
    create_job: Callable[..., Awaitable[dict]],
    dispatch_generation: Callable[..., Awaitable[None]],
    find_job: Callable[[str], Awaitable[Optional[dict]]],
    abs_path_from_url: Callable[[str], str],
    require_comfyui: Callable[[], Awaitable[None]],
) -> None:
    def _local_upload(url: str) -> Path:
        raw = (url or "").strip()
        if "/static/uploads/" in raw:
            raw = "/static/uploads/" + raw.split("/static/uploads/", 1)[1].split("?")[0]
        path = Path(abs_path_from_url(raw)).resolve()
        if upload_dir.resolve() not in path.parents or not path.is_file():
            raise HTTPException(400, "Una de las fotos no está subida. Vuelve a subirla.")
        return path

    @api_router.get("/ngn/profiles")
    async def ngn_profiles():
        return {
            "profiles": ngn.list_profiles(),
            "sliders": ngn.PARAM_DEFS,
            "tonal_sliders": ngn.TONAL_DEFS,
            "references": ngn.references_status(),
            "max_photos": ngn.MAX_PHOTOS,
            "default_profile": ngn.BUILTIN_ID,
        }

    @api_router.post("/ngn/profiles")
    async def ngn_save_profile(body: ProfileBody):
        try:
            return ngn.save_profile(body.name, body.params, body.tonal, body.tone_map)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @api_router.delete("/ngn/profiles/{profile_id}")
    async def ngn_delete_profile(profile_id: str):
        try:
            if not ngn.delete_profile(profile_id):
                raise HTTPException(404, "Ese perfil no existe.")
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"ok": True}

    @api_router.get("/ngn/references/{n}/image")
    async def ngn_reference_image(n: str):
        path = ngn.reference_path(n)
        if path is None or not path.is_file():
            raise HTTPException(404, "Referencia no instalada.")
        return FileResponse(path, media_type="image/png")

    @api_router.post("/ngn/references/{n}")
    async def ngn_upload_reference(n: str, file: UploadFile = File(...)):
        raw = await file.read()
        if len(raw) > 25 * 1024 * 1024:
            raise HTTPException(400, "Imagen demasiado grande (máx. 25 MB).")
        try:
            return ngn.save_reference(n, raw)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @api_router.post("/ngn/generate")
    async def ngn_generate(body: GenerateBody):
        photos = [p for p in body.photos if (p or "").strip()]
        if not photos:
            raise HTTPException(400, "Sube al menos una fotografía.")
        if len(photos) > ngn.MAX_PHOTOS:
            raise HTTPException(400, f"Máximo {ngn.MAX_PHOTOS} fotografías por tanda.")
        profile = ngn.get_profile(body.profile_id) or ngn.builtin_profile()
        params, tonal = ngn.normalize(body.params or profile["params"], body.tonal or profile["tonal"])
        sources = [_local_upload(p) for p in photos]
        await require_comfyui()

        batch_id = uuid.uuid4().hex[:12]
        style_urls = ngn.publish_references(upload_dir)
        warnings: list[str] = []
        if len(style_urls) < len(ngn.MASTER_REFS):
            warnings.append(
                "Faltan referencias maestras: el trazo se aproxima solo con el texto del perfil. "
                "Súbelas en «Referencias maestras» para el resultado completo."
            )
        items: list[dict] = []
        for index, src in enumerate(sources):
            work = upload_dir / f"ngn_src_{batch_id}_{index + 1}.png"
            try:
                width, height = await asyncio.to_thread(ngn.prepare_source, src, work)
            except Exception as exc:
                raise HTTPException(400, f"No pude leer la foto {index + 1}: {exc}") from exc
            job_params = ngn.build_job_params(
                params, tonal, body.tone_map,
                source_url=f"/static/uploads/{work.name}",
                style_urls=style_urls, width=width, height=height,
            )
            job = await create_job("flux_image", job_params["prompt"], job_params)
            await dispatch_generation(job["id"], "flux_image", job_params, None)
            items.append({
                "index": index + 1,
                "job_id": job["id"],
                "status": "queued",
                "progress": 0,
                "message": "En cola",
                "source_url": f"/static/uploads/{work.name}",
                "original_url": "",
                "result_url": "",
                "error": "",
            })
        batch = {
            "id": batch_id,
            "profile_id": profile["id"],
            "params": params,
            "tonal": tonal,
            "tone_map": bool(body.tone_map),
            "references_used": len(style_urls),
            "warnings": warnings,
            "items": items,
        }
        _BATCHES[batch_id] = batch
        _summary(batch)
        _save_batch(batch)
        task = asyncio.create_task(_watch(batch))
        _WATCHERS.add(task)
        task.add_done_callback(_WATCHERS.discard)
        return batch

    async def _watch(batch: dict) -> None:
        for item in batch["items"]:
            try:
                await _finish_item(batch, item)
            except Exception as exc:
                logger.exception("NGN tanda %s foto %s", batch["id"], item["index"])
                item.update(status="failed", error=str(exc) or "Error al terminar la foto.")
            _summary(batch)
            _save_batch(batch)

    async def _finish_item(batch: dict, item: dict) -> None:
        while True:
            job = await find_job(item["job_id"])
            if job:
                item["progress"] = int(job.get("progress") or 0)
                item["message"] = job.get("message") or item["message"]
                if job.get("status") in _TERMINAL:
                    break
            await asyncio.sleep(1.5)
        if job.get("status") not in {"completed", "done"} or not (job.get("image_url") or "").strip():
            item.update(status="failed", error=(job.get("error") or job.get("message") or "El motor no devolvió imagen.").strip())
            return
        item["original_url"] = job["image_url"]
        item.update(status="processing", message="Ajustando tonos y papel…", progress=96)
        raw = Path(abs_path_from_url(job["image_url"]))
        if not raw.is_file():
            item.update(status="failed", error="No encuentro la imagen generada en disco.")
            return
        dest = upload_dir / f"ngn_{batch['id']}_{item['index']}.png"
        tone = await asyncio.to_thread(ngn.postprocess, raw, dest, batch["params"], batch["tonal"], batch["tone_map"])
        item.update(
            status="done", progress=100, message="Listo",
            result_url=f"/static/uploads/{dest.name}", tone=tone,
        )

    @api_router.get("/ngn/batches/{batch_id}")
    async def ngn_batch(batch_id: str):
        batch = _BATCHES.get(batch_id)
        if batch is None:
            path = _batch_file(batch_id)
            if path.is_file():
                try:
                    return json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    pass
            raise HTTPException(404, "Esa tanda no existe.")
        for item in batch["items"]:
            if item["status"] in {"queued", "running"}:
                job = await find_job(item["job_id"])
                if job:
                    item["progress"] = int(job.get("progress") or 0)
                    item["message"] = job.get("message") or item["message"]
                    if job.get("status") == "running":
                        item["status"] = "running"
        return _summary(batch)
