"""Refuerza prompts adultos en español para SDXL (acción + anatomía), sin censurar."""
from __future__ import annotations

import re

from adult_local_detection import detect_adult_local_intent

# El IP-Adapter copia la pose de la foto de identidad; hay que bajar fuerza si el
# usuario pide una acción distinta (p. ej. sexo) y no hay foto de pose.
_ACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"comiendo\s+(dos\s+)?pollas?|mamada|felaci[oó]n|blow\s*job|fellatio|"
            r"chupa(?:r|ndo|ndole|ndole|le)?\s*.{0,24}(polla|pene|pija|verga)|"
            r"chupando.{0,24}(polla|pene|pija|verga)",
            re.I,
        ),
        "fellatio, deep oral, most of the shaft inside her mouth not just the tip, "
        "lips past the glans sealed around the shaft, jaw open, she sucks, not looking at it, "
        "male mouths empty",
    ),
    (
        re.compile(
            r"dos\s+pollas|tres\s+pollas|cuatro\s+pollas|two\s+cocks|threesome|tr[ií]o|"
            r"dos\s+hombres|tres\s+hombres|cuatro\s+hombres|varios\s+hombres|a\s+varios|"
            r"(?:dos|tres|cuatro|two|three|four|\d)\s+t[ií]os|"
            r"(?:dos|tres|cuatro)\s+chicos",
            re.I,
        ),
        "__MEN_COUNT__",
    ),
    (
        re.compile(
            r"hombres?\s+negros?|polla.{0,12}negra|black\s+men?|bbc|interracial",
            re.I,
        ),
        "__BLACK_PARTNER__",
    ),
    (
        re.compile(r"penetr|follan|cogien|intercourse|sex[oa]\b", re.I),
        "penetrative sex, intercourse, bodies engaged in sex, explicit copulation",
    ),
    (
        re.compile(
            r"\bbdsm\b|atad[ao]s?|bondage|shibari|cuerdas?|rope\s*bond|restrain",
            re.I,
        ),
        "bondage, bound with ropes, restrained, BDSM, rope bondage, keep restraints of the scene",
    ),
)

_PENIS_RE = re.compile(
    r"polla|penes?|penis|cocks?|verga|pija|shaft|glans|fellatio|blow\s*job|mamada",
    re.I,
)

# Regla del programa: un pene solo nace en la ingle. Si el cuerpo falla, solo el pene.
ANATOMY_LOCK = (
    "photorealistic natural realistic human anatomy, "
    "every penis grows only from a groin and crotch between the legs "
    "attached to the pelvis below the waist, "
    "every visible man has exactly one penis on his own groin, "
    "no man with an empty crotch, no floating penis, "
    "never from a mouth face tongue neck shoulder arm chest hand or forehead, "
    "if a man's body cannot be drawn do not draw his torso, show only his penis "
    "coming from an out-of-frame groin, "
    "realistic glans shaft skin and veins, not a blob, not plastic"
)

_BLACK_ONE = (
    "one Black adult male partner, dark brown skin, "
    "his penis on his own groin, interracial"
)
_BLACK_MANY = (
    "every man is a Black man with dark brown skin, "
    "each has his own erect penis on his own groin, no empty crotch, interracial"
)
_MULTI_MEN = re.compile(
    r"\b(dos|tres|varios|two|three)\b|hombres\s+negros|black\s+men",
    re.I,
)

_MEN_COUNT_RE = re.compile(
    r"\b(dos|tres|cuatro|two|three|four|\d)\s+"
    r"(t[ií]os?|hombres?|chicos?|negros?|tipos?|guys?|men\b|pollas?|penes?|vergas?)",
    re.I,
)
_MEN_COUNT_WORD = {
    "dos": 2,
    "two": 2,
    "tres": 3,
    "three": 3,
    "cuatro": 4,
    "four": 4,
}


def men_requested(text: str) -> int | None:
    """Cuántos hombres pide el texto. None = no lo dice. El trío, si no dice nada, son dos."""
    last = None
    for match in _MEN_COUNT_RE.finditer(text or ""):
        raw = match.group(1).lower()
        count = int(raw) if raw.isdigit() else _MEN_COUNT_WORD.get(raw)
        if count and 2 <= count <= 4:
            last = count
    return last


def _men_count_phrase(text: str) -> str:
    count = men_requested(text) or 2
    if count == 2:
        return "two penises, two male partners, threesome, MMF"
    word = {3: "three", 4: "four"}.get(count, str(count))
    return (
        f"{word} ordinary adult men, {word} penises, "
        "each penis on his own groin, no empty crotch"
    )


def scene_mentions_penis(text: str) -> bool:
    return bool(_PENIS_RE.search(text or ""))


def adult_action_boost(text: str) -> str:
    """Frases EN para que SDXL ejecute la acción pedida en español."""
    low = text or ""
    bits: list[str] = []
    seen: set[str] = set()
    penis_scene = scene_mentions_penis(low)
    for pat, phrase in _ACTION_PATTERNS:
        if pat.search(low) and phrase not in seen:
            if phrase == "__BLACK_PARTNER__":
                phrase = _BLACK_MANY if _MULTI_MEN.search(low) else _BLACK_ONE
            elif phrase == "__MEN_COUNT__":
                phrase = _men_count_phrase(low)
            bits.append(phrase)
            seen.add(phrase)
            if any(tok in phrase for tok in ("penis", "fellatio", "penetrative")):
                penis_scene = True
    if penis_scene:
        bits.append(ANATOMY_LOCK)
    return ", ".join(bits)


def apply_adult_prompt_boost(prompt: str) -> tuple[str, str]:
    """Devuelve (prompt, boost). Si no hay boost, prompt igual."""
    src = (prompt or "").strip()
    if not src or not detect_adult_local_intent(src):
        return src, ""
    boost = adult_action_boost(src)
    if not boost:
        return src, ""
    if boost.lower() in src.lower():
        return src, boost
    return f"{src}, {boost}", boost


def relax_identity_for_action(prompt: str, *, has_subject: bool, has_pose: bool) -> float | None:
    """Peso IP-Adapter de identidad. None = no tocar el default."""
    if not has_subject or has_pose:
        return None
    if not adult_action_boost(prompt or ""):
        return None
    return 0.48
