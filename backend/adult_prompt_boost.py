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
            r"\bchupa\w*",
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
        re.compile(r"\bculo\b|por el culo|\banal\b", re.I),
        "anal sex only, penis inside her anus, her mouth is empty",
    ),
    (
        re.compile(r"coi?[nñ]o|\bvagina\b", re.I),
        "vaginal sex only, penis inside her vagina, her mouth is empty",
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
    r"polla|penes?|penis|cocks?|dicks?|verga|pija|shaft|glans|fellatio|blow\s*job|mamada|"
    r"test[ií]culos|erecci[oó]n",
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


def _is_sex_act(phrase: str) -> bool:
    return phrase.startswith(("fellatio", "anal sex", "vaginal sex", "penetrative sex", "bondage"))


def adult_action_boost(text: str) -> str:
    """Frases EN para que SDXL ejecute la acción pedida en español.

    Si el texto lista varios actos y no dice «a la vez», se queda el primero.
    Una foto no puede ser boca, coño y culo al mismo tiempo.
    """
    low = text or ""
    other: list[str] = []
    sex_hits: list[tuple[int, str]] = []
    seen: set[str] = set()
    penis_scene = scene_mentions_penis(low)
    for pat, phrase in _ACTION_PATTERNS:
        found = pat.search(low)
        if found and phrase not in seen:
            if phrase == "__BLACK_PARTNER__":
                phrase = _BLACK_MANY if _MULTI_MEN.search(low) else _BLACK_ONE
            elif phrase == "__MEN_COUNT__":
                phrase = _men_count_phrase(low)
            seen.add(phrase)
            if any(tok in phrase for tok in ("penis", "fellatio", "penetrative", "anal", "vaginal")):
                penis_scene = True
            if _is_sex_act(phrase):
                sex_hits.append((found.start(), phrase))
            else:
                other.append(phrase)
    sex_hits.sort()
    together = re.search(r"a la vez|al mismo tiempo|simult|mientras", low, re.I)
    specific = [hit for hit in sex_hits if not hit[1].startswith("penetrative")]
    if not together and specific:
        sex_hits = [specific[0]]
    elif not together and len(sex_hits) > 1:
        sex_hits = sex_hits[:1]
    bits = [phrase for _, phrase in sex_hits] + other
    if penis_scene and ANATOMY_LOCK not in bits:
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


_SEQUENCE_SPLIT = re.compile(
    r"(?i)\b(?:empieza(?:n|ndo)?|continua(?:n|ndo)?|continúa|"
    r"despu[eé]s|luego|para terminar|al final)\b"
)
_ORAL = re.compile(
    r"comiendo\s+(dos\s+)?pollas?|mamada|felaci[oó]n|blow\s*job|fellatio|"
    r"chupa",
    re.I,
)
_ANAL = re.compile(r"\bculo\b|\banal\b|por el culo", re.I)
_VAGINAL = re.compile(r"coi?[nñ]o|vagina|meti[eé]ndole", re.I)
_CUM = re.compile(r"se corre|corrida|ejacul", re.I)
_SITTING = re.compile(r"sentad[ao]", re.I)
_CENSOR_BIT = re.compile(r"(?i)(?<![a-z])(?:nsfw|censored|sfw)(?![a-z])")
_PARTNER = re.compile(
    r"hombres?\s+negros?|polla.{0,16}negra|black\s+men?|\bbbc\b|interracial",
    re.I,
)

# Lo que SDXL llega a leer. El resto del párrafo se corta a las 75 palabras.
CLIP_WORD_BUDGET = 70
CENSOR_SHAPE_NEGATIVE = (
    "black paint, black smear across her body, black clothing covering her, "
    "censored bar, mosaic censor"
)


def sequence_beats(text: str) -> list[str]:
    """Parte «empieza… continúa… después… para terminar» en un momento por foto.

    Lo de antes del primer «empieza» es el título, no una foto.
    """
    raw = (text or "").strip()
    if not raw or len(_SEQUENCE_SPLIT.findall(raw)) < 2:
        return []
    parts = [p.strip(" ,.;:") for p in _SEQUENCE_SPLIT.split(raw)]
    parts = [p for p in parts if len(p) > 6]
    steps = parts[1:] if len(parts) > 1 else parts
    return steps if len(steps) >= 2 else []


def spread_beats(beats: list[str], count: int) -> list[str]:
    """Reparte los momentos entre las fotos. Una sola foto se queda en el primero."""
    if not beats:
        return []
    n = max(1, int(count or 1))
    if n == 1 or len(beats) == 1:
        return [beats[0]] * n
    indexes = [round(i * (len(beats) - 1) / (n - 1)) for i in range(n)]
    return [beats[i] for i in indexes]


def _partner_phrase(text: str) -> str:
    if not _PARTNER.search(text or ""):
        return ""
    return _BLACK_MANY if _MULTI_MEN.search(text or "") else _BLACK_ONE


def _short_act(text: str) -> str:
    """Una frase corta por momento. El párrafo largo no cabe en el modelo."""
    low = text or ""
    bits: list[str] = []
    if _SITTING.search(low):
        bits.append("she is sitting")
    if _ORAL.search(low):
        bits.append("fellatio, his penis in her mouth, she sucks")
    if _ANAL.search(low):
        bits.append("anal sex, penis inside her anus")
    if _VAGINAL.search(low):
        bits.append("vaginal sex, penis inside her vagina")
    if _CUM.search(low):
        bits.append("he ejaculates in her mouth" if _ORAL.search(low) else "he ejaculates")
    if re.search(r"\bbdsm\b|atad|bondage", low, re.I):
        bits.append("bondage, she is bound with ropes")
    count = men_requested(low)
    if count and count >= 2:
        bits.append(_men_count_phrase(low))
    return ", ".join(bits)


def clip_scene_line(user_text: str, *, has_subject: bool = False, context: str = "") -> str:
    """Frase en inglés que el modelo sí lee: la cara, el acto y la pareja, al principio."""
    src = (user_text or "").strip()
    beats = sequence_beats(src)
    if beats:
        src = beats[0]
    act = _short_act(src)
    partner = _partner_phrase(f"{context} {src}")
    if not act and not partner:
        return src
    bits = ["photorealistic explicit photograph"]
    if has_subject:
        bits.append("same woman as the reference photos, identical face, not another person")
    if partner:
        bits.append(partner)
    if act:
        bits.append(act)
    bits.append("penis only on his groin, not a black smear, not black clothing")
    words = ", ".join(bits).split()
    if len(words) > CLIP_WORD_BUDGET:
        words = words[:CLIP_WORD_BUDGET]
    return " ".join(words)


def strip_censor_negative(negative: str) -> str:
    """Quita «NSFW» del negativo. Si se queda, el modelo evita justo la escena pedida."""
    kept: list[str] = []
    for bit in (negative or "").split(","):
        piece = bit.strip()
        if piece and not _CENSOR_BIT.search(piece):
            kept.append(piece)
    return ", ".join(kept)


def relax_identity_for_action(prompt: str, *, has_subject: bool, has_pose: bool) -> float | None:
    """Peso IP-Adapter de identidad. None = no tocar el default."""
    if not has_subject or has_pose:
        return None
    if not adult_action_boost(prompt or ""):
        return None
    return 0.48
