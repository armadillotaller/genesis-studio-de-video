"""
series_batch_engine.py — Génesis Studio
Generación de series de imágenes con continuidad controlada.

Modos:
  variations        → mismo concepto, variaciones de pose/encuadre/expresión
  narrative         → secuencia de escenas que avanzan narrativamente
  shot_list         → planos específicos (general, medio, primer plano, detalle…)

Flujo:
  1. build_master_prompt()   → prompt base con identidad + estilo + lugar
  2. build_frame_prompts()   → N prompts específicos por frame/plano
  3. launch_series()         → crea jobs individuales vía _create_job
  4. save_series()           → persiste metadata en backend/data/photo_series/
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# ──────────────────────────────────────────────────────────────────────────────
# Continuidad: textos que "anclan" la identidad entre frames
# ──────────────────────────────────────────────────────────────────────────────

_CONTINUITY_ANCHORS = [
    "same person identity",
    "same distinctive facial features",
    "same hairstyle and hair color",
    "consistent skin tone",
    "unified lighting style",
    "identical color palette",
    "cohesive visual atmosphere",
]
_CLOTHES_ANCHOR = "same clothing and costume"

_VARIATION_AXES = {
    "variations": [
        "different body pose",
        "another viewpoint of the same person",
        "changed facial expression",
        "alternative framing",
    ],
    "narrative": [
        "narrative progression",
        "evolving action",
        "scene transition",
        "story beat",
    ],
    "shot_list": [
        "changed shot size",
        "different focal depth",
        "alternative perspective",
        "cinematic composition",
    ],
    "pose_gallery": [
        "match reference body pose",
        "match reference composition",
        "same action as reference photo",
        "consistent identity with reference framing",
    ],
}

# Descriptores de encuadre para shot_list estándar
_DEFAULT_SHOT_LIST = [
    "extreme wide shot — establishing the full environment",
    "wide shot — character in full body within the setting",
    "medium shot — character from waist up",
    "medium close-up — chest and face",
    "close-up — face filling the frame",
    "extreme close-up — detail, eye or hands",
]

# ──────────────────────────────────────────────────────────────────────────────
# Prompt builders
# ──────────────────────────────────────────────────────────────────────────────

SAME_PERSON_LINE = (
    "same person as the uploaded photo, identical face, not a different person, not a new model"
)
SAME_PERSON_NEGATIVE = (
    "different person, another face, generic pretty woman, holding a camera, "
    "photographer, camera in hands, dslr, taking a photograph"
)


def lora_act_line(lora_name: str) -> str:
    """El LoRA tiene que decir el acto en el prompt. Sin esto, las fotos vestidas ganan."""
    name = (lora_name or "").strip()
    if not name or name.lower() == "none":
        return ""
    try:
        from nude_catalog import lora_does

        does = (lora_does(name) or "").strip()
    except Exception:
        does = ""
    if not does:
        return ""
    cut = does.lower().find("no dice")
    if cut >= 0:
        does = does[:cut]
    cut = does.find("«by")
    if cut >= 0:
        does = does[:cut]
    does = does.strip(" .")
    if not does or does.lower() in {"el nombre"}:
        return ""
    return does


USER_RECTIFY_LINE = (
    "follow the written prompt closely, it rectifies this photo: "
    "framing, mouth, pose details, setting, lighting and partners follow the written text; "
    "the LoRA keeps the sexual act"
)


def compose_photo_prompt(user_text: str, lora_name: str = "") -> str:
    """LoRA = acto. Si hay texto, ese texto rectifica la foto y va primero."""
    user = (user_text or "").strip()
    act = lora_act_line(lora_name)
    if user and act:
        parts = [user, USER_RECTIFY_LINE, f"written corrections: {user}"]
        if act.lower() not in user.lower():
            parts.append(f"LoRA action: {act}")
        return ", ".join(parts)
    if user:
        return user
    if act:
        return act
    return ""


def build_master_prompt(
    base_brief: str,
    style_suffix: str = "",
    continuity_strength: float = 0.8,
    color_mode: str = "color",
    ref_hints: list[str] | None = None,
    has_subject: bool = False,
    lora_name: str = "",
    keep_clothes: bool = True,
) -> str:
    """Construye el prompt maestro que describe la identidad y el mundo visual de la serie."""
    parts: list[str] = []
    composed = compose_photo_prompt(base_brief, lora_name)
    if composed:
        parts.append(composed)

    if has_subject:
        parts.append(SAME_PERSON_LINE)

    # Anclas de continuidad proporcionales a la fuerza elegida
    n_anchors = max(1, round(len(_CONTINUITY_ANCHORS) * continuity_strength))
    anchors = list(_CONTINUITY_ANCHORS[:n_anchors])
    if keep_clothes and _CLOTHES_ANCHOR not in anchors:
        anchors.insert(3, _CLOTHES_ANCHOR)
    if not keep_clothes:
        anchors = [a for a in anchors if a != _CLOTHES_ANCHOR]
        parts.append("nudity and sex follow the LoRA, not the clothes in the uploaded photo")
    parts.append(", ".join(anchors))

    if style_suffix.strip():
        parts.append(style_suffix.strip())

    if color_mode == "bw":
        parts.append("black and white, monochrome, high contrast")

    if ref_hints and not has_subject:
        parts.append(f"reference context: {', '.join(ref_hints)}")

    return ", ".join(p for p in parts if p)


def build_frame_prompts(
    master_prompt: str,
    mode: str,                       # "variations" | "narrative" | "shot_list"
    frame_notes: list[str],          # nota por frame (puede ser "" para auto)
    variation_strength: float = 0.5,
    output_count: int | None = None,
) -> list[str]:
    """Deriva un prompt específico para cada frame de la serie."""
    n = output_count or len(frame_notes) or 4
    # Asegurar que tenemos exactamente n notas (rellenar o truncar)
    notes = list(frame_notes)[:n]
    while len(notes) < n:
        notes.append("")

    variation_axes = _VARIATION_AXES.get(mode, _VARIATION_AXES["variations"])
    n_axes = max(1, round(len(variation_axes) * variation_strength))
    variation_str = ", ".join(variation_axes[:n_axes])

    prompts: list[str] = []
    for i, note in enumerate(notes, start=1):
        frame_parts: list[str] = [master_prompt]

        # Descriptor automático de frame según modo
        if mode == "shot_list" and not note.strip():
            auto = _DEFAULT_SHOT_LIST[(i - 1) % len(_DEFAULT_SHOT_LIST)]
            frame_parts.append(auto)
        elif mode == "narrative" and not note.strip():
            frame_parts.append(f"scene {i} of {n}, narrative progression, story beat {i}")
        elif mode == "variations" and not note.strip():
            frame_parts.append(f"variation {i}: {variation_str}")
        elif mode == "pose_gallery":
            frame_parts.append(
                f"[POSE REF {i}: replicate body pose, framing and action from reference photo {i}]"
            )

        if note.strip():
            frame_parts.append(f"[FRAME {i}: {note.strip()}]")

        if variation_str and "camera" not in variation_str.lower():
            frame_parts.append(variation_str)
        prompts.append(", ".join(p for p in frame_parts if p))

    return prompts


MAX_SERIES_COUNT = 30

_SESSION_VARIATIONS = [
    "slightly different pose, same person identity",
    "seen from the side, same face and body",
    "alternative framing, medium shot, same person",
    "closer framing of the same face",
    "full body, same clothing and identity",
    "three-quarter view, same person",
    "looks to the other side, same hairstyle",
    "hands in a different position, same identity",
    "softer expression, same facial features",
    "stronger pose, same person",
    "seen from a little below, same identity",
    "seen straight on, same face",
]


def variation_denoise(variation_strength: float) -> float:
    """Cuánto puede alejarse la foto subida. La cara sigue siendo la de esa imagen."""
    try:
        strength = float(variation_strength)
    except (TypeError, ValueError):
        strength = 0.5
    strength = max(0.0, min(1.0, strength))
    return round(0.46 + 0.26 * strength, 2)


def clamp_series_count(n: int, *, minimum: int = 1, maximum: int = MAX_SERIES_COUNT) -> int:
    try:
        v = int(n)
    except (TypeError, ValueError):
        v = minimum
    return max(minimum, min(maximum, v))


def session_frame_user_prompts(
    master: str,
    prompt_mode: str,
    frame_notes: list[str] | None,
    output_count: int,
) -> list[str]:
    """Prompts que ve el usuario: uno común partido en N, o uno por foto."""
    n = clamp_series_count(output_count, minimum=1)
    notes = [str(x or "").strip() for x in (frame_notes or [])]
    while len(notes) < n:
        notes.append("")
    notes = notes[:n]
    master_text = (master or "").strip()
    mode = (prompt_mode or "shared").strip().lower()
    if mode != "per_frame" and master_text and not any(notes):
        import klein_edit

        beats = klein_edit.scene_beats(master_text)
        if len(beats) >= 2:
            if n == 1:
                return [klein_edit.one_photograph(master_text)]
            indexes = [round(i * (len(beats) - 1) / (n - 1)) for i in range(n)]
            return [beats[i] for i in indexes]
        moments = klein_edit.listed_act_moments(master_text)
        if len(moments) >= 2:
            from adult_prompt_boost import spread_beats

            return spread_beats(moments, n)
    if mode == "per_frame":
        out: list[str] = []
        for i, note in enumerate(notes):
            text = note or master_text
            if not text:
                text = f"foto {i + 1} de {n}, misma persona, misma cara"
            out.append(text)
        return out
    out = []
    for i in range(n):
        extra = notes[i]
        parts = [p for p in (master_text, extra) if p]
        out.append(", ".join(parts) if parts else master_text)
    return out


# ──────────────────────────────────────────────────────────────────────────────
# Persistencia de series
# ──────────────────────────────────────────────────────────────────────────────

SERIES_DIR = Path(__file__).parent / "data" / "photo_series"
_CANCELLED_SERIES: set[str] = set()


def request_series_cancel(series_id: str) -> None:
    """La sesión no debe lanzar la siguiente foto."""
    sid = (series_id or "").strip()
    if sid:
        _CANCELLED_SERIES.add(sid)


def series_cancel_requested(series_id: str) -> bool:
    return (series_id or "").strip() in _CANCELLED_SERIES


def save_series(series: dict) -> Path:
    SERIES_DIR.mkdir(parents=True, exist_ok=True)
    path = SERIES_DIR / f"{series['id']}.json"
    path.write_text(json.dumps(series, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_series(series_id: str) -> dict | None:
    path = SERIES_DIR / f"{series_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def update_series(series_id: str, updates: dict) -> dict | None:
    series = load_series(series_id)
    if not series:
        return None
    series.update(updates)
    series["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_series(series)
    return series


def list_series(limit: int = 50) -> list[dict]:
    if not SERIES_DIR.exists():
        return []
    items = []
    for p in sorted(SERIES_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            items.append({k: d.get(k) for k in ("id", "title", "mode", "output_count", "status", "created_at")})
        except Exception:
            continue
    return items


# ──────────────────────────────────────────────────────────────────────────────
# Factoría de payload por frame
# ──────────────────────────────────────────────────────────────────────────────

def klein_frame_request_kwargs(series: dict, frame_index: int) -> dict:
    """Campos de KleinEditRequest para un frame de sesión."""
    base = series.get("klein_base") or {}
    prompts = series.get("frame_user_prompts") or series.get("frame_prompts") or []
    user_prompt = ""
    if 0 <= frame_index < len(prompts):
        user_prompt = str(prompts[frame_index] or "")
    act = (base.get("act") or "libre").strip() or "libre"
    frame_acts = series.get("frame_acts") or []
    if 0 <= frame_index < len(frame_acts) and str(frame_acts[frame_index] or "").strip():
        act = str(frame_acts[frame_index]).strip()
    elif (series.get("prompt_mode") or "shared") == "per_frame":
        act = "libre"
    return {
        "image_url": base.get("image_url") or "",
        "identity_urls": list(base.get("identity_urls") or []),
        "guide_url": base.get("guide_url") or "",
        "partner_urls": list(base.get("partner_urls") or []),
        "anatomy_url": base.get("anatomy_url") or "",
        "prompt": user_prompt,
        "act": act,
        "pairing": base.get("pairing") or "",
        "partner": base.get("partner") or "auto",
        "pene_size": base.get("pene_size") or "grande",
        "nipple_size": base.get("nipple_size") or "enormes",
        "nipple_points": list(base.get("nipple_points") or []),
        "role": base.get("role") or "receive",
        "quality": base.get("quality") or "calidad",
        "remote_hf": bool(base.get("remote_hf")),
    }


def brief_wants_bw_photograph(style_preset: str, brief: str) -> bool:
    """El chip B&N de una foto no es el estilo de dibujo a tinta."""
    preset = (style_preset or "").strip().lower()
    if preset == "photo_bw":
        return True
    if preset != "bw":
        return False
    text = (brief or "").lower()
    if any(w in text for w in ("ilustr", "grabado", "dibujo", "ink drawing", "engraving", "sketch")):
        return False
    return any(w in text for w in ("photograph", "fotograf", "photo", "leica", "film"))


def _scene_first(frame_prompt: str, series: dict, frame_index: int) -> str:
    """La escena va al principio. El modelo solo lee las primeras ~70 palabras.

    Si la nota del plano va al final de un ensayo, esa escena no llega.
    Blanco y negro de una foto es una fotografía, no un dibujo a tinta.
    """
    notes = series.get("frame_notes") or []
    note = ""
    if 0 <= frame_index < len(notes):
        note = str(notes[frame_index] or "").strip()
    if not note:
        match = re.search(r"\[FRAME\s+\d+\s*:\s*(.+?)\]", frame_prompt or "", re.I | re.S)
        note = match.group(1).strip() if match else ""
    scene = note or (frame_prompt or "").strip()
    brief = f"{series.get('master_brief') or ''} {scene}".lower().replace("-", " ").replace("—", " ")
    style = str(series.get("style_preset") or "").strip().lower()
    illustration = style in {
        "engraving", "pencil", "ink_blue", "fine_art", "line_art", "comic", "charcoal",
    }
    wants_photo = (
        not illustration
        and (
            str(series.get("color_mode") or "") == "bw"
            or style in {"", "bw", "cinematic", "vintage"}
            or "photograph" in brief
            or "fotograf" in brief
        )
    )
    bits: list[str] = []
    if wants_photo and (
        str(series.get("color_mode") or "") == "bw"
        or style in {"bw", "photo_bw"}
        or "black and white" in brief
        or "blanco y negro" in brief
    ):
        bits.append("black and white photograph, monochrome film")
    elif wants_photo:
        bits.append("photorealistic photograph")
    bits.append(scene)
    bits.append("same face as the reference photo")
    words = " ".join(bits).split()
    return " ".join(words[:70])


_KONTEXT_CHANGES = (
    "Change the photograph. Not a copy. Wide view from much farther away, full body, a different pose, bright daylight.",
    "Change the photograph. Not a copy. Night, heavy snow, the subject walking, seen from the side.",
    "Change the photograph. Not a copy. Close view in the rain and wind, a different expression, storm clouds.",
    "Change the photograph. Not a copy. Seen from the water, the subject small in the distance, rough sea, another hour.",
    "Change the photograph. Not a copy. High view looking down, summer light, a different season.",
    "Change the photograph. Not a copy. Dawn fog, the subject sitting somewhere else in the same landscape.",
)


def _order_is_only_similar(text: str) -> bool:
    """«Hazme otras, con esta de ejemplo» no es una escena. Kontext, si no hay cambio, reimprime la foto."""
    raw = (text or "").strip()
    if not raw:
        return False
    if not re.search(
        r"(?i)diferent|distint|similares|parecid|variacion|ejemplo|jemple|jemplo|como esta",
        raw,
    ):
        return False
    stripped = re.sub(
        r"(?i)quiero que|crees|crea|hazme|genera|im[aá]genes|fotos|fotograf[ií]as|"
        r"diferentes|distintas|similares|parecidas|variaciones|teniendo|esta|este|"
        r"como|ejemplo|jemple|jemplo|cpon|con|una|unas|la|el",
        " ",
        raw,
    )
    words = [w for w in re.findall(r"[a-záéíóúñ]+", stripped, re.I) if len(w) > 2]
    return len(words) <= 3


def _named_change(text: str) -> str:
    low = (text or "").lower()
    bits: list[str] = []
    if re.search(r"aurora", low):
        bits.append("a huge green aurora borealis filling the sky")
    if re.search(r"barco", low):
        bits.append("fishing boats on the water")
    if re.search(r"\bfaro\b", low):
        bits.append("the lighthouse in the background")
    if re.search(r"nieve|nevada", low):
        bits.append("heavy snow")
    return ", ".join(bits)


def kontext_order(user_text: str, frame_index: int, *, bw: bool) -> str:
    """Cada foto pide un cambio distinto. La frase del usuario entra si describe una escena."""
    film = "black and white photograph, monochrome film. " if bw else "photorealistic photograph. "
    change = _KONTEXT_CHANGES[frame_index % len(_KONTEXT_CHANGES)]
    extra = _named_change(user_text)
    if extra:
        change = f"{change} Include {extra}."
    scene = re.sub(r"\s+", " ", (user_text or "")).strip()
    if scene and not _order_is_only_similar(scene):
        change = f"{change} Follow this scene: {scene}."
    return film + change


def apply_photo_engine(
    params: dict,
    *,
    intent: str,
    has_person: bool,
    adult: bool,
    illustration: bool,
    user_scene: str = "",
    frame_index: int = 0,
) -> None:
    """Personas → Kontext. Entorno → Z-Image. Intimidad → Lustify."""
    choice = (intent or "").strip().lower()
    if choice in {"", "normal"} and adult:
        choice = "x"
    elif choice in {"", "normal"}:
        choice = "persona" if has_person else "entorno"
    if illustration:
        return
    if choice == "x" or (adult and choice not in {"persona", "entorno"}):
        params["image_engine"] = ""
        params.pop("zimage_unet", None)
        ck = (params.get("checkpoint") or "").lower()
        if not ck or any(k in ck for k in ("cocksxl", "juggernaut", "epicrealism", "dreamshaper")):
            params["checkpoint"] = "lustify"
        return
    if choice == "entorno" or (not has_person and choice != "persona"):
        params["image_engine"] = "z_image_turbo"
        params["zimage_unet"] = "z_image_turbo_bf16.safetensors"
        params["checkpoint"] = ""
        params["_profile_checkpoint_hint"] = ""
        params["steps"] = 8
        params["cfg"] = 1.0
        meta = params.setdefault("_photo_meta", {})
        meta["workflow_template"] = "z_image_turbo.json"
        meta["engine_stack"] = "LOCAL · Z-Image · entorno"
        return
    params["image_engine"] = "kontext"
    params.pop("zimage_unet", None)
    params["checkpoint"] = ""
    params["_profile_checkpoint_hint"] = ""
    params["steps"] = 20
    params["cfg"] = 1.0
    params["face_detailer"] = False
    params.pop("denoise_strength", None)
    meta = params.setdefault("_photo_meta", {})
    meta["workflow_template"] = "kontext_person.json"
    meta["engine_stack"] = "LOCAL · FLUX Kontext · la cara de la foto"
    if params.get("director_locked"):
        params.pop("denoise_strength", None)
        if (params.get("image_engine") or "") == "kontext":
            params["kontext_ref"] = "first"
        return
    prompt = (params.get("prompt") or "").strip()
    if "different body pose" in prompt.lower() or _order_is_only_similar(user_scene):
        params["kontext_ref"] = "first"
        params["prompt"] = kontext_order(
            user_scene,
            frame_index,
            bw=prompt.lower().startswith("black and white"),
        )
        return
    lead = "Keep the same person as the reference photo, identical face and hair."
    if prompt and lead.lower() not in prompt.lower():
        if prompt.lower().startswith("black and white"):
            head, _, tail = prompt.partition(". ")
            params["prompt"] = f"{head}. {lead}" + (f" {tail}" if tail else "")
        else:
            params["prompt"] = f"{lead} {prompt}"


def make_frame_job_params(
    series: dict,
    frame_index: int,
    frame_prompt: str,
) -> dict:
    """Construye el dict de params para _run_generation de un frame concreto."""
    aspect_map = {
        "1:1":  (1024, 1024),
        "3:2":  (1152, 768),
        "2:3":  (768, 1152),
        "4:3":  (1024, 768),
        "16:9": (1024, 576),
        "9:16": (576, 1024),
    }
    w, h = aspect_map.get(series.get("aspect_ratio", "1:1"), (1024, 1024))

    frame_pose_refs = series.get("frame_pose_refs") or []
    per_frame_pose = ""
    if frame_pose_refs and frame_index < len(frame_pose_refs):
        per_frame_pose = frame_pose_refs[frame_index]

    has_real_refs = bool(
        series.get("subject_refs")
        or series.get("pose_refs")
        or series.get("location_refs")
        or series.get("style_refs")
        or per_frame_pose
    )
    force_comfy = bool(series.get("_force_comfyui")) or has_real_refs

    from adult_prompt_boost import (
        CENSOR_SHAPE_NEGATIVE,
        adult_action_boost,
        clip_scene_line,
        strip_censor_negative,
    )

    from crear_photo_guard import parse_body_edits

    pose_for_frame = [per_frame_pose] if per_frame_pose else list(series.get("pose_refs") or [])
    subjects = list(series.get("subject_refs") or [])
    notes = series.get("frame_notes") or []
    note = str(notes[frame_index] or "").strip() if 0 <= frame_index < len(notes) else ""
    is_plate = str(series.get("guided_intent") or "").strip().startswith("illustration_")
    body_edits = parse_body_edits(" ".join(x for x in (series.get("master_brief") or "", note) if x))
    raw_action = bool(
        adult_action_boost(frame_prompt)
        or adult_action_boost(series.get("master_brief") or "")
    )
    own_body_edit = (
        bool(subjects)
        and not is_plate
        and bool(body_edits.changes_body or body_edits.keep_outfit)
        and (body_edits.self_anatomy or not raw_action)
    )
    action = raw_action and not (own_body_edit and body_edits.self_anatomy)
    # En una secuencia la foto es la cara. Copiarla como pose redibuja esa escena
    # y sale otra persona. Solo las variaciones sin texto nuevo rehacen la foto.
    orders = [str(x).strip() for x in (series.get("director_orders") or [])]
    director_locked = bool(series.get("director_locked")) and frame_index < len(orders) and bool(orders[frame_index])
    if director_locked:
        frame_prompt = orders[frame_index]
    vary_uploaded = (
        bool(subjects)
        and not pose_for_frame
        and not action
        and not director_locked
        and (series.get("mode") or "variations") == "variations"
        and not any(str(n or "").strip() for n in (series.get("frame_notes") or []))
    )
    if vary_uploaded or (own_body_edit and not pose_for_frame):
        pose_for_frame = [subjects[0]]

    negative = strip_censor_negative((series.get("painting_negative_prompt") or "").strip())
    if subjects and SAME_PERSON_NEGATIVE not in negative:
        negative = ", ".join(p for p in [negative, SAME_PERSON_NEGATIVE] if p)
    if action and CENSOR_SHAPE_NEGATIVE not in negative:
        negative = ", ".join(p for p in [negative, CENSOR_SHAPE_NEGATIVE] if p)
    if director_locked:
        pass
    elif action:
        frame_prompt = clip_scene_line(
            frame_prompt,
            has_subject=bool(subjects),
            context=series.get("master_brief") or "",
        )
    elif subjects:
        frame_prompt = _scene_first(
            frame_prompt,
            series,
            frame_index,
        )
    if frame_prompt.lower().startswith("black and white"):
        bw_neg = "color photograph, vibrant colors, illustration, ink drawing"
        if bw_neg not in negative.lower():
            negative = ", ".join(p for p in [negative, bw_neg] if p)

    photo_meta = dict(series.get("_photo_meta") or {"visual_profile": series.get("visual_profile", "auto")})
    photo_meta.pop("privado_local_warning", None)
    if vary_uploaded:
        photo_meta["vary_uploaded_person"] = True
    if own_body_edit:
        photo_meta["own_body_edit"] = True

    params = {
        "prompt": frame_prompt,
        "negative_prompt": negative,
        "flux_mode": "hf_api",
        "width": w,
        "height": h,
        "steps": 0,
        "hf_model": "",
        "illustration_style_id": "",
        "illustration_engine": "flux",
        "quality_mode": series.get("quality_mode", "quality"),
        "checkpoint": series.get("checkpoint", ""),
        "lora_name": series.get("lora_name", ""),
        "lora_strength": series.get("lora_strength", 1.0),
        "visual_profile": series.get("visual_profile", "auto"),
        "style_preset": series.get("style_preset", ""),
        "color_mode": series.get("color_mode", "color"),
        "_photo_refs": {
            "subject": series.get("subject_refs", []),
            "pose": pose_for_frame,
            "location": series.get("location_refs", []),
            "style": series.get("style_refs", []),
            "hints": series.get("ref_hints", []),
            **({"frame_pose": per_frame_pose} if per_frame_pose else {}),
        },
        "_photo_meta": photo_meta,
        **({"denoise_strength": max(
            variation_denoise(series.get("variation_strength", 0.5)),
            0.68 if (series.get("master_brief") or "").strip() else 0.58,
        )} if vary_uploaded else {}),
        "_series_id": series["id"],
        "_frame_index": frame_index,
    }
    if own_body_edit:
        params["face_detailer"] = False
    if subjects and not pose_for_frame:
        # La foto es la cara. Afinarla después pone a otra persona.
        params["face_detailer"] = False
        params["subject_strength"] = 1.0
        if not (params.get("checkpoint") or "").strip() and not params.get("_profile_checkpoint_hint"):
            params["_profile_checkpoint_hint"] = ""
    if director_locked:
        params["director_locked"] = True
    if force_comfy:
        params["_force_comfyui"] = True
    if series.get("_local_only"):
        params["_local_only"] = True
    if series.get("continuity_seed"):
        base_seed = int(series["continuity_seed"])
        if own_body_edit:
            # Misma semilla en todos los frames dibuja la misma foto N veces.
            base_seed = (base_seed + frame_index * 7919) % (2**31 - 1) or 1
        params["continuity"] = {"seed": base_seed}
    hint = (series.get("_profile_checkpoint_hint") or "").strip()
    if hint:
        params["_profile_checkpoint_hint"] = hint
    apply_photo_engine(
        params,
        intent=str(series.get("image_intent") or ""),
        has_person=bool(subjects),
        adult=bool(action),
        illustration=str(series.get("style_preset") or "").strip().lower() in {
            "engraving", "pencil", "ink_blue", "fine_art", "line_art", "comic", "charcoal",
        },
        user_scene=note or str(series.get("master_brief") or "").strip(),
        frame_index=frame_index,
    )
    if not is_plate:
        from crear_photo_guard import finalize_photo_params

        finalize_photo_params(
            params,
            user_text=" ".join(x for x in (series.get("master_brief") or "", note) if x),
        )
    return params


SERIES_FRAME_OK = frozenset({"done", "completed"})
SERIES_FRAME_FAIL = frozenset({"error", "failed", "cancelled"})
SERIES_FRAME_END = SERIES_FRAME_OK | SERIES_FRAME_FAIL


def seed_frame_results(count: int) -> dict:
    """Huecos 0..N-1 para que la UI muestre toda la sesión desde el primer poll."""
    n = max(0, int(count or 0))
    return {
        str(i): {"job_id": "", "status": "waiting", "image_url": None}
        for i in range(n)
    }


def series_is_complete(frame_results: dict | None, output_count: int = 0) -> bool:
    """True solo cuando las N fotos de la sesión han terminado (ok o error)."""
    frames = frame_results or {}
    n = int(output_count or 0) or len(frames)
    if n <= 0:
        return False
    for i in range(n):
        st = str((frames.get(str(i)) or {}).get("status") or "")
        if st not in SERIES_FRAME_END:
            return False
    return True
