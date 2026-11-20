"""LoRAs SDXL de extraterrestres y planetas. No entran en Nude ni en ilustración histórica."""
from __future__ import annotations

import logging
from pathlib import Path

from illustration_catalog import (
    _download_one,
    _enable_hub,
    _link_into,
    comfy_models_dir,
    pack_job,
)
from nude_catalog import LIBRARY_ROOT

logger = logging.getLogger(__name__)

SPACE_DIR = LIBRARY_ROOT / "estilos" / "espacio"
COMFY_FOLDER = "genesis_espacio"

PERIODS = (
    {
        "id": "alien",
        "label": "Extraterrestres",
        "hint": "Estilo de mundos y figuras alienígenas. La palabra alienzkin activa el LoRA.",
    },
    {
        "id": "planeta",
        "label": "Planetas",
        "hint": "Planetas, gigantes de gas y texturas de superficie. SDXL sobre Juggernaut.",
    },
)

PACK = (
    {
        "filename": "Space_Alien_Estilo_SDXL.safetensors",
        "label": "Estilo alienígena",
        "period": "alien",
        "strength": 0.75,
        "prompt": "alienzkin, extraterrestre, mundo alienígena, space art",
        "repo": "RalFinger/alien-style-lora-sdxl",
        "remote": "alienzkin-sdxl.safetensors",
    },
    {
        "filename": "Space_Planetas_SDXL.safetensors",
        "label": "Planetas",
        "period": "planeta",
        "strength": 0.85,
        "prompt": "planet in space, gas giant, planetary surface, cosmos",
        "repo": "biswaroop/sd-planets-model-lora-sdxl",
        "remote": "pytorch_lora_weights.safetensors",
    },
    {
        "filename": "Space_Textura_Planetas_SDXL.safetensors",
        "label": "Textura de planetas",
        "period": "planeta",
        "strength": 0.8,
        "prompt": "turquoise gas giant, swirling clouds, planetary texture, deep space",
        "repo": "sshh12/sdxl-lora-planet-textures",
        "remote": "pytorch_lora_weights.bin",
        "convert_bin": True,
    },
)


def _bin_to_safetensors(bin_path: Path, dest: Path) -> None:
    import torch
    from safetensors.torch import save_file

    try:
        obj = torch.load(bin_path, map_location="cpu", weights_only=True)
    except Exception:
        obj = torch.load(bin_path, map_location="cpu", weights_only=False)
    if not isinstance(obj, dict):
        raise RuntimeError("el archivo no es un diccionario de pesos")
    tensors = {k: v.contiguous() for k, v in obj.items() if hasattr(v, "shape")}
    if not tensors:
        raise RuntimeError("el archivo no trae tensores")
    dest.parent.mkdir(parents=True, exist_ok=True)
    save_file(tensors, str(dest))


def _download_bin_as_safetensors(repo: str, remote: str, dest: Path) -> str:
    if dest.is_file() and dest.stat().st_size > 1_000_000:
        return "ya estaba"
    dest.parent.mkdir(parents=True, exist_ok=True)
    _enable_hub()
    from huggingface_hub import hf_hub_download

    cached = hf_hub_download(repo_id=repo, filename=remote)
    _bin_to_safetensors(Path(cached), dest)
    logger.info("LoRA de universo convertida: %s", dest.name)
    return "descargada"


def download_space_pack() -> list[dict]:
    """Descarga los LoRAs de universo SDXL y los enlaza en ComfyUI."""
    report = []
    for row in PACK:
        dest = SPACE_DIR / row["filename"]
        try:
            if row.get("convert_bin"):
                state = _download_bin_as_safetensors(row["repo"], row["remote"], dest)
            else:
                state = _download_one(row["repo"], row["remote"], dest)
            linked = _link_into(dest, COMFY_FOLDER)
        except Exception as exc:
            logger.exception("No se pudo bajar %s", row["filename"])
            report.append({"filename": row["filename"], "state": "error", "detail": str(exc)})
            continue
        report.append({"filename": row["filename"], "state": state, "linked": linked})
    return report


def build_space_catalog() -> dict:
    loras = []
    for row in PACK:
        path = SPACE_DIR / row["filename"]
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
        "download": pack_job("space"),
    }
