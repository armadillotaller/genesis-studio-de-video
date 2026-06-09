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
FACE_RESTORE_DIR = Path(r"D:/ComfyUI_Portable/ComfyUI/models/facerestore_models")
FACE_RESTORE_CANDIDATES = (
    "codeformer-v0.1.0.pth",
    "GFPGANv1.4.pth",
    "GFPGANv1.3.pth",
    "GPEN-BFR-512.onnx",
)
DEFAULT_REFINE_MODEL = "codeformer-v0.1.0.pth"
REFINE_FACE_RESTORE_VISIBILITY = 0.68
REFINE_CODEFORMER_WEIGHT = 0.55
REFINE_WORKFLOW = "identity_face_reactor_refine.json"

INSTANTID_NODES = ("easy instantIDApply", "InstantIDFaceAnalysis")
FACEDETAILER_NODES = ("FaceDetailer", "UltralyticsDetectorProvider")
FACEID_NODES = ("IPAdapterFaceID", "IPAdapterUnifiedLoaderFaceID", "IPAdapterInsightFaceLoader")


def swap_model_path() -> Path | None:
    for p in SWAP_MODEL_CANDIDATES:
        if p.is_file():
            return p
    return None


def list_face_restore_models() -> list[str]:
    if not FACE_RESTORE_DIR.is_dir():
        return []
    return [name for name in FACE_RESTORE_CANDIDATES if (FACE_RESTORE_DIR / name).is_file()]


def preferred_refine_model() -> str | None:
    present = list_face_restore_models()
    if not present:
        return None
    if DEFAULT_REFINE_MODEL in present:
        return DEFAULT_REFINE_MODEL
    return present[0]


def refine_workflow_path() -> Path:
    return Path(__file__).resolve().parent / "workflows" / REFINE_WORKFLOW


def refine_workflow_ready() -> bool:
    return refine_workflow_path().is_file() and preferred_refine_model() is not None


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


async def check_reactor_refine_available(comfy_url: str) -> dict[str, Any]:
    """Face restore ReActor (CodeFormer/GFPGAN) — sin FaceDetailer obligatorio."""
    reactor_status = await check_reactor_operational(comfy_url)
    data = await _comfy_object_info(comfy_url)
    restore_model = preferred_refine_model()
    restore_models = list_face_restore_models()
    reactor_restore_node = "ReActorRestoreFace" in data
    facedetailer = any(n in data for n in FACEDETAILER_NODES)
    workflow_ok = refine_workflow_ready()
    operational = bool(
        reactor_status.get("operational")
        and restore_model
        and workflow_ok
    )
    block_reason = None
    if not reactor_status.get("operational"):
        block_reason = reactor_status.get("block_reason") or "ReActor no operativo."
    elif not restore_models:
        block_reason = (
            "Faltan modelos face restore en ComfyUI/models/facerestore_models/ "
            "(codeformer o GFPGAN)."
        )
    elif not workflow_ok:
        block_reason = f"Falta workflow {REFINE_WORKFLOW}."
    return {
        "refine_available": operational,
        "reactor_refine_enabled": operational,
        "face_restore_model": restore_model,
        "face_restore_models_present": restore_models,
        "face_restore_visibility_default": REFINE_FACE_RESTORE_VISIBILITY,
        "codeformer_weight_default": REFINE_CODEFORMER_WEIGHT,
        "workflow_used": REFINE_WORKFLOW if operational else None,
        "workflow_ready": workflow_ok,
        "reactor_restore_node_available": reactor_restore_node,
        "facedetailer_available": facedetailer,
        "contour_refine_available": facedetailer,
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
    "DEFAULT_REFINE_MODEL",
    "MIN_VISIBLE_CHANGE_SCORE",
    "REACTOR_NODE",
    "REFINE_CODEFORMER_WEIGHT",
    "REFINE_FACE_RESTORE_VISIBILITY",
    "REFINE_WORKFLOW",
    "SWAP_MODEL_NAME",
    "check_reactor_operational",
    "check_reactor_refine_available",
    "compute_visible_change_score",
    "insightface_face_count",
    "list_face_restore_models",
    "preferred_refine_model",
    "refine_workflow_ready",
    "scan_faceswap_nodes",
    "swap_model_path",
]
