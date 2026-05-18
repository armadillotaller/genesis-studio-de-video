"""Fusión de prompts al estilo ComfyUI-Easy-Use / Fooocus (misma lógica que easy stylesSelector)."""
from __future__ import annotations

from typing import Any

from illustration_styles.fooocus_loader import load_fooocus_styles_by_name


def apply_fooocus_style_names(
    user_prompt: str,
    style_names: list[str],
    *,
    all_styles: dict[str, dict[str, Any]] | None = None,
) -> tuple[str, str]:
    """
    Devuelve (positive, negative) combinando presets Fooocus por nombre.
    Réplica simplificada de stylesPromptSelector.execute en ComfyUI-Easy-Use.
    """
    positive = (user_prompt or "").strip()
    negative = ""
    if not style_names:
        return positive, negative

    styles = all_styles if all_styles is not None else load_fooocus_styles_by_name()
    positive_prompt = ""
    negative_prompt = ""
    has_prompt = False

    for val in style_names:
        if val not in styles:
            continue
        st = styles[val]
        if "prompt" in st:
            p = st["prompt"]
            if "{prompt}" in p and not has_prompt:
                positive_prompt = p.replace("{prompt}", positive)
                has_prompt = True
            elif "{prompt}" in p:
                positive_prompt += ", " + p.replace(", {prompt}", "").replace("{prompt}", "")
            else:
                positive_prompt = p if not positive_prompt else positive_prompt + ", " + p
        if st.get("negative_prompt"):
            neg = st["negative_prompt"]
            negative_prompt = f"{negative_prompt}, {neg}" if negative_prompt else neg

    if not has_prompt and positive:
        positive_prompt = positive + positive_prompt + ", " if positive_prompt else positive

    return (positive_prompt or positive).strip(), negative_prompt.strip()


def merge_for_style_id(user_prompt: str, style_id: str) -> dict[str, Any]:
    from illustration_styles.fooocus_loader import get_style_entry

    entry = get_style_entry(style_id)
    if not entry:
        raise ValueError(f"Estilo desconocido: {style_id}")
    if entry.get("status") == "pending":
        reason = entry.get("pending_reason") or "Estilo pendiente en Fooocus/Easy-Use"
        raise ValueError(reason)

    names = [n for n in (entry.get("fooocus_style_names") or []) if n]
    if not names:
        raise ValueError(entry.get("pending_reason") or "Sin presets Fooocus asignados")

    pos, neg = apply_fooocus_style_names(user_prompt, names)
    return {
        "style_id": style_id,
        "label": entry.get("label"),
        "fooocus_style_names": names,
        "prompt": pos,
        "negative_prompt": neg,
        "source": "fooocus_styles.json via ComfyUI-Easy-Use",
    }
