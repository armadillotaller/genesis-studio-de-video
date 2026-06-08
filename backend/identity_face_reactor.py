"""Comprobación operativa de ReActor y utilidades para identity_face_reactor."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import httpx

from identity_face_auto import (
    MIN_VISIBLE_CHANGE_SCORE,
    compute_visible_change_score,
    insightface_face_count,
)

logger = logging.getLogger(__name__)

REACTOR_NODE = "ReActorFaceSwap"
SWAP_MODEL_NAME = "inswapper_128.onnx"
SWAP_MODEL_CANDIDATES = (
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/insightface") / SWAP_MODEL_NAME,
    Path(r"D:/ComfyUI_Portable/ComfyUI/models/insightface/models") / SWAP_MODEL_NAME,
)

INSTANTID_NODES = ("easy instantIDApply", "InstantIDFaceAnalysis")
FACEDETAILER_NODES = ("FaceDetailer", "UltralyticsDetectorProvider")
FACEID_NODES = ("IPAdapterFaceID", "IPAdapterUnifiedLoaderFaceID", "IPAdapterInsightFaceLoader")


def swap_model_path() -> Path | None:
    for p in SWAP_MODEL_CANDIDATES:
        if p.is_file():
            return p
    return None


async def _comfy_object_info(comfy_url: str) -> dict[str, Any]:
    base = (comfy_url or "").strip().rstrip("/")
    if not base:
        return {}
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            r = await cli.get(f"{base}/object_info")
            if r.status_code == 200:
                return r.json()
    except Exception as e:
        logger.warning("_comfy_object_info: %s", e)
    return {}


async def check_reactor_operational(comfy_url: str) -> dict[str, Any]:
    """Comprueba nodo ReActorFaceSwap y modelo inswapper en disco."""
    data = await _comfy_object_info(comfy_url)
    comfy_ok = bool(data)
    node_present = REACTOR_NODE in data
    model = swap_model_path()
    model_ok = model is not None
    operational = bool(comfy_ok and node_present and model_ok)
    block_reason = None
    if not comfy_ok:
        block_reason = "ComfyUI no responde."
    elif not node_present:
        block_reason = (
            "ReActor no está instalado en ComfyUI. "
            "Clona ComfyUI-ReActor en custom_nodes/ y reinicia ComfyUI."
        )
    elif not model_ok:
        block_reason = (
            f"Falta modelo de swap ({SWAP_MODEL_NAME}) en "
            "ComfyUI/models/insightface/. Ejecuta install.py de ReActor."
        )
    return {
        "operational": operational,
        "reactor_enabled": operational,
        "node_used": "ReActor" if operational else "",
        "comfyui_reachable": comfy_ok,
        "reactor_node_present": node_present,
        "swap_model_present": model_ok,
        "swap_model_path": str(model) if model else None,
        "block_reason": block_reason,
    }


async def scan_faceswap_nodes(comfy_url: str) -> dict[str, Any]:
    """Inventario de motores de face swap disponibles en ComfyUI."""
    data = await _comfy_object_info(comfy_url)
    comfy_ok = bool(data)
    reactor = REACTOR_NODE in data
    instantid = any(n in data for n in INSTANTID_NODES)
    facedetailer = any(n in data for n in FACEDETAILER_NODES)
    faceid = all(n in data for n in FACEID_NODES)
    return {
        "comfyui_reachable": comfy_ok,
        "reactor_available": reactor,
        "instantid_available": instantid,
        "facedetailer_available": facedetailer,
        "ipadapter_faceid_available": faceid,
        "nodes": {
            "ReActorFaceSwap": reactor,
            "InstantID": instantid,
            "FaceDetailer": facedetailer,
            "IPAdapterFaceID": faceid,
        },
    }


__all__ = [
    "MIN_VISIBLE_CHANGE_SCORE",
    "REACTOR_NODE",
    "SWAP_MODEL_NAME",
    "check_reactor_operational",
    "compute_visible_change_score",
    "insightface_face_count",
    "scan_faceswap_nodes",
    "swap_model_path",
]
