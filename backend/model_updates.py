"""Avisos de modelos que el programa puede enseñar sin salir a internet.

Wan 3.0 y los siguientes no tienen pesos públicos: el aviso lo dice para que
nadie intente instalarlos en la gráfica local.
"""
from __future__ import annotations

from datetime import datetime, timezone

# Se añade una entrada cuando sale un modelo que cambia el vídeo o la foto.
# installable=False significa que no hay archivo para ComfyUI en esta PC.
MODEL_NOTICES = (
    {
        "id": "wan30-2026-08",
        "date": "2026-08-25",
        "title": "Wan 3.0 no se instala en esta PC",
        "body": (
            "Hace clips de hasta 30 segundos de una vez, con audio. "
            "Solo funciona en la nube de ComfyUI, de pago. "
            "No hay pesos para descargar, así que la gráfica de 8 GB no puede ejecutarlo. "
            "Génesis sigue generando en local con Wan 2.2."
        ),
        "level": "info",
        "installable": False,
    },
)


def list_model_updates() -> dict:
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "items": [dict(item) for item in MODEL_NOTICES],
    }
