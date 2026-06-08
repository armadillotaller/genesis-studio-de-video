"""
series_batch_engine.py — Génesis Studio
Generación de series de imágenes con continuidad controlada.

Modos:
  variations        → mismo concepto, variaciones de pose/encuadre/expresión
  narrative         → secuencia de escenas que avanzan narrativamente
  shot_list         → planos específicos (general, medio, primer plano, detalle…)

Flujo:
  1. build_master_prompt()   → prompt base con identidad + estilo + lugar
  2. build_frame_prompts()   → N prompts específicos por frame/plano
  3. launch_series()         → crea jobs individuales vía _create_job
  4. save_series()           → persiste metadata en backend/data/photo_series/
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# ──────────────────────────────────────────────────────────────────────────────
# Continuidad: textos que "anclan" la identidad entre frames
# ──────────────────────────────────────────────────────────────────────────────

_CONTINUITY_ANCHORS = [
    "same person identity",
    "same distinctive facial features",
    "same hairstyle and hair color",
    "same clothing and costume",
    "consistent skin tone",
    "unified lighting style",
    "identical color palette",
    "cohesive visual atmosphere",
]

_VARIATION_AXES = {
    "variations": [
        "different body pose",
        "varied camera angle",
        "changed facial expression",
        "alternative framing",
    ],
    "narrative": [
        "narrative progression",
        "evolving action",
        "scene transition",
        "story beat",
    ],
    "shot_list": [
        "changed shot size",
        "different focal depth",
        "alternative perspective",
        "cinematic composition",
    ],
    "pose_gallery": [
        "match reference body pose",
        "match reference composition",
        "same action as reference photo",
        "consistent identity with reference framing",
    ],
}

# Descriptores de encuadre para shot_list estándar
_DEFAULT_SHOT_LIST = [
    "extreme wide shot — establishing the full environment",
    "wide shot — character in full body within the setting",
    "medium shot — character from waist up",
    "medium close-up — chest and face",
    "close-up — face filling the frame",
    "extreme close-up — detail, eye or hands",
]

# ──────────────────────────────────────────────────────────────────────────────
# Prompt builders
# ──────────────────────────────────────────────────────────────────────────────

def build_master_prompt(
    base_brief: str,
    style_suffix: str = "",
    continuity_strength: float = 0.8,
    color_mode: str = "color",
    ref_hints: list[str] | None = None,
) -> str:
    """Construye el prompt maestro que describe la identidad y el mundo visual de la serie."""
    parts: list[str] = []

    if base_brief.strip():
        parts.append(base_brief.strip())

    # Anclas de continuidad proporcionales a la fuerza elegida
    n_anchors = max(1, round(len(_CONTINUITY_ANCHORS) * continuity_strength))
    anchor_str = ", ".join(_CONTINUITY_ANCHORS[:n_anchors])
    parts.append(f"[SERIES IDENTITY: {anchor_str}]")

    if style_suffix.strip():
        parts.append(style_suffix.strip())

    if color_mode == "bw":
        parts.append("black and white, monochrome, high contrast")

    if ref_hints:
        parts.append(f"reference context: {', '.join(ref_hints)}")

    return ", ".join(p for p in parts if p)


def build_frame_prompts(
    master_prompt: str,
    mode: str,                       # "variations" | "narrative" | "shot_list"
    frame_notes: list[str],          # nota por frame (puede ser "" para auto)
    variation_strength: float = 0.5,
    output_count: int | None = None,
) -> list[str]:
    """Deriva un prompt específico para cada frame de la serie."""
    n = output_count or len(frame_notes) or 4
    # Asegurar que tenemos exactamente n notas (rellenar o truncar)
    notes = list(frame_notes)[:n]
    while len(notes) < n:
        notes.append("")

    variation_axes = _VARIATION_AXES.get(mode, _VARIATION_AXES["variations"])
    n_axes = max(1, round(len(variation_axes) * variation_strength))
    variation_str = ", ".join(variation_axes[:n_axes])

    prompts: list[str] = []
    for i, note in enumerate(notes, start=1):
        frame_parts: list[str] = [master_prompt]

        # Descriptor automático de frame según modo
        if mode == "shot_list" and not note.strip():
            auto = _DEFAULT_SHOT_LIST[(i - 1) % len(_DEFAULT_SHOT_LIST)]
            frame_parts.append(auto)
        elif mode == "narrative" and not note.strip():
            frame_parts.append(f"scene {i} of {n}, narrative progression, story beat {i}")
        elif mode == "variations" and not note.strip():
            frame_parts.append(f"variation {i}: {variation_str}")
        elif mode == "pose_gallery":
            frame_parts.append(
                f"[POSE REF {i}: replicate body pose, framing and action from reference photo {i}]"
            )

        if note.strip():
            frame_parts.append(f"[FRAME {i}: {note.strip()}]")

        frame_parts.append(f"[VARIATION: {variation_str}]")
        prompts.append(", ".join(p for p in frame_parts if p))

    return prompts


# ──────────────────────────────────────────────────────────────────────────────
# Persistencia de series
# ──────────────────────────────────────────────────────────────────────────────

SERIES_DIR = Path(__file__).parent / "data" / "photo_series"


def save_series(series: dict) -> Path:
    SERIES_DIR.mkdir(parents=True, exist_ok=True)
    path = SERIES_DIR / f"{series['id']}.json"
    path.write_text(json.dumps(series, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_series(series_id: str) -> dict | None:
    path = SERIES_DIR / f"{series_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def update_series(series_id: str, updates: dict) -> dict | None:
    series = load_series(series_id)
    if not series:
        return None
    series.update(updates)
    series["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_series(series)
    return series


def list_series(limit: int = 50) -> list[dict]:
    if not SERIES_DIR.exists():
        return []
    items = []
    for p in sorted(SERIES_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            items.append({k: d.get(k) for k in ("id", "title", "mode", "output_count", "status", "created_at")})
        except Exception:
            continue
    return items


# ──────────────────────────────────────────────────────────────────────────────
# Factoría de payload por frame
# ──────────────────────────────────────────────────────────────────────────────

def make_frame_job_params(
    series: dict,
    frame_index: int,
    frame_prompt: str,
) -> dict:
    """Construye el dict de params para _run_generation de un frame concreto."""
    aspect_map = {
        "1:1":  (1024, 1024),
        "3:2":  (1152, 768),
        "2:3":  (768, 1152),
        "4:3":  (1024, 768),
        "16:9": (1024, 576),
        "9:16": (576, 1024),
    }
    w, h = aspect_map.get(series.get("aspect_ratio", "1:1"), (1024, 1024))

    frame_pose_refs = series.get("frame_pose_refs") or []
    per_frame_pose = ""
    if frame_pose_refs and frame_index < len(frame_pose_refs):
        per_frame_pose = frame_pose_refs[frame_index]

    has_real_refs = bool(
        series.get("subject_refs")
        or series.get("pose_refs")
        or series.get("location_refs")
        or series.get("style_refs")
        or per_frame_pose
    )
    force_comfy = bool(series.get("_force_comfyui")) or has_real_refs

    pose_for_frame = [per_frame_pose] if per_frame_pose else series.get("pose_refs", [])

    params = {
        "prompt": frame_prompt,
        "negative_prompt": series.get("painting_negative_prompt", ""),
        "flux_mode": "hf_api",
        "width": w,
        "height": h,
        "steps": 0,
        "hf_model": "",
        "illustration_style_id": "",
        "illustration_engine": "flux",
        "quality_mode": series.get("quality_mode", "quality"),
        "checkpoint": series.get("checkpoint", ""),
        "lora_name": series.get("lora_name", ""),
        "lora_strength": series.get("lora_strength", 1.0),
        "visual_profile": series.get("visual_profile", "auto"),
        "_photo_refs": {
            "subject": series.get("subject_refs", []),
            "pose": pose_for_frame,
            "location": series.get("location_refs", []),
            "style": series.get("style_refs", []),
            "hints": series.get("ref_hints", []),
            **({"frame_pose": per_frame_pose} if per_frame_pose else {}),
        },
        "_photo_meta": dict(series.get("_photo_meta") or {"visual_profile": series.get("visual_profile", "auto")}),
        "_series_id": series["id"],
        "_frame_index": frame_index,
    }
    if force_comfy:
        params["_force_comfyui"] = True
    if series.get("_local_only"):
        params["_local_only"] = True
    hint = (series.get("_profile_checkpoint_hint") or "").strip()
    if hint:
        params["_profile_checkpoint_hint"] = hint
    return params
