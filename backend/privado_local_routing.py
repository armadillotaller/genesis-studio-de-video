"""Selección segura de motor/modelo para perfil privado_local — LOCAL ONLY."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Negative anatómico reforzado (privado_local)
PRIVADO_LOCAL_NEG_ANATOMY = (
    "extra fingers, missing fingers, fused fingers, malformed hands, melted face, "
    "distorted mouth, duplicate teeth, multiple mouths, disembodied limbs, "
    "floating objects, anatomical nonsense, warped anatomy, deformed body, "
    "extra limbs, plastic doll skin, uncanny valley, bad proportions"
)

ADULT_CKPT_KEYWORDS = ("explicito", "cocksxl", "lustify", "nsfw", "nudeart")
ADULT_LORA_KEYWORDS = ("explicito", "nsfw", "xxx", "lustify", "pov")
SAFE_FALLBACK_CKPT_HINT = "epicrealism"
SAFE_FALLBACK_CKPT_KEYWORDS = (
    "epicrealism",
    "juggernaut-xl_v9",
    "juggernautxl_v9",
    "juggernaut_v9",
    "juggernaut",
)
SDXL_BLOCKLIST = ("v1-5", "sd15", "pony", "wan", "flux", "animagine", "anime")


def _is_sdxl_checkpoint(name: str) -> bool:
    low = name.lower()
    return not any(bad in low for bad in SDXL_BLOCKLIST)


def _pick_from_installed(keywords: tuple[str, ...], installed: list[str]) -> str:
    for kw in keywords:
        for name in installed:
            low = name.lower()
            if kw in low and _is_sdxl_checkpoint(name):
                return name
    return ""


def _resolve_user_pick(name: str, installed: list[str]) -> str:
    pick = (name or "").strip()
    if not pick:
        return ""
    if pick in installed:
        return pick
    low = pick.lower()
    for item in installed:
        if low in item.lower() or item.lower() in low:
            return item
    return ""


def resolve_privado_local_models(
    *,
    installed_checkpoints: list[str],
    installed_loras: list[str],
    user_checkpoint: str = "",
    user_lora: str = "",
    has_subject: bool,
    has_pose: bool,
) -> dict[str, Any]:
    """
    Elige checkpoint/LoRA/workflow para privado_local sin cloud.

    Devuelve dict con: mode, checkpoint, checkpoint_hint, lora, engine_stack,
    workflow_template, warning, adult_checkpoint_available, adult_lora_available.
    """
    ckpts = list(installed_checkpoints or [])
    loras = list(installed_loras or [])

    user_ck = _resolve_user_pick(user_checkpoint, ckpts)
    user_lr = _resolve_user_pick(user_lora, loras)

    adult_ck = _pick_from_installed(ADULT_CKPT_KEYWORDS, ckpts)
    adult_loras = [l for l in loras if any(k in l.lower() for k in ADULT_LORA_KEYWORDS)]

    checkpoint = ""
    checkpoint_hint = ""
    warning_parts: list[str] = []
    lora_selected = user_lr
    lora_note = ""

    if user_ck:
        checkpoint = user_ck
    elif adult_ck:
        checkpoint = adult_ck
    else:
        fallback = _pick_from_installed(SAFE_FALLBACK_CKPT_KEYWORDS, ckpts)
        if fallback:
            checkpoint = fallback
            checkpoint_hint = SAFE_FALLBACK_CKPT_HINT
            warning_parts.append(
                "Sin checkpoint adulto/local instalado — usando fallback fotorrealista SDXL "
                f"({fallback.replace('.safetensors', '')}). "
                "Adulto local avanzado pendiente."
            )
        else:
            warning_parts.append(
                "No hay checkpoint SDXL compatible en ComfyUI. Instala EpicRealism o Juggernaut XL."
            )

    if user_lr:
        lora_note = f"LoRA seleccionada: {user_lr.replace('.safetensors', '')}"
    elif adult_loras:
        lora_note = (
            f"Sin LoRA seleccionada · {len(adult_loras)} LoRA(s) adulto/local disponibles "
            "(elige una en el panel si quieres refinar escena)"
        )
    else:
        lora_note = "Sin LoRA adulto/local instalada"

    if has_subject and has_pose:
        mode = "privado_local_referencias"
        wf = "flux_image_ref_pose.json"
        stack = (
            f"LOCAL · {checkpoint.replace('.safetensors', '') if checkpoint else 'SDXL fallback'} "
            "· IP-Adapter PLUS (identidad) · StyleComposition (escena/pose)"
        )
        if user_lr:
            warning_parts.append(
                "LoRA seleccionada: el workflow con referencias aún no inyecta LoRA "
                "(solo aplica en modo sin refs). Usa Personaje/LoRA o genera sin refs."
            )
    elif has_subject:
        mode = "privado_local_referencias"
        wf = "flux_image_ref.json"
        stack = (
            f"LOCAL · {checkpoint.replace('.safetensors', '') if checkpoint else 'SDXL fallback'} "
            "· IP-Adapter PLUS (identidad)"
        )
        if user_lr:
            warning_parts.append(
                "LoRA seleccionada no se aplica en workflow ref simple — usa Personaje/LoRA."
            )
    elif has_pose:
        mode = "privado_local_referencias"
        wf = "flux_image_pose.json"
        stack = (
            f"LOCAL · {checkpoint.replace('.safetensors', '') if checkpoint else 'SDXL fallback'} "
            "· IP-Adapter StyleComposition (escena/pose)"
        )
    elif user_lr:
        mode = "privado_local_personaje_lora"
        wf = "flux_image_lora.json"
        stack = (
            f"LOCAL · {checkpoint.replace('.safetensors', '') if checkpoint else 'SDXL fallback'} "
            f"· LoRA {user_lr.replace('.safetensors', '')}"
        )
    else:
        mode = "privado_local_default"
        wf = "flux_image.json"
        stack = (
            f"LOCAL · {checkpoint.replace('.safetensors', '') if checkpoint else 'SDXL fallback'} "
            "· texto a imagen (sin refs)"
        )

    return {
        "mode": mode,
        "checkpoint": checkpoint,
        "checkpoint_hint": checkpoint_hint,
        "lora": lora_selected,
        "lora_note": lora_note,
        "workflow_template": wf,
        "engine_stack": stack,
        "warning": " ".join(warning_parts).strip() or None,
        "adult_checkpoint_available": bool(adult_ck),
        "adult_lora_available": bool(adult_loras),
        "adult_lora_count": len(adult_loras),
    }


def apply_privado_local_to_params(
    params: dict,
    *,
    resolution: dict[str, Any],
    has_subject: bool,
    has_pose: bool,
) -> None:
    """Mutates params in-place con selección privado_local."""
    meta = params.setdefault("_photo_meta", {})

    if params.get("quality_mode") == "fast":
        params["quality_mode"] = "quality"
        meta["quality_bumped_for_privado"] = True

    if resolution.get("checkpoint"):
        params["checkpoint"] = resolution["checkpoint"]
    elif resolution.get("checkpoint_hint"):
        params["_profile_checkpoint_hint"] = resolution["checkpoint_hint"]

    meta["privado_local_mode"] = resolution["mode"]
    preserve_wf = meta.get("edit_mode") in {"face_auto", "face_swap_reactor", "body_edit", "body_zone_replace"}
    if not preserve_wf:
        meta["workflow_template"] = resolution["workflow_template"]
        meta["engine_stack"] = resolution["engine_stack"]
    meta["lora_note"] = resolution.get("lora_note")
    meta["adult_checkpoint_available"] = resolution.get("adult_checkpoint_available", False)
    meta["adult_lora_available"] = resolution.get("adult_lora_available", False)
    if resolution.get("warning"):
        meta["privado_local_warning"] = resolution["warning"]

    # Negative reforzado
    base_neg = (params.get("negative_prompt") or "").strip()
    extra = PRIVADO_LOCAL_NEG_ANATOMY
    if extra not in base_neg:
        params["negative_prompt"] = ", ".join(p for p in [base_neg, extra] if p)

    logger.info(
        "privado_local mode=%s ckpt=%s wf=%s warn=%s",
        resolution["mode"],
        resolution.get("checkpoint") or resolution.get("checkpoint_hint"),
        resolution.get("workflow_template"),
        resolution.get("warning"),
    )
