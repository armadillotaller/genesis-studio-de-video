"""Instalación del Age Slider LoRA (SDXL) para Espejo de edad + Escultor.

Descarga si falta, copia a biblioteca Génesis y enlaza en ComfyUI/models/loras/.

Variables:
  GENESIS_AGE_MIRROR_LORA_BOOTSTRAP=1|0
  GENESIS_AGE_MIRROR_LORA_URL
  GENESIS_AGE_MIRROR_LORA_FILENAME
  GENESIS_COMFYUI_MODELS  (ej. D:/ComfyUI_Portable/ComfyUI/models)
"""
from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

import lora_download_manager

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parent
LORA_LIBRARY_DIR = BACKEND_ROOT / "data" / "loras" / "library" / "sliders"

DEFAULT_AGE_LORA_URL = (
    "https://huggingface.co/Muapi/age-slider-lora-ponyxl-sdxl/"
    "resolve/main/age-slider-lora-ponyxl-sdxl.safetensors"
)
CANONICAL_FILENAMES = (
    "age_slider.safetensors",
    "age_slider_sdxl.safetensors",
)


def _comfy_loras_dir() -> Path:
    models = (os.environ.get("GENESIS_COMFYUI_MODELS") or "").strip()
    if not models:
        models = r"D:\ComfyUI_Portable\ComfyUI\models"
    return Path(models.replace("/", "\\")) / "loras"


def age_mirror_bootstrap_enabled() -> bool:
    return os.environ.get("GENESIS_AGE_MIRROR_LORA_BOOTSTRAP", "1").strip().lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def _dest_filename() -> str:
    custom = (os.environ.get("GENESIS_AGE_MIRROR_LORA_FILENAME") or "").strip()
    if custom:
        return custom if custom.lower().endswith(".safetensors") else f"{custom}.safetensors"
    return "age_slider_sdxl.safetensors"


def _find_existing_age_lora(*roots: Path) -> Path | None:
    for root in roots:
        if not root.is_dir():
            continue
        try:
            for p in root.rglob("*.safetensors"):
                low = p.name.lower()
                if "age" in low and "slider" in low:
                    return p
        except OSError as e:
            logger.debug("scan %s: %s", root, e)
    return None


def _link_or_copy(src: Path, dst: Path) -> bool:
    if dst.is_file():
        try:
            if dst.stat().st_size == src.stat().st_size:
                return True
        except OSError:
            pass
    try:
        if dst.is_file():
            dst.unlink()
    except OSError:
        pass
    try:
        os.link(src, dst)
        return True
    except OSError:
        pass
    try:
        shutil.copy2(src, dst)
        return True
    except OSError as e:
        logger.warning("No se pudo copiar %s → %s: %s", src, dst, e)
        return False


def ensure_age_mirror_lora_installed(force: bool = False) -> dict:
    """Descarga / enlaza Age Slider en biblioteca + ComfyUI. Informe serializable."""
    out: dict = {
        "ok": False,
        "skipped": False,
        "error": None,
        "comfy_path": None,
        "library_path": None,
        "aliases": [],
        "install_report": None,
    }
    if not age_mirror_bootstrap_enabled():
        out["skipped"] = True
        out["ok"] = True
        out["error"] = "bootstrap_disabled"
        return out

    comfy_loras = _comfy_loras_dir()
    LORA_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    comfy_loras.mkdir(parents=True, exist_ok=True)

    existing = _find_existing_age_lora(comfy_loras, LORA_LIBRARY_DIR, BACKEND_ROOT / "data" / "loras")
    dest_name = _dest_filename()
    primary_comfy = comfy_loras / dest_name
    primary_lib = LORA_LIBRARY_DIR / "age_slider.safetensors"

    if existing and not force:
        if not primary_comfy.is_file():
            _link_or_copy(existing, primary_comfy)
        if not primary_lib.is_file():
            _link_or_copy(existing, primary_lib)
        out["ok"] = True
        out["skipped"] = True
        out["error"] = "already_present"
        out["comfy_path"] = str(primary_comfy if primary_comfy.is_file() else existing)
        out["library_path"] = str(primary_lib if primary_lib.is_file() else existing)
    elif not existing or force:
        url = (os.environ.get("GENESIS_AGE_MIRROR_LORA_URL") or DEFAULT_AGE_LORA_URL).strip()
        force_dl = force or os.environ.get("GENESIS_AGE_MIRROR_LORA_FORCE", "").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        rep = lora_download_manager.install_lora_from_url(
            url=url,
            dest_dir=LORA_LIBRARY_DIR,
            filename=dest_name,
            force=force_dl,
            sidecar_extra={
                "display_name": "Age Slider SDXL",
                "category": "sliders",
                "base": "sdxl",
                "source": "age_mirror_bootstrap",
                "enabled_for_local_flux": False,
                "trigger_words": "",
            },
        )
        out["install_report"] = rep.as_dict()
        if not rep.ok:
            out["error"] = rep.error or "download_failed"
            return out
        existing = Path(rep.path) if rep.path else primary_lib
        if existing and not primary_comfy.is_file():
            _link_or_copy(existing, primary_comfy)
        out["library_path"] = str(existing)
        out["comfy_path"] = str(primary_comfy)
        out["ok"] = True
    else:
        out["ok"] = True
        out["comfy_path"] = str(primary_comfy)
        out["library_path"] = str(primary_lib)

    # Alias estándar age_slider.safetensors (Escultor + workflow)
    if existing and existing.is_file():
        src = primary_comfy if primary_comfy.is_file() else existing
        for alias_name in CANONICAL_FILENAMES:
            alias = comfy_loras / alias_name
            if alias.resolve() == src.resolve():
                continue
            if _link_or_copy(src, alias):
                out["aliases"].append(str(alias))

    out["ok"] = bool(out.get("comfy_path") or out.get("library_path"))
    return out
