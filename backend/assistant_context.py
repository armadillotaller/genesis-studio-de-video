"""Contexto por pantalla para el Asistente IA canónico (ASISTENTE-IA-2/3).

Reglas de sugerencias/acciones: solo placeholders (enabled=false); no ejecutan motores.
"""
from __future__ import annotations

from typing import Any

# Acciones Mejora IA (16 + preset encadenado)
EDIT_ACTION_LABELS: dict[str, str] = {
    "auto_color": "Aplicar balance automático de color",
    "smart_contrast": "Aplicar contraste inteligente",
    "structure": "Aplicar estructura / microcontraste",
    "sharpen": "Aplicar nitidez (con moderación)",
    "cinematic_grade": "Aplicar grado cinematográfico",
    "bw_dramatic": "Aplicar blanco y negro dramático",
    "exposure": "Ajustar exposición y tonos",
    "curves": "Aplicar curva S",
    "hsl_basic": "Ajustar saturación / vibrance / WB",
    "dehaze_basic": "Aplicar dehaze básico",
    "denoise_basic": "Aplicar reducción de ruido suave",
    "vignette": "Aplicar viñeta",
    "grain": "Aplicar grano fílmico",
    "matte": "Aplicar look matte",
    "glow": "Aplicar glow suave",
    "skin_refine_basic": "Suavizar piel (básico, sin IA pesada)",
    "preset": "Aplicar preset encadenado",
}

ALL_EDIT_ACTION_IDS = frozenset(EDIT_ACTION_LABELS.keys())

BASE_PROMPT = (
    "Eres el asistente visual de Génesis Studio de Video (Halia). "
    "Ayudas con fotografía, edición, prompts, personajes, LoRAs, estilos, composición, color e iluminación. "
    "No cambias archivos ni ejecutas motores. Respuestas en español: cortas (1–3 párrafos), prácticas y accionables. "
    "Si recomiendas Mejora IA, nombra acciones exactas: "
    "auto_color, smart_contrast, structure, sharpen, cinematic_grade, bw_dramatic, "
    "exposure, curves, hsl_basic, dehaze_basic, denoise_basic, vignette, grain, matte, glow, skin_refine_basic. "
    "También presets: cinematic_editorial, portrait_clean, flat_photo_rescue, vintage_archive, product_crisp "
    "(action preset + param preset)."
)

VIEW_PROMPTS: dict[str, str] = {
    "foto": (
        "\n\n[PANTALLA: Crear Fotografía]\n"
        "Ayuda con prompts, negatives, modo Con personaje (LoRA/trigger automáticos), composición y luz."
    ),
    "effects": (
        "\n\n[PANTALLA: Efectos · Mejora IA]\n"
        "16 acciones locales Pillow + presets encadenados. Sin ejecutar por tu cuenta; solo recomienda.\n"
        "Mapeo rápido:\n"
        "· plana / sin fuerza → smart_contrast, curves, structure (o preset flat_photo_rescue)\n"
        "· más cine / editorial → cinematic_grade, matte, grain, vignette (o preset cinematic_editorial)\n"
        "· bruma / neblina → dehaze_basic\n"
        "· ruido / grano digital → denoise_basic\n"
        "· apagada / oscura → exposure, hsl_basic\n"
        "· vintage / archivo → matte, grain, curves soft (o preset vintage_archive)\n"
        "· piel suave → skin_refine_basic (básico; puede afectar toda la imagen si no hay máscara facial)\n"
        "· sombras / levantar → exposure con shadows positivo\n"
        "· B/N → bw_dramatic\n"
        "· producto nítido → preset product_crisp o sharpen + smart_contrast"
    ),
    "characters": (
        "\n\n[PANTALLA: Personajes]\n"
        "LoRA, trigger, dataset, por qué no se parece el personaje; Personajes prepara, Crear Fotografía produce."
    ),
    "gallery": (
        "\n\n[PANTALLA: Galería]\n"
        "Elegir mejor variante, pasar a Mejora IA, regenerar con negative ajustado."
    ),
}

# (keywords_any, action_ids, suggestion_lines)
_PHRASE_RULES: list[tuple[tuple[str, ...], list[str], list[str]]] = [
    (
        ("plana", "plano", "sin contraste", "sin fuerza", "arreglo una foto plana", "foto plana"),
        ["smart_contrast", "curves", "structure"],
        ["Contraste local + curvas", "Preset flat_photo_rescue en Mejora IA"],
    ),
    (
        ("cinematográf", "cinematograf", "cinematic", "más cine", "editorial", "película", "pelicula"),
        ["cinematic_grade", "matte", "grain", "vignette"],
        ["Look cinematográfico", "Preset cinematic_editorial"],
    ),
    (
        ("bruma", "neblina", "haze", "mucho bruma", "hay bruma"),
        ["dehaze_basic"],
        ["Quitar bruma con dehaze_basic"],
    ),
    (
        ("ruido", "noise", "granulado digital", "tiene ruido", "foto tiene ruido"),
        ["denoise_basic"],
        ["Denoise suave; no exagerar para no perder detalle"],
    ),
    (
        ("apagada", "oscura", "subexpon", "muy oscura", "está muy apagada"),
        ["exposure", "hsl_basic"],
        ["Subir exposure y sombras; vibrance en hsl_basic"],
    ),
    (
        ("vintage", "retro", "archivo", "antigua", "look vintage"),
        ["matte", "grain", "curves"],
        ["Preset vintage_archive"],
    ),
    (
        ("piel", "suavizar", "suave sin plástico", "plastic", "poros"),
        ["skin_refine_basic"],
        ["skin_refine_basic es suave y global; no es retoque facial IA"],
    ),
    (
        ("sombras", "más luz en sombras", "levantar sombras"),
        ["exposure"],
        ["exposure con shadows positivo (~0.2–0.35)"],
    ),
    (
        ("blanco y negro", "b&w", "blanco negro", "monocrom"),
        ["bw_dramatic"],
        ["Blanco y negro dramático"],
    ),
    (
        ("deslavada", "mal color", "amarill", "balance color"),
        ["auto_color", "hsl_basic"],
        ["Balance auto_color primero"],
    ),
    (
        ("blanda", "desenfocad", "falta nitidez", "sharp"),
        ["sharpen", "structure"],
        ["Poco sharpen al final"],
    ),
    (
        ("retrato", "portrait", "cara limpia"),
        ["preset"],
        ["Preset portrait_clean"],
    ),
    (
        ("producto", "packshot", "ecommerce"),
        ["preset", "sharpen"],
        ["Preset product_crisp"],
    ),
]

FALLBACK_BY_VIEW: dict[str, list[str]] = {
    "effects": [
        "Foto plana: smart_contrast + curves + structure, o preset flat_photo_rescue.",
        "Más cine: cinematic_grade o preset cinematic_editorial.",
        "Bruma: dehaze_basic. Ruido: denoise_basic con moderación.",
        "Piel: skin_refine_basic (básico). B/N: bw_dramatic.",
    ],
    "foto": [
        "En modo Con personaje no repitas trigger/LoRA manualmente.",
        "Negative útil: plastic skin, deformed face, blurry eyes.",
    ],
    "characters": [
        "Si no se parece: trigger en prompt, LoRA 0.7–0.85, sin ref. sujeto en modo Con personaje.",
    ],
    "gallery": [
        "Compara ojos y piel; si casi funciona, Mejora IA antes de regenerar.",
    ],
}


def normalize_view(view: str) -> str:
    v = (view or "").strip().lower()
    aliases = {
        "crear fotografía": "foto",
        "crear fotografia": "foto",
        "mejora ia": "effects",
        "efectos": "effects",
        "personajes": "characters",
        "historial": "gallery",
        "galería": "gallery",
        "galeria": "gallery",
    }
    return aliases.get(v, v)


def build_system_prompt(current_view: str, context: dict[str, Any] | None) -> str:
    ctx = context or {}
    view = normalize_view(current_view)
    parts = [BASE_PROMPT]
    label = (ctx.get("screen_label") or "").strip()
    if label:
        parts.append(f"\nEtiqueta de pantalla: {label}.")
    chips = ctx.get("chips")
    if isinstance(chips, list) and chips:
        parts.append(f" Chips activos: {', '.join(str(c) for c in chips)}.")
    parts.append(VIEW_PROMPTS.get(view, "\n\n[PANTALLA: general]\nAyuda creativa breve."))
    return "".join(parts)


def _msg_lower(message: str) -> str:
    return (message or "").lower()


def _edit_action(action_id: str, label: str | None = None) -> dict[str, Any]:
    return {
        "label": label or EDIT_ACTION_LABELS.get(action_id, action_id),
        "action": action_id,
        "enabled": False,
    }


def _preset_action(preset_id: str) -> dict[str, Any]:
    labels = {
        "cinematic_editorial": "Preset: Cine editorial",
        "portrait_clean": "Preset: Retrato limpio",
        "flat_photo_rescue": "Preset: Rescate foto plana",
        "vintage_archive": "Preset: Vintage archivo",
        "product_crisp": "Preset: Producto nítido",
    }
    return {
        "label": labels.get(preset_id, f"Preset: {preset_id}"),
        "action": "preset",
        "preset": preset_id,
        "enabled": False,
    }


def _pick_fallback_text(view: str, message: str) -> str:
    m = _msg_lower(message)
    view = normalize_view(view)

    if any(k in m for k in ("cinematográf", "cinematograf", "cinematic", "más cine", "cinematografica")):
        return (
            "Para un look cinematográfico: **cinematic_grade** o el preset **cinematic_editorial** "
            "(contraste + grade + matte + grano + viñeta). Si está deslavada, **auto_color** o **smart_contrast** antes."
        )
    if any(k in m for k in ("plana", "arreglo", "sin fuerza", "sin contraste", "mejoro una foto")):
        return (
            "Foto plana: **smart_contrast**, **curves** (medium) y **structure**. "
            "Atajo: preset **flat_photo_rescue** en Efectos → Mejora IA."
        )
    if any(k in m for k in ("ruido", "noise", "granulado digital")):
        return "**denoise_basic** con strength ~0.35–0.5. No abuses o perderás textura fina."
    if any(k in m for k in ("bruma", "neblina", "haze")):
        return "Con bruma usa **dehaze_basic** (strength ~0.4–0.7). Luego puedes afinar con **exposure** o **hsl_basic**."
    if any(k in m for k in ("piel", "suave", "plástico", "plastic")):
        return (
            "**skin_refine_basic** (strength ~0.2–0.3) suaviza sin GFPGAN. Es básico: puede actuar globalmente. "
            "Para retrato completo prueba preset **portrait_clean**."
        )
    if any(k in m for k in ("no se parece", "identidad", "personaje")):
        return (
            "Identidad: trigger en prompt, LoRA 0.7–0.85, sin referencia de sujeto en modo Con personaje, dataset de cara limpio."
        )
    if "blanco y negro" in m or "b&w" in m:
        return "**bw_dramatic** para B/N dramático."

    pool = FALLBACK_BY_VIEW.get(view) or FALLBACK_BY_VIEW.get("effects", [])
    if pool:
        import random
        return random.choice(pool)
    return "Puedo ayudarte con Mejora IA, prompts o personajes. ¿Qué buscas?"


def enrich_response(
    current_view: str,
    message: str,
    text: str,
    context: dict[str, Any] | None,
) -> tuple[list[str], list[dict[str, Any]]]:
    view = normalize_view(current_view)
    m = _msg_lower(message)
    suggestions: list[str] = []
    actions: list[dict[str, Any]] = []
    seen_a: set[str] = set()

    def add_action(aid: str, label: str | None = None) -> None:
        key = aid
        if aid == "preset" and label:
            key = f"preset:{label}"
        if key in seen_a:
            return
        seen_a.add(key)
        if aid == "preset" and label:
            actions.append(_preset_action(label))
        else:
            actions.append(_edit_action(aid))

    edit_context = view == "effects" or any(
        k in m
        for k in (
            "mejora", "efecto", "editar", "foto", "imagen", "plana", "ruido", "bruma",
            "cinematográf", "piel", "vintage", "exposición", "exposicion",
        )
    )

    if edit_context:
        for keywords, action_ids, sug_lines in _PHRASE_RULES:
            if any(kw in m for kw in keywords):
                for aid in action_ids:
                    if aid == "preset":
                        if "retrato" in m or "portrait" in m:
                            add_action("preset", "portrait_clean")
                        elif "producto" in m or "packshot" in m:
                            add_action("preset", "product_crisp")
                        elif any(k in m for k in ("plana", "plano")):
                            add_action("preset", "flat_photo_rescue")
                        elif any(k in m for k in ("vintage", "retro")):
                            add_action("preset", "vintage_archive")
                        elif any(k in m for k in ("cine", "cinematográf", "editorial")):
                            add_action("preset", "cinematic_editorial")
                    else:
                        add_action(aid)
                for s in sug_lines:
                    if s not in suggestions:
                        suggestions.append(s)

    if view == "foto" and any(k in m for k in ("negative", "negativo")):
        suggestions.append("cgi, plastic skin, deformed face, blurry eyes")

    if view == "characters" and any(k in m for k in ("no se parece", "lora", "trigger")):
        suggestions.append("Quitar referencia de sujeto en modo Con personaje")

    if edit_context and not actions:
        add_action("smart_contrast")
        add_action("cinematic_grade")

    # dedupe suggestions
    seen_s: set[str] = set()
    uniq_s = []
    for s in suggestions:
        if s not in seen_s:
            seen_s.add(s)
            uniq_s.append(s)

    return uniq_s[:6], actions[:6]


def fallback_response(current_view: str, message: str) -> str:
    return _pick_fallback_text(normalize_view(current_view), message)
