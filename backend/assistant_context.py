"""Contexto por pantalla para el Asistente IA canónico (ASISTENTE-IA-2).

Reglas de sugerencias/acciones: solo placeholders (enabled=false); no ejecutan motores.
"""
from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# System prompts por pantalla
# ---------------------------------------------------------------------------

BASE_PROMPT = (
    "Eres el asistente visual de Génesis Studio de Video (Halia). "
    "Ayudas con fotografía, edición, prompts, personajes, LoRAs, estilos, composición, color e iluminación. "
    "No cambias archivos ni ejecutas motores. Respuestas en español: cortas (1–3 párrafos), prácticas y accionables. "
    "Si recomiendas una acción de Mejora IA, nómbrala exactamente: auto_color, smart_contrast, structure, "
    "sharpen, cinematic_grade o bw_dramatic."
)

VIEW_PROMPTS: dict[str, str] = {
    "foto": (
        "\n\n[PANTALLA: Crear Fotografía]\n"
        "Ayuda con: prompts fotográficos editoriales, negative prompts, estilo, composición, luz, ratio, "
        "modos Desde texto / Desde referencias / Con personaje. "
        "En modo Con personaje: el LoRA, trigger y checkpoint se cargan solos; el usuario solo describe escena, "
        "ropa, lugar y emoción. No pidas rutas ComfyUI ni archivos .safetensors manualmente. "
        "Sugiere negatives anti-plástico: cgi, plastic skin, deformed face, bad anatomy, overprocessed. "
        "Para retratos: lente 85mm, luz natural, fondo desenfocado, piel realista."
    ),
    "effects": (
        "\n\n[PANTALLA: Efectos · pestaña Mejora IA]\n"
        "Explica y recomienda estas acciones locales (Pillow, sin modelos pesados):\n"
        "- auto_color: balance automático de color/exposición por canal.\n"
        "- smart_contrast: contraste local (claridad sin quemar luces).\n"
        "- structure: microcontraste / textura.\n"
        "- sharpen: nitidez básica (usar con moderación).\n"
        "- cinematic_grade: look editorial/cinematográfico (curvas, viñeta suave).\n"
        "- bw_dramatic: blanco y negro dramático.\n"
        "Mapeo de intención → acción:\n"
        "· «más cinematográfica» → cinematic_grade\n"
        "· «le falta fuerza / plana» → smart_contrast + structure\n"
        "· «blanco y negro dramático» → bw_dramatic\n"
        "· «se ve blanda / falta nitidez» → sharpen (con cuidado, poco)\n"
        "· «mal color / deslavada» → auto_color"
    ),
    "characters": (
        "\n\n[PANTALLA: Personajes]\n"
        "Ayuda con el flujo Génesis:\n"
        "- Personaje rápido por referencias: ficha + fotos de referencia, sin entrenar LoRA; sirve para probar.\n"
        "- LoRA Pro: dataset preparado, entrenamiento Kohya, trigger único, .safetensors en biblioteca.\n"
        "Explica: trigger_word en cada prompt; captions con el token; dataset limpio (caras reales en carpeta cara); "
        "por qué una LoRA falla (pocas fotos, duplicados, mismo outfit, trigger ausente, peso LoRA alto, "
        "referencia de sujeto compitiendo con LoRA en modo Con personaje). "
        "Personajes prepara; Crear Fotografía produce."
    ),
    "gallery": (
        "\n\n[PANTALLA: Galería / Historial]\n"
        "Ayuda a: elegir la mejor variante, detectar problemas (ojos borrosos, piel plástica, anatomía), "
        "sugerir pasar a Efectos → Mejora IA, o nueva generación con prompt/negative ajustado. "
        "Si hay metadata de job (checkpoint, LoRA, seed), úsala para explicar diferencias entre resultados."
    ),
}

# Acciones Mejora IA (placeholder)
EDIT_ACTIONS: dict[str, str] = {
    "auto_color": "Aplicar balance automático de color",
    "smart_contrast": "Aplicar contraste inteligente",
    "structure": "Aplicar estructura / microcontraste",
    "sharpen": "Aplicar nitidez (con moderación)",
    "cinematic_grade": "Aplicar grado cinematográfico",
    "bw_dramatic": "Aplicar blanco y negro dramático",
}

# Fallbacks contextuales cuando Ollama no está disponible
FALLBACK_BY_VIEW: dict[str, list[str]] = {
    "foto": [
        "En Crear Fotografía, escribe la escena en lenguaje natural. En modo Con personaje el trigger y LoRA "
        "ya van cargados: no los repitas a mano salvo que quieras reforzar identidad.",
        "Negative útil: cgi, plastic skin, deformed face, bad anatomy, blurry eyes, overprocessed.",
        "Para retrato editorial: 85mm, luz natural lateral, fondo desenfocado, piel realista, mirada a cámara.",
    ],
    "effects": [
        "Para un look más cinematográfico, prueba cinematic_grade en Mejora IA.",
        "Si la foto se ve plana: smart_contrast y luego structure. Si queda blanda, un toque de sharpen.",
        "Blanco y negro dramático: bw_dramatic. Mal balance de color: auto_color.",
    ],
    "characters": [
        "Si el personaje no se parece: revisa que el trigger esté en el prompt, peso LoRA ~0.7–0.85, "
        "dataset de cara limpio y sin referencia de sujeto en modo Con personaje.",
        "LoRA Pro necesita dataset variado (ángulos, luz, ropa). Personaje por referencias es más rápido pero menos fiable.",
        "Captions coherentes con el trigger ayudan en el entrenamiento.",
    ],
    "gallery": [
        "Compara variantes por ojos, piel y manos. La mejor suele tener mirada nítida y sin artefactos en bordes.",
        "Si una imagen casi funciona, llévala a Efectos → Mejora IA antes de regenerar.",
        "Para la siguiente generación, anota qué negative corregiría el fallo que ves.",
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

    mode = (ctx.get("creation_mode") or ctx.get("mode") or "").strip()
    if mode:
        parts.append(f" Modo UI: {mode}.")

    char_name = (ctx.get("character_name") or ctx.get("selected_character") or "").strip()
    if char_name:
        parts.append(f" Personaje seleccionado: {char_name}.")

    parts.append(VIEW_PROMPTS.get(view, "\n\n[PANTALLA: general]\nAyuda creativa breve según la pregunta."))
    return "".join(parts)


def _msg_lower(message: str) -> str:
    return (message or "").lower()


def _pick_fallback_text(view: str, message: str) -> str:
    """Respuesta fallback determinista para preguntas frecuentes."""
    m = _msg_lower(message)
    view = normalize_view(view)

    if any(k in m for k in ("cinematográf", "cinematograf", "cinematic", "película", "pelicula")):
        return (
            "Para un look más cinematográfico, en Efectos → Mejora IA usa **cinematic_grade**: "
            "curvas tipo editorial, viñeta suave y contraste controlado. "
            "Si antes la imagen está deslavada, aplica antes **auto_color** o **smart_contrast**."
        )

    if any(k in m for k in ("no se parece", "no parece", "identidad", "no se ve como", "no reconoce")):
        return (
            "Si el personaje no se parece: (1) confirma el **trigger** en el prompt en modo Con personaje; "
            "(2) peso LoRA 0.7–0.85; (3) no uses referencia de sujeto/cara — compite con el LoRA; "
            "(4) revisa el dataset (caras limpias, variedad de ángulos y luz); "
            "(5) si v1 falla, prepara v2 con más recortes faciales reales antes de reentrenar."
        )

    if any(k in m for k in ("plana", "plano", "sin contraste", "deslavada", "sin fuerza", "mejoro una foto")):
        return (
            "Para una foto plana: en Mejora IA prueba **smart_contrast** (contraste local) y luego **structure** "
            "(microcontraste). Si el color global falla, **auto_color** antes. "
            "Nitidez solo al final y con poco: **sharpen**."
        )

    if "blanco y negro" in m or "b&w" in m or "blanco negro" in m:
        return "Para blanco y negro dramático usa **bw_dramatic** en Mejora IA. Si el contraste base es bajo, aplica antes smart_contrast."

    if "blanda" in m or "desenfocad" in m or "nitidez" in m:
        return "Si se ve blanda, un toque de **sharpen** puede ayudar — poco, para no crear halos. Antes valora smart_contrast + structure."

    pool = FALLBACK_BY_VIEW.get(view) or FALLBACK_BY_VIEW.get("foto", [])
    if pool:
        import random
        return random.choice(pool)
    return "Puedo ayudarte con prompts, personajes, Mejora IA o elegir resultados. ¿Qué quieres conseguir?"


def _edit_action(action_id: str) -> dict[str, Any]:
    return {
        "label": EDIT_ACTIONS.get(action_id, action_id),
        "action": action_id,
        "enabled": False,
    }


def enrich_response(
    current_view: str,
    message: str,
    text: str,
    context: dict[str, Any] | None,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Deriva suggestions y actions placeholder desde pantalla + mensaje."""
    view = normalize_view(current_view)
    m = _msg_lower(message)
    suggestions: list[str] = []
    actions: list[dict[str, Any]] = []

    if view == "effects" or any(k in m for k in ("mejora", "efecto", "editar", "cinematográf", "contraste", "nitidez", "plana")):
        if any(k in m for k in ("cinematográf", "cinematograf", "cinematic", "película")):
            actions.append(_edit_action("cinematic_grade"))
            suggestions.extend(["Aplicar grado cinematográfico", "Revisar contraste antes del grade"])
        if any(k in m for k in ("plana", "plano", "sin contraste", "deslavada", "sin fuerza", "mejoro")):
            actions.append(_edit_action("smart_contrast"))
            actions.append(_edit_action("structure"))
            suggestions.extend(["Contraste local + estructura", "Balance de color previo (auto_color)"])
        if "blanco y negro" in m or "b&w" in m:
            actions.append(_edit_action("bw_dramatic"))
            suggestions.append("Blanco y negro dramático")
        if any(k in m for k in ("blanda", "desenfocad", "nitidez", "sharp")):
            actions.append(_edit_action("sharpen"))
            suggestions.append("Nitidez moderada al final del pipeline")
        if any(k in m for k in ("color", "balance", "deslavada", "amarill")):
            actions.append(_edit_action("auto_color"))
            suggestions.append("Balance automático de color")

    if view == "foto":
        suggestions.extend([
            "Añadir negative anti-plástico",
            "Modo Con personaje + escena en una frase",
            "Luz lateral + 85mm en el prompt",
        ])
        if any(k in m for k in ("negative", "negativo")):
            suggestions.append("cgi, plastic skin, deformed face, blurry eyes")

    if view == "characters":
        suggestions.extend([
            "Revisar trigger en el prompt",
            "Peso LoRA 0.7–0.85",
            "Dataset cara limpio para v2",
        ])
        if any(k in m for k in ("no se parece", "identidad", "lora", "trigger", "dataset")):
            suggestions.append("Quitar referencia de sujeto en modo Con personaje")

    if view == "gallery":
        suggestions.extend([
            "Comparar ojos y piel entre variantes",
            "Llevar a Mejora IA si casi funciona",
            "Regenerar con negative más estricto",
        ])

    # Deduplicate preserving order
    seen_s: set[str] = set()
    uniq_s: list[str] = []
    for s in suggestions:
        if s not in seen_s:
            seen_s.add(s)
            uniq_s.append(s)
    suggestions = uniq_s[:5]

    seen_a: set[str] = set()
    uniq_a: list[dict[str, Any]] = []
    for a in actions:
        aid = a.get("action", "")
        if aid and aid not in seen_a:
            seen_a.add(aid)
            uniq_a.append(a)
    actions = uniq_a[:4]

    # Generic placeholders if nothing matched (effects screen)
    if view == "effects" and not actions:
        actions = [_edit_action("cinematic_grade"), _edit_action("smart_contrast")]

    return suggestions, actions


def fallback_response(current_view: str, message: str) -> str:
    return _pick_fallback_text(normalize_view(current_view), message)
