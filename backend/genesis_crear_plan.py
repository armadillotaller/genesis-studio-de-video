"""Asistente Crear: una pregunta clara → un plan explícito → los params exactos.

Este módulo NO genera nada. Decide qué motor, qué checkpoint y qué LoRA se van a
usar, y lo explica en español para que el usuario lo lea ANTES de pulsar Generar.
El resultado (`body`) es el cuerpo exacto para POST /api/generate/photo.

Regla de oro: nada implícito. Si falta algo (ComfyUI apagado, modelo sin
instalar), el plan lo dice en `bloqueos` y no finge que va a funcionar.
"""
from __future__ import annotations

import uuid
from typing import Any

from genesis_canon_personaje import ANCLA_IDENTIDAD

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
    {"id": "comic", "label": "Cómic"},
    {"id": "bw", "label": "Blanco y negro"},
]

_VALID_OBJETIVOS = {o["id"] for o in OBJETIVOS}
_VALID_ORIGENES = {o["id"] for o in ORIGENES}

# Tamaños SDXL (múltiplos de 64). El asistente manda el formato; sin esto el
# backend deja el lienzo en 1024×1024 y el botón de formato no hace nada.
_ASPECT_PX: dict[str, tuple[int, int]] = {
    "1:1": (1024, 1024),
    "2:3": (832, 1216),
    "3:2": (1216, 832),
    "9:16": (768, 1344),
    "16:9": (1344, 768),
}


def _label(options: list[dict[str, str]], oid: str) -> str:
    for o in options:
        if o["id"] == oid:
            return o["label"]
    return oid


# El estilo de la lámina lo pone su modelo, no una frase añadida al texto.
_ESTILO_ARCHIVO = {
    "engraving": "Illus_Grabado_SDXL.safetensors",
    "pencil": "Illus_Carboncillo_SDXL.safetensors",
    "ink_blue": "Illus_Libro_Antiguo_SDXL.safetensors",
    "fine_art": "Illus_Libro_Antiguo_SDXL.safetensors",
    "comic": "Western_Comic",
}


def _instalado(nombre: str, ficheros: list[str]) -> str:
    clave = (nombre or "").lower()
    if not clave:
        return ""
    for fichero in ficheros or []:
        if clave in fichero.lower():
            return fichero
    return ""


def _nombre_corto(fichero: str) -> str:
    return (fichero or "").rsplit("/", 1)[-1].replace(".safetensors", "").replace(".gguf", "")


def _ya_esta(texto: str, trozo: str) -> bool:
    return bool(trozo) and trozo.lower() in (texto or "").lower()


def _prompt_de_personaje(prompt: str, *, notas: str = "", trigger: str = "") -> str:
    """El texto del usuario manda. Detrás van los rasgos fijos y el ancla de parecido.

    El ancla es lo que pide «la misma cara, el mismo pelo, la misma ropa» en cada
    viñeta. Si no se mete en el prompt, el plan lo promete y el modelo no lo ve.
    """
    partes: list[str] = []
    if trigger and not _ya_esta(prompt, trigger):
        partes.append(trigger.strip())
    if prompt.strip():
        partes.append(prompt.strip())
    if notas and not _ya_esta(prompt, notas):
        partes.append(notas.strip())
    if not _ya_esta(prompt, ANCLA_IDENTIDAD):
        partes.append(ANCLA_IDENTIDAD)
    return ", ".join(partes)


def build_plan(
    *,
    objetivo: str,
    origen: str = "nada",
    prompt: str = "",
    estilo: str = "",
    subject_refs: list[str] | None = None,
    pose_refs: list[str] | None = None,
    serie: str = "una",
    lora_name: str = "",
    usar_lora: str = "auto",          # "auto" | "si" | "no"
    output_count: int = 1,
    aspect: str = "2:3",
    color: str = "color",
    foto_tipo: str = "",
    comfy_ok: bool = False,
    klein_ready: bool = False,
    personaje: dict[str, Any] | None = None,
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
    poses = [r for r in (pose_refs or []) if r]
    serie = (serie or "una").strip().lower()
    if serie not in {"una", "variations", "narrative", "shot_list", "pose_gallery"}:
        serie = "una"
    ckpts = list(installed_checkpoints or [])
    loras = list(installed_loras or [])
    lora_name = (lora_name or "").strip()

    pasos: list[str] = []
    avisos: list[str] = []
    bloqueos: list[str] = []
    endpoint = "/generate/photo"
    accion_sugerida = ""

    body: dict[str, Any] = {
        "prompt": prompt,
        "subject_refs": [],
        "output_count": max(1, min(int(output_count or 1), 30)),
        "aspect_ratio": aspect or "2:3",
        "quality_mode": "quality",
        "lora_name": "",
        "visual_profile": "auto",
        "allow_auto_privado_routing": True,
        "flux_mode": "local",
    }

    # ── Lo que el usuario escribe es obligatorio salvo con foto + LoRA ──────
    if not prompt and not refs and not lora_name:
        bloqueos.append("Escribe qué quieres ver. Sin texto y sin foto no hay nada que generar.")

    # ── ¿De quién? ─────────────────────────────────────────────────────────
    canon_semilla = 0
    if origen == "personaje":
        if not personaje:
            bloqueos.append("Elige el personaje de tu biblioteca.")
        else:
            nombre_pj = (personaje.get("nombre") or "ese personaje").strip()
            canon_refs = [r for r in (personaje.get("refs") or []) if r]
            if canon_refs:
                refs = canon_refs[:4]
                canon_semilla = int(personaje.get("semilla") or 0)
                pasos.append(
                    f"Uso el canónigo de {nombre_pj}: sus vistas aprobadas como "
                    "referencia y su misma semilla, para que salga igual que "
                    "en las otras viñetas."
                )
                notas_pj = (personaje.get("notas") or "").strip()
                if notas_pj:
                    pasos.append(f"Añado sus rasgos fijos: {notas_pj}.")
                if personaje.get("lora") and usar_lora != "no" and not lora_name:
                    lora_name = personaje["lora"]
                    pasos.append(f"Y su LoRA entrenada: {_nombre_corto(lora_name)}.")
                trigger_pj = (personaje.get("trigger") or "").strip()
                prompt = _prompt_de_personaje(
                    prompt,
                    notas=notas_pj,
                    trigger=trigger_pj if (lora_name and usar_lora != "no") else "",
                )
                body["prompt"] = prompt
            else:
                bloqueos.append(
                    f"{nombre_pj} todavía no tiene canónigo, así que no puedo "
                    "garantizar que salga igual. Créalo primero: son unos minutos "
                    "y vale para todo el cómic."
                )
                accion_sugerida = "crear_canon"
    elif origen == "foto" and not refs and not lora_name:
        bloqueos.append(
            "Has elegido partir de una foto, pero no has subido ninguna."
        )
    if refs and origen != "personaje":
        pasos.append(f"Mantengo la cara de la foto que has subido ({len(refs)} imagen(es)).")

    # ── LoRA: decisión explícita, nunca a escondidas ────────────────────────
    lora_elegida = ""
    if usar_lora == "no":
        pasos.append("Sin LoRA: solo el modelo base y tu texto.")
    elif lora_name:
        lora_elegida = lora_name
        if not any("LoRA" in p for p in pasos):
            pasos.append(f"Uso la LoRA que has elegido: {_nombre_corto(lora_name)}.")

    from crear_photo_guard import is_style_lora, parse_body_edits

    ediciones = parse_body_edits(prompt)
    if objetivo != "ilustracion" and lora_elegida and is_style_lora(lora_elegida):
        avisos.append(
            f"«{_nombre_corto(lora_elegida)}» es una LoRA de dibujo o grabado. "
            "En fotografía no la uso, para que salga en color y realista. "
            "Si quieres ese estilo, elige Ilustración."
        )
        lora_elegida = ""
        lora_name = ""

    # ── Rutas por objetivo ─────────────────────────────────────────────────
    if objetivo == "ilustracion":
        body["style_preset"] = (estilo or "engraving").strip()
        if body["style_preset"] == "bw":
            body["color_mode"] = "bw"
        # Juggernaut aguanta el LoRA de estilo. Auto, con texto adulto, se iría al modelo de foto.
        body["visual_profile"] = "realista"
        body["allow_auto_privado_routing"] = False
        archivo = _ESTILO_ARCHIVO.get(body["style_preset"], "")
        modelo_estilo = _instalado(archivo, loras) if usar_lora != "no" and not lora_elegida else ""
        if modelo_estilo:
            lora_elegida = modelo_estilo
            pasos.insert(0, f"Ilustración. El estilo lo hace el modelo {_nombre_corto(modelo_estilo)}.")
        else:
            pasos.insert(0, f"Ilustración en estilo «{_label(ESTILOS_ILUSTRACION, body['style_preset'])}».")
        if refs and not comfy_ok:
            bloqueos.append(
                "Mantener a esa persona en la ilustración necesita ComfyUI local. Arráncalo."
            )

    elif objetivo == "escena":
        if not refs:
            bloqueos.append("Para llevar a alguien a otro sitio hace falta al menos una foto suya.")
        body["visual_profile"] = "referencias"
        body["image_intent"] = "persona"
        body["image_engine"] = "kontext"
        body.pop("zimage_unet", None)
        body["composition_hint"] = "full_body"
        pasos.insert(0, "Retrato con FLUX Kontext: la cara es la de la foto, el sitio es el que escribes.")
        if not comfy_ok:
            bloqueos.append(
                "Las referencias necesitan ComfyUI en tu ordenador. Arráncalo desde el "
                "launcher de Génesis; esto no se puede hacer en la nube."
            )

    elif objetivo == "desnudo":
        body["visual_profile"] = "privado_local"
        body["flux_mode"] = "local"
        body["image_intent"] = "x"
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
            klein_ready=False,
            ckpts=ckpts,
            loras=loras,
        )
        pasos.extend(p for p in plan_adulto["pasos"] if "Klein" not in p)
        avisos.extend(plan_adulto["avisos"])
        for k, v in plan_adulto["body"].items():
            if k == "image_engine" and v == "z_image_turbo":
                continue
            body[k] = v
        if plan_adulto.get("lora") and "klein" not in plan_adulto["lora"].lower():
            lora_elegida = plan_adulto["lora"]
        if not body.get("checkpoint"):
            foto = _instalado("lustify", ckpts)
            if foto:
                body["checkpoint"] = foto
            pasos.append("El modelo es Lustify: fotografía explícita. El de 6 GB no entra.")

    else:  # foto
        body["visual_profile"] = "realista"
        tipo = (foto_tipo or "").strip().lower()
        if tipo == "x":
            body["image_intent"] = "x"
            body["visual_profile"] = "privado_local"
            pasos.insert(0, "Intimidad. El modelo es Lustify, en tu ordenador.")
        elif tipo == "entorno" or (not tipo and not refs):
            body["image_intent"] = "entorno"
            body["image_engine"] = "z_image_turbo"
            body["zimage_unet"] = "z_image_turbo_bf16.safetensors"
            pasos.insert(0, "Entorno con Z-Image. No hay una persona concreta que mantener.")
        else:
            body["image_intent"] = "persona"
            body["image_engine"] = "kontext"
            body.pop("zimage_unet", None)
            if not refs:
                bloqueos.append("Para un retrato hace falta la foto de la persona, o su canónigo.")
            pasos.insert(0, "Retrato con FLUX Kontext: usa la cara de las fotos.")
        if (color or "").strip().lower() == "bw":
            body["color_mode"] = "bw"
            pasos.insert(0, "Fotografía en blanco y negro.")
        if not comfy_ok:
            bloqueos.append("Arranca ComfyUI. Estas fotos se hacen en tu ordenador.")

    # El menú manda el medio. Una foto no pasa al modelo de edición, aunque el texto sea adulto.
    if objetivo != "desnudo" and endpoint == "/generate/photo":
        from adult_local_detection import detect_adult_local_intent

        if detect_adult_local_intent(prompt) and objetivo == "ilustracion":
            body["flux_mode"] = "local"
            pasos.append("Sigue siendo la ilustración elegida. No pasa al modelo de fotografía.")
        elif (
            detect_adult_local_intent(prompt)
            and objetivo in {"foto", "escena"}
            and (foto_tipo or "").strip().lower() not in {"persona", "entorno"}
        ) or (
            objetivo in {"foto", "escena"}
            and ediciones.explicit
            and (foto_tipo or "").strip().lower() != "entorno"
        ):
            body["visual_profile"] = "privado_local"
            body["flux_mode"] = "local"
            foto = _instalado("lustify", ckpts)
            if foto:
                body["checkpoint"] = foto
            body["image_intent"] = "x"
            body.pop("image_engine", None)
            body.pop("zimage_unet", None)
            pasos.append("El modelo es Lustify: fotografía explícita. El de 6 GB no entra.")

    if ediciones.changes_body and objetivo != "ilustracion":
        pasos.append(
            "Tus cambios de cuerpo y ropa van escritos tal cual en la orden"
            + ("" if lora_elegida else " (no hace falta LoRA)")
            + ": el programa los pone delante del texto, refuerza el negativo "
            "y deja que la foto cambie lo bastante para que se vean."
        )
    if objetivo != "ilustracion" and (color or "").strip().lower() != "bw":
        pasos.append("Fotografía en color y realista: bloqueo grabado, dibujo y blanco y negro.")

    if usar_lora == "si" and not lora_elegida:
        bloqueos.append(
            "Has dicho que sí a la LoRA, pero no has elegido cuál. "
            "Elige una de la lista, o marca «Que decida el programa»."
        )
    elif usar_lora == "auto" and not lora_elegida and not any(p.startswith("Sin LoRA") for p in pasos):
        pasos.append("Sin LoRA: ninguna encaja con lo que pides. Uso solo el modelo base y tu texto.")

    if endpoint == "/generate/photo":
        body["prompt"] = prompt
        body["subject_refs"] = refs
        body["lora_name"] = lora_elegida if (lora_elegida and usar_lora != "no") else ""
        if body["lora_name"] and objetivo != "ilustracion":
            body["lora_strength"] = 0.85
        ancho, alto = _ASPECT_PX.get((body.get("aspect_ratio") or "2:3"), (832, 1216))
        body["width"] = ancho
        body["height"] = alto
        if canon_semilla:
            body["continuity_seed"] = canon_semilla
        if int(body.get("output_count") or 1) > 1 and serie == "una":
            body["series_id"] = uuid.uuid4().hex

    if serie != "una":
        cuantas = max(1, min(int(output_count or 1), 30))
        sujeto = list(refs)
        escenas = list(poses)
        if serie == "pose_gallery" and not escenas:
            escenas = list(refs)
            sujeto = []
        if serie == "pose_gallery" and not escenas:
            bloqueos.append(
                "El álbum necesita las fotos de las escenas. Súbelas y saco una imagen de cada una."
            )
        else:
            if serie == "pose_gallery":
                cuantas = min(30, len(escenas))
        nombres = {
            "variations": "Variaciones: la misma escena, otras poses",
            "narrative": "Secuencia: las escenas avanzan la historia",
            "shot_list": "Planos: del general al detalle",
            "pose_gallery": "Álbum: una imagen por cada foto de escena",
        }
        perfil = "privado_local" if objetivo == "desnudo" else (body.get("visual_profile") or "auto")
        endpoint = "/generate/photo-series"
        body = {
            "title": (prompt[:70] or "Serie"),
            "master_brief": prompt,
            "mode": serie,
            "prompt_mode": "shared",
            "output_count": cuantas,
            "continuity_strength": 0.85,
            "variation_strength": 0.45,
            "subject_refs": sujeto,
            "pose_refs": escenas if serie == "pose_gallery" else [],
            "location_refs": [],
            "style_refs": [],
            "style_preset": body.get("style_preset") or "",
            "color_mode": body.get("color_mode") or "color",
            "aspect_ratio": aspect or "2:3",
            "lora_name": lora_elegida if (lora_elegida and usar_lora != "no") else "",
            "image_intent": body.get("image_intent") or "",
            **({"lora_strength": 0.85} if (lora_elegida and usar_lora != "no" and objetivo != "ilustracion") else {}),
            "quality_mode": "quality",
            "checkpoint": body.get("checkpoint") or "",
            "visual_profile": perfil,
            "allow_auto_privado_routing": bool(body.get("allow_auto_privado_routing", True)),
        }
        pasos.insert(0, f"{nombres[serie]}. {cuantas} imágenes.")

    # Sin ComfyUI no se genera. La nube modera, pierde la cara y no avisa.
    if not comfy_ok and not any("ComfyUI" in b for b in bloqueos):
        bloqueos.append(
            "ComfyUI no responde. No genero en la nube: ahí se pierde la cara y "
            "se censura el contenido. Arráncalo desde el launcher de Génesis."
        )

    # ── Dónde se genera: la frase que el usuario necesita leer ─────────────
    if not comfy_ok:
        donde = "En ningún sitio hasta que ComfyUI responda. No uso la nube."
    elif (
        objetivo == "desnudo"
        or body.get("visual_profile") == "privado_local"
        or endpoint == "/generate/klein-edit"
    ):
        donde = "Tu ordenador (ComfyUI). Nunca la nube."
    else:
        donde = "Tu ordenador (ComfyUI)."

    return {
        "objetivo": objetivo,
        "objetivo_label": _label(OBJETIVOS, objetivo),
        "origen": origen,
        "donde_se_genera": donde,
        "pasos": pasos,
        "avisos": avisos,
        "bloqueos": bloqueos,
        "puede_generar": not bloqueos,
        "accion_sugerida": accion_sugerida,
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
