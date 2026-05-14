"""Instalación del LoRA de anatomía FLUX en la biblioteca local del proyecto.

Destino: backend/data/loras/library/ (misma convención que GENESIS_LORA_SCAN_DIRS en env.example).

Delega la descarga en lora_download_manager (chunks, reintentos, SHA-256 opcional, dedupe).

Variables:
  GENESIS_FLUX_ANATOMY_LORA_BOOTSTRAP=1|0
  GENESIS_FLUX_ANATOMY_LORA_URL
  GENESIS_FLUX_ANATOMY_LORA_FILENAME
  GENESIS_FLUX_ANATOMY_LORA_SHA256
  GENESIS_FLUX_ANATOMY_LORA_FORCE
  GENESIS_FLUX_ANATOMY_LORA_CHUNK_BYTES
  GENESIS_FLUX_ANATOMY_LORA_DOWNLOAD_ATTEMPTS
  GENESIS_FLUX_ANATOMY_LORA_DOWNLOAD_RETRY_SEC
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

import lora_download_manager

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parent
LORA_LIBRARY_DIR = BACKEND_ROOT / "data" / "loras" / "library"

DEFAULT_ANATOMY_LORA_URL = (
    "https://huggingface.co/uriel353/flux-female-anatomy/resolve/main/flux-female-anatomy.safetensors"
)


def _dest_filename() -> str:
    custom = (os.environ.get("GENESIS_FLUX_ANATOMY_LORA_FILENAME") or "").strip()
    if custom:
        return custom if custom.lower().endswith(".safetensors") else f"{custom}.safetensors"
    url = (os.environ.get("GENESIS_FLUX_ANATOMY_LORA_URL") or DEFAULT_ANATOMY_LORA_URL).strip()
    from urllib.parse import unquote, urlparse

    tail = unquote(urlparse(url).path.rstrip("/").split("/")[-1])
    if tail.lower().endswith(".safetensors"):
        return tail
    return "anatomy_realistic_flux.safetensors"


def flux_anatomy_bootstrap_enabled() -> bool:
    return os.environ.get("GENESIS_FLUX_ANATOMY_LORA_BOOTSTRAP", "1").strip().lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def anatomy_lora_dest_path() -> Path:
    LORA_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    return LORA_LIBRARY_DIR / _dest_filename()


def ensure_flux_anatomy_lora_downloaded(force: bool = False) -> dict:
    """Instala el LoRA de anatomía; devuelve informe serializable (lora_download_manager)."""
    out: dict = {"ok": False, "skipped": False, "error": None, "install_report": None}
    if not flux_anatomy_bootstrap_enabled():
        out["skipped"] = True
        out["ok"] = True
        out["error"] = "bootstrap_disabled"
        return out

    url = (os.environ.get("GENESIS_FLUX_ANATOMY_LORA_URL") or DEFAULT_ANATOMY_LORA_URL).strip()
    force_dl = force or os.environ.get("GENESIS_FLUX_ANATOMY_LORA_FORCE", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    sha = (os.environ.get("GENESIS_FLUX_ANATOMY_LORA_SHA256") or "").strip() or None
    chunk = max(256 * 1024, int(os.environ.get("GENESIS_FLUX_ANATOMY_LORA_CHUNK_BYTES", str(4 * 1024 * 1024))))
    attempts = max(1, min(int(os.environ.get("GENESIS_FLUX_ANATOMY_LORA_DOWNLOAD_ATTEMPTS", "5")), 25))
    base_delay = max(0.5, float(os.environ.get("GENESIS_FLUX_ANATOMY_LORA_DOWNLOAD_RETRY_SEC", "2.0")))

    sidecar = {
        "display_name": os.environ.get("GENESIS_FLUX_ANATOMY_LORA_DISPLAY_NAME", "Anatomy Realistic Flux"),
        "category": "anatomy",
        "base": "flux",
        "source": "bootstrap_url",
        "enabled_for_local_flux": True,
        "trigger_words": "realistic anatomy, anatomically correct, natural proportions",
    }

    rep = lora_download_manager.install_lora_from_url(
        url=url,
        dest_dir=LORA_LIBRARY_DIR,
        filename=_dest_filename(),
        expected_sha256=sha,
        force=force_dl,
        chunk_size=chunk,
        max_download_attempts=attempts,
        base_delay_sec=base_delay,
        sidecar_extra=sidecar,
    )
    out["install_report"] = rep.as_dict()
    out["ok"] = bool(rep.ok)
    out["skipped"] = bool(rep.skipped)
    out["error"] = rep.error
    out["path"] = rep.path
    return out
