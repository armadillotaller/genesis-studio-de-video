"""Merge identity + optional age LoRA into a single `loras` list for engines."""
from __future__ import annotations


def merge_lora_params(params: dict) -> dict:
    """If `loras` is absent, build it from lora_name / lora_strength and age_lora_*.

    Order: identity (tu LoRA) first, then age slider — matches WanVideoLoraSelectMulti slots.
    """
    if params.get("loras"):
        return params
    out: list[dict] = []
    ln = (params.get("lora_name") or "").strip()
    if ln:
        out.append({"name": ln, "strength": float(params.get("lora_strength", 1.0))})
    an = (params.get("age_lora_name") or "").strip()
    try:
        ast = float(params.get("age_lora_strength", 0.0))
    except (TypeError, ValueError):
        ast = 0.0
    if an and ast != 0.0:
        out.append({"name": an, "strength": ast})
    if not out:
        return params
    merged = dict(params)
    merged["loras"] = out
    return merged
