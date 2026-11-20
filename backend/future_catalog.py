"""LoRAs SDXL de ciudad futurista y mechas. No entran en Nude, historia ni universo."""
from __future__ import annotations

import logging
from pathlib import Path

from illustration_catalog import _download_one, _link_into, comfy_models_dir, pack_job
from nude_catalog import LIBRARY_ROOT

logger = logging.getLogger(__name__)

FUTURE_DIR = LIBRARY_ROOT / "estilos" / "futuro"
COMFY_FOLDER = "genesis_futuro"

PERIODS = (
    {
        "id": "ciudad",
        "label": "Ciudad futurista",
        "hint": "Neón, lluvia y arquitectura cyberpunk. SDXL sobre Juggernaut.",
    },
    {
        "id": "mecha",
        "label": "Mechas",
        "hint": "Robots y armaduras futuristas. SDXL sobre Juggernaut.",
    },
)

PACK = (
    {
        "filename": "Future_Cyberpunk_Mundo_SDXL.safetensors",
        "label": "Mundo cyberpunk",
        "period": "ciudad",
        "strength": 0.75,
        "prompt": "CyberpunkWorld, futuristic city, neon lights, rain, chrome",
        "repo": "mnemic/CyberpunkWorldXL-SDXL-LoRA",
        "remote": "CyberpunkWorldXL.safetensors",
    },
    {
        "filename": "Future_Ciudad_Neon_SDXL.safetensors",
        "label": "Ciudad neón",
        "period": "ciudad",
        "strength": 0.8,
        "prompt": "in cbrpnk style, neon skyline, futuristic rooftop, night city",
        "repo": "BRUHCUH/sdxl-cyberpunk-lora",
        "remote": "pytorch_lora_weights.safetensors",
    },
    {
        "filename": "Future_Mecha_SDXL.safetensors",
        "label": "Mini mecha",
        "period": "mecha",
        "strength": 0.8,
        "prompt": "mecha, futuristic robot, industrial armor, cinematic",
        "repo": "Yangdf/mini-mecha-sdxl-lora",
        "remote": "mini-mecha-sdxl-lora.safetensors",
    },
)


def download_future_pack() -> list[dict]:
    """Descarga los LoRAs futuristas SDXL y los enlaza en ComfyUI."""
    report = []
    for row in PACK:
        dest = FUTURE_DIR / row["filename"]
        try:
            state = _download_one(row["repo"], row["remote"], dest)
            linked = _link_into(dest, COMFY_FOLDER)
        except Exception as exc:
            logger.exception("No se pudo bajar %s", row["filename"])
            report.append({"filename": row["filename"], "state": "error", "detail": str(exc)})
            continue
        report.append({"filename": row["filename"], "state": state, "linked": linked})
    return report


def build_future_catalog() -> dict:
    loras = []
    for row in PACK:
        path = FUTURE_DIR / row["filename"]
        comfy = comfy_models_dir() / "loras" / COMFY_FOLDER / row["filename"]
        if path.is_file() and not comfy.exists():
            _link_into(path, COMFY_FOLDER)
        from lora_inspector import example_url_for

        loras.append({
            "filename": row["filename"],
            "label": row["label"],
            "period": row["period"],
            "strength": row["strength"],
            "prompt": row["prompt"],
            "installed": path.is_file(),
            "in_comfy": comfy.exists() or path.is_file(),
            "example_url": example_url_for(path, comfy),
        })
    return {
        "periods": list(PERIODS),
        "loras": loras,
        "family": "sdxl",
        "checkpoint": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors",
        "download": pack_job("future"),
    }
