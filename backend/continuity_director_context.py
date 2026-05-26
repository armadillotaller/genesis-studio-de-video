"""Contexto de continuidad para el Prompt Director (7D) — texto breve, sin duplicar instruction/goal."""
from __future__ import annotations

from typing import Any, Optional


def _mentioned(haystack: str, needle: str) -> bool:
    n = (needle or "").strip()
    if not n or len(n) < 3:
        return False
    return n.lower() in (haystack or "").lower()


def _active_lock_labels(locks: Any) -> list[str]:
    if not isinstance(locks, dict):
        return []
    labels = {
        "character": "personaje",
        "seed": "coherencia de semilla",
        "style": "estilo",
        "palette": "paleta",
        "reference": "referencia visual",
        "negative": "evitar",
    }
    return [labels[k] for k, on in locks.items() if on and k in labels]


def build_director_continuity_extra(
    continuity: Optional[dict],
    *,
    instruction: str = "",
    goal: str = "",
) -> tuple[str, dict]:
    """
    Devuelve bloque para `extra_context` del Director y metadatos para la respuesta API.
    No incluye JSON bruto; evita repetir lo que ya está en instruction/goal.
    """
    if not continuity or not isinstance(continuity, dict):
        return "", {}

    combined = f"{instruction or ''}\n{goal or ''}"
    lines: list[str] = []

    profile_label = (continuity.get("profile_name") or continuity.get("profile_id") or "").strip()
    if profile_label:
        lines.append(f"Perfil de continuidad activo: «{profile_label}».")

    char_name = (continuity.get("character_name") or "").strip()
    if char_name and not _mentioned(combined, char_name):
        lines.append(f"Identidad a mantener: {char_name}.")

    style_prompt = (continuity.get("style_prompt") or "").strip()
    if style_prompt and not _mentioned(combined, style_prompt):
        lines.append(f"Dirección estética: {style_prompt}")

    palette = (continuity.get("palette_notes") or "").strip()
    if palette and not _mentioned(combined, palette):
        lines.append(f"Paleta y ambiente: {palette}")

    seed = continuity.get("seed")
    seed_s = str(seed).strip() if seed is not None else ""
    if seed_s and not _mentioned(combined, seed_s) and "semilla" not in combined.lower():
        lines.append(f"Mantener coherencia visual entre tomas (referencia de semilla {seed_s}).")

    ref_url = (continuity.get("reference_url") or "").strip()
    if ref_url and ref_url not in combined:
        lines.append("Hay imagen de referencia de continuidad en las URLs de estilo/sujeto; úsala para coherencia.")

    negative = (continuity.get("negative_notes") or "").strip()
    if negative and not _mentioned(combined, negative):
        lines.append(f"Evitar en prompts y narrativa: {negative}")

    lock_tags = _active_lock_labels(continuity.get("locks"))
    if lock_tags:
        lines.append("Locks activos: " + ", ".join(lock_tags) + ".")

    if not lines:
        meta = {
            "applied": False,
            "profile_id": continuity.get("profile_id") or "",
            "profile_name": continuity.get("profile_name") or "",
            "reason": "sin_campos_nuevos_o_ya_en_instruction",
        }
        return "", meta

    block = "### Continuidad del estudio (contexto estructurado)\n" + "\n".join(f"- {ln}" for ln in lines)
    meta = {
        "applied": True,
        "profile_id": continuity.get("profile_id") or "",
        "profile_name": continuity.get("profile_name") or "",
        "reference_mode": continuity.get("reference_mode"),
        "reference_applied": continuity.get("reference_applied"),
    }
    return block, meta


def merge_continuity_style_url(
    continuity: Optional[dict],
    subject_urls: list[str],
    style_urls: list[str],
) -> tuple[list[str], list[str]]:
    """Añade reference_url a style_reference_urls si es URL válida y no duplicada."""
    if not continuity or not isinstance(continuity, dict):
        return subject_urls, style_urls
    ref = (continuity.get("reference_url") or "").strip()
    if not ref:
        return subject_urls, style_urls
    subj = list(subject_urls or [])
    style = list(style_urls or [])
    if ref not in subj and ref not in style:
        style.append(ref)
    return subj, style
