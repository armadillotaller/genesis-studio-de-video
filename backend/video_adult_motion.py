"""Acción explícita para Wan. El atajo a CFG 1 pega el clip a la foto y no obedece el texto."""
from __future__ import annotations

import re

_ORAL_RE = re.compile(
    r"mamada|felaci[oó]n|blow\s*job|fellatio|"
    r"com(?:o|er|iendo|erme|i[eé]ndomela)\s+(?:la\s+|una\s+|el\s+|su\s+)?(?:polla|pene|pija|verga)|"
    r"chup\w*",
    re.I,
)
_GENITAL_RE = re.compile(r"polla|penes?|pija|verga|cock|dick", re.I)
_CUM_RE = re.compile(
    r"corrida|correrse|corri[eé]ndose|(?<![a-z])corr[aá]\b|se\s+corre|c[oó]rrete|"
    r"semen|eyacul|ejacul|creampie|cumshot|"
    r"dentro\s+de\s+(?:la\s+)?boca",
    re.I,
)
_BLACK_RE = re.compile(r"hombres?\s+negros?|\bnegro\b|black\s+men?|\bbbc\b|interracial", re.I)

_ORAL_MOTION = (
    "explicit fellatio, the erect penis slides into her open mouth, "
    "the shaft passes her lips and stays inside, her lips seal around the shaft, "
    "she sucks and her head bobs along the shaft, the penis comes from his groin"
)
_CUM_MOTION = (
    "he ejaculates inside her mouth, thick opaque creamy white semen pulses from the penis into her mouth, "
    "viscous white cum filling the mouth, not water, not clear, not a transparent splash"
)
_BLACK = "the man is a Black man with dark brown skin"
_ORAL_NEG = (
    "penis hovering in front of the lips, penis outside the mouth, no oral contact, "
    "closed mouth, just looking, static, not moving"
)
_CUM_NEG = "water, clear liquid, transparent fluid, watery splash, saliva spray, milk, cartoon liquid"


def wants_explicit_video_action(text: str) -> bool:
    low = text or ""
    oral = bool(_ORAL_RE.search(low)) and (
        bool(_GENITAL_RE.search(low)) or bool(re.search(r"mamada|felaci|blow\s*job|fellatio", low, re.I))
    )
    return oral or bool(_CUM_RE.search(low))


def apply_video_adult_motion(prompt: str) -> tuple[str, str, bool]:
    """Devuelve (prompt, negativo extra, hay acción explícita)."""
    src = (prompt or "").strip()
    if not wants_explicit_video_action(src):
        return src, "", False
    oral = bool(_ORAL_RE.search(src)) and (
        bool(_GENITAL_RE.search(src)) or bool(re.search(r"mamada|felaci|blow\s*job|fellatio", src, re.I))
    )
    bits: list[str] = []
    neg: list[str] = []
    if oral:
        bits.append(_ORAL_MOTION)
        neg.append(_ORAL_NEG)
    if _BLACK_RE.search(src):
        bits.append(_BLACK)
    if _CUM_RE.search(src):
        bits.append(_CUM_MOTION)
        neg.append(_CUM_NEG)
    motion = " ".join(bits)
    merged = src if motion.lower() in src.lower() else f"{motion} {src}".strip()
    return merged, ", ".join(neg), True
