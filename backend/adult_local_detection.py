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
    "local only", "solo local", "nunca cloud", "sin cloud",
)


def detect_adult_local_intent(text: str) -> bool:
    """True si el texto sugiere contenido adulto/local/privado."""
    low = (text or "").lower()
    if not low.strip():
        return False
    return any(sig in low for sig in _ADULT_LOCAL_SIGNALS)


def resolve_effective_visual_profile(
    visual_profile: str,
    *,
    prompt: str = "",
    narrative: str = "",
    has_refs: bool = False,
) -> tuple[str, bool, str]:
    """
    Devuelve (perfil_efectivo, auto_promovido, motivo).

    - privado_local explícito → se mantiene
    - prompt/narrative adulto/local → privado_local automático
    - referencias + adulto → privado_local (ComfyUI + modelo local)
    """
    profile = (visual_profile or "auto").strip().lower()
    combined = f"{prompt} {narrative}".strip()

    if profile == "privado_local":
        return "privado_local", False, ""

    if detect_adult_local_intent(combined):
        reason = "refs_adult_local" if has_refs else "prompt_adult_local"
        return "privado_local", True, reason

    return profile, False, ""
