"""Detección prudente de intención adulto/local — solo enruta, no censura."""
from __future__ import annotations

# Señales genéricas ES/EN (routing local, no bloqueo moral)
_ADULT_LOCAL_SIGNALS: tuple[str, ...] = (
    "adulto", "adulta", "privado", "privada", "explicit", "explícit", "explicito",
    "nude", "nudes", "nsfw", "desnud", "desnudo", "desnuda", "erót", "erot",
    "porn", "sexo", "sexual", "coño", "coño", "vagina", "pene", "polla",
    "penetr", "orgasm", "masturb", "xxx", "intim", "íntim", "intima",
    "genital", "pezon", "pezón", "topless", "naked", "bare skin",
    "gangbang", "blowjob", "fellatio", "cunnilingus", "intercourse",
    "mamada", "oral", "chupando",
    "bdsm", "bondage", "shibari", "atada", "atado", "atadas",
    "local only", "solo local", "nunca cloud", "sin cloud",
)


def detect_adult_local_intent(text: str) -> bool:
    """True si el texto sugiere contenido adulto/local/privado."""
    low = (text or "").lower()
    if not low.strip():
        return False
    return any(sig in low for sig in _ADULT_LOCAL_SIGNALS)


# Estilos de lámina. Si el menú eligió uno, el texto adulto no cambia el modelo a fotografía.
MEDIOS_ILUSTRACION = {
    "engraving", "pencil", "ink_blue", "fine_art", "line_art", "bw",
    "charcoal", "comic", "paint_tempera_medieval",
}


def resolve_effective_visual_profile(
    visual_profile: str,
    *,
    prompt: str = "",
    narrative: str = "",
    has_refs: bool = False,
    allow_keyword_promotion: bool = False,
    local_engine: bool = False,
    keep_medium: bool = False,
) -> tuple[str, bool, str]:
    """
    Devuelve (perfil_efectivo, auto_promovido, motivo).

    - privado_local explícito → se mantiene
    - motor local + prompt adulto en Auto → privado_local (checkpoint local, sin cloud)
    - prompt/narrative adulto/local → privado_local solo si allow_keyword_promotion
    - referencias + adulto → privado_local
    """
    profile = (visual_profile or "auto").strip().lower()
    combined = f"{prompt} {narrative}".strip()

    if keep_medium:
        if profile in ("", "auto", "privado_local"):
            profile = "realista"
        return profile, False, ""

    if profile == "privado_local":
        return "privado_local", False, ""

    if profile == "auto" and detect_adult_local_intent(combined):
        # El contenido adulto va SIEMPRE a local. Si no hay motor local, el
        # router privado_local lo dirá claramente en vez de mandarlo a la nube,
        # que lo modera y devuelve una imagen genérica.
        reason = "local_engine_adult" if local_engine else "prompt_adult_local"
        if has_refs:
            reason = "refs_adult_local"
        return "privado_local", True, reason

    if detect_adult_local_intent(combined) and (allow_keyword_promotion or has_refs):
        reason = "refs_adult_local" if has_refs else "prompt_adult_local"
        return "privado_local", True, reason

    return profile, False, ""
