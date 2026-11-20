"""Arreglo automático de caras (Impact Pack FaceDetailer) en las fotos SDXL."""
from __future__ import annotations

from typing import Any

FACE_DETAILER = "FaceDetailer"
DETECTOR_PROVIDER = "UltralyticsDetectorProvider"
PREFERRED_DETECTORS = ("bbox/face_yolov8m.pt", "bbox/face_yolov8s.pt", "bbox/face_yolov8n.pt")
DENOISE_AFTER_SWAP = 0.3
DENOISE_DEFAULT = 0.4


def _spec_default(spec: Any) -> Any:
    """Valor por defecto de una entrada de /object_info."""
    if not isinstance(spec, list) or not spec:
        return None
    kind = spec[0]
    opts = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
    if isinstance(kind, list):
        return opts.get("default", kind[0] if kind else None)
    if kind == "COMBO":
        options = opts.get("options") or []
        return opts.get("default", options[0] if options else None)
    if kind in {"INT", "FLOAT", "BOOLEAN", "STRING"}:
        return opts.get("default", {"INT": 0, "FLOAT": 0.0, "BOOLEAN": False, "STRING": ""}[kind])
    return None


def _combo_options(spec: Any) -> list:
    if isinstance(spec, list) and spec:
        if isinstance(spec[0], list):
            return spec[0]
        if spec[0] == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
            return spec[1].get("options") or []
    return []


def pick_detector(provider_info: dict) -> str | None:
    req = (provider_info.get(DETECTOR_PROVIDER) or {}).get("input", {}).get("required", {})
    opts = _combo_options(req.get("model_name"))
    for name in PREFERRED_DETECTORS:
        if name in opts:
            return name
    return next((o for o in opts if "face" in str(o).lower()), None)


def _find_chain(workflow: dict) -> dict | None:
    """KSampler principal, checkpoint y el nodo que alimenta el SaveImage."""
    save_id = next(
        (nid for nid, n in workflow.items() if isinstance(n, dict) and n.get("class_type") == "SaveImage"),
        None,
    )
    ckpt_id = next(
        (nid for nid, n in workflow.items() if isinstance(n, dict) and n.get("class_type") == "CheckpointLoaderSimple"),
        None,
    )
    sampler_id = next(
        (nid for nid, n in workflow.items() if isinstance(n, dict) and n.get("class_type") == "KSampler"),
        None,
    )
    if not (save_id and ckpt_id and sampler_id):
        return None
    image_link = workflow[save_id].get("inputs", {}).get("images")
    if not isinstance(image_link, list):
        return None
    has_swap = any(
        isinstance(n, dict) and str(n.get("class_type", "")).startswith("ReActor")
        for n in workflow.values()
    )
    return {
        "save": save_id, "ckpt": ckpt_id, "sampler": sampler_id,
        "image": image_link, "has_swap": has_swap,
    }


def inject_face_detailer(workflow: dict, fd_info: dict, detector: str) -> dict | None:
    """Mete FaceDetailer justo antes del SaveImage. Devuelve resumen o None."""
    chain = _find_chain(workflow)
    spec = (fd_info.get(FACE_DETAILER) or {}).get("input", {})
    required = spec.get("required") or {}
    if not chain or not required:
        return None
    sampler = workflow[chain["sampler"]]["inputs"]
    links = {
        "image": chain["image"],
        "model": sampler.get("model"),
        "clip": [chain["ckpt"], 1],
        "vae": [chain["ckpt"], 2],
        "positive": sampler.get("positive"),
        "negative": sampler.get("negative"),
        "bbox_detector": ["910", 0],
    }
    denoise = DENOISE_AFTER_SWAP if chain["has_swap"] else DENOISE_DEFAULT
    wanted = {
        "guide_size": 512,
        "max_size": 1024,
        "steps": 20,
        "cfg": float(sampler.get("cfg") or 6.0),
        "sampler_name": sampler.get("sampler_name") or "dpmpp_2m",
        "scheduler": sampler.get("scheduler") or "karras",
        "denoise": denoise,
        "bbox_threshold": 0.5,
        "bbox_crop_factor": 3.0,
        "feather": 5,
        "seed": 0,
    }
    inputs: dict[str, Any] = {}
    for key, field in required.items():
        if key in links:
            if links[key] is None:
                return None
            inputs[key] = links[key]
        elif key in wanted:
            inputs[key] = wanted[key]
        else:
            default = _spec_default(field)
            if default is None:
                return None
            inputs[key] = default
    workflow["910"] = {
        "class_type": DETECTOR_PROVIDER,
        "_meta": {"title": "Face Detector"},
        "inputs": {"model_name": detector},
    }
    workflow["911"] = {
        "class_type": FACE_DETAILER,
        "_meta": {"title": "Face Detailer"},
        "inputs": inputs,
    }
    workflow[chain["save"]]["inputs"]["images"] = ["911", 0]
    return {"detector": detector, "denoise": denoise, "after_swap": chain["has_swap"]}
