"""Zona corporal: máscaras automáticas y comprobación operativa."""
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path
from typing import Any

import httpx

from identity_face_auto import COMFYUI_PYTHON_CANDIDATES, MIN_VISIBLE_CHANGE_SCORE, compute_visible_change_score

logger = logging.getLogger(__name__)

BODY_PARTS = ("face", "chest", "torso", "full_body")
SELECTION_METHODS = ("auto", "manual_assisted")

BODY_PART_DEFAULTS: dict[str, dict[str, Any]] = {
    "face": {"denoise": 0.55, "label": "Rostro", "composition": 0.70},
    "chest": {"denoise": 0.60, "label": "Pecho", "composition": 0.65},
    "torso": {"denoise": 0.65, "label": "Torso", "composition": 0.65},
    "full_body": {"denoise": 0.72, "label": "Cuerpo completo", "composition": 0.60},
}

MIN_ZONE_MASK_PIXELS = 64


def _comfyui_python() -> Path | None:
    for py in COMFYUI_PYTHON_CANDIDATES:
        if py.is_file():
            return py
    return None


def _zone_mask_helper() -> Path:
    return Path(__file__).resolve().parent / "scripts" / "_zone_mask_helper.py"


def generate_zone_mask_png(
    image_path: Path,
    body_part: str,
    out_path: Path,
    manual_rect: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Genera máscara automática (± rect manual) para la zona en imagen base."""
    part = (body_part or "torso").strip().lower()
    if part not in BODY_PARTS:
        raise ValueError(f"Parte corporal no válida: {body_part}")

    py = _comfyui_python()
    helper = _zone_mask_helper()
    if not py or not helper.is_file():
        raise RuntimeError("Helper de máscara de zona no disponible (Python ComfyUI).")
    if not image_path.is_file():
        raise ValueError("Imagen base no encontrada.")

    rect_json = json.dumps(manual_rect) if manual_rect else ""
    cmd = [str(py), str(helper), str(image_path), part]
    if rect_json:
        cmd.append(rect_json)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    except Exception as e:
        raise RuntimeError(f"zone mask helper failed: {e}") from e

    lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
    if r.returncode != 0 or not lines:
        raise RuntimeError(
            f"No se pudo generar máscara para {part}. "
            f"{(r.stderr or r.stdout or '')[:300]}"
        )
    try:
        data = json.loads(lines[-1])
    except json.JSONDecodeError as e:
        raise RuntimeError(f"zone mask parse error: {e}") from e
    if data.get("error"):
        raise ValueError(
            f"No se detectó zona «{part}» en la imagen base. "
            "Prueba manual asistido o otra foto."
        )

    src_mask = Path(data["mask_path"])
    if not src_mask.is_file():
        raise RuntimeError("Helper no devolvió máscara en disco.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(src_mask.read_bytes())
    try:
        src_mask.unlink(missing_ok=True)
    except OSError:
        pass

    white = int(data.get("white_pixels") or 0)
    if white < MIN_ZONE_MASK_PIXELS:
        raise ValueError(f"Zona «{part}» demasiado pequeña ({white} px). Ajusta selección manual.")

    return {
        "body_part": part,
        "white_pixels": white,
        "bbox": data.get("bbox"),
        "face_detected": data.get("face_detected"),
        "detector": data.get("detector"),
        "selection_method": "manual_assisted" if manual_rect else "auto",
    }


async def check_body_zone_operational(comfy_url: str) -> dict[str, Any]:
    """Comprueba inpaint + IP-Adapter + helper de máscara."""
    base = (comfy_url or "").strip().rstrip("/")
    nodes_needed = ("easy ipadapterApply", "CheckpointLoaderSimple", "SetLatentNoiseMask")
    nodes_present: dict[str, bool] = {n: False for n in nodes_needed}
    comfy_ok = False
    human_seg = False
    if base:
        try:
            async with httpx.AsyncClient(timeout=8.0) as cli:
                r = await cli.get(f"{base}/object_info")
                if r.status_code == 200:
                    comfy_ok = True
                    data = r.json()
                    for n in nodes_needed:
                        nodes_present[n] = n in data
                    human_seg = "easy humanSegmentation" in data
        except Exception as e:
            logger.warning("check_body_zone_operational: %s", e)

    helper_ok = _comfyui_python() is not None and _zone_mask_helper().is_file()
    workflow_path = Path(__file__).parent / "workflows" / "identity_body_zone_replace.json"
    workflow_ok = workflow_path.is_file()
    operational = bool(comfy_ok and all(nodes_present.values()) and helper_ok and workflow_ok)
    block_reason = None
    if not comfy_ok:
        block_reason = "ComfyUI no responde."
    elif not workflow_ok:
        block_reason = "Falta workflow identity_body_zone_replace.json."
    elif not all(nodes_present.values()):
        missing = [k for k, v in nodes_present.items() if not v]
        block_reason = f"Faltan nodos ComfyUI: {', '.join(missing)}"
    elif not helper_ok:
        block_reason = "Helper de máscara de zona no disponible."

    return {
        "operational": operational,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": workflow_ok,
        "nodes_present": nodes_present,
        "human_segmentation_available": human_seg,
        "zone_mask_helper_available": helper_ok,
        "body_parts": list(BODY_PARTS),
        "block_reason": block_reason,
    }


__all__ = [
    "BODY_PARTS",
    "BODY_PART_DEFAULTS",
    "MIN_VISIBLE_CHANGE_SCORE",
    "MIN_ZONE_MASK_PIXELS",
    "SELECTION_METHODS",
    "check_body_zone_operational",
    "compute_visible_change_score",
    "generate_zone_mask_png",
]
