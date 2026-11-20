"""Asistente Crear: una pregunta clara → un plan explícito → los params exactos.

Este módulo NO genera nada. Decide qué motor, qué checkpoint y qué LoRA se van a
usar, y lo explica en español para que el usuario lo lea ANTES de pulsar Generar.
El resultado (`body`) es el cuerpo exacto para POST /api/generate/photo.

Regla de oro: nada implícito. Si falta algo (ComfyUI apagado, modelo sin
instalar), el plan lo dice en `bloqueos` y no finge que va a funcionar.
"""
from __future__ import annotations

from typing import Any

# ── Catálogo de objetivos (lo que el usuario quiere hacer) ──────────────────
OBJETIVOS: list[dict[str, str]] = [
    {
        "id": "foto",
        "label": "Una fotografía realista",
        "hint": "Retrato, escena, producto. Nada de dibujo.",
    },
    {
        "id": "ilustracion",
        "label": "Una ilustración para un libro",
        "hint": "Lámina de novela: grabado, lápiz, óleo, cuento.",
    },
    {
        "id": "escena",
        "label": "Poner a una persona o personaje en otro sitio",
        "hint": "Subes una foto (o eliges personaje) y lo llevas a otro lugar.",
    },
    {
        "id": "desnudo",
        "label": "Desnudo o contenido explícito",
        "hint": "Siempre en tu ordenador. Nunca sale a la nube.",
    },
]

ORIGENES: list[dict[str, str]] = [
    {"id": "nada", "label": "Nada: solo mi texto", "hint": "El modelo inventa a la persona."},
    {"id": "foto", "label": "Una foto que subo", "hint": "Se mantiene esa cara."},
    {"id": "personaje", "label": "Un personaje de mi biblioteca", "hint": "Usa su LoRA si la tiene."},
]

# Estilos de ilustración → style_preset que /generate/photo ya entiende.
ESTILOS_ILUSTRACION: list[dict[str, str]] = [
    {"id": "engraving", "label": "Grabado antiguo"},
    {"id": "pencil", "label": "Lápiz / carboncillo"},
    {"id": "ink_blue", "label": "Tinta azul"},
    {"id": "fine_art", "label": "Óleo / pintura"},
    {"id": "line_art", "label": "Línea limpia (para colorear)"},
    {"id": "bw", "label": "Blanco y negro"},
]

_VALID_OBJETIVOS = {o["id"] for o in OBJETIVOS}
_VALID_ORIGENES = {o["id"] for o in ORIGENES}


def _label(options: list[dict[str, str]], oid: str) -> str:
    for o in options:
        if o["id"] == oid:
            return o["label"]
    return oid


def _nombre_corto(fichero: str) -> str:
    return (fichero or "").rsplit("/", 1)[-1].replace(".safetensors", "").replace(".gguf", "")


def build_plan(
    *,
    objetivo: str,
    origen: str = "nada",
    prompt: str = "",
    estilo: str = "",
    subject_refs: list[str] | None = None,
    lora_name: str = "",
    usar_lora: str = "auto",          # "auto" | "si" | "no"
    output_count: int = 1,
    aspect: str = "2:3",
    comfy_ok: bool = False,
    klein_ready: bool = False,
    installed_checkpoints: list[str] | None = None,
    installed_loras: list[str] | None = None,
) -> dict[str, Any]:
    """Devuelve el plan legible + el body exacto para /api/generate/photo."""
    objetivo = (objetivo or "").strip().lower()
    if objetivo not in _VALID_OBJETIVOS:
        objetivo = "foto"
    origen = (origen or "nada").strip().lower()
    if origen not in _VALID_ORIGENES:
        origen = "nada"
    usar_lora = (usar_lora or "auto").strip().lower()
    if usar_lora not in {"auto", "si", "no"}:
        usar_lora = "auto"

    prompt = (prompt or "").strip()
    refs = [r for r in (subject_refs or []) if r]
    ckpts = list(installed_checkpoints or [])
    loras = list(installed_loras or [])
    lora_name = (lora_name or "").strip()

    pasos: list[str] = []
    avisos: list[str] = []
    bloqueos: list[str] = []
    endpoint = "/generate/photo"

    body: dict[str, Any] = {
        "prompt": prompt,
        "subject_refs": refs,
        "output_count": max(1, min(int(output_count or 1), 12)),
        "aspect_ratio": aspect or "2:3",
        "quality_mode": "quality",
        "lora_name": "",
        "visual_profile": "auto",
        "allow_auto_privado_routing": True,
        "flux_mode": "local" if comfy_ok else "hf_api",
    }

    # ── Lo que el usuario escribe es obligatorio salvo con foto + LoRA ──────
    if not prompt and not refs and not lora_name:
        bloqueos.append("Escribe qué quieres ver. Sin texto y sin foto no hay nada que generar.")

    # ── ¿De quién? ─────────────────────────────────────────────────────────
    if origen in {"foto", "personaje"} and not refs and not lora_name:
        bloqueos.append(
            "Has elegido partir de una persona, pero no has subido foto ni elegido personaje."
        )
    if refs:
        pasos.append(f"Mantengo la cara de la foto que has subido ({len(refs)} imagen(es)).")

    # ── LoRA: decisión explícita, nunca a escondidas ────────────────────────
    lora_elegida = ""
    if usar_lora == "no":
        pasos.append("Sin LoRA: solo el modelo base y tu texto.")
    elif lora_name:
        lora_elegida = lora_name
        pasos.append(f"Uso la LoRA que has elegido: {_nombre_corto(lora_name)}.")

    # ── Rutas por objetivo ─────────────────────────────────────────────────
    if objetivo == "ilustracion":
        body["style_preset"] = (estilo or "engraving").strip()
        if body["style_preset"] == "bw":
            body["color_mode"] = "bw"
        body["visual_profile"] = "auto"
        pasos.insert(0, f"Ilustración en estilo «{_label(ESTILOS_ILUSTRACION, body['style_preset'])}».")
        if refs:
            body["guided_intent"] = "illustration_continue"
            pasos.append("Copio la línea, la tinta y el papel de la lámina de referencia.")

    elif objetivo == "escena":
        if not refs:
            bloqueos.append("Para llevar a alguien a otro sitio hace falta al menos una foto suya.")
        body["visual_profile"] = "referencias"
        body["composition_hint"] = "full_body"
        pasos.insert(0, "Llevo a esa persona al lugar que describes, manteniendo su cara.")
        if not comfy_ok:
            bloqueos.append(
                "Las referencias necesitan ComfyUI en tu ordenador. Arráncalo desde el "
                "launcher de Génesis; esto no se puede hacer en la nube."
            )

    elif objetivo == "desnudo":
        body["visual_profile"] = "privado_local"
        body["flux_mode"] = "local"
        pasos.insert(0, "Todo en tu ordenador. Esta imagen no sale a internet.")
        if not comfy_ok:
            bloqueos.append(
                "ComfyUI no responde y el desnudo solo se genera en local. "
                "Arranca ComfyUI y vuelve a intentarlo."
            )
        plan_adulto = _plan_adulto(
            describir_motor=comfy_ok,
            prompt=prompt,
            refs=refs,
            lora_name=lora_elegida,
            usar_lora=usar_lora,
            klein_ready=klein_ready,
            ckpts=ckpts,
            loras=loras,
        )
        pasos.extend(plan_adulto["pasos"])
        avisos.extend(plan_adulto["avisos"])
        for k, v in plan_adulto["body"].items():
            body[k] = v
        if plan_adulto.get("lora"):
            lora_elegida = plan_adulto["lora"]
        if plan_adulto.get("motor") == "klein":
            if refs:
                endpoint = "/generate/klein-edit"
                body = {
                    "image_url": refs[0],
                    "identity_urls": refs[:3],
                    "prompt": prompt,
                    "act": plan_adulto.get("acto") or "libre",
                    "quality": "calidad",
                    "remote_hf": False,
                }
                pasos.append("Klein edita tu propia foto, así que la cara es la tuya de verdad.")
            else:
                avisos.append(
                    "El motor Klein edita una foto tuya y no has subido ninguna: "
                    "sube una foto o el modelo se inventará la persona."
                )

    else:  # foto
        body["visual_profile"] = "realista"
        pasos.insert(0, "Fotografía realista.")
        if refs and not comfy_ok:
            bloqueos.append(
                "Mantener una cara concreta necesita ComfyUI en tu ordenador. Arráncalo."
            )

    if endpoint == "/generate/photo":
        body["lora_name"] = lora_elegida if (lora_elegida and usar_lora != "no") else ""

    # ── Dónde se genera: la frase que el usuario necesita leer ─────────────
    solo_local = (
        objetivo == "desnudo"
        or body.get("visual_profile") == "privado_local"
        or endpoint == "/generate/klein-edit"
    )
    if solo_local:
        donde = "Tu ordenador (ComfyUI). Nunca la nube."
    elif comfy_ok:
        donde = "Tu ordenador (ComfyUI)."
    else:
        donde = "La nube de Hugging Face, porque ComfyUI no responde."
        avisos.append(
            "ComfyUI está apagado: iría a la nube, que modera el contenido y da "
            "resultados genéricos. Arranca ComfyUI para usar tus modelos."
        )

    return {
        "objetivo": objetivo,
        "objetivo_label": _label(OBJETIVOS, objetivo),
        "origen": origen,
        "donde_se_genera": donde,
        "pasos": pasos,
        "avisos": avisos,
        "bloqueos": bloqueos,
        "puede_generar": not bloqueos,
        "endpoint": endpoint,
        "body": body,
    }


def _plan_adulto(
    *,
    describir_motor: bool = True,
    prompt: str,
    refs: list[str],
    lora_name: str,
    usar_lora: str,
    klein_ready: bool,
    ckpts: list[str],
    loras: list[str],
) -> dict[str, Any]:
    """Elige motor/LoRA para desnudo reutilizando el enrutador por acto."""
    pasos: list[str] = []
    avisos: list[str] = []
    body: dict[str, Any] = {}
    lora = lora_name
    motor_elegido = ""
    acto_elegido = ""

    try:
        import act_engine_router as act_router
    except Exception:
        act_router = None

    if act_router is not None:
        bloqueo_animal = act_router.animal_sex_blocked(prompt)
        if bloqueo_animal:
            avisos.append(bloqueo_animal)
        acto = act_router.infer_act(prompt)
        if acto:
            eleccion = act_router.resolve(
                acto, klein_ready=klein_ready, text=prompt, keep_person=bool(refs)
            )
            motor = eleccion.get("engine") or ""
            motor_elegido = motor
            acto_elegido = acto
            etiqueta = act_router.ENGINE_LABELS.get(motor, motor or "SDXL")
            pasos.append(f"Reconozco el acto que pides y uso el motor {etiqueta}.")
            if eleccion.get("hint"):
                pasos.append(eleccion["hint"])
            if usar_lora != "no" and not lora and eleccion.get("lora"):
                lora = eleccion["lora"]
                pasos.append(f"Añado la LoRA que encaja: {_nombre_corto(lora)}.")
            if motor == "zimage":
                body["image_engine"] = "z_image_turbo"
            elif motor == "sdxl":
                body["checkpoint"] = act_router.sdxl_checkpoint()

    # Si no hay acto reconocido, deja que privado_local elija el checkpoint adulto.
    if (
        describir_motor
        and not body.get("checkpoint")
        and not body.get("image_engine")
        and motor_elegido != "klein"
    ):
        try:
            from privado_local_routing import resolve_privado_local_models

            eleccion = resolve_privado_local_models(
                installed_checkpoints=ckpts,
                installed_loras=loras,
                user_lora=lora,
                has_subject=bool(refs),
                has_pose=False,
            )
            if eleccion.get("engine_stack"):
                pasos.append(f"Motor: {eleccion['engine_stack']}.")
            if eleccion.get("warning"):
                avisos.append(eleccion["warning"])
        except Exception:
            pass

    return {
        "pasos": pasos,
        "avisos": avisos,
        "body": body,
        "lora": lora,
        "motor": motor_elegido,
        "acto": acto_elegido,
    }
