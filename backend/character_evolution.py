"""Evolución de personaje — etapas adultas, img2img local SDXL. LOCAL ONLY."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

EVOLUTION_STAGES: dict[str, dict[str, Any]] = {
    "young_adult": {
        "label": "Adulto joven",
        "prompt": (
            "young adult person, late twenties appearance, smooth healthy skin, "
            "same identity, photorealistic, natural lighting"
        ),
        "denoise_offset": -0.04,
    },
    "current": {
        "label": "Adulto actual",
        "prompt": (
            "adult person, thirties to early forties, natural skin texture, "
            "same identity, photorealistic, balanced features"
        ),
        "denoise_offset": 0.0,
    },
    "mature": {
        "label": "Adulto maduro",
        "prompt": (
            "mature adult person, forties to fifties, subtle age lines, dignified, "
            "same identity, photorealistic"
        ),
        "denoise_offset": 0.04,
    },
    "elder": {
        "label": "Adulto mayor",
        "prompt": (
            "older adult person, sixties or seventies, natural wrinkles, silver or grey hair, "
            "same identity, photorealistic, dignified"
        ),
        "denoise_offset": 0.08,
    },
    "ancient": {
        "label": "Anciano",
        "prompt": (
            "very elderly adult person, eighties or nineties appearance, deep natural wrinkles, "
            "thin aged skin, white or silver hair, same identity, photorealistic, dignified portrait"
        ),
        "denoise_offset": 0.1,
    },
    "tired": {
        "label": "Cansado / herido",
        "prompt": (
            "adult person, tired exhausted appearance, dark circles under eyes, weary expression, "
            "same identity, photorealistic"
        ),
        "denoise_offset": 0.05,
    },
    "heroic": {
        "label": "Heroico / final",
        "prompt": (
            "adult person, heroic powerful appearance, confident gaze, dramatic cinematic lighting, "
            "same identity, photorealistic, epic portrait"
        ),
        "denoise_offset": 0.06,
    },
    "worn": {
        "label": "Deteriorado / herido",
        "prompt": (
            "adult person, worn battle-worn appearance, minor scars, weathered skin, tired eyes, "
            "same identity, photorealistic, dramatic"
        ),
        "denoise_offset": 0.07,
    },
    "glam": {
        "label": "Glam / mejorada",
        "prompt": (
            "adult person, polished glamorous appearance, refined skin, editorial lighting, "
            "same identity, photorealistic, high-end portrait"
        ),
        "denoise_offset": 0.03,
    },
}

STAGE_IDS = tuple(EVOLUTION_STAGES.keys())

BLOCKED_UNDERAGE_STAGES = frozenset({
    "child",
    "children",
    "kid",
    "teen",
    "teenager",
    "adolescent",
    "adolescente",
    "minor",
    "underage",
    "baby",
    "infant",
    "toddler",
    "niño",
    "nino",
    "niña",
    "nina",
})

MINOR_BLOCKED_RE = re.compile(
    r"\b("
    r"child|children|kid|kids|teen|teenager|teenage|minor|minors|underage|under\s*age|"
    r"niñ[oa]s?|menor(?:es)?|adolescente|preteen|pre-teen|toddler|infant|baby|babies|"
    r"schoolgirl|schoolboy|loli|shota|jailbait|pedo|paedoph"
    r")\b",
    re.IGNORECASE,
)

DEFAULT_NEGATIVE = (
    "child, children, teenager, teen, minor, underage, baby, infant, toddler, "
    "low quality, blurry, distorted, watermark, text, deformed, wrong person, different identity, "
    "plastic skin, doll face, bad anatomy"
)


def workflow_ready() -> bool:
    return (Path(__file__).resolve().parent / "workflows" / "character_evolution.json").is_file()


def intensity_to_denoise(intensity: int, stage_id: str) -> float:
    """Map 0–100 UI intensity to img2img denoise (experimental)."""
    i = max(0, min(100, int(intensity)))
    base = 0.28 + (i / 100.0) * 0.42
    offset = float(EVOLUTION_STAGES.get(stage_id, {}).get("denoise_offset", 0.0))
    return round(max(0.22, min(0.78, base + offset)), 3)


def build_prompt(
    stage_id: str,
    *,
    preserve_pose: bool = True,
    preserve_clothing: bool = True,
    extra_prompt: str = "",
) -> str:
    stage = EVOLUTION_STAGES.get(stage_id, EVOLUTION_STAGES["current"])
    parts = [stage["prompt"]]
    if preserve_pose:
        parts.append("same pose, same composition, same framing")
    if preserve_clothing:
        parts.append("same outfit, same clothing")
    extra = (extra_prompt or "").strip()
    if extra:
        parts.append(extra)
    return ", ".join(p for p in parts if p)


def validate_evolution_stage(stage_id: str) -> str | None:
    """Return error message if stage implies minors (blocked in MVP)."""
    sid = (stage_id or "").strip().lower()
    if sid in BLOCKED_UNDERAGE_STAGES:
        return (
            f"Etapa «{stage_id}» no permitida. "
            "Este módulo solo admite evoluciones de personajes adultos."
        )
    if sid and sid not in EVOLUTION_STAGES:
        return f"Etapa «{stage_id}» no reconocida."
    return None


def validate_adult_only(*texts: str) -> str | None:
    """Return error message if any text suggests minors."""
    for t in texts:
        if not t:
            continue
        m = MINOR_BLOCKED_RE.search(t)
        if m:
            return (
                f"Contenido no permitido («{m.group(0)}»). "
                "Este módulo solo admite personajes adultos."
            )
    return None


async def check_operational(comfyui_url: str) -> dict[str, Any]:
    """Comprueba si el workflow de evolución puede ejecutarse en ComfyUI."""
    base = (comfyui_url or "").strip().rstrip("/")
    out: dict[str, Any] = {
        "operational": False,
        "comfyui_reachable": False,
        "workflow_ready": workflow_ready(),
        "nodes_present": {
            "CheckpointLoaderSimple": False,
            "easy ipadapterApply": False,
        },
        "block_reason": None,
    }
    if not out["workflow_ready"]:
        out["block_reason"] = "Falta workflow character_evolution.json."
        return out
    if not base:
        out["block_reason"] = "COMFYUI_URL no configurado."
        return out
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            r = await cli.get(f"{base}/system_stats")
            if r.status_code != 200:
                out["block_reason"] = "ComfyUI no responde."
                return out
            out["comfyui_reachable"] = True
            obj = await cli.get(f"{base}/object_info")
            if obj.status_code == 200:
                nodes = obj.json()
                out["nodes_present"]["CheckpointLoaderSimple"] = "CheckpointLoaderSimple" in nodes
                out["nodes_present"]["easy ipadapterApply"] = "easy ipadapterApply" in nodes
    except Exception as e:
        out["block_reason"] = f"ComfyUI no responde: {e}"
        return out

    if not out["nodes_present"]["CheckpointLoaderSimple"]:
        out["block_reason"] = "Falta CheckpointLoaderSimple en ComfyUI."
        return out
    out["operational"] = True
    out["block_reason"] = None
    return out
