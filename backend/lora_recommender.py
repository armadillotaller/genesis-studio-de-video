"""lora_recommender.py — Motor de recomendación automática de LoRA para Crear Fotografía.

Dado un prompt + preset + color_mode + refs, clasifica la intención y devuelve
la LoRA más adecuada del catálogo instalado junto con alternativas y razón.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Mapa de intención: (keywords de detección) → categoría interna
# ---------------------------------------------------------------------------

_INTENT_RULES: list[tuple[str, list[str]]] = [
    # Explícito / adulto — va PRIMERO para evitar falsos positivos en otras categorías
    ("explicit_adult", [
        "nude", "naked", "nsfw", "erotic", "explicit", "sex", "porn", "boudoir",
        "topless", "pornographic", "adult content", "18+", "xxx",
        "futa", "futanari", "ladyboy", "interracial", "gangbang", "bbc",
    ]),
    # Gótico / oscuro
    ("gothic_dark", [
        "gothic", "vampire", "dark fantasy", "horror", "occult", "dark art",
        "skull", "shadow", "noir", "witchcraft", "dark", "sinister", "evil",
        "zombie", "undead", "bloodshot", "crimson dark",
    ]),
    # Ilustración / arte / anime
    ("illustration", [
        "anime", "manga", "cartoon", "comic", "illustration", "illustrated",
        "2d art", "cel shading", "pixel art", "stylized", "fantasy art",
        "concept art", "digital painting", "painterly",
    ]),
    # Dibujo a mano / técnica artística
    ("sketch_pencil", [
        "pencil", "charcoal", "sketch", "drawing", "engraving", "etching",
        "ink drawing", "line art", "crosshatch", "watercolor", "oil painting",
        "acrylic", "pastel", "gouache", "lithograph", "woodcut", "blueprint",
    ]),
    # Cine / cinematográfico
    ("cinematic", [
        "cinematic", "film still", "movie still", "anamorphic", "35mm",
        "film grain", "color graded", "cinematography", "director of photography",
        "wide angle lens", "shallow depth of field", "bokeh lens",
    ]),
    # Vintage / retro / B&N
    ("vintage_bw", [
        "vintage", "retro", "old photo", "antique", "sepia", "black and white",
        "monochrome", "1920s", "1950s", "1960s", "1970s", "1980s",
        "aged photo", "faded", "grainy film",
    ]),
    # Moda / editorial
    ("editorial_fashion", [
        "fashion", "editorial", "vogue", "magazine", "runway", "haute couture",
        "model", "outfit", "clothing", "dress", "fashion shoot", "fashion photo",
        "glamour", "commercial photography",
    ]),
    # Retrato / personaje
    ("portrait", [
        "portrait", "headshot", "face", "close-up face", "facial features",
        "skin texture", "natural skin", "pores", "eyes detail", "freckles",
        "character portrait", "person", "woman face", "man face",
    ]),
    # Fotografía realista — más genérico, va casi al final
    ("realistic_photo", [
        "realistic", "photorealistic", "photo", "photograph", "photography",
        "real", "hyperrealistic", "lifelike", "natural light", "studio photo",
        "professional photo", "4k photo", "8k photo", "raw photo",
        "dslr", "canon", "nikon", "sigma", "lens",
    ]),
]

# Mapa de categoría interna → categorías de LoRA preferidas (en orden)
_INTENT_TO_LORA_CATS: dict[str, list[str]] = {
    "realistic_photo":   ["fotografía/realismo", "retrato/personaje", "técnica/calidad"],
    "portrait":          ["retrato/personaje", "fotografía/realismo", "técnica/calidad"],
    "editorial_fashion": ["fotografía/realismo", "retrato/personaje", "estilos artísticos"],
    "cinematic":         ["fotografía/realismo", "iluminación", "estilos artísticos"],
    "vintage_bw":        ["fotografía/realismo", "estilos artísticos", "técnica/calidad"],
    "illustration":      ["ilustración/arte", "anime/manga", "concept art", "estilos artísticos"],
    "sketch_pencil":     ["ilustración/arte", "tinta/grabado", "acuarela", "estilos artísticos"],
    "gothic_dark":       ["estilos artísticos", "ilustración/arte", "retrato/personaje"],
    "explicit_adult":    ["_explicit", "adulto"],
}

_INTENT_LABELS: dict[str, str] = {
    "realistic_photo":   "Fotografía realista",
    "portrait":          "Retrato / Personaje",
    "editorial_fashion": "Moda / Editorial",
    "cinematic":         "Cinematográfico",
    "vintage_bw":        "Vintage / B&N",
    "illustration":      "Ilustración / Arte",
    "sketch_pencil":     "Dibujo / Técnica artística",
    "gothic_dark":       "Gótico / Oscuro",
    "explicit_adult":    "Contenido adulto",
}

# Fuerza recomendada por intención
_INTENT_STRENGTH: dict[str, float] = {
    "realistic_photo":   0.72,
    "portrait":          0.78,
    "editorial_fashion": 0.70,
    "cinematic":         0.65,
    "vintage_bw":        0.68,
    "illustration":      0.75,
    "sketch_pencil":     0.80,
    "gothic_dark":       0.72,
    "explicit_adult":    0.85,
}

# Mapa estilo-preset → intención directa
_PRESET_INTENT: dict[str, str] = {
    "fine_art":       "realistic_photo",
    "cinematic":      "cinematic",
    "vintage":        "vintage_bw",
    "bw":             "vintage_bw",
    "pencil":         "sketch_pencil",
    "charcoal":       "sketch_pencil",
    "line_art":       "sketch_pencil",
    "engraving":      "sketch_pencil",
    "ink_blue":       "sketch_pencil",
    "cyanotype":      "vintage_bw",
    "oil_painting":   "illustration",
    "watercolor":     "illustration",
    "nordic_folk":    "illustration",
    "pop_art":        "illustration",
    "baroque":        "illustration",
    "botanical":      "illustration",
}


# ---------------------------------------------------------------------------
# Clasificador de intención
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> str:
    return re.sub(r"[_\-]+", " ", (text or "")).lower()


def classify_intent(
    prompt: str = "",
    style_preset: str = "",
    painting_style_prompt: str = "",
    color_mode: str = "color",
    has_subject_refs: bool = False,
) -> tuple[str, float]:
    """Devuelve (intent, confidence 0-1)."""

    # 1. Preset tiene precedencia directa
    preset_key = _tokenize(style_preset).replace(" ", "_")
    if preset_key in _PRESET_INTENT:
        return (_PRESET_INTENT[preset_key], 0.90)

    # 2. B&N explícito
    if color_mode == "bw":
        return ("vintage_bw", 0.75)

    # Texto combinado a analizar
    combined = _tokenize(" ".join([prompt, painting_style_prompt, style_preset]))

    # 3. Puntuar cada intención
    scores: dict[str, int] = {}
    for intent, keywords in _INTENT_RULES:
        hits = sum(1 for kw in keywords if kw in combined)
        if hits:
            scores[intent] = hits

    if not scores:
        # Si hay refs de sujeto sin estilo claro → retrato/realista
        if has_subject_refs:
            return ("portrait", 0.50)
        return ("", 0.0)  # Sin intención clara

    best_intent = max(scores, key=lambda k: scores[k])
    max_hits = scores[best_intent]
    # Calcular número de keywords para normalizar
    n_kw = len(dict(_INTENT_RULES)[best_intent]) if best_intent in dict(_INTENT_RULES) else 1
    confidence = min(0.95, 0.40 + (max_hits / max(n_kw, 1)) * 0.55)
    return (best_intent, round(confidence, 2))


# ---------------------------------------------------------------------------
# Selección de LoRA del catálogo
# ---------------------------------------------------------------------------

def _score_lora(item: dict, preferred_cats: list[str], intent_keywords: list[str]) -> float:
    """Puntúa un item de la biblioteca para una intención dada."""
    score = 0.0
    cat = (item.get("category") or "").lower()
    content_tier = item.get("content_tier", "sfw")
    tags = [t.lower() for t in (item.get("tags") or [])]
    name = _tokenize(item.get("display_name") or item.get("filename") or "")
    trigger = _tokenize(item.get("trigger_word") or "")

    # Categoría match
    for i, pcat in enumerate(preferred_cats):
        if pcat == "_explicit":
            if content_tier == "explicit":
                score += 100 - i * 5
        elif pcat in cat:
            score += 100 - i * 5
            break

    # Keywords en nombre/trigger/tags
    for kw in intent_keywords:
        if kw in name:
            score += 8
        if kw in trigger:
            score += 6
        for t in tags:
            if kw in t:
                score += 3

    # Penalizar sin preview (menos visual)
    if not item.get("has_preview"):
        score -= 5

    # Bonus si tiene display_name legible
    if item.get("display_name") and item["display_name"] != item.get("filename"):
        score += 3

    return score


def recommend_loras(
    lora_items: list[dict],
    prompt: str = "",
    style_preset: str = "",
    painting_style_prompt: str = "",
    color_mode: str = "color",
    has_subject_refs: bool = False,
    max_alternatives: int = 4,
) -> dict:
    """Motor principal de recomendación.

    Returns:
    {
        intent: str,
        intent_label: str,
        confidence: float,
        recommended: {filename, display_name, category, strength, preview_url} | None,
        alternatives: [...],
        reason: str,
        no_match: bool,
    }
    """
    intent, confidence = classify_intent(
        prompt=prompt,
        style_preset=style_preset,
        painting_style_prompt=painting_style_prompt,
        color_mode=color_mode,
        has_subject_refs=has_subject_refs,
    )

    no_match = not intent or confidence < 0.30

    if no_match:
        return {
            "intent": "",
            "intent_label": "Sin categoría clara",
            "confidence": confidence,
            "recommended": None,
            "alternatives": [],
            "reason": "El prompt no sugiere un estilo concreto. Usa el selector manual.",
            "no_match": True,
        }

    preferred_cats = _INTENT_TO_LORA_CATS.get(intent, [])
    intent_keywords = [kw for kw in dict(_INTENT_RULES).get(intent, [])]

    # Solo incluir explicit si es intención explícita
    include_explicit = (intent == "explicit_adult")
    candidates = [
        item for item in lora_items
        if include_explicit or item.get("content_tier") != "explicit"
    ]

    scored = []
    for item in candidates:
        s = _score_lora(item, preferred_cats, intent_keywords)
        if s > 0:
            scored.append((s, item))

    scored.sort(key=lambda x: -x[0])

    def _fmt(item: dict, strength: float) -> dict:
        return {
            "filename": item.get("filename", ""),
            "display_name": item.get("display_name") or item.get("filename", ""),
            "category": item.get("category", ""),
            "content_tier": item.get("content_tier", "sfw"),
            "strength": strength,
            "preview_url": item.get("preview_url") or "",
            "has_preview": bool(item.get("has_preview")),
            "trigger_word": item.get("trigger_word") or "",
        }

    strength = _INTENT_STRENGTH.get(intent, 0.72)
    recommended = _fmt(scored[0][1], strength) if scored else None
    alternatives = [_fmt(it, strength) for _, it in scored[1: max_alternatives + 1]]

    intent_label = _INTENT_LABELS.get(intent, intent)
    reason = f"Detectado: {intent_label}"
    if confidence >= 0.80:
        reason += " (alta confianza)"
    elif confidence >= 0.50:
        reason += " (confianza media)"
    else:
        reason += " (baja confianza — revisa manualmente)"

    logger.info(
        "LoRA recommend intent=%s confidence=%.2f top=%s score=%.1f",
        intent, confidence,
        scored[0][1].get("filename", "—") if scored else "—",
        scored[0][0] if scored else 0,
    )

    return {
        "intent": intent,
        "intent_label": intent_label,
        "confidence": confidence,
        "recommended": recommended,
        "alternatives": alternatives,
        "reason": reason,
        "no_match": False,
    }
