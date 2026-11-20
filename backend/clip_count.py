"""Cuántos clips pide el texto. Si no dice número, manda el botón."""
from __future__ import annotations

import re

_WORDS = {
    "un": 1,
    "uno": 1,
    "una": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
}
_NUM = re.compile(
    r"\b(\d+|un|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\b",
    re.I,
)
_CLIP = re.compile(r"\bclips?\b", re.I)


def _number(raw: str) -> int | None:
    token = (raw or "").lower()
    count = int(token) if token.isdigit() else _WORDS.get(token)
    if count and 1 <= count <= 10:
        return count
    return None


def clips_asked(text: str) -> int | None:
    """El número junto a «clips». «cuatro o cinco clips» se queda en cinco."""
    src = text or ""
    last = None
    for match in _CLIP.finditer(src):
        before = src[max(0, match.start() - 48): match.start()]
        nums = list(_NUM.finditer(before))
        if nums:
            count = _number(nums[-1].group(1))
            if count:
                last = count
                continue
        after = src[match.end(): match.end() + 16]
        nxt = _NUM.search(after)
        if nxt and after[: nxt.start()].strip(" \t:=x×") == "":
            count = _number(nxt.group(1))
            if count:
                last = count
    return last
