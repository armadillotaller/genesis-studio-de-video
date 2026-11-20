"""Descarga el checkpoint FLUX al disco (archivo, por si el Hub lo retira).

No activa el modo local de generación. Eso es GENESIS_FLUX_MODE=local cuando
la GPU aguante (Flux completo pide más de 8 GB VRAM o CPU-offload lento).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
for _k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
    os.environ.pop(_k, None)

DEFAULT_REPO = os.environ.get("GENESIS_FLUX_DEFAULT_MODEL", "shauray/FLUX-UNCENSORED-merged").strip()
DEFAULT_DEST = Path(os.environ.get("GENESIS_FLUX_LOCAL_DIR") or (ROOT / "data" / "flux-local"))


def ensure_flux_local_downloaded(repo_id: str | None = None, dest: Path | None = None) -> dict:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as e:
        return {"ok": False, "error": "Falta huggingface_hub (pip install huggingface_hub)", "detail": str(e)}

    repo = (repo_id or DEFAULT_REPO).strip()
    target = Path(dest or DEFAULT_DEST)
    target.mkdir(parents=True, exist_ok=True)
    token = (os.environ.get("HF_TOKEN") or "").strip() or None
    path = snapshot_download(
        repo_id=repo,
        local_dir=str(target),
        token=token,
        resume_download=True,
    )
    return {"ok": True, "path": str(path), "repo": repo}


if __name__ == "__main__":
    r = ensure_flux_local_downloaded()
    print(json.dumps(r, ensure_ascii=False, indent=2))
    raise SystemExit(0 if r.get("ok") else 1)
