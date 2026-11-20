"""ControlNet de pose para «Tú en otra escena»: fija la postura de la foto de muestra."""
from __future__ import annotations

from typing import Any

POSE_PREPROCESSOR = "DWPreprocessor"
SCENE_DENOISE_WITH_POSE = 0.6
POSE_STRENGTH = 0.85
POSE_END = 0.9


def pick_union_controlnet(controlnets: list[str]) -> str | None:
    """ControlNet Union SDXL (sirve para pose, profundidad y más)."""
    for name in controlnets or []:
        low = name.lower()
        if "union" in low and ("sdxl" in low or "xl" in low or "promax" in low):
            return name
    return None


def _node_title(node: dict) -> str:
    return (node.get("_meta", {}).get("title") or "").lower()


def _find_scene_sampler(workflow: dict) -> tuple[str, str, str] | None:
    """(id KSampler, id lienzo de escena, enlace VAE) si el sampler parte de la escena."""
    canvas_id = next(
        (nid for nid, n in workflow.items()
         if isinstance(n, dict) and n.get("class_type") == "ImageScale" and "scene" in _node_title(n)),
        None,
    )
    if not canvas_id:
        return None
    for sid, node in workflow.items():
        if not isinstance(node, dict) or node.get("class_type") != "KSampler":
            continue
        latent = node.get("inputs", {}).get("latent_image")
        if not isinstance(latent, list):
            continue
        enc = workflow.get(str(latent[0]))
        if not isinstance(enc, dict) or enc.get("class_type") != "VAEEncode":
            continue
        pixels = enc.get("inputs", {}).get("pixels")
        if isinstance(pixels, list) and str(pixels[0]) == canvas_id:
            return sid, canvas_id, enc["inputs"].get("vae")
    return None


def inject_pose_controlnet(
    workflow: dict,
    controlnet_name: str,
    preprocessor_inputs: dict[str, Any] | None = None,
    strength: float = POSE_STRENGTH,
    end_percent: float = POSE_END,
) -> bool:
    """Añade pose (DWPose) + ControlNet Union delante del KSampler de la escena."""
    found = _find_scene_sampler(workflow)
    if not found:
        return False
    sampler_id, canvas_id, vae_link = found
    sampler = workflow[sampler_id]["inputs"]

    pre_inputs = {
        "image": [canvas_id, 0],
        "detect_hand": "enable",
        "detect_body": "enable",
        "detect_face": "enable",
        "resolution": 1024,
    }
    pre_inputs.update(preprocessor_inputs or {})

    workflow["900"] = {
        "class_type": "ControlNetLoader",
        "_meta": {"title": "Scene Pose ControlNet"},
        "inputs": {"control_net_name": controlnet_name},
    }
    workflow["901"] = {
        "class_type": "SetUnionControlNetType",
        "_meta": {"title": "Scene Pose Type"},
        "inputs": {"control_net": ["900", 0], "type": "openpose"},
    }
    workflow["902"] = {
        "class_type": POSE_PREPROCESSOR,
        "_meta": {"title": "Scene Pose Detect"},
        "inputs": pre_inputs,
    }
    apply_inputs = {
        "positive": sampler["positive"],
        "negative": sampler["negative"],
        "control_net": ["901", 0],
        "image": ["902", 0],
        "strength": float(strength),
        "start_percent": 0.0,
        "end_percent": float(end_percent),
    }
    if isinstance(vae_link, list):
        apply_inputs["vae"] = vae_link
    workflow["903"] = {
        "class_type": "ControlNetApplyAdvanced",
        "_meta": {"title": "Scene Pose Apply"},
        "inputs": apply_inputs,
    }
    sampler["positive"] = ["903", 0]
    sampler["negative"] = ["903", 1]
    return True


def preprocessor_defaults(object_info: dict) -> dict[str, Any]:
    """Valores válidos de DWPreprocessor según la versión instalada."""
    req = (object_info.get(POSE_PREPROCESSOR) or {}).get("input", {})
    fields = {**req.get("required", {}), **req.get("optional", {})}
    out: dict[str, Any] = {}

    def _options(spec):
        if isinstance(spec, list) and spec:
            first = spec[0]
            if isinstance(first, list):
                return first
            if first == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
                return spec[1].get("options") or []
        return []

    for key, prefer in (
        ("bbox_detector", "yolox_l.onnx"),
        ("pose_estimator", "dw-ll_ucoco_384_bs5.torchscript.pt"),
        ("scale_stick_for_xinsr_cn", "enable"),
    ):
        opts = _options(fields.get(key))
        if opts:
            out[key] = prefer if prefer in opts else opts[0]
    return out
