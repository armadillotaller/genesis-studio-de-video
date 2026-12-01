"""LoRAs de ilustración histórica (SDXL) y la piel realista de Z-Image.

Cada archivo entra en un solo periodo. No se mezclan con el menú Nude.
"""
from __future__ import annotations

import logging
import os
import re
import shutil
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parent
LIBRARY_ROOT = BACKEND_ROOT / "data" / "loras" / "library"
ILLUS_DIR = LIBRARY_ROOT / "estilos" / "ilustracion"
NUDE_DIR = LIBRARY_ROOT / "nude"

PERIODS = (
    {
        "id": "medieval",
        "label": "Medieval",
        "hint": "Manuscrito, marginalia y figura de la Edad Media. Va con Juggernaut, no con Z-Image.",
    },
    {
        "id": "libro",
        "label": "Libro antiguo",
        "hint": "Lámina de libro ilustrado. Historias y objetos de época.",
    },
    {
        "id": "grabado",
        "label": "Grabado",
        "hint": "Estampa histórica, buril y trama. No es una foto.",
    },
    {
        "id": "dibujo",
        "label": "Dibujo",
        "hint": "Carboncillo y apunte. Dibujo, no pintura al óleo.",
    },
    {
        "id": "japon",
        "label": "Japón histórico",
        "hint": "Ukiyo-e, periodo Edo. Fuerza cerca de 0,7 para no romper el dibujo.",
    },
)

# Archivos con nombre estable. La descarga los copia aquí desde Hugging Face.
PACK = (
    {
        "filename": "Illus_Medieval_Marginalia_SDXL.safetensors",
        "label": "Marginalia de manuscrito",
        "period": "medieval",
        "strength": 0.9,
        "style_preset": "paint_tempera_medieval",
        "prompt": "medieval illuminated manuscript marginalia, parchment, iron-gall ink, gold leaf, flat medieval drawing",
        "repo": "Nanite-Labs/nanites-marginalia-sdxl-1.0",
        "remote": "adapter_model.safetensors",
    },
    {
        "filename": "Illus_Medieval_Drolleries_SDXL.safetensors",
        "label": "Drôleries de manuscrito",
        "period": "medieval",
        "strength": 0.9,
        "style_preset": "paint_tempera_medieval",
        "prompt": "medieval manuscript drolleries, grotesques in the margins, colored ink on parchment",
        "repo": "Deborneeee/drolleries_style_LoRA",
        "remote": "pytorch_lora_weights.safetensors",
    },
    {
        "filename": "Illus_Medieval_Caballero_SDXL.safetensors",
        "label": "Caballero medieval",
        "period": "medieval",
        "strength": 0.8,
        "style_preset": "paint_tempera_medieval",
        "prompt": "medieval knight in plate armor, gothic, historical illustration",
        "repo": "thliang01/medieval-knight-sdxl-lora-r8-v0-1",
        "remote": "medieval-knight-sdxl-lora-r8-v0-1.safetensors",
    },
    {
        "filename": "Illus_Libro_Antiguo_SDXL.safetensors",
        "label": "Libro antiguo",
        "period": "libro",
        "strength": 0.85,
        "style_preset": "",
        "prompt": "old book illustration, antique storybook plate, historical engraving",
        "repo": "AdamLucek/sdxl-base-1.0-oldbookillustrations-lora",
        "remote": "pytorch_lora_weights.safetensors",
    },
    {
        "filename": "Illus_Grabado_SDXL.safetensors",
        "label": "Grabado a buril",
        "period": "grabado",
        "strength": 0.75,
        "style_preset": "engraving",
        "prompt": "copperplate engraving, fine crosshatching, historical print",
        "repo": "MaxNoichl/engraving-sdxl-lora-001",
        "remote": "engraving-sdxl-lora-001.safetensors",
    },
    {
        "filename": "Illus_Carboncillo_SDXL.safetensors",
        "label": "Carboncillo",
        "period": "dibujo",
        "strength": 0.8,
        "style_preset": "charcoal",
        "prompt": "charcoal drawing on dark paper, historical sketch",
        "repo": "mnemic/CharcoalDarkStyleXL-SDXL-LoRA",
        "remote": "CharcoalDarkStyleXL.safetensors",
    },
    {
        "filename": "Illus_UkiyoE_SDXL.safetensors",
        "label": "Ukiyo-e",
        "period": "japon",
        "strength": 0.7,
        "style_preset": "",
        "prompt": "ukiyo-e woodblock print, Edo period, flat color, black keyblock line",
        "repo": "ronniealfaro/uyiko-e_Lora",
        "remote": "Ukiyo-e_LoRa.safetensors",
    },
)

SKIN_PACK = {
    "filename": "ZImage_Skin_Texture_Photoreal_v45.safetensors",
    "repo": "JosephMinchala/JosephMinchala-skin-texture-zturbo-v45",
    "remote": "skin texture Photorealistic style v4.5.safetensors",
}


def comfy_models_dir() -> Path:
    from nude_catalog import comfy_models_dir as _dir

    return _dir()


def _enable_hub():
    os.environ.pop("HF_HUB_OFFLINE", None)
    os.environ["HF_HUB_OFFLINE"] = "0"
    os.environ.pop("TRANSFORMERS_OFFLINE", None)
    import huggingface_hub.constants as hf_const

    hf_const.HF_HUB_OFFLINE = False


def _download_one(repo: str, remote: str, dest: Path) -> str:
    if dest.is_file() and dest.stat().st_size > 1_000_000:
        return "ya estaba"
    dest.parent.mkdir(parents=True, exist_ok=True)
    _enable_hub()
    from huggingface_hub import hf_hub_download

    cached = hf_hub_download(repo_id=repo, filename=remote)
    if Path(cached).resolve() != dest.resolve():
        shutil.copy2(cached, dest)
    logger.info("LoRA de ilustración descargada: %s", dest.name)
    return "descargada"


def _link_into(src: Path, folder_name: str) -> bool:
    if not src.is_file():
        return False
    dest_dir = comfy_models_dir() / "loras" / folder_name
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if dest.exists():
        return True
    try:
        os.link(src, dest)
    except OSError:
        shutil.copy2(src, dest)
    return True


_PACK_JOBS: dict[str, dict] = {}
_PACK_LOCKS: dict[str, threading.Lock] = {}


def pack_job(key: str) -> dict:
    job = _PACK_JOBS.get(key) or {"state": "idle", "detail": ""}
    return {"state": job.get("state", "idle"), "detail": job.get("detail", "")}


def start_pack_job(key: str, download) -> dict:
    """Descarga un pack en segundo plano. Una sola descarga por clave."""
    lock = _PACK_LOCKS.setdefault(key, threading.Lock())
    if not lock.acquire(blocking=False):
        return pack_job(key) | {"state": "downloading"}
    _PACK_JOBS[key] = {"state": "downloading", "detail": "Descargando modelos…"}

    def run():
        try:
            report = download()
            errors = [row for row in report if row.get("state") == "error"]
            if errors:
                _PACK_JOBS[key] = {"state": "error", "detail": errors[0].get("detail") or "No se pudo descargar"}
            else:
                _PACK_JOBS[key] = {"state": "ready", "detail": "Modelos listos"}
        except Exception as exc:
            logger.exception("Pack %s", key)
            _PACK_JOBS[key] = {"state": "error", "detail": str(exc)}
        finally:
            lock.release()

    threading.Thread(target=run, name=f"pack-{key}", daemon=True).start()
    return pack_job(key)


def download_illustration_pack() -> list[dict]:
    """Descarga el pack histórico SDXL y la piel de Z-Image, y los enlaza en ComfyUI."""
    report = []
    for row in PACK:
        dest = ILLUS_DIR / row["filename"]
        try:
            state = _download_one(row["repo"], row["remote"], dest)
            linked = _link_into(dest, "genesis_ilustracion")
        except Exception as exc:
            logger.exception("No se pudo bajar %s", row["filename"])
            report.append({"filename": row["filename"], "state": "error", "detail": str(exc)})
            continue
        report.append({"filename": row["filename"], "state": state, "linked": linked})
    skin_dest = NUDE_DIR / SKIN_PACK["filename"]
    try:
        state = _download_one(SKIN_PACK["repo"], SKIN_PACK["remote"], skin_dest)
        linked = _link_into(skin_dest, "genesis_nude")
        report.append({"filename": SKIN_PACK["filename"], "state": state, "linked": linked})
    except Exception as exc:
        logger.exception("No se pudo bajar la piel Z-Image")
        report.append({"filename": SKIN_PACK["filename"], "state": "error", "detail": str(exc)})
    return report


def build_illustration_catalog() -> dict:
    loras = []
    for row in PACK:
        path = ILLUS_DIR / row["filename"]
        comfy = comfy_models_dir() / "loras" / "genesis_ilustracion" / row["filename"]
        if path.is_file() and not comfy.exists():
            _link_into(path, "genesis_ilustracion")
        from lora_inspector import example_url_for

        loras.append({
            "filename": row["filename"],
            "label": row["label"],
            "period": row["period"],
            "strength": row["strength"],
            "style_preset": row["style_preset"],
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
        "download": pack_job("illustration"),
    }


# Técnicas que ya tienen un modelo propio. El resto no se finge con Z-Image.
_TECNICAS_INSTALADAS = (
    (("carboncillo", "charcoal"), "Illus_Carboncillo_SDXL.safetensors", 0.8, "Carboncillo"),
    (("grabado", "engraving", "aguafuerte", "buril"), "Illus_Grabado_SDXL.safetensors", 0.75, "Grabado"),
    (("ukiyo", "ukiyo-e"), "Illus_UkiyoE_SDXL.safetensors", 0.7, "Ukiyo-e"),
    (("libro antiguo", "old book"), "Illus_Libro_Antiguo_SDXL.safetensors", 0.85, "Libro antiguo"),
)
_CHECKPOINT_DIBUJO = "dreamshaperXL_lightningDPMSDE.safetensors"


_TECNICAS_DE_FOTO = (
    (("carboncillo", "charcoal"), "Change the photograph into a charcoal drawing on textured paper, with visible strokes."),
    (("grafito", "graphite", "lápiz", "lapiz", "pencil"), "Change the photograph into a graphite pencil drawing on cream paper."),
    (("acuarela", "watercolor"), "Change the photograph into a watercolor on cold-press paper, with transparent washes."),
    (("óleo", "oleo", "oil paint"), "Change the photograph into an oil painting on canvas, with visible brushstrokes."),
    (("acrílico", "acrilico", "acrylic"), "Change the photograph into an acrylic painting on canvas."),
    (("grabado", "engraving", "aguafuerte", "buril"), "Change the photograph into a copperplate engraving with fine crosshatching."),
    (("tinta", "ink drawing"), "Change the photograph into an ink drawing on paper."),
)


def _tiene(blob: str, clave: str) -> bool:
    return re.search(rf"(?<![\wáéíóúü]){re.escape(clave)}(?![\wáéíóúü])", blob) is not None


def _blob_artistico(lectura: dict | None, frase: str) -> str:
    dato = lectura or {}
    return " ".join(
        str(x or "")
        for x in (frase, dato.get("tecnica"), dato.get("medio"), dato.get("estetica"))
    ).lower()


def destino_artistico(lectura: dict | None, frase: str = "", *, hay_foto: bool = False) -> dict | None:
    """Con foto, Kontext transforma. Sin foto, la LoRA instalada. Si no hay modelo, no se finge."""
    blob = _blob_artistico(lectura, frase)
    if not blob.strip():
        return None
    for claves, arranque in _TECNICAS_DE_FOTO:
        if not any(_tiene(blob, clave) for clave in claves):
            continue
        etiqueta = claves[0]
        if hay_foto:
            return {
                "motor": "kontext",
                "etiqueta": etiqueta,
                "arranque": arranque,
                "workflow": "kontext_person.json",
            }
        instalada = ajuste_artistico(lectura, frase)
        if instalada and instalada.get("archivo"):
            return {"motor": "sdxl", "arranque": arranque, **instalada, "workflow": "flux_image_lora.json"}
        return {"motor": "", "falta": etiqueta, "arranque": arranque}
    return None


def ajuste_artistico(lectura: dict | None, frase: str = "") -> dict | None:
    """Si la frase pide una técnica que ya está instalada, devuelve su LoRA."""
    dato = lectura or {}
    blob = " ".join(
        str(x or "")
        for x in (frase, dato.get("tecnica"), dato.get("medio"), dato.get("estetica"))
    ).lower()
    if not blob.strip():
        return None
    for claves, archivo, fuerza, etiqueta in _TECNICAS_INSTALADAS:
        if not any(_tiene(blob, clave) for clave in claves):
            continue
        comfy = comfy_models_dir() / "loras" / "genesis_ilustracion" / archivo
        if not comfy.is_file():
            return {"falta": etiqueta, "archivo": archivo}
        return {
            "archivo": archivo,
            "fuerza": fuerza,
            "etiqueta": etiqueta,
            "checkpoint": _CHECKPOINT_DIBUJO,
        }
    return None
