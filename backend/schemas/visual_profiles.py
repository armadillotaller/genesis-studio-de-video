"""Perfiles visuales — catálogo canónico para UI y API."""
from __future__ import annotations

VISUAL_PROFILES: list[dict[str, str]] = [
    {
        "id": "auto",
        "label": "Auto",
        "hint": "Sin refs → cloud si está disponible · Con refs → ComfyUI local",
    },
    {
        "id": "realista",
        "label": "Realista",
        "hint": "Juggernaut XL · foto editorial",
    },
    {
        "id": "rapido",
        "label": "Rápido",
        "hint": "Lightning · generación rápida",
    },
    {
        "id": "retrato",
        "label": "Retrato",
        "hint": "RealVis XL · belleza y retrato",
    },
    {
        "id": "referencias",
        "label": "Referencias",
        "hint": "IP-Adapter · requiere imágenes de referencia",
    },
    {
        "id": "personaje_lora",
        "label": "Personaje/LoRA",
        "hint": "Solo ComfyUI local · LoRA de personaje",
    },
    {
        "id": "privado_local",
        "label": "Privado local",
        "hint": "LOCAL ONLY · nunca cloud · contenido adulto/explícito",
    },
]

VALID_PROFILE_IDS = frozenset(p["id"] for p in VISUAL_PROFILES)
