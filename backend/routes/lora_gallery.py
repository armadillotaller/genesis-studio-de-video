"""Galería de LoRAs: ficha (miniatura + efecto), notas y miniatura subida a mano."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Awaitable, Callable, Optional

import httpx
from fastapi import File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

import lora_gallery
import lora_inspector

_MEDIA = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


class LoraNoteBody(BaseModel):
    name: str
    label: str = ""
    description: str = ""
    kinds: list[str] = []


def register_lora_gallery_routes(
    api_router,
    *,
    list_lora_names: Callable[[], Awaitable[list[str]]],
    comfy_base_url: Callable[[], str],
    extra_roots: Callable[[], list[Path]] = lambda: [],
) -> None:
    @api_router.get("/loras/gallery")
    async def loras_gallery(objetivo: Optional[str] = None, foto_tipo: str = "", serie: str = "una"):
        """Con `objetivo`, solo las LoRAs que sirven para esa tarea; el resto va en `hidden` con el motivo."""
        names = list(await list_lora_names())
        in_comfy = True
        if not names:
            in_comfy = False
            items = await asyncio.to_thread(lora_inspector.scan_lora_library)
            names = [it["filename"] for it in items if it.get("filename")]
        roots = list(extra_roots())
        gallery = await asyncio.to_thread(
            lora_gallery.build_gallery,
            names,
            extra_roots=roots,
            objetivo=objetivo,
            foto_tipo=foto_tipo,
            serie=serie,
        )
        for item in gallery["items"] + gallery["hidden"]:
            item["in_comfy"] = in_comfy
        return {**gallery, "in_comfy": in_comfy, "kinds": lora_gallery.KINDS}

    @api_router.put("/loras/notes")
    async def loras_save_note(body: LoraNoteBody):
        try:
            entry = lora_gallery.save_note(
                body.name, label=body.label, description=body.description, kinds=body.kinds
            )
        except ValueError as e:
            raise HTTPException(400, str(e))
        return {"ok": True, **entry}

    @api_router.post("/loras/preview-upload")
    async def loras_preview_upload(name: str = Form(...), file: UploadFile = File(...)):
        data = await file.read()
        try:
            dest = lora_gallery.save_preview(name, data)
        except ValueError as e:
            raise HTTPException(400, str(e))
        return {"ok": True, "file": dest.name}

    @api_router.delete("/loras/preview-upload")
    async def loras_preview_delete(name: str):
        return {"ok": True, "removed": lora_gallery.clear_preview(name)}

    @api_router.get("/loras/thumb")
    async def loras_thumb(name: str, v: Optional[int] = None):
        """Miniatura: la que subes > foto junto al .safetensors > vista previa de ComfyUI."""
        headers = {"Cache-Control": "no-cache"}
        custom = lora_gallery.custom_preview_path(name)
        if custom:
            return FileResponse(custom, media_type=_MEDIA.get(custom.suffix.lower(), "image/png"), headers=headers)
        basename = str(name).replace("\\", "/").rsplit("/", 1)[-1]
        if basename and not basename.lower().endswith(".safetensors"):
            basename += ".safetensors"
        sibling = lora_inspector.locate_lora_example(basename, list(extra_roots()))
        if sibling:
            return FileResponse(sibling, media_type=_MEDIA.get(sibling.suffix.lower(), "image/png"), headers=headers)
        base = (comfy_base_url() or "").rstrip("/")
        if base:
            try:
                async with httpx.AsyncClient(timeout=4.0) as cli:
                    for path in lora_gallery.comfy_preview_candidates(name):
                        r = await cli.get(base + path)
                        ctype = (r.headers.get("content-type") or "").split(";")[0]
                        if r.status_code == 200 and ctype.startswith("image/") and r.content:
                            return Response(content=r.content, media_type=ctype, headers=headers)
            except Exception:
                pass
        raise HTTPException(404, "Esta LoRA no tiene miniatura")
