"""API de catálogo y ejecución Illustration Styles (Fooocus + FLUX; ComfyUI opcional)."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from illustration_styles.fooocus_loader import (
    catalog_path,
    get_style_entry,
    load_catalog,
    load_fooocus_styles_by_name,
    resolve_fooocus_json_path,
)
from illustration_styles.prompt_merge import merge_for_style_id

logger = logging.getLogger(__name__)

COMFY_WORKFLOW_DIR = (
    Path(__file__).resolve().parents[1] / "comfyui_workflows" / "illustration_styles"
)


def list_styles_for_api() -> dict[str, Any]:
    cat = load_catalog()
    fooocus_path = resolve_fooocus_json_path()
    fooocus_loaded = bool(load_fooocus_styles_by_name())
    styles_out = []
    for s in cat.get("styles") or []:
        names = s.get("fooocus_style_names") or []
        missing = []
        if s.get("status") == "ready" and fooocus_loaded:
            by_name = load_fooocus_styles_by_name()
            missing = [n for n in names if n not in by_name]
        status = s.get("status") or "ready"
        ui_visible = s.get("ui_visible", True) is not False
        available = status == "ready" and not missing and fooocus_loaded
        styles_out.append(
            {
                **s,
                "ui_visible": ui_visible,
                "available": available,
                "disabled": not available,
                "badge": "pendiente" if status == "pending" else ("" if available else "no disponible"),
                "fooocus_missing": missing,
            }
        )
    return {
        "group": cat.get("group", "Illustration Styles"),
        "source": cat.get("source"),
        "fooocus_json": str(fooocus_path) if fooocus_path else None,
        "fooocus_loaded": fooocus_loaded,
        "comfy_workflow_dir": str(COMFY_WORKFLOW_DIR),
        "styles": styles_out,
    }


def build_flux_params(user_prompt: str, style_id: str | None) -> dict[str, str]:
    """Enriquece prompt/negative para flux-image sin sustituir el texto del usuario."""
    base = (user_prompt or "").strip()
    if not style_id:
        return {"prompt": base, "negative_prompt": ""}

    merged = merge_for_style_id(base, style_id)
    return {
        "prompt": merged["prompt"],
        "negative_prompt": merged.get("negative_prompt") or "",
        "illustration_style_id": style_id,
        "illustration_meta": json.dumps(
            {
                "label": merged.get("label"),
                "fooocus_style_names": merged.get("fooocus_style_names"),
                "source": merged.get("source"),
            },
            ensure_ascii=False,
        ),
    }


def append_negative_for_hf(flux_prompt: str, negative: str) -> str:
    """FLUX Inference API no expone negative clásico; anexar guía breve si está activado."""
    neg = (negative or "").strip()
    if not neg:
        return flux_prompt
    if not _truthy_env("GENESIS_ILLUSTRATION_APPEND_NEGATIVE", True):
        return flux_prompt
    cap = int(os.environ.get("GENESIS_ILLUSTRATION_NEGATIVE_MAX_CHARS", "320"))
    short = neg[:cap] + ("…" if len(neg) > cap else "")
    return f"{flux_prompt}. Avoid: {short}"


def _truthy_env(name: str, default: bool) -> bool:
    v = (os.environ.get(name) or "").strip().lower()
    if not v:
        return default
    return v not in ("0", "false", "no", "off")


async def run_comfy_illustration(
    *,
    user_prompt: str,
    style_id: str,
    image_path: str | None,
    width: int,
    height: int,
) -> dict[str, Any]:
    """Ejecuta workflow illustration_styles en ComfyUI (requiere Easy-Use + checkpoint SDXL)."""
    import engines
    from illustration_styles.comfy_runner import run_illustration_workflow

    if engines.config.mode != "local_comfyui" or not (engines.config.comfyui_url or "").strip():
        raise RuntimeError(
            "Illustration Styles vía ComfyUI requiere motor local_comfyui y COMFYUI_URL."
        )
    entry = get_style_entry(style_id)
    if not entry or entry.get("status") != "ready":
        raise ValueError(f"Estilo no disponible para ComfyUI: {style_id}")

    merged = merge_for_style_id(user_prompt, style_id)
    return await run_illustration_workflow(
        base_url=engines.config.comfyui_url.rstrip("/"),
        user_prompt=merged["prompt"],
        negative_prompt=merged.get("negative_prompt") or "",
        fooocus_style_names=entry.get("fooocus_style_names") or [],
        image_path=image_path,
        width=width,
        height=height,
    )
