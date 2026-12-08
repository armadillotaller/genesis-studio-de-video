"""Qué imagen va a pose vs estilo/lugar en los workflows IP-Adapter."""
from __future__ import annotations


def resolve_photo_ref_slots(refs: dict | None) -> dict[str, list]:
    """
    Pose manda en composición corporal.
    Si hay pose y lugar, el lugar entra como estilo (ambiente), no se descarta.
    Si solo hay lugar, se usa como composición.
    """
    refs = refs or {}
    pose = list(refs.get("pose") or [])
    location = list(refs.get("location") or [])
    style = list(refs.get("style") or [])
    subject = list(refs.get("subject") or [])

    pose_slot = pose or location
    if pose and location:
        style_slot = location
        leftover_style = style
    else:
        style_slot = style
        leftover_style = []

    return {
        "subject": subject,
        "pose": pose_slot,
        "style": style_slot,
        "leftover_style": leftover_style,
        "has_subject": bool(subject),
        "has_pose": bool(pose_slot),
        "has_style": bool(style_slot),
        "has_location": bool(location),
    }


IDENTITY_LOCK_PROMPT = (
    "same person as the identity reference photo, identical face, identical body, "
    "not a different person, not a generic pretty model, not a celebrity lookalike"
)
# Con foto de escena, el cuerpo lo pone esa foto. Pedir «cuerpo idéntico»
# mezcla el selfie con la otra persona y deforma la pose.
IDENTITY_FACE_LOCK_PROMPT = (
    "same face as the identity reference photo, this person replaces only the face "
    "in the scene, not a different person, not a generic model, not a celebrity lookalike"
)
POSE_LOCK_PROMPT = (
    "keep the exact pose, framing and action already visible in the scene reference"
)
POSE_LOCK_CLOTHES = "keep the clothing already visible in the scene reference"
POSE_LOCK_NO_CLOTHES = (
    "clothing and nudity follow the written prompt, not the clothes in the reference photo"
)
NUDE_OUTPUT_NEGATIVE = (
    "clothed, fully dressed, white dress, wedding dress, gown, wearing a dress"
)
ILLUSTRATION_CAPTION_NEGATIVE = (
    "letters, words, caption, title, subtitle, signature, stamp, seal, "
    "watermark, typography, inscription, label, writing, printed text, "
    "latin text, logo, page number, fake latin"
)


def illustration_intent(intent: str) -> bool:
    return str(intent or "").startswith("illustration_")


def prepare_illustration_plate(params: dict, *, page_index: int = 0, page_count: int = 1) -> dict:
    """Lámina de una serie: misma semilla de partida, sin caras de foto y sin rótulos."""
    params["face_detailer"] = False
    nude_bits = {b.strip() for b in NUDE_OUTPUT_NEGATIVE.split(",") if b.strip()}
    kept: list[str] = []
    for bit in str(params.get("negative_prompt") or "").split(","):
        piece = bit.strip()
        if piece and piece not in nude_bits:
            kept.append(piece)
    if ILLUSTRATION_CAPTION_NEGATIVE not in ", ".join(kept):
        kept.append(ILLUSTRATION_CAPTION_NEGATIVE)
    params["negative_prompt"] = ", ".join(kept)

    page_count = max(1, int(page_count))
    page_index = max(0, int(page_index))
    page_line = (
        f"page {page_index + 1} of {page_count} of the same illustrated series, "
        "same line, same ink, same paper and same palette as the reference plate, "
        "blank margins, no letters, no caption, no stamp, no signature"
    )
    prompt = str(params.get("prompt") or "").strip()
    if "same illustrated series" not in prompt:
        params["prompt"] = f"{prompt}, {page_line}" if prompt else page_line

    cont = params.get("continuity")
    if isinstance(cont, dict) and cont.get("seed") is not None:
        cont = dict(cont)
        cont["seed"] = int(cont["seed"]) + page_index
        params["continuity"] = cont

    meta = params.setdefault("_photo_meta", {})
    meta["illustration_plate"] = True
    meta["page_index"] = page_index
    meta["page_count"] = page_count
    meta["series_seed"] = (params.get("continuity") or {}).get("seed")
    return params


def keep_reference_clothes(
    *,
    prompt_boosted: bool,
    checkpoint: str = "",
    lora_name: str = "",
    image_engine_note: str = "",
) -> bool:
    """Un desnudo pedido no debe heredar el vestido de la foto de referencia."""
    if prompt_boosted:
        return False
    blob = f"{checkpoint} {lora_name} {image_engine_note}".lower()
    tokens = ("nsfw", "nude", "nudif", "lustify", "explicito", "naked", "xxx")
    return not any(tok in blob for tok in tokens)


def identity_prompt_lock(
    *,
    has_subject: bool,
    has_pose: bool,
    keep_clothes: bool = True,
) -> str:
    bits: list[str] = []
    if has_subject and has_pose:
        bits.append(IDENTITY_FACE_LOCK_PROMPT)
        bits.append(POSE_LOCK_PROMPT)
        bits.append(POSE_LOCK_CLOTHES if keep_clothes else POSE_LOCK_NO_CLOTHES)
    elif has_subject:
        bits.append(IDENTITY_LOCK_PROMPT)
    elif has_pose:
        bits.append(POSE_LOCK_PROMPT)
        bits.append(POSE_LOCK_CLOTHES if keep_clothes else POSE_LOCK_NO_CLOTHES)
    return ", ".join(bits)


def identity_follow_weights(
    *,
    has_subject: bool,
    has_pose: bool,
    has_style: bool,
    action_prompt: bool,
) -> dict[str, float]:
    """Cara fuerte (PuLID + ReActor) y la escena casi intacta.

    Un denoise alto y un IP-Adapter de cuerpo sobre el selfie reconstruyen
    la pose y mezclan los dos cuerpos. Aquí la foto de escena manda.
    """
    out: dict[str, float] = {}
    if has_subject and has_pose:
        out["subject_strength"] = 1.0
        # 0: la escena manda el cuerpo. Un PLUS sobre el selfie lo deforma/voltea.
        out["body_strength"] = 0.0
        out["denoise_strength"] = 0.42
        if has_style:
            out["style_strength"] = 0.28
        return out
    if has_subject and action_prompt:
        out["subject_strength"] = 1.0
        return out
    if has_subject:
        out["subject_strength"] = 1.0
        return out
    if has_pose:
        out["denoise_strength"] = 0.42
    return out
