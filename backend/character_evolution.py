"""Espejo de edad / evolución de personaje — img2img SDXL + Age Slider LoRA. LOCAL ONLY."""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, Sequence

import httpx

logger = logging.getLogger(__name__)

DEFAULT_AGE_LORA = "age_slider_sdxl.safetensors"
AGE_LORA_ALIASES = (
    "age_slider_sdxl.safetensors",
    "age_slider.safetensors",
    "age-slider-lora-ponyxl-sdxl.safetensors",
)
# Age Slider necesita base fotorrealista SDXL (no Lightning ni checkpoints NSFW de especialidad).
AGE_MIRROR_CHECKPOINT_PRIORITY = (
    "juggernaut-xl_v9",
    "juggernautxl_v9",
    "juggernaut_v9",
    "juggernaut",
    "realvisxl",
    "epicrealism",
)
AGE_MIRROR_CHECKPOINT_BLOCKLIST = (
    "explicito",
    "cocksxl",
    "lustify",
    "lightning",
    "turbo",
    "dreamshaper",
    "anime",
    "animagine",
    "pony",
    "wooden_horse",
    # epiCRealism Natural Sin RC1 es SD 1.5; el XL sí vale.
    "naturalsin",
)
AGE_LORA_STRENGTH_MIN = -4.0
AGE_LORA_STRENGTH_MAX = 4.0

PROMPT_REFUSAL_RE = re.compile(
    r"(no puedo cumplir|cannot fulfill|can't help|no puedo ayudar|"
    r"imágenes de menores|images of minors|manipular imágenes de menores)",
    re.IGNORECASE,
)
YEARS_PER_LORA_UNIT_AGING = 7.0
YEARS_PER_LORA_UNIT_REJUV = 6.5

EVOLUTION_STAGES: dict[str, dict[str, Any]] = {
    "young_adult": {
        "label": "Adulto joven",
        "prompt": (
            "young adult person, late twenties appearance, smooth healthy skin, "
            "same identity, photorealistic, natural lighting"
        ),
        "denoise_offset": -0.04,
    },
    "current": {
        "label": "Adulto actual",
        "prompt": (
            "adult person, thirties to early forties, natural skin texture, "
            "same identity, photorealistic, balanced features"
        ),
        "denoise_offset": 0.0,
    },
    "mature": {
        "label": "Adulto maduro",
        "prompt": (
            "mature adult person, forties to fifties, subtle age lines, dignified, "
            "same identity, photorealistic"
        ),
        "denoise_offset": 0.04,
    },
    "elder": {
        "label": "Adulto mayor",
        "prompt": (
            "older adult person, sixties or seventies, natural wrinkles, silver or grey hair, "
            "same identity, photorealistic, dignified"
        ),
        "denoise_offset": 0.08,
    },
    "ancient": {
        "label": "Anciano",
        "prompt": (
            "very elderly adult person, eighties or nineties appearance, deep natural wrinkles, "
            "thin aged skin, white or silver hair, same identity, photorealistic, dignified portrait"
        ),
        "denoise_offset": 0.1,
    },
    "tired": {
        "label": "Cansado / herido",
        "prompt": (
            "adult person, tired exhausted appearance, dark circles under eyes, weary expression, "
            "same identity, photorealistic"
        ),
        "denoise_offset": 0.05,
    },
    "heroic": {
        "label": "Heroico / final",
        "prompt": (
            "adult person, heroic powerful appearance, confident gaze, dramatic cinematic lighting, "
            "same identity, photorealistic, epic portrait"
        ),
        "denoise_offset": 0.06,
    },
    "worn": {
        "label": "Deteriorado / herido",
        "prompt": (
            "adult person, worn battle-worn appearance, minor scars, weathered skin, tired eyes, "
            "same identity, photorealistic, dramatic"
        ),
        "denoise_offset": 0.07,
    },
    "glam": {
        "label": "Glam / mejorada",
        "prompt": (
            "adult person, polished glamorous appearance, refined skin, editorial lighting, "
            "same identity, photorealistic, high-end portrait"
        ),
        "denoise_offset": 0.03,
    },
}

STAGE_IDS = tuple(EVOLUTION_STAGES.keys())

BLOCKED_UNDERAGE_STAGES = frozenset({
    "child",
    "children",
    "kid",
    "teen",
    "teenager",
    "adolescent",
    "adolescente",
    "minor",
    "underage",
    "baby",
    "infant",
    "toddler",
    "niño",
    "nino",
    "niña",
    "nina",
})

MINOR_BLOCKED_RE = re.compile(
    r"\b("
    r"child|children|kid|kids|teenager|teenage|underage|under\s*age|"
    r"niñ[oa]s?|menor(?:es)?\b(?!\s+de\s+edad)|adolescente|preteen|pre-teen|toddler|infant|baby|babies|"
    r"schoolgirl|schoolboy|loli|shota|jailbait|pedo|paedoph|"
    r"minor\s+(child|children|kids?|teen)|underage\s+minor"
    r")\b",
    re.IGNORECASE,
)

# «minor wrinkles/scars» en prompts de envejecimiento — no confundir con menor de edad.
_MINOR_ADJECTIVE_SAFE_RE = re.compile(
    r"\bminor\s+("
    r"wrinkles?|scars?|blemishes?|imperfections?|flaws?|changes?|adjustments?|"
    r"sagging|skin\s+texture|details?|age\s+lines?|variations?|differences?"
    r")\b",
    re.IGNORECASE,
)

# «teen» solo como sustantivo (no dentro de «teenager», ya cubierto arriba).
_TEEN_NOUN_RE = re.compile(r"\bteen\b(?!\s*age)", re.IGNORECASE)

DEFAULT_NEGATIVE = (
    "low quality, blurry, distorted, watermark, text, deformed, wrong person, different identity, "
    "plastic skin, doll face, bad anatomy, extra limbs, mutated hands"
)

AGE_MIRROR_NEGATIVE_CAMERA = (
    "camera, dslr, lens, tripod, photographic equipment, photographer, holding camera, "
    "viewfinder, studio camera, cinema camera, selfie stick, photo studio setup, "
    "prop camera, different scene, unrelated objects, random props, new background"
)

AGE_MIRROR_NEGATIVE_EXTRA = (
    "wax skin, uncanny face, asymmetrical eyes, malformed hands, extra fingers, "
    "asymmetrical body, deformed chest, mismatched nipples, lopsided breasts, "
    "extra breasts, three breasts, duplicate nipples, duplicated chest, "
    "melted skin, duplicated anatomy, blurry skin patches, uneven skin texture, "
    "patchy skin, inconsistent texture left and right, one side deformed, "
    "warped anatomy, uneven chest, distorted torso"
)

AGE_MIRROR_ANATOMY_POSITIVE = (
    "symmetrical anatomy, anatomically correct body, bilateral symmetry, "
    "consistent natural skin texture across entire body, even skin detail left and right, "
    "coherent torso, uniform lighting on skin"
)

ANATOMY_PRESERVE_HINT_RE = re.compile(
    r"\b(pezón|pezones|pezon|areola|areolas|nipple|nipples|fisionomía|fisionomia)\b",
    re.IGNORECASE,
)

NIPPLE_SIZE_HINT_RE = re.compile(
    r"\b("
    r"enorme|enormous|gigante|giant|huge|massive|muy grande|muy grandes|"
    r"very large|extra large|oversized|above average|por encima de la media|"
    r"mushroom|champiñón|champinon|domed|protruding|saltones|hyper|"
    r"abultad|abultados|abultada|bulky|protuberante|protuberantes"
    r")\b",
    re.IGNORECASE,
)

NIPPLE_REFERENCE_MATCH_RE = re.compile(
    r"\b("
    r"así los tengo|asi los tengo|como en la foto|como la foto|igual que la foto|"
    r"ya los muestra|ya muestra|la foto ya|foto ya|tal como|tal cual|"
    r"los tengo|tengo muy|photo shows|already shows|already large|"
    r"reference photo|input photo|misma foto|foto original|en la foto"
    r")\b",
    re.IGNORECASE,
)

NIPPLE_ENLARGE_HINT_RE = re.compile(
    r"\b("
    r"más grande|mas grande|más grandes|mas grandes|aún más|aun más|todavía más|todavia más|"
    r"incluso más|incluso mas|aún mayor|aun mayor|súper grande|super grande|"
    r"even bigger|even larger|bigger than|larger than|increase size|enlarge|enlarged|"
    r"agrandar|agrand|hacer más grande|hacer mas grande|que sean más|que sean mas|"
    r"más enormes|mas enormes|hiper|gigantic|maximum size|max size|más que la foto|"
    r"al doble|doble de tamaño|doble tamaño|el doble|duplicar|double size|twice|2x|2×"
    r")\b",
    re.IGNORECASE,
)

NIPPLE_LORA_KEYWORDS: tuple[tuple[str, ...], ...] = (
    ("nipples_pump", "nipple_pump"),
    ("long_nipples", "long nipples"),
    ("prominent_nipples", "prominent nipples"),
    ("puffy_nipples", "puffy"),
    ("real_nipples", "nipples_and_areola", "areola_textures"),
)

BODY_REGION_HINT_RE = re.compile(
    r"\b("
    r"culo|cul|glúteo|gluteo|glute|glutes|butt|buttocks|ass|nalgas|nádegas|nadegas|"
    r"trasero|entrepierna|ingle|genital|pene|vulva|vagina|ano|anus|"
    r"pecho|senos|breasts?|torso|barriga|vientre|abdomen|muslo|thigh|pierna|leg"
    r")\b",
    re.IGNORECASE,
)

FRAMING_FULL_BODY_RE = re.compile(
    r"\b(full body|cuerpo entero|de pies a cabeza|plano entero)\b",
    re.IGNORECASE,
)


def wants_anatomy_preservation(text: str) -> bool:
    """True si el usuario pide conservar rasgos corporales distintivos (p. ej. pezones)."""
    t = (text or "").strip()
    if not t:
        return False
    if wants_nipple_reference_match(t):
        return True
    if ANATOMY_PRESERVE_HINT_RE.search(t):
        return True
    low = t.lower()
    preserve = any(w in low for w in ("guardar", "conserv", "mantener", "preserve", "mantén", "misma forma", "respet"))
    anatomy = any(w in low for w in ("forma", "shape", "cuerpo", "anatom", "fisionom", "figura", "pecho", "tamaño", "tamano", "size"))
    return preserve and anatomy


def wants_nipple_size_emphasis(text: str) -> bool:
    """Pezones grandes / forma distintiva aunque no diga «conservar» explícitamente."""
    t = (text or "").strip()
    if not t:
        return False
    return bool(ANATOMY_PRESERVE_HINT_RE.search(t) and NIPPLE_SIZE_HINT_RE.search(t))


def wants_nipple_reference_match(text: str) -> bool:
    """La foto de entrada YA muestra pezones grandes — copiar fielmente, no normalizar."""
    t = (text or "").strip()
    if not t:
        return False
    low = t.lower()
    if re.search(
        r"al doble|doble de tamaño|doble tamaño|el doble|duplicar|"
        r"más grande que|mas grande que|más grandes que|mas grandes que|"
        r"incluso más|incluso mas|even bigger than|larger than|bigger than|2x|twice",
        low,
    ):
        return False
    has_nipple = bool(ANATOMY_PRESERVE_HINT_RE.search(t))
    has_chest = bool(re.search(r"pecho|seno|breast|torso|pezon|pezón|nipple", low))
    if re.search(r"abultad|protuberante|saliente", low) and re.search(
        r"foto|ya|muestra|tengo|original|referencia|así|asi", low
    ):
        return True
    if has_nipple and NIPPLE_REFERENCE_MATCH_RE.search(t):
        return True
    if has_nipple and re.search(r"abultad|protuberante|saliente", low):
        return True
    if (has_nipple or has_chest) and re.search(r"muy grande|muy grandes|enorme|enormous|huge", low) and re.search(
        r"así|asi|ya|foto|tengo|como|original|referencia|muestra", low
    ):
        return True
    if re.search(r"\blos\b", low) and re.search(r"muy grande|abultad|muestra", low) and re.search(
        r"foto|ya|tengo|así|asi", low
    ):
        return True
    return False


def wants_nipple_enlargement(text: str) -> bool:
    """Usuario pide pezones MÁS GRANDES que la referencia (no solo conservar)."""
    t = (text or "").strip()
    if not t:
        return False
    if not ANATOMY_PRESERVE_HINT_RE.search(t):
        return False
    # «Muy grandes en la foto» = conservar, no agrandar.
    if wants_nipple_reference_match(t):
        low = t.lower()
        bigger_than = (
            "más grande que",
            "mas grande que",
            "más grandes que",
            "mas grandes que",
            "incluso más",
            "incluso mas",
            "even bigger than",
            "larger than reference",
            "bigger than reference",
            "al doble",
            "doble de tamaño",
            "doble tamaño",
            "el doble",
            "double the size",
            "twice the size",
            "2x",
        )
        if not any(p in low for p in bigger_than):
            return False
    if NIPPLE_ENLARGE_HINT_RE.search(t):
        return True
    low = t.lower()
    return any(
        phrase in low
        for phrase in (
            "más grande que",
            "mas grande que",
            "más grandes que",
            "mas grandes que",
            "incluso más",
            "incluso mas",
            "aún más grande",
            "aun mas grande",
        )
    )


def nipple_lora_strength(extra_prompt: str) -> float:
    low = (extra_prompt or "").lower()
    if wants_nipple_enlargement(extra_prompt):
        if re.search(r"doble|double|2x|2×|twice", low):
            return 0.85
        return 0.82
    if wants_nipple_reference_match(extra_prompt):
        return 0.68
    if wants_nipple_size_emphasis(extra_prompt):
        return 0.72
    return 0.62


def anatomy_preservation_tags(text: str) -> list[str]:
    """Etiquetas SDXL en inglés para conservar o agrandar anatomía adulta distintiva."""
    if not wants_anatomy_preservation(text) and not wants_nipple_size_emphasis(text) and not wants_nipple_enlargement(text):
        return []
    low = (text or "").lower()
    tags: list[str] = []
    enlarge = wants_nipple_enlargement(text)
    ref_match = wants_nipple_reference_match(text) and not enlarge

    if re.search(r"pezón|pezon|pezones|nipple", low) or (ref_match and re.search(r"abultad|pecho|seno|torso", low)):
        if enlarge:
            if re.search(r"doble|double|2x|2×|twice|duplicar", low):
                tags.append(
                    "approximately double nipple size vs reference photo, 2x enlarged nipples and areolas, "
                    "same mushroom nipple style as reference, preserve nipple shape and texture while scaling up"
                )
            else:
                tags.append(
                    "gigantic hyper-prominent nipples, dramatically enlarged beyond reference photo, "
                    "maximum nipple projection and areola diameter, even bigger than source, "
                    "dominant oversized nipples, nipple enlargement"
                )
            if re.search(r"mismo estilo|misma forma|same style|same shape|conservar.*forma|mantener.*forma", low):
                tags.append(
                    "preserve nipple style shape and areola texture from reference, only scale size up"
                )
        elif ref_match:
            tags.append(
                "identical nipple size and protrusion as input reference photo, "
                "exact copy of source chest anatomy, large bulky protruding nipples from reference, "
                "do not shrink normalize or smooth nipples, faithful img2img of reference nipples"
            )
        else:
            tags.append(
                "same nipple size and shape as reference photo, "
                "do not shrink or smooth nipples, preserve nipple projection from source"
            )
        if enlarge or wants_nipple_size_emphasis(text) or re.search(r"large|grande|prominent|oversized", low):
            tags.append(
                "extremely large prominent nipples, oversized areolas, "
                "well above average nipple size, not normalized to average anatomy"
            )
    if re.search(r"areola|areolas", low):
        if enlarge:
            tags.append("massively enlarged areolas, wide areola diameter, prominent areola texture")
        else:
            tags.append("natural areolas matching reference, preserve areola size and shape")
    if re.search(r"mushroom|champiñón|champinon|domed|champignon", low):
        tags.append(
            "mushroom-shaped prominent nipples, domed nipple caps, pronounced rounded nipple tips, "
            + ("exaggerated mushroom nipple shape" if enlarge else "bulky mushroom nipple shape from reference")
        )
    if re.search(r"abultad|abultados|bulky|protuberante|protuberantes", low):
        tags.append("bulky protruding nipples, pronounced nipple volume, raised nipple projection from chest")
    if enlarge:
        tags.append("chest focal point on huge nipples, increased nipple-to-breast scale")
    elif re.search(r"por encima de la media|above average|más grande|mas grande|very large|enorme|enormous|huge", low):
        tags.append("above-average anatomical proportions from source, retain distinctive chest scale")
    if not enlarge and any(w in low for w in ("guardar", "conserv", "mantener", "preserve", "fisionom", "respet")):
        tags.append(
            "preserve distinctive adult body anatomy from reference photograph, "
            "consistent nipple and chest appearance across age change"
        )
    seen: set[str] = set()
    out: list[str] = []
    for tag in tags:
        if tag not in seen:
            seen.add(tag)
            out.append(tag)
    return out


def _merge_prompt_fragments(base: str, additions: list[str]) -> str:
    """Une fragmentos sin duplicar frases ya presentes."""
    parts = [base.strip()] if base and base.strip() else []
    low = (base or "").lower()
    for tag in additions:
        t = (tag or "").strip()
        if not t:
            continue
        snippet = t.split(",")[0].strip().lower()[:28]
        if snippet and snippet in low:
            continue
        if t.lower() in low:
            continue
        parts.append(t)
        low = ", ".join(parts).lower()
    return ", ".join(p for p in parts if p)


def pick_nipple_preservation_lora(installed: list[str], extra_prompt: str = "") -> str | None:
    """Elige LoRA SDXL de pezones si está en ComfyUI."""
    if not installed:
        return None
    if not (
        wants_anatomy_preservation(extra_prompt)
        or wants_nipple_size_emphasis(extra_prompt)
        or wants_nipple_enlargement(extra_prompt)
        or wants_nipple_reference_match(extra_prompt)
    ):
        return None
    norm = [(n, (n or "").replace("\\", "/").rsplit("/", 1)[-1].lower()) for n in installed]
    low = (extra_prompt or "").lower()
    if wants_nipple_enlargement(extra_prompt):
        keyword_groups = list(NIPPLE_LORA_KEYWORDS)
    elif wants_nipple_reference_match(extra_prompt):
        keyword_groups = (
            ("prominent_nipples", "prominent nipples"),
            ("real_nipples", "nipples_and_areola", "areola_textures"),
            ("long_nipples", "long nipples"),
            ("puffy_nipples", "puffy"),
        )
    elif re.search(r"mushroom|champiñón|champinon|long|largo|salton", low):
        keyword_groups = (
            ("long_nipples", "long nipples"),
            ("prominent_nipples", "prominent nipples"),
            ("real_nipples", "nipples_and_areola"),
            ("puffy_nipples", "puffy"),
        )
    else:
        keyword_groups = list(NIPPLE_LORA_KEYWORDS)
    for keys in keyword_groups:
        for full, bare in norm:
            if any(k in bare for k in keys):
                return full
    return None


def attach_nipple_preservation_lora(
    params: dict,
    installed: list[str],
    extra_prompt: str,
    *,
    strength: float | None = None,
) -> str | None:
    """Usa el slot Identity LoRA del workflow para anatomía de pezones (si no hay LoRA de personaje)."""
    loras = list(params.get("loras") or [])
    if any((e.get("role") or "").strip().lower() == "identity" for e in loras):
        return None
    name = pick_nipple_preservation_lora(installed, extra_prompt)
    if not name:
        return None
    s = float(strength if strength is not None else nipple_lora_strength(extra_prompt))
    loras.insert(0, {"name": match_comfy_lora_name(name, installed), "strength": s, "role": "identity"})
    params["loras"] = loras
    params["nipple_preservation_lora"] = name
    params["nipple_lora_strength"] = s
    return name


def combine_age_mirror_user_text(user_intent: str = "", prompt: str = "") -> str:
    """Une intención en español + prompt refinado en inglés para anatomía y encuadre."""
    return "\n".join(x.strip() for x in (user_intent, prompt) if (x or "").strip())


def enrich_extra_prompt(extra_prompt: str) -> str:
    """Añade refuerzo de anatomía aunque el prompt ya mencione nipples/areolas."""
    base = (extra_prompt or "").strip()
    tags = anatomy_preservation_tags(base)
    if not tags:
        return base
    return _merge_prompt_fragments(base, tags)


def age_mirror_negative_extra(extra_prompt: str = "") -> str:
    """Negativo adaptado: no penalizar pezones grandes si el usuario pide conservarlos."""
    camera_block = AGE_MIRROR_NEGATIVE_CAMERA
    if wants_anatomy_preservation(extra_prompt) or wants_nipple_size_emphasis(extra_prompt) or wants_nipple_enlargement(extra_prompt):
        return (
            f"{camera_block}, "
            "wax skin, uncanny face, asymmetrical eyes, malformed hands, extra fingers, "
            "asymmetrical body, melted skin, duplicated anatomy, blurry skin patches, "
            "uneven skin texture, patchy skin, inconsistent texture left and right, "
            "one side deformed, warped anatomy, distorted torso, "
            "shrunken nipples, erased nipples, smoothed flat chest, generic average anatomy, "
            "nipple removal, areola erasure, small nipples, tiny areolas, flat chest, inverted nipples"
        )
    return f"{camera_block}, {AGE_MIRROR_NEGATIVE_EXTRA}"


def clamp_age(age: int) -> int:
    return max(0, min(99, int(age)))


def is_age_mirror_mode(current_age: int | None, target_age: int | None) -> bool:
    return current_age is not None and target_age is not None


def ages_to_lora_strength(current_age: int, target_age: int) -> float:
    """Map year delta → Age Slider LoRA weight (−4…+4). Rejuvenation uses stronger negative weights."""
    cur, tgt = clamp_age(current_age), clamp_age(target_age)
    delta = tgt - cur
    if delta == 0:
        return 0.0
    unit = YEARS_PER_LORA_UNIT_REJUV if delta < 0 else YEARS_PER_LORA_UNIT_AGING
    raw = delta / unit
    if delta < 0:
        if tgt <= 12:
            raw *= 1.2
        elif tgt <= 17:
            raw *= 1.1
        if abs(delta) >= 20:
            raw *= 1.08
    elif delta > 0:
        if delta >= 12:
            raw *= 1.12
        if tgt >= 65:
            raw *= 1.08
        if tgt >= 80:
            raw *= 1.05
    return round(max(AGE_LORA_STRENGTH_MIN, min(AGE_LORA_STRENGTH_MAX, raw)), 2)


def age_mirror_age_delta(current_age: int, target_age: int) -> int:
    cur, tgt = clamp_age(current_age), clamp_age(target_age)
    return abs(tgt - cur)


def age_mirror_bypass_ipadapter() -> bool:
    """Espejo de edad: la referencia es la misma foto → IP-Adapter global provoca parches asimétricos."""
    return True


def age_mirror_subject_strength(
    current_age: int,
    target_age: int,
    *,
    preserve_identity: bool = True,
) -> float:
    """Sin IP global en espejo de edad (identidad desde latent img2img + LoRA)."""
    return 0.0


def age_mirror_ipadapter_end_at(current_age: int, target_age: int) -> float:
    return 0.0


def age_delta_to_denoise(
    current_age: int,
    target_age: int,
    *,
    framing: str = "reference_match",
    anatomy_lock: bool = False,
    nipple_enlarge: bool = False,
    nipple_reference_lock: bool = False,
) -> float:
    """img2img denoise sube con el salto de edad (envejecer y rejuvenecer)."""
    cur, tgt = clamp_age(current_age), clamp_age(target_age)
    delta = abs(tgt - cur)
    if delta <= 2:
        base = 0.30
    else:
        base = 0.30 + min(delta, 50) / 50.0 * 0.26
        if tgt < cur:
            base += 0.06
            if tgt <= 17:
                base += 0.06
            if tgt <= 12:
                base += 0.08
            if tgt <= 5:
                base += 0.04
        elif tgt > cur:
            if delta >= 10:
                base += 0.05
            if tgt >= 60:
                base += 0.06
            if tgt >= 75:
                base += 0.04
    if framing == "body_closeup":
        base = max(0.24, base - 0.10)
    elif framing == "reference_match":
        base = max(0.26, base - 0.04)
    if nipple_enlarge:
        base = min(0.58, base + 0.08)
    elif nipple_reference_lock:
        # Mínimo re-pintado: la foto YA tiene el tamaño correcto.
        base = max(0.20, base - 0.10)
    elif anatomy_lock:
        base = max(0.22, base - 0.06)
    return round(max(0.22, min(0.58, base)), 3)


def age_mirror_quality_labels() -> dict[str, str]:
    return {
        "fast": "Rápido (~8–12 min/foto)",
        "quality": "Equilibrado (~15–20 min/foto)",
        "ultra": "Máxima calidad (~30–40 min/foto)",
    }


AGE_MIRROR_QUALITY_MODES = frozenset({"fast", "quality", "ultra"})


def normalize_age_mirror_quality(mode: str | None) -> str:
    default = (os.environ.get("GENESIS_AGE_MIRROR_DEFAULT_QUALITY") or "quality").strip().lower()
    m = (mode or default).strip().lower()
    return m if m in AGE_MIRROR_QUALITY_MODES else "quality"


def pick_age_mirror_checkpoint(
    installed_checkpoints: Sequence[str],
    preferred: str = "",
) -> str | None:
    """Elige checkpoint SDXL fotorrealista para espejo de edad.

    Evita Lightning/turbo y bases NSFW de especialidad (Explicito, etc.): el Age Slider
    LoRA se entrenó sobre SDXL foto y con esos checkpoints el cambio de edad falla o
    casi no se nota.
    """
    ckpts = [c for c in (installed_checkpoints or []) if c]
    if not ckpts:
        return None

    pref = (preferred or "").strip()
    if pref:
        for c in ckpts:
            if c == pref or pref.lower() in c.lower() or c.lower() in pref.lower():
                low = c.lower()
                if not any(b in low for b in AGE_MIRROR_CHECKPOINT_BLOCKLIST):
                    return c
                break

    for kw in AGE_MIRROR_CHECKPOINT_PRIORITY:
        for c in ckpts:
            low = c.lower()
            if kw in low and not any(b in low for b in AGE_MIRROR_CHECKPOINT_BLOCKLIST):
                return c

    for c in ckpts:
        low = c.lower()
        if not any(b in low for b in AGE_MIRROR_CHECKPOINT_BLOCKLIST):
            if "xl" in low or "sdxl" in low or "juggernaut" in low:
                return c

    for c in ckpts:
        low = c.lower()
        if not any(b in low for b in AGE_MIRROR_CHECKPOINT_BLOCKLIST):
            return c
    return ckpts[0]


def age_mirror_engine_params(
    current_age: int,
    target_age: int,
    *,
    quality_mode: str | None = "quality",
) -> dict[str, int | float | str | bool]:
    """Pasos, resolución y refinado según modo. Rápido = 1 pase + imagen más pequeña."""
    mode = normalize_age_mirror_quality(quality_mode)
    delta = age_mirror_age_delta(current_age, target_age)
    if mode == "fast":
        preset = {
            "steps": 18,
            "cfg": 4.2,
            "sampler_name": "euler",
            "scheduler": "normal",
            "refine_steps": 0,
            "refine_denoise": 0.0,
            "refine_cfg": 4.0,
            "max_side": 1280,
            "expected_sec": 720,
        }
    elif mode == "quality":
        preset = {
            "steps": 26,
            "cfg": 4.4,
            "sampler_name": "dpmpp_2m",
            "scheduler": "karras",
            "refine_steps": 12,
            "refine_denoise": 0.14 if delta >= 8 else 0.12,
            "refine_cfg": 4.0,
            "max_side": 1536,
            "expected_sec": 1200,
        }
    else:
        preset = {
            "steps": 38 if delta >= 12 else 34,
            "cfg": 4.4 if delta >= 8 else 4.8,
            "sampler_name": "dpmpp_2m",
            "scheduler": "karras",
            "refine_steps": 24 if delta >= 10 else 20,
            "refine_denoise": 0.18 if delta > 12 else (0.16 if delta > 3 else 0.12),
            "refine_cfg": 4.0 if delta >= 8 else 4.2,
            "max_side": 2048,
            "expected_sec": 2400,
        }
    skip_refine = int(preset["refine_steps"]) <= 0
    return {
        "steps": preset["steps"],
        "cfg": preset["cfg"],
        "sampler_name": preset["sampler_name"],
        "scheduler": preset["scheduler"],
        "refine_steps": preset["refine_steps"],
        "refine_denoise": preset["refine_denoise"],
        "refine_cfg": preset["refine_cfg"],
        "age_mirror_max_side": preset["max_side"],
        "age_mirror_skip_refine": skip_refine,
        "age_mirror_expected_sec": preset["expected_sec"],
        "quality_mode": mode,
    }


def age_mirror_sampler_params(current_age: int, target_age: int) -> dict[str, int | float | str]:
    """Compat: parámetros del pase principal en modo ultra."""
    p = age_mirror_engine_params(current_age, target_age, quality_mode="ultra")
    return {
        "steps": p["steps"],
        "cfg": p["cfg"],
        "sampler_name": p["sampler_name"],
        "scheduler": p["scheduler"],
    }


def age_mirror_refine_params(current_age: int, target_age: int) -> dict[str, int | float | str]:
    """Compat: segundo pase en modo ultra."""
    p = age_mirror_engine_params(current_age, target_age, quality_mode="ultra")
    return {
        "refine_denoise": p["refine_denoise"],
        "refine_steps": p["refine_steps"],
        "refine_cfg": p["refine_cfg"],
    }


def effective_preserve_clothing(
    current_age: int,
    target_age: int,
    *,
    preserve_clothing: bool,
) -> bool:
    """Ropa de adulto ancla el cuerpo; al bajar mucho de edad conviene permitir cambio."""
    if not preserve_clothing:
        return False
    cur, tgt = clamp_age(current_age), clamp_age(target_age)
    if tgt < cur and tgt <= 17 and (cur - tgt) >= 8:
        return False
    return True


def _age_descriptor(age: int, *, framing: str = "reference_match") -> str:
    a = clamp_age(age)
    body_hint = " on visible body skin" if framing in {"body_closeup", "reference_match"} else ""
    if a <= 2:
        return (
            f"toddler aged {a} years old, very young child appearance, "
            f"small child body, short stature, round youthful face{body_hint}"
        )
    if a <= 12:
        return (
            f"child aged {a} years old, childlike body proportions, "
            f"shorter stature, youthful face{body_hint}"
        )
    if a <= 17:
        return (
            f"adolescent aged {a} years old, teenage appearance, "
            f"younger body proportions, youthful skin{body_hint}"
        )
    if a <= 29:
        return f"young adult aged {a} years old, smooth skin"
    if a <= 44:
        return f"adult aged {a} years old, natural skin texture"
    if a <= 59:
        return f"middle-aged adult aged {a} years old, subtle age lines"
    if a <= 74:
        return f"older adult aged {a} years old, natural wrinkles, dignified"
    return f"elderly person aged {a} years old, deep natural wrinkles, aged skin, silver hair"


def _clothing_era_hint(target_age: int, current_age: int) -> str:
    """Rough decade hint when rejuvenating (optional)."""
    delta = clamp_age(current_age) - clamp_age(target_age)
    if delta < 12:
        return ""
    if target_age <= 12:
        return "child-appropriate clothing for the era"
    if target_age <= 25:
        return "youthful casual clothing appropriate for the period"
    return "clothing style appropriate for the person's age"


def match_comfy_lora_name(candidate: str, installed_loras: Sequence[str]) -> str:
    """Devuelve el nombre exacto que ComfyUI espera (p. ej. backslash en Windows)."""
    cand = (candidate or "").strip()
    if not cand:
        return cand
    norm_cand = cand.replace("\\", "/")
    bare = norm_cand.rsplit("/", 1)[-1].lower()
    for name in installed_loras:
        n = (name or "").strip()
        if not n:
            continue
        norm_n = n.replace("\\", "/")
        if norm_n == norm_cand or norm_n.lower() == norm_cand.lower():
            return n
        if norm_n.rsplit("/", 1)[-1].lower() == bare:
            return n
    if "/" in norm_cand and os.name == "nt":
        return norm_cand.replace("/", "\\")
    return cand


def pick_age_lora(installed_loras: Sequence[str], preferred: str = "") -> str | None:
    pref = (preferred or "").strip()
    if pref and pref in installed_loras:
        return pref
    by_base = {
        n.replace("\\", "/").rsplit("/", 1)[-1].lower(): n
        for n in (installed_loras or [])
        if n
    }
    if pref:
        hit = by_base.get(pref.replace("\\", "/").rsplit("/", 1)[-1].lower())
        if hit:
            return hit
    for alias in AGE_LORA_ALIASES:
        if alias in installed_loras:
            return alias
        hit = by_base.get(alias.lower())
        if hit:
            return hit
    for name in installed_loras:
        low = name.lower()
        if "age" in low and "slider" in low:
            return name
    for name in installed_loras:
        low = name.lower()
        if any(k in low for k in ("age_slider", "age-slider", "ageslider")):
            return name
    for name in installed_loras:
        low = name.lower()
        if "age" in low and any(k in low for k in ("young", "old", "elder")):
            return name
    return None


def infer_age_mirror_framing(
    extra_prompt: str = "",
    *,
    image_path: str | Path | None = None,
) -> str:
    """
    reference_match — editar la misma foto (default seguro para recortes corporales).
    body_closeup — primer plano de zona corporal sin cara visible.
    portrait — retrato con cara.
    full_body — cuerpo entero explícito.
    """
    text = (extra_prompt or "").strip()
    if FRAMING_FULL_BODY_RE.search(text):
        return "full_body"
    if BODY_REGION_HINT_RE.search(text):
        return "body_closeup"
    if image_path:
        try:
            import identity_face_auto as ifa

            detection = ifa.detect_faces_on_image(Path(image_path))
            if int(detection.get("face_count") or 0) > 0:
                return "portrait"
            return "body_closeup"
        except Exception as exc:
            logger.debug("infer_age_mirror_framing: %s", exc)
    return "reference_match"


def body_region_prompt_tags(extra_prompt: str) -> str:
    """Etiquetas SDXL para conservar la zona corporal visible del original."""
    if not BODY_REGION_HINT_RE.search(extra_prompt or ""):
        return (
            "same visible body area from reference photo, only age the skin shown, "
            "do not add objects or change scene"
        )
    low = (extra_prompt or "").lower()
    if re.search(r"culo|glute|butt|nalg|trasero|ass\b", low):
        return (
            "close-up of same buttocks and glutes from reference, preserve exact crop, "
            "only age or rejuvenate the visible skin, no camera, no new objects"
        )
    if re.search(r"pecho|seno|breast|torso|pezón|pezon|nipple", low):
        if wants_nipple_reference_match(extra_prompt or ""):
            return (
                "close-up of same chest/torso from reference photo, identical bulky nipple size as input, "
                "preserve exact nipple protrusion and areola scale, only age skin texture, "
                "do not shrink or normalize nipples"
            )
        return (
            "close-up of same chest/torso from reference, preserve exact crop, "
            "only age the visible skin, no camera, no new objects"
        )
    if re.search(r"entrepierna|ingle|genital|pene|vulva|vagina|ano|anus", low):
        return (
            "close-up of same groin/genital region from reference, preserve exact crop, "
            "only age the visible skin, no camera, no new objects"
        )
    return (
        "close-up of same body region from reference photo, preserve exact crop, "
        "only age the visible skin, no camera, no new objects"
    )


def _age_mirror_base_prompt(framing: str, *, anatomy_lock: bool) -> str:
    if framing == "full_body":
        return "photorealistic full body image, same person, same identity"
    if framing == "portrait":
        return "photorealistic portrait, same person, same identity, same face"
    if framing == "body_closeup":
        return (
            "photorealistic img2img edit of the reference photo, same body region, "
            "same skin area visible, no camera equipment"
        )
    return (
        "photorealistic img2img edit of the same reference image, same person, "
        "same identity, preserve exact crop and visible anatomy"
    )


def build_age_mirror_prompt(
    current_age: int,
    target_age: int,
    *,
    preserve_pose: bool = True,
    preserve_clothing: bool = False,
    adapt_clothing_era: bool = False,
    extra_prompt: str = "",
    framing: str | None = None,
    image_path: str | Path | None = None,
) -> str:
    cur, tgt = clamp_age(current_age), clamp_age(target_age)
    extra_raw = (extra_prompt or "").strip()
    nipple_enlarge = wants_nipple_enlargement(extra_raw)
    nipple_reference_lock = wants_nipple_reference_match(extra_raw) and not nipple_enlarge
    anatomy_lock = (
        wants_anatomy_preservation(extra_raw)
        or wants_nipple_size_emphasis(extra_raw)
        or nipple_reference_lock
    ) and not nipple_enlarge
    frame = framing or infer_age_mirror_framing(extra_raw, image_path=image_path)
    parts = [
        _age_mirror_base_prompt(frame, anatomy_lock=anatomy_lock),
        (
            "photorealistic natural adult anatomy matching reference body, "
            "preserve individual chest and nipple characteristics from source, "
            "identical bulky nipple scale from input photo"
            if nipple_reference_lock
            else (
                "photorealistic natural adult anatomy matching reference body, "
                "preserve individual chest and nipple characteristics from source"
                if anatomy_lock
                else AGE_MIRROR_ANATOMY_POSITIVE
            )
        ),
        _age_descriptor(tgt, framing=frame),
        f"aged from {cur} to {tgt} years appearance",
    ]
    if frame in {"body_closeup", "reference_match"}:
        parts.append(body_region_prompt_tags(extra_raw))
    if preserve_pose:
        parts.append(
            "same pose, same composition, same framing, same viewpoint as reference, "
            "do not zoom out, do not change crop"
        )
    if preserve_clothing:
        parts.append("same outfit, same clothing")
    elif adapt_clothing_era:
        hint = _clothing_era_hint(tgt, cur)
        if hint:
            parts.append(hint)
    if tgt > cur:
        parts.append("natural aging, age progression, visible age change")
        if tgt >= 60:
            parts.append("wrinkles, aged skin texture, grey or white hair where natural")
        if tgt >= 75:
            parts.append("elderly features, deep age lines, thinner aged skin")
    elif tgt < cur:
        parts.append("natural rejuvenation, de-aging, younger appearance")
        if anatomy_lock:
            parts.append(
                "retain same nipple and areola size from reference, do not reduce chest anatomy scale"
            )
        elif nipple_enlarge:
            parts.append(
                "enlarged nipples and areolas larger than reference, exaggerated chest anatomy scale"
            )
        if tgt <= 12:
            parts.append("child-sized body, youthful proportions, smaller frame")
        elif tgt <= 17:
            parts.append("teenage proportions, visibly younger face and body")
    extra = enrich_extra_prompt(extra_raw)
    if extra:
        parts.append(extra)
    return ", ".join(p for p in parts if p)


def workflow_ready() -> bool:
    return (Path(__file__).resolve().parent / "workflows" / "character_evolution.json").is_file()


def intensity_to_denoise(intensity: int, stage_id: str) -> float:
    """Map 0–100 UI intensity to img2img denoise (experimental)."""
    i = max(0, min(100, int(intensity)))
    base = 0.28 + (i / 100.0) * 0.42
    offset = float(EVOLUTION_STAGES.get(stage_id, {}).get("denoise_offset", 0.0))
    return round(max(0.22, min(0.78, base + offset)), 3)


def build_prompt(
    stage_id: str,
    *,
    preserve_pose: bool = True,
    preserve_clothing: bool = True,
    extra_prompt: str = "",
) -> str:
    stage = EVOLUTION_STAGES.get(stage_id, EVOLUTION_STAGES["current"])
    parts = [stage["prompt"]]
    if preserve_pose:
        parts.append("same pose, same composition, same framing")
    if preserve_clothing:
        parts.append("same outfit, same clothing")
    extra = (extra_prompt or "").strip()
    if extra:
        parts.append(extra)
    return ", ".join(p for p in parts if p)


def validate_evolution_stage(stage_id: str) -> str | None:
    """Return error message if stage implies minors (blocked in MVP)."""
    sid = (stage_id or "").strip().lower()
    if sid in BLOCKED_UNDERAGE_STAGES:
        return (
            f"Etapa «{stage_id}» no permitida. "
            "Este módulo solo admite evoluciones de personajes adultos."
        )
    if sid and sid not in EVOLUTION_STAGES:
        return f"Etapa «{stage_id}» no reconocida."
    return None


def is_prompt_refusal(text: str) -> bool:
    """Detecta cuando Ollama/IA devuelve un rechazo en lugar de etiquetas de prompt."""
    t = (text or "").strip()
    if not t or len(t) < 24:
        return False
    if not PROMPT_REFUSAL_RE.search(t):
        return False
    # Si además hay etiquetas útiles (p. ej. nipples), no tratar como rechazo puro.
    low = t.lower()
    if any(tok in low for tok in ("nipple", "areola", "breast", "adult", "wrinkle", "aged", "mature")):
        refusal_only = PROMPT_REFUSAL_RE.sub("", t).strip()
        if len(refusal_only) < 20:
            return True
        return False
    return True


# Colores de ojos / expresiones habituales en prompts SD (no menores).
_BABY_COLOR_SAFE_RE = re.compile(
    r"\bbaby\s+(blue|blues|brown|green|grey|gray)(\s+eyes?)?\b",
    re.IGNORECASE,
)


def _scrub_minor_false_positives(text: str) -> str:
    """Quita falsos positivos antes del filtro de menores."""
    scrubbed = (text or "")
    scrubbed = _MINOR_ADJECTIVE_SAFE_RE.sub(" ", scrubbed)
    scrubbed = _BABY_COLOR_SAFE_RE.sub(" ", scrubbed)
    return scrubbed


def _find_minor_blocked_term(text: str) -> re.Match[str] | None:
    scrubbed = _scrub_minor_false_positives(text)
    m = MINOR_BLOCKED_RE.search(scrubbed)
    if m:
        return m
    if _TEEN_NOUN_RE.search(scrubbed):
        return _TEEN_NOUN_RE.search(scrubbed)
    return None


def validate_prompt_refusal_only(*texts: str) -> str | None:
    """Solo detecta rechazos de IA (sin filtro de palabras clave)."""
    for t in texts:
        if not t:
            continue
        if is_prompt_refusal(t):
            return (
                "El refinado con IA devolvió un rechazo (no un prompt válido). "
                "Desactiva «Refinar automáticamente» y escribe las instrucciones en inglés "
                "en «Instrucciones para el motor»."
            )
    return None


def validate_adult_only(*texts: str, age_mirror: bool = False) -> str | None:
    """Filtro de texto libre. En espejo de edad (LOCAL ONLY) no aplica palabras clave."""
    if age_mirror:
        return validate_prompt_refusal_only(*texts)

    combined = " ".join((t or "").strip() for t in texts if (t or "").strip())
    if wants_anatomy_preservation(combined):
        return validate_prompt_refusal_only(*texts)

    for t in texts:
        if not t:
            continue
        if is_prompt_refusal(t):
            return (
                "El refinado con IA devolvió un rechazo (no un prompt válido). "
                "Desactiva «Refinar automáticamente» y escribe las instrucciones en inglés "
                "en «Instrucciones para el motor»."
            )
        m = _find_minor_blocked_term(t)
        if m:
            return (
                f"Contenido no permitido en el prompt («{m.group(0)}»). "
                "Revisa el texto adicional."
            )
    return None


async def check_operational(comfyui_url: str) -> dict[str, Any]:
    """Comprueba si el workflow de evolución puede ejecutarse en ComfyUI."""
    base = (comfyui_url or "").strip().rstrip("/")
    out: dict[str, Any] = {
        "operational": False,
        "comfyui_reachable": False,
        "workflow_ready": workflow_ready(),
        "nodes_present": {
            "CheckpointLoaderSimple": False,
            "easy ipadapterApply": False,
        },
        "block_reason": None,
    }
    if not out["workflow_ready"]:
        out["block_reason"] = "Falta workflow character_evolution.json."
        return out
    if not base:
        out["block_reason"] = "COMFYUI_URL no configurado."
        return out
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            r = await cli.get(f"{base}/system_stats")
            if r.status_code != 200:
                out["block_reason"] = "ComfyUI no responde."
                return out
            out["comfyui_reachable"] = True
            obj = await cli.get(f"{base}/object_info")
            if obj.status_code == 200:
                nodes = obj.json()
                out["nodes_present"]["CheckpointLoaderSimple"] = "CheckpointLoaderSimple" in nodes
                out["nodes_present"]["easy ipadapterApply"] = "easy ipadapterApply" in nodes
    except Exception as e:
        out["block_reason"] = f"ComfyUI no responde: {e}"
        return out

    if not out["nodes_present"]["CheckpointLoaderSimple"]:
        out["block_reason"] = "Falta CheckpointLoaderSimple en ComfyUI."
        return out
    out["operational"] = True
    out["block_reason"] = None
    return out
