"""Rutas y motor de cola espejo de edad (batch + vídeo)."""
from __future__ import annotations

import asyncio
import logging
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

from fastapi import BackgroundTasks, HTTPException

import comfyui_maintenance as cum
import engines
from schemas.evolution import (
    AgeMirrorSubjectPreviewRequest,
    CharacterEvolutionBatchRequest,
    CharacterEvolutionRequest,
    CharacterEvolutionVideoRequest,
)

logger = logging.getLogger(__name__)


@dataclass
class AgeMirrorDeps:
    db: Any
    upload_dir: Path
    video_dir: Path
    job_out_model: type
    reconcile_stale_job: Callable[..., Awaitable[dict]]
    prepare_character_evolution_params: Callable[..., Awaitable[dict]]
    create_job: Callable[..., Awaitable[dict]]
    run_generation: Callable[..., Awaitable[None]]
    update_job: Callable[..., Awaitable[None]]
    fail_job: Callable[..., Awaitable[None]]
    require_comfyui: Callable[..., Awaitable[None]]
    reload_engine_from_db: Callable[..., Awaitable[None]]
    abs_path_from_url: Callable[[str], str]
    resolve_batch_item_settings: Callable[[str, dict], dict]
    downscale_age_mirror_assets: Callable[[dict], None]
    age_mirror_segmentation_available: Callable[[], bool]


_ctx: AgeMirrorDeps | None = None
_age_mirror_batch_locks: set[str] = set()


def _d() -> AgeMirrorDeps:
    if _ctx is None:
        raise RuntimeError("age_mirror routes not registered")
    return _ctx


async def _sync_age_mirror_batch_from_jobs(batch: dict) -> dict:
    import age_mirror_batch_engine as amb

    for item in batch.get("items") or []:
        job_id = item.get("job_id")
        if not job_id:
            continue
        doc = await _d().db.jobs.find_one({"id": job_id})
        if not doc:
            continue
        doc = await _d().reconcile_stale_job(doc)
        st = doc.get("status") or item.get("status")
        item["status"] = st
        err = (doc.get("error") or doc.get("message") or item.get("error") or "").strip()
        if st == "failed" and not err:
            err = "Generación fallida sin detalle — revisa la consola de ComfyUI."
        item["error"] = err or None
        out = (doc.get("image_url") or "").strip()
        if st == "completed" and out:
            item["image_url"] = out
        elif st == "failed":
            item["image_url"] = None
    return amb.summarize_batch(batch)


async def _ensure_comfyui_for_batch_item(item_index: int) -> None:
    """Entre fotos de una serie: liberar VRAM y esperar si ComfyUI se cayó."""
    base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")
    if await cum.is_reachable(base):
        await cum.prepare_vram_before_job(base, wait_sec=6.0, interrupt_first=True)
    elif item_index > 0:
        logger.warning("[AGE_MIRROR] ComfyUI no responde antes de foto %s — esperando…", item_index + 1)
    if await cum.is_reachable(base):
        return
    recovered = await cum.wait_until_reachable(
        base,
        max_wait_sec=150,
        poll_sec=5.0,
        try_restart=True,
    )
    if not recovered:
        raise HTTPException(
            422,
            detail={
                "code": "character_evolution_requires_comfyui",
                "message": (
                    "ComfyUI dejó de responder (suele ser falta de VRAM tras varias fotos). "
                    "Abre la ventana ComfyUI, pulsa «Unload models» o reinicia con Abrir-Génesis.bat "
                    "y vuelve a lanzar la serie."
                ),
                "comfyui_url": base or None,
            },
        )


async def _run_age_mirror_batch_item(
    batch_id: str,
    idx: int,
    source_url: str,
    settings: dict,
    batch_total: int,
    job_ids: list[str],
) -> None:
    import age_mirror_batch_engine as amb

    item_settings = _d().resolve_batch_item_settings(source_url, settings)
    item_settings.setdefault("quality_mode", settings.get("quality_mode") or "quality")
    req = CharacterEvolutionRequest(image_url=source_url, **item_settings)
    params = await _d().prepare_character_evolution_params(req)
    if batch_total > 1:
        params["age_mirror_max_side"] = min(int(params.get("age_mirror_max_side") or 1024), 1024)
        params["age_mirror_expected_sec"] = max(int(params.get("age_mirror_expected_sec") or 720), 1200)
        _d().downscale_age_mirror_assets(params)
    params["_age_mirror_batch_id"] = batch_id
    params["_age_mirror_batch_index"] = idx
    meta = params.setdefault("_photo_meta", {})
    meta["age_mirror_batch_id"] = batch_id
    meta["age_mirror_batch_index"] = idx
    meta["age_mirror_batch_total"] = batch_total
    if item_settings.get("_batch_scope_auto"):
        meta["batch_scope_auto"] = item_settings["_batch_scope_auto"]

    job = await _d().create_job("character_evolution", params["prompt"], params)
    job_ids.append(job["id"])
    amb.update_item(batch_id, idx, job_id=job["id"], status="running", error=None, image_url=None)
    amb.update_batch(batch_id, current_index=idx, job_ids=job_ids)

    await _d().run_generation(job["id"], "character_evolution", params)

    doc = await _d().db.jobs.find_one({"id": job["id"]}) or {}
    st = doc.get("status") or "failed"
    out = (doc.get("image_url") or "").strip()
    err = (doc.get("error") or doc.get("message") or "").strip()
    if st == "failed" and not err:
        err = "Generación fallida sin detalle — revisa la consola de ComfyUI."
    amb.update_item(
        batch_id,
        idx,
        status=st,
        image_url=out if st == "completed" and out else None,
        error=err or None,
    )
    if st != "completed":
        raise RuntimeError(err or "Generación fallida")


async def _run_age_mirror_batch(batch_id: str, *, resume: bool = False) -> None:
    import age_mirror_batch_engine as amb

    if batch_id in _age_mirror_batch_locks:
        return
    _age_mirror_batch_locks.add(batch_id)
    try:
        batch = amb.load_batch(batch_id)
        if not batch:
            return
        amb.update_batch(batch_id, status="generating")
        settings = dict(batch.get("settings") or {})
        settings["quality_mode"] = "fast"
        amb.update_batch(batch_id, settings=settings)
        job_ids: list[str] = list(batch.get("job_ids") or [])
        comfy_base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")

        for item in batch.get("items") or []:
            live = amb.load_batch(batch_id)
            if live and (live.get("status") or "") in {"paused", "cancelled"}:
                logger.info("[AGE_MIRROR] serie %s detenida (%s)", batch_id[:8], live.get("status"))
                break

            idx = int(item.get("index", 0))
            item_st = (item.get("status") or "pending").strip()
            if resume and item_st == "completed":
                continue
            if resume and item_st in {"running", "failed"}:
                amb.update_item(
                    batch_id,
                    idx,
                    status="pending",
                    error="Reintentando…" if item_st == "failed" else "Reintentando tras reinicio…",
                    job_id=None,
                    image_url=None,
                )
                item_st = "pending"

            source_url = (item.get("source_url") or "").strip()
            if not source_url:
                amb.update_item(batch_id, idx, status="failed", error="URL de imagen vacía")
                continue

            item_ok = False
            last_err = ""
            for attempt in range(3):
                try:
                    await _ensure_comfyui_for_batch_item(idx)
                    await _run_age_mirror_batch_item(
                        batch_id,
                        idx,
                        source_url,
                        settings,
                        int(batch.get("total") or 0),
                        job_ids,
                    )
                    item_ok = True
                    break
                except HTTPException as e:
                    last_err = cum.format_exception_message(e)
                    if attempt < 2 and cum.is_comfy_disconnect_error(e):
                        logger.warning(
                            "[AGE_MIRROR] foto %s falló por ComfyUI — reintento %s/3",
                            idx + 1,
                            attempt + 2,
                        )
                        await cum.free_vram(comfy_base, wait_sec=8.0)
                        await cum.wait_until_reachable(comfy_base, max_wait_sec=120, try_restart=True)
                        continue
                    amb.update_item(batch_id, idx, status="failed", error=last_err)
                    break
                except Exception as e:
                    last_err = cum.format_exception_message(e)
                    retry = attempt < 2 and (
                        cum.is_comfy_disconnect_error(e)
                        or not last_err
                        or "timeout" in last_err.lower()
                        or "comfyui" in last_err.lower()
                    )
                    if retry:
                        logger.warning(
                            "[AGE_MIRROR] foto %s error — reintento %s/3: %s",
                            idx + 1,
                            attempt + 2,
                            last_err[:120],
                        )
                        await cum.free_vram(comfy_base, wait_sec=8.0)
                        await cum.wait_until_reachable(comfy_base, max_wait_sec=120, try_restart=True)
                        continue
                    amb.update_item(batch_id, idx, status="failed", error=last_err)
                    break

            if not item_ok and last_err and cum.is_comfy_disconnect_error(RuntimeError(last_err)):
                if not await cum.wait_until_reachable(comfy_base, max_wait_sec=45, try_restart=False):
                    amb.update_batch(
                        batch_id,
                        status="paused",
                    )
                    amb.update_item(
                        batch_id,
                        idx,
                        status="failed",
                        error=last_err,
                    )
                    logger.warning(
                        "[AGE_MIRROR] serie %s pausada — ComfyUI caído tras foto %s",
                        batch_id[:8],
                        idx + 1,
                    )
                    break

            # VRAM: _run_generation ya libera en finally; pausa entre fotos en GPU 8 GB.
            if item_ok:
                await cum.free_vram(comfy_base, wait_sec=6.0)
                await asyncio.sleep(4.0)

        final = amb.load_batch(batch_id)
        if final:
            amb.save_batch(amb.summarize_batch(final))
    finally:
        _age_mirror_batch_locks.discard(batch_id)


async def _generate_character_evolution_batch(
    req: CharacterEvolutionBatchRequest,
    background: BackgroundTasks,
):
    """Cola espejo de edad: hasta 50 fotos, una tras otra (dejar el PC toda la noche)."""
    import age_mirror_batch_engine as amb

    await _d().reload_engine_from_db()

    if req.current_age is None or req.target_age is None:
        raise HTTPException(
            422,
            detail={
                "code": "age_mirror_ages_required",
                "message": "Indica edad actual y edad objetivo para la serie.",
            },
        )

    import character_evolution as cev

    urls = [u.strip() for u in req.image_urls if (u or "").strip()]
    if not urls:
        raise HTTPException(400, "No hay imágenes en la serie.")
    if len(urls) > amb.MAX_BATCH_SIZE:
        raise HTTPException(
            422,
            detail={
                "code": "age_mirror_batch_too_large",
                "message": f"Máximo {amb.MAX_BATCH_SIZE} fotos por serie.",
            },
        )

    for url in urls:
        p = Path(_d().abs_path_from_url(url))
        if not p.is_file():
            raise HTTPException(400, f"Imagen no encontrada: {url}")

    await _d().require_comfyui(
        "character_evolution_requires_comfyui",
        "Espejo de edad en serie requiere ComfyUI activo. Abre Abrir-Génesis.bat.",
    )

    settings = req.model_dump(exclude={"image_urls", "title"})
    import character_evolution as cev

    settings["quality_mode"] = cev.normalize_age_mirror_quality(settings.get("quality_mode"))
    # Series largas: bajar a rápido para no tumbar VRAM; 1–3 fotos respetan el modo elegido.
    if len(urls) > 3 and settings["quality_mode"] == "ultra":
        settings["quality_mode"] = "quality"

    batch = amb.create_batch(title=req.title, image_urls=urls, settings=settings)
    background.add_task(_run_age_mirror_batch, batch["id"])

    print(
        "[AGE_MIRROR] batch queued",
        {"batch_id": batch["id"], "count": len(urls), "current_age": req.current_age, "target_age": req.target_age},
        flush=True,
    )
    return {
        "batch_id": batch["id"],
        "title": batch["title"],
        "status": "queued",
        "total": len(urls),
        "current_age": req.current_age,
        "target_age": req.target_age,
        "message": f"Serie en cola: {len(urls)} fotos. Puedes cerrar esta pantalla; sigue en segundo plano.",
    }


async def _get_age_mirror_batch(batch_id: str):
    import age_mirror_batch_engine as amb

    batch = amb.load_batch(batch_id)
    if not batch:
        raise HTTPException(404, "Serie no encontrada.")
    return await _sync_age_mirror_batch_from_jobs(batch)


async def _pause_age_mirror_batch(batch_id: str, *, reason: str = "Pausado por el usuario.") -> dict:
    """Detiene la serie en curso sin borrar fotos pendientes."""
    import age_mirror_batch_engine as amb

    batch = amb.load_batch(batch_id)
    if not batch:
        raise HTTPException(404, "Serie no encontrada.")
    base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")

    for item in batch.get("items") or []:
        idx = int(item.get("index", 0))
        if (item.get("status") or "") == "completed":
            continue
        job_id = item.get("job_id")
        if job_id:
            doc = await _d().db.jobs.find_one({"id": job_id}) or {}
            if (doc.get("status") or "") in {"running", "queued"}:
                await _d().fail_job(job_id, reason, params=doc.get("params"))
        if (item.get("status") or "") in {"running", "queued"}:
            amb.update_item(
                batch_id,
                idx,
                status="pending",
                error=reason,
                job_id=None,
                image_url=None,
            )

    await cum.interrupt_running(base)
    await cum.free_vram(base, wait_sec=3.0)
    amb.update_batch(batch_id, status="paused")
    fresh = amb.load_batch(batch_id) or batch
    return await _sync_age_mirror_batch_from_jobs(fresh)

async def _prep_comfyui_and_run_age_mirror_batch(batch_id: str) -> None:
    """Liberar VRAM en segundo plano y reanudar serie (no bloquea la API)."""
    base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")
    await cum.interrupt_running(base)
    await cum.free_vram(base, wait_sec=6.0)
    await _run_age_mirror_batch(batch_id, resume=True)


async def _unlock_age_mirror_batch(batch_id: str, background: BackgroundTasks):
    """Interrumpe ComfyUI, marca jobs colgados como fallidos y reanuda la serie."""
    import age_mirror_batch_engine as amb

    batch = amb.load_batch(batch_id)
    if not batch:
        raise HTTPException(404, "Serie no encontrada.")

    settings = dict(batch.get("settings") or {})
    settings["quality_mode"] = "fast"
    amb.update_batch(batch_id, settings=settings)

    for item in batch.get("items") or []:
        idx = int(item.get("index", 0))
        if (item.get("status") or "") == "completed":
            continue
        job_id = item.get("job_id")
        if job_id:
            doc = await _d().db.jobs.find_one({"id": job_id}) or {}
            if (doc.get("status") or "") in {"running", "queued"}:
                await _d().fail_job(
                    job_id,
                    "Cola desbloqueada — reintentando en modo rápido…",
                    params=doc.get("params"),
                )
        amb.update_item(
            batch_id,
            idx,
            status="pending",
            error="Reintentando tras desbloqueo…",
            job_id=None,
            image_url=None,
        )

    _age_mirror_batch_locks.discard(batch_id)
    amb.update_batch(batch_id, status="generating")
    background.add_task(_prep_comfyui_and_run_age_mirror_batch, batch_id)
    fresh = amb.load_batch(batch_id) or batch
    return await _sync_age_mirror_batch_from_jobs(fresh)


async def _sync_age_mirror_video_from_jobs(batch: dict) -> dict:
    import age_mirror_video_engine as amv

    items = batch.get("items") or []
    if not items:
        return amv.summarize_batch(batch)
    job_ids = [it.get("job_id") for it in items if it.get("job_id")]
    if not job_ids:
        return amv.summarize_batch(batch)
    cursor = _d().db.jobs.find({"id": {"$in": job_ids}}, {"_id": 0})
    by_id = {j["id"]: j async for j in cursor}
    for it in items:
        jid = it.get("job_id")
        if not jid or jid not in by_id:
            continue
        doc = by_id[jid]
        st = doc.get("status") or it.get("status")
        out = (doc.get("image_url") or doc.get("thumbnail_url") or "").strip()
        it["status"] = st
        if out:
            it["image_url"] = out
        if doc.get("error"):
            it["error"] = doc.get("error")
    batch["items"] = items
    amv.save_batch(batch)
    return amv.summarize_batch(batch)


async def _run_age_mirror_video(batch_id: str, parent_job_id: str) -> None:
    import age_mirror_video_engine as amv

    batch = amv.load_batch(batch_id)
    if not batch:
        return
    amv.update_batch(batch_id, status="extracting")
    await _d().update_job(
        parent_job_id,
        status="running",
        stage="extracting",
        message="Extrayendo fotogramas del vídeo…",
        progress=2,
    )

    video_path = Path(_d().abs_path_from_url(batch["video_url"]))
    work_root = amv.VIDEO_BATCH_DIR / batch_id / "work"
    frames_in = work_root / "frames_in"
    frames_out = work_root / "frames_out"
    shutil.rmtree(work_root, ignore_errors=True)

    try:
        meta = amv.probe_video(video_path)
        frame_paths, effective_fps = amv.extract_frames(
            video_path,
            frames_in,
            stride=int(batch.get("frame_stride") or 1),
            max_frames=int(batch.get("max_frames") or amv.DEFAULT_MAX_FRAMES),
        )

        items: list[dict] = []
        for i, fp in enumerate(frame_paths):
            pub_name = f"amvid_{batch_id.replace('-', '')[:10]}_{i:06d}.png"
            dest = _d().upload_dir / pub_name
            shutil.copy2(fp, dest)
            url = f"/static/uploads/{pub_name}"
            items.append(
                {
                    "index": i,
                    "source_url": url,
                    "job_id": None,
                    "status": "pending",
                    "image_url": None,
                    "error": None,
                }
            )

        amv.update_batch(
            batch_id,
            status="generating",
            items=items,
            total=len(items),
            video_meta={**meta, "effective_fps": effective_fps, "frame_count": len(items)},
        )

        settings = dict(batch.get("settings") or {})
        job_ids: list[str] = []
        total = len(items)

        for item in items:
            idx = int(item["index"])
            source_url = (item.get("source_url") or "").strip()
            await _d().update_job(
                parent_job_id,
                stage="processing",
                message=f"Fotograma {idx + 1}/{total} — espejo de edad (mismo motor que fotos)",
                progress=min(94, int((idx / max(total, 1)) * 90) + 5),
            )
            amv.update_batch(batch_id, current_index=idx)
            if not source_url:
                amv.update_item(batch_id, idx, status="failed", error="Frame vacío")
                continue
            try:
                req = CharacterEvolutionRequest(image_url=source_url, **settings)
                params = await _d().prepare_character_evolution_params(req)
                params["_age_mirror_video_batch_id"] = batch_id
                params["_age_mirror_video_frame_index"] = idx
                photo_meta = params.setdefault("_photo_meta", {})
                photo_meta["age_mirror_video_batch_id"] = batch_id
                photo_meta["age_mirror_video_frame_index"] = idx
                photo_meta["age_mirror_video_frame_total"] = total

                job = await _d().create_job("character_evolution", params["prompt"], params)
                job_ids.append(job["id"])
                amv.update_item(batch_id, idx, job_id=job["id"], status="running")
                amv.update_batch(batch_id, job_ids=job_ids)

                await _d().run_generation(job["id"], "character_evolution", params)

                doc = await _d().db.jobs.find_one({"id": job["id"]}) or {}
                st = doc.get("status") or "failed"
                out = (doc.get("image_url") or doc.get("thumbnail_url") or "").strip()
                err = (doc.get("error") or doc.get("message") or "").strip()
                amv.update_item(batch_id, idx, status=st, image_url=out or None, error=err or None)

                if st == "completed" and out:
                    out_path = Path(_d().abs_path_from_url(out))
                    if out_path.is_file():
                        frames_out.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(out_path, frames_out / f"frame_{idx + 1:06d}.png")
            except Exception as e:
                logger.exception("age_mirror_video frame=%s batch=%s", idx, batch_id)
                amv.update_item(batch_id, idx, status="failed", error=str(e))

        processed = sorted(frames_out.glob("frame_*.png"))
        if not processed:
            await _d().update_job(
                parent_job_id,
                status="failed",
                stage="error",
                message="Ningún fotograma se generó correctamente.",
                error="Sin frames de salida",
                progress=100,
            )
            amv.update_batch(batch_id, status="failed")
            return

        await _d().update_job(
            parent_job_id,
            stage="assembling",
            message="Montando vídeo final con ffmpeg…",
            progress=96,
        )
        out_mp4 = _d().video_dir / f"age_mirror_{parent_job_id}.mp4"
        audio_src = video_path if batch.get("preserve_audio", True) else None
        refreshed = amv.load_batch(batch_id) or {}
        eff_fps = float((refreshed.get("video_meta") or {}).get("effective_fps") or 24.0)
        amv.assemble_video(processed, out_mp4, eff_fps, audio_source=audio_src)
        pub_video = f"/static/videos/{out_mp4.name}"

        thumb = ""
        thumb_dest = _d().upload_dir / f"age_mirror_{parent_job_id}_thumb.png"
        shutil.copy2(processed[0], thumb_dest)
        thumb = f"/static/uploads/{thumb_dest.name}"

        amv.update_batch(batch_id, status="completed", output_video_url=pub_video)
        final = amv.load_batch(batch_id)
        if final:
            amv.save_batch(amv.summarize_batch(final))

        await _d().update_job(
            parent_job_id,
            status="completed",
            stage="complete",
            message=f"Vídeo listo — {len(processed)} fotogramas procesados",
            progress=100,
            video_url=pub_video,
            image_url=thumb,
            thumbnail_url=thumb,
        )
    except Exception as e:
        logger.exception("age_mirror_video batch=%s", batch_id)
        await _d().update_job(
            parent_job_id,
            status="failed",
            stage="error",
            message=str(e),
            error=str(e),
            progress=100,
        )
        amv.update_batch(batch_id, status="failed", error=str(e))


async def _generate_character_evolution_video(
    req: CharacterEvolutionVideoRequest,
    background: BackgroundTasks,
):
    """Espejo de edad en vídeo: frame a frame con el mismo motor SDXL + Age Slider."""
    import age_mirror_video_engine as amv

    await _d().reload_engine_from_db()

    if req.current_age is None or req.target_age is None:
        raise HTTPException(
            422,
            detail={
                "code": "age_mirror_ages_required",
                "message": "Indica edad actual y edad objetivo para el vídeo.",
            },
        )

    video_url = (req.video_url or "").strip()
    if not video_url:
        raise HTTPException(400, "Falta el vídeo de entrada.")
    video_path = Path(_d().abs_path_from_url(video_url))
    if not video_path.is_file():
        raise HTTPException(400, f"Vídeo no encontrado: {video_url}")

    try:
        meta = amv.probe_video(video_path)
    except Exception as e:
        raise HTTPException(400, f"No se pudo leer el vídeo (¿ffmpeg instalado?): {e}") from e

    est_frames = int(meta.get("frame_count") or 0)
    stride = int(req.frame_stride or 1)
    if est_frames > 0:
        est_out = min(int(req.max_frames), max(1, est_frames // stride))
    else:
        est_out = int(req.max_frames)

    settings = req.model_dump(
        exclude={"video_url", "title", "frame_stride", "max_frames", "preserve_audio"},
    )
    batch = amv.create_video_batch(
        title=req.title,
        video_url=video_url,
        settings=settings,
        frame_stride=req.frame_stride,
        max_frames=req.max_frames,
        preserve_audio=req.preserve_audio,
    )

    import character_evolution as cev

    cur_age = cev.clamp_age(req.current_age)
    tgt_age = cev.clamp_age(req.target_age)
    clothing_lock = cev.effective_preserve_clothing(
        cur_age,
        tgt_age,
        preserve_clothing=req.preserve_clothing,
    )
    prompt = cev.build_age_mirror_prompt(
        cur_age,
        tgt_age,
        preserve_pose=req.preserve_pose,
        preserve_clothing=clothing_lock,
        adapt_clothing_era=req.adapt_clothing_era or (tgt_age < cur_age and tgt_age <= 17),
        extra_prompt=req.prompt,
        image_path=_d().abs_path_from_url(video_url) if video_url else None,
    )

    params = {
        **settings,
        "video_url": video_url,
        "prompt": prompt,
        "age_mirror_video_batch_id": batch["id"],
        "frame_stride": req.frame_stride,
        "max_frames": req.max_frames,
        "preserve_audio": req.preserve_audio,
        "_photo_meta": {
            "edit_mode": "age_mirror_video",
            "age_mirror_video_batch_id": batch["id"],
            "estimated_frames": est_out,
            "video_duration": meta.get("duration"),
            "source_fps": meta.get("fps"),
            "current_age": cur_age,
            "target_age": tgt_age,
            "evolution_label": "Espejo de edad (vídeo)",
        },
    }

    job = await _d().create_job("character_evolution_video", params["prompt"], params)
    amv.update_batch(batch["id"], parent_job_id=job["id"])
    background.add_task(_run_age_mirror_video, batch["id"], job["id"])

    print(
        "[AGE_MIRROR] video queued",
        {
            "batch_id": batch["id"],
            "job_id": job["id"],
            "stride": req.frame_stride,
            "max_frames": req.max_frames,
            "est_frames": est_out,
        },
        flush=True,
    )
    return {
        "batch_id": batch["id"],
        "job_id": job["id"],
        "title": batch["title"],
        "status": "queued",
        "estimated_frames": est_out,
        "current_age": req.current_age,
        "target_age": req.target_age,
        "message": (
            f"Vídeo en cola: ~{est_out} fotogramas con el mismo motor espejo de edad. "
            "Puede tardar horas según duración y GPU."
        ),
        "job": _d().job_out_model(**job),
    }


async def _get_age_mirror_video(batch_id: str):
    import age_mirror_video_engine as amv

    batch = amv.load_batch(batch_id)
    if not batch:
        raise HTTPException(404, "Vídeo en cola no encontrado.")
    return await _sync_age_mirror_video_from_jobs(batch)

async def resume_interrupted_age_mirror_batches() -> None:
    """Reanudar series interrumpidas (startup)."""
    import age_mirror_batch_engine as amb

    for batch_id in amb.list_resumable_batch_ids():
        logger.info("[AGE_MIRROR] reanudando serie interrumpida: %s", batch_id)
        asyncio.create_task(_run_age_mirror_batch(batch_id, resume=True))


def register_age_mirror_routes(api_router, deps: AgeMirrorDeps) -> None:
    """Monta rutas age-mirror en el router /api."""
    global _ctx
    _ctx = deps

    @api_router.post("/engine/age-mirror/subject-preview")
    async def age_mirror_subject_preview(req: AgeMirrorSubjectPreviewRequest):
        import age_mirror_subject_mask as amsm

        base_path = Path(_d().abs_path_from_url(req.image_url))
        if not base_path.is_file():
            raise HTTPException(400, "Imagen no encontrada.")
        if not _d().age_mirror_segmentation_available():
            raise HTTPException(
                422,
                detail={
                    "code": "age_mirror_segmentation_unavailable",
                    "message": "Contorno automático no disponible (opencv/detector facial).",
                },
            )
        try:
            data = amsm.list_person_subjects(base_path)
        except ValueError as e:
            raise HTTPException(400, detail={"code": "subject_preview_failed", "message": str(e)}) from e
        persons = data.get("persons") or []
        idx = min(max(0, req.target_face_index), max(0, len(persons) - 1)) if persons else 0
        selected = persons[idx] if persons else None
        return {
            **data,
            "selected_index": idx,
            "selected_contour": (selected or {}).get("contour") or [],
            "selected_face_box": (selected or {}).get("face_box"),
        }

    @api_router.post("/generate/character-evolution-batch")
    async def generate_character_evolution_batch(
        background: BackgroundTasks,
        req: CharacterEvolutionBatchRequest,
    ):
        return await _generate_character_evolution_batch(req, background)

    @api_router.get("/age-mirror-batches/{batch_id}")
    async def get_age_mirror_batch(batch_id: str):
        return await _get_age_mirror_batch(batch_id)

    @api_router.post("/age-mirror-batches/{batch_id}/pause")
    async def pause_age_mirror_batch(batch_id: str):
        return await _pause_age_mirror_batch(batch_id)

    @api_router.post("/age-mirror-batches/{batch_id}/unlock")
    async def unlock_age_mirror_batch(batch_id: str, background: BackgroundTasks):
        return await _unlock_age_mirror_batch(batch_id, background)

    @api_router.post("/generate/character-evolution-video")
    async def generate_character_evolution_video(
        background: BackgroundTasks,
        req: CharacterEvolutionVideoRequest,
    ):
        return await _generate_character_evolution_video(req, background)

    @api_router.get("/age-mirror-videos/{batch_id}")
    async def get_age_mirror_video(batch_id: str):
        return await _get_age_mirror_video(batch_id)
