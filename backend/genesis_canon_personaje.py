"""Canónigo de personaje: de 2-10 fotos a una hoja de personaje reutilizable.

No entrena nada. La identidad la sostienen las fotos de referencia (IP-Adapter)
y una semilla fija compartida por todas las vistas, de modo que el personaje
salga igual en cada viñeta del cómic.

Si después se quiere más fidelidad, el paquete aprobado sirve ya como dataset
para entrenar la LoRA con Kohya, que es el camino lento pero más fiel.
"""
from __future__ import annotations

import random
from typing import Any

# Vistas de una hoja de personaje clásica. El `prompt` va en inglés porque es
# lo que entienden los checkpoints; la etiqueta es lo que lee el usuario.
VISTAS: list[dict[str, str]] = [
    {
        "id": "frente",
        "label": "De frente, cuerpo entero",
        "prompt": "full body character reference, standing straight, facing camera, front view, neutral pose, arms relaxed at the sides, feet visible, plain flat background",
        "composition": "full_body",
    },
    {
        "id": "tres_cuartos",
        "label": "Tres cuartos",
        "prompt": "full body character reference, three quarter view, body turned 45 degrees, standing, neutral pose, plain flat background",
        "composition": "full_body",
    },
    {
        "id": "perfil",
        "label": "Perfil",
        "prompt": "full body character reference, side view, strict profile, standing, neutral pose, plain flat background",
        "composition": "full_body",
    },
    {
        "id": "espalda",
        "label": "De espaldas",
        "prompt": "full body character reference, back view, seen from behind, standing, neutral pose, plain flat background",
        "composition": "full_body",
    },
    {
        "id": "cabeza",
        "label": "Cabeza, de frente",
        "prompt": "head and shoulders character reference, facing camera, neutral expression, even light, plain flat background",
        "composition": "portrait",
    },
    {
        "id": "cabeza_perfil",
        "label": "Cabeza, de perfil",
        "prompt": "head and shoulders character reference, strict side profile, neutral expression, plain flat background",
        "composition": "portrait",
    },
    {
        "id": "expresiones",
        "label": "Gestos (contento, enfadado)",
        "prompt": "character expression study, same face, smiling and frowning, head only, plain flat background",
        "composition": "portrait",
    },
    {
        "id": "medio",
        "label": "Medio cuerpo, en acción",
        "prompt": "medium shot character reference, half body, hands visible and doing something, plain flat background",
        "composition": "medium_shot",
    },
]

VISTAS_POR_DEFECTO = ["frente", "tres_cuartos", "perfil", "espalda", "cabeza", "expresiones"]

# Lo que sostiene el parecido: misma persona, mismo diseño, nada de variaciones.
ANCLA_IDENTIDAD = (
    "same character as the reference images, identical face, identical hair, "
    "identical clothes and colours, consistent character design, model sheet"
)

NEGATIVO_CANON = (
    "different person, different face, different outfit, inconsistent design, "
    "multiple characters, collage, text, letters, watermark, signature, "
    "cropped head, cropped feet, busy background, props clutter"
)

# Estilos de hoja de personaje. Para cómic interesa la línea, no la foto.
ESTILOS: list[dict[str, str]] = [
    {
        "id": "comic",
        "label": "Cómic / línea",
        "prompt": "comic book character model sheet, clean ink line art, flat colours, cel shading",
    },
    {
        "id": "manga",
        "label": "Manga",
        "prompt": "manga character model sheet, clean lineart, screentone shading, anime style",
    },
    {
        "id": "ilustracion",
        "label": "Ilustración de cuento",
        "prompt": "storybook illustration character sheet, painted, soft texture, warm palette",
    },
    {
        "id": "foto",
        "label": "Fotográfico",
        "prompt": "photographic character reference sheet, studio light, neutral grey backdrop",
    },
]

# Hoja completa en una sola imagen. La hacen las LoRAs tipo CharacterSheet /
# TripleView: con una referencia devuelven frente, lateral y espalda juntos.
# Se elige esta vía antes que ACE++ porque es un solo archivo .safetensors que
# se deja caer en ComfyUI/models/loras, sin flujos ni modelos Fill aparte.
VISTA_HOJA: dict[str, str] = {
    "id": "hoja",
    "label": "Hoja completa en una imagen (frente, lateral, espalda)",
    "prompt": "character sheet of the same character, front view, side view and back view side by side, full body, orthographic, plain flat background",
    "composition": "landscape",
}

_LORA_HOJA_CLAVES: tuple[str, ...] = (
    "charactersheet", "character_sheet", "character-sheet",
    "tripleview", "triple_view", "quadview", "quad_view",
    "turnaround", "charturner", "model_sheet", "modelsheet",
)


def lora_hoja_disponible(loras: list[str] | None) -> str:
    """Devuelve la LoRA de hoja de personaje instalada, si hay alguna."""
    for nombre in loras or []:
        plano = (nombre or "").lower().replace(" ", "")
        if any(clave in plano for clave in _LORA_HOJA_CLAVES):
            return nombre
    return ""


_VISTAS_POR_ID = {v["id"]: v for v in VISTAS}
_VISTAS_POR_ID[VISTA_HOJA["id"]] = VISTA_HOJA
_ESTILOS_POR_ID = {e["id"]: e for e in ESTILOS}


def vistas_seleccionadas(ids: list[str] | None) -> list[dict[str, str]]:
    """Devuelve las vistas pedidas, en el orden del catálogo, sin repetir."""
    pedidos = [i for i in (ids or []) if i in _VISTAS_POR_ID] or list(VISTAS_POR_DEFECTO)
    vistos: set[str] = set()
    orden: list[dict[str, str]] = []
    for v in VISTAS:
        if v["id"] in pedidos and v["id"] not in vistos:
            vistos.add(v["id"])
            orden.append(v)
    return orden


def nueva_semilla() -> int:
    return random.randint(1, 2**31 - 1)


def prompt_de_vista(
    vista: dict[str, str],
    *,
    nombre: str = "",
    notas_fisicas: str = "",
    trigger: str = "",
    estilo: str = "comic",
) -> str:
    """Prompt de una vista: estilo + vista + ancla de identidad + rasgos fijos."""
    estilo_prompt = (_ESTILOS_POR_ID.get(estilo) or _ESTILOS_POR_ID["comic"])["prompt"]
    partes = [estilo_prompt, vista["prompt"], ANCLA_IDENTIDAD]
    rasgos = (notas_fisicas or "").strip()
    if rasgos:
        partes.append(rasgos)
    if trigger.strip():
        partes.insert(0, trigger.strip())
    return ", ".join(p for p in partes if p)


def plan_canon(
    *,
    nombre: str = "",
    notas_fisicas: str = "",
    trigger: str = "",
    estilo: str = "comic",
    vistas: list[str] | None = None,
    refs: list[str] | None = None,
    semilla: int | None = None,
    lora_hoja: str = "",
) -> dict[str, Any]:
    """Qué se va a generar, vista a vista, con la semilla compartida."""
    elegidas = vistas_seleccionadas(vistas)
    if lora_hoja:
        # Con la LoRA instalada, la hoja de las tres vistas va primero: sale en
        # una sola imagen y es la más fiel al parecido.
        elegidas = [VISTA_HOJA] + [v for v in elegidas if v["id"] != VISTA_HOJA["id"]]
    semilla = int(semilla) if semilla else nueva_semilla()
    refs = [r for r in (refs or []) if r]
    return {
        "semilla": semilla,
        "estilo": estilo if estilo in _ESTILOS_POR_ID else "comic",
        "refs": refs,
        "negativo": NEGATIVO_CANON,
        "lora_hoja": lora_hoja or "",
        "vistas": [
            {
                "id": v["id"],
                "label": v["label"],
                "composition_hint": v["composition"],
                "lora": lora_hoja if (lora_hoja and v["id"] == VISTA_HOJA["id"]) else "",
                "prompt": prompt_de_vista(
                    v,
                    nombre=nombre,
                    notas_fisicas=notas_fisicas,
                    trigger=trigger,
                    estilo=estilo,
                ),
            }
            for v in elegidas
        ],
    }


def pack_aprobado(
    *,
    urls: list[str],
    semilla: int,
    estilo: str = "comic",
    vistas: list[str] | None = None,
    notas_fisicas: str = "",
    trigger: str = "",
) -> dict[str, Any]:
    """El canónigo que se guarda en el personaje y manda en cada viñeta."""
    limpias = [u for u in (urls or []) if u][:12]
    return {
        "urls": limpias,
        "semilla": int(semilla) if semilla else 0,
        "estilo": estilo if estilo in _ESTILOS_POR_ID else "comic",
        "vistas": [v for v in (vistas or []) if v in _VISTAS_POR_ID],
        "notas_fisicas": (notas_fisicas or "").strip(),
        "trigger": (trigger or "").strip(),
        "negativo": NEGATIVO_CANON,
        "ancla": ANCLA_IDENTIDAD,
    }


def refs_para_generar(pack: dict[str, Any] | None, *, maximo: int = 4) -> list[str]:
    """Las imágenes del canónigo que se mandan como referencia de identidad."""
    if not isinstance(pack, dict):
        return []
    return [u for u in (pack.get("urls") or []) if u][:maximo]
