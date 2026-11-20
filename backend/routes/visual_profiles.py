"""Catálogo de perfiles visuales y preferencias de routing."""
from __future__ import annotations

import os

from schemas.visual_profiles import VISUAL_PROFILES


def register_visual_profile_routes(api_router) -> None:
    @api_router.get("/visual-profiles")
    async def list_visual_profiles():
        """Perfiles disponibles y modo de routing por defecto del backend."""
        env_auto = (os.environ.get("GENESIS_VISUAL_PROFILE_AUTO_ROUTING") or "0").strip().lower()
        default_auto_routing = env_auto in {"1", "true", "yes", "on"}
        return {
            "profiles": VISUAL_PROFILES,
            "default_allow_auto_privado_routing": default_auto_routing,
            "routing_note": (
                "Por defecto el perfil lo eliges tú en la UI. "
                "Activa «routing automático» solo si quieres que el texto promueva a Privado local."
            ),
        }
