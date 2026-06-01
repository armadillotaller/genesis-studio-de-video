"""Director Visual 1 — planes ejecutables limitados a Foto-IA (acciones + presets existentes).

Sin Ollama obligatorio: reglas por intención en español/inglés básico.
Bloquea peticiones de cuerpo, inpainting, pose, face swap, etc.
"""
from __future__ import annotations

import re
from typing import Any

import image_edit_engine as ied

ALLOWED_ACTIONS = frozenset(ied.SUPPORTED_ACTIONS)
ALLOWED_PRESETS = frozenset(ied.PRESET_IDS)

BLOCKED_BODY = (
    "cuerpo", "body", "agrandar", "adelgazar", "engord", "pecho", "cadera", "glute",
    "brazo", "pierna", "muslo", "cintura", "abdomen", "busto",
)
BLOCKED_POSE_SCENE = (
    "pose", "postura", "recolocar", "mover persona", "mover la persona", "otra escena",
    "poner en", "cambiar escena", "face swap", "cambiar cara", "intercambiar cara",
    "sustituir rostro",
)
BLOCKED_INPAINT = (
    "inpaint", "inpainting", "borrar objeto", "quitar objeto", "eliminar objeto",
    "quitar persona", "borrar persona", "sustituir ropa", "cambiar ropa", "cambiar outfit",
    "quitar fondo", "eliminar fondo", "segmentar", "sam2", "lama",
)


def _msg_lower(message: str) -> str:
    return (message or "").strip().lower()


def detect_block(message: str) -> tuple[bool, str | None]:
    m = _msg_lower(message)
    if not m:
        return False, None

    for kw in BLOCKED_BODY:
        if kw in m:
            return True, "body_edit"
    for kw in BLOCKED_POSE_SCENE:
        if kw in m:
            return True, "pose_scene"
    for kw in BLOCKED_INPAINT:
        if kw in m:
            return True, "inpaint_mask"

    if re.search(r"\bcamb(i|ia|ie)\w*\s+(el\s+)?cuerpo", m):
        return True, "body_edit"
    if "cambiale el cuerpo" in m or "cámbiale el cuerpo" in m:
        return True, "body_edit"

    return False, None


def blocked_response(reason: str | None = None) -> dict[str, Any]:
    return {
        "intent": "blocked_advanced_edit",
        "text": (
            "Eso requiere máscaras/inpainting/pose editing y queda fuera del Director Visual 1. "
            "Puedo ayudarte con look, color, contraste, ambiente, grano, viñeta o presets seguros."
        ),
        "plan": [],
        "can_execute": False,
        "requires_confirmation": False,
        "blocked": True,
        "block_reason": reason or "advanced_edit",
    }


def _step(action: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"action": action, "params": params or {}}


def _preset(preset_id: str) -> dict[str, Any]:
    return _step("preset", {"preset": preset_id})


def build_visual_plan(message: str, view: str = "effects") -> dict[str, Any]:
    """Construye plan + metadatos para execute=false."""
    blocked, reason = detect_block(message)
    if blocked:
        return blocked_response(reason)

    m = _msg_lower(message)
    view = (view or "effects").strip().lower()

    # ── intenciones (orden: específico → general) ───────────────────────────

    if any(k in m for k in ("blanco y negro", "b&w", "blanco negro", "monocrom", "dramático en bn")):
        return {
            "intent": "bw_dramatic",
            "text": "Aplico blanco y negro dramático con mezcla de canales y curva.",
            "plan": [_step("bw_dramatic", {})],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("bruma", "neblina", "haze", "quita bruma", "quitar bruma")):
        return {
            "intent": "dehaze",
            "text": "Quito bruma con dehaze básico y ajusto ligeramente el color después.",
            "plan": [
                _step("dehaze_basic", {"strength": 0.55}),
                _step("hsl_basic", {"vibrance": 0.12, "saturation": 1.03}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("ruido", "noise", "reduce ruido", "reducir ruido", "granulado digital")):
        return {
            "intent": "denoise",
            "text": "Reduzco ruido con denoise suave para no perder textura fina.",
            "plan": [_step("denoise_basic", {"strength": 0.42})],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("piel", "suavizar", "suave sin plástico", "plastic", "poros", "limpia este retrato", "retrato limpio")):
        if any(k in m for k in ("retrato", "portrait", "limpia", "limpiar")):
            return {
                "intent": "portrait_clean",
                "text": "Limpio el retrato con el preset portrait_clean (color, piel suave, nitidez ligera).",
                "plan": [_preset("portrait_clean")],
                "can_execute": True,
                "requires_confirmation": True,
                "blocked": False,
            }
        return {
            "intent": "skin_soft",
            "text": (
                "Suavizo piel con skin_refine_basic (básico, sin GFPGAN). "
                "Puede actuar de forma global si no detecta cara."
            ),
            "plan": [_step("skin_refine_basic", {"strength": 0.26})],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("tétric", "tetric", "gótic", "gotic", "gothic", "oscuro", "sombrío", "somrio", "moody")):
        return {
            "intent": "gothic_mood",
            "text": "Te propongo un look tétrico con base vintage, matte, grano y viñeta.",
            "plan": [
                _preset("vintage_archive"),
                _step("matte", {"lift": 0.09}),
                _step("grain", {"amount": 16}),
                _step("vignette", {"strength": 0.38, "feather": 1.7}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("cinematográf", "cinematograf", "cinematic", "más cine", "editorial", "película")):
        return {
            "intent": "cinematic_mood",
            "text": "Look cinematográfico con el preset cinematic_editorial (contraste, grade, matte, grano, viñeta).",
            "plan": [_preset("cinematic_editorial")],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("vintage", "retro", "archivo", "antigua", "look vintage", "dale look vintage")):
        return {
            "intent": "vintage_look",
            "text": "Look vintage/archivo con preset vintage_archive.",
            "plan": [_preset("vintage_archive")],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("plana", "plano", "sin contraste", "arregla", "rescate", "foto plana")):
        return {
            "intent": "flat_rescue",
            "text": "Rescato una foto plana con sombras, contraste, curvas y estructura (preset flat_photo_rescue).",
            "plan": [_preset("flat_photo_rescue")],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("producto", "packshot", "ecommerce", "nítido producto")):
        return {
            "intent": "product_crisp",
            "text": "Producto nítido con preset product_crisp.",
            "plan": [_preset("product_crisp")],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("más contraste", "mas contraste", "contraste", "contrasty")):
        return {
            "intent": "more_contrast",
            "text": "Subo contraste con smart_contrast y microcontraste en structure.",
            "plan": [
                _step("smart_contrast", {"strength": 1.15}),
                _step("structure", {"strength": 0.38, "radius": 24.0}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("apagada", "oscura", "más luz", "sombras", "subexpon")):
        return {
            "intent": "lift_exposure",
            "text": "Levanto sombras y exposición global con exposure + vibrance suave.",
            "plan": [
                _step("exposure", {"shadows": 0.30, "exposure": 0.14, "highlights": -0.06}),
                _step("hsl_basic", {"vibrance": 0.14}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    if any(k in m for k in ("deslavada", "mal color", "balance")):
        return {
            "intent": "color_balance",
            "text": "Corrijo color con auto_color y un toque de hsl.",
            "plan": [
                _step("auto_color", {}),
                _step("hsl_basic", {"vibrance": 0.16}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    # Default seguro en pantalla effects / mensaje genérico de mejora
    if view in ("effects", "efectos", "mejora ia") or any(k in m for k in ("mejora", "editar", "imagen", "foto")):
        return {
            "intent": "gentle_enhance",
            "text": "Mejora equilibrada: auto color, contraste inteligente y un toque de estructura.",
            "plan": [
                _step("auto_color", {}),
                _step("smart_contrast", {"strength": 1.05}),
                _step("structure", {"strength": 0.30, "radius": 22.0}),
            ],
            "can_execute": True,
            "requires_confirmation": True,
            "blocked": False,
        }

    return {
        "intent": "unknown",
        "text": (
            "No reconozco una intención de estilo clara. Prueba: «más cinematográfica», "
            "«look vintage», «arregla foto plana» o «quita bruma»."
        ),
        "plan": [],
        "can_execute": False,
        "requires_confirmation": False,
        "blocked": False,
    }


def validate_plan_steps(plan: list[dict[str, Any]]) -> None:
    if not plan:
        raise ValueError("Plan vacío.")
    for i, step in enumerate(plan):
        action = (step.get("action") or "").strip().lower()
        if action not in ALLOWED_ACTIONS:
            raise ValueError(f"Paso {i + 1}: acción '{action}' no permitida.")
        params = step.get("params") if isinstance(step.get("params"), dict) else {}
        if action == "preset":
            pid = (params.get("preset") or "").strip().lower()
            if pid not in ALLOWED_PRESETS:
                raise ValueError(f"Paso {i + 1}: preset '{pid}' no permitido.")
