"""Ruta de subida de archivos (/api/upload)."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import File, HTTPException, UploadFile

UPLOAD_MAX_IMAGE_BYTES = int(os.environ.get("GENESIS_UPLOAD_MAX_IMAGE_MB", "25")) * 1024 * 1024
UPLOAD_MAX_VIDEO_BYTES = int(os.environ.get("GENESIS_UPLOAD_MAX_VIDEO_MB", "100")) * 1024 * 1024
UPLOAD_VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".webm"})

_ALLOWED_SUFFIXES = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".heif",
    ".mp4", ".mov", ".webm",
})


def register_upload_routes(api_router, *, upload_dir: Path) -> None:
    """Monta POST /upload en el router /api principal."""

    @api_router.post("/upload")
    async def upload(file: UploadFile = File(...)):
        suffix = Path(file.filename or "").suffix or ".bin"
        suffix_low = suffix.lower()
        if suffix_low not in _ALLOWED_SUFFIXES:
            raise HTTPException(400, "Tipo de archivo no soportado")
        max_bytes = (
            UPLOAD_MAX_VIDEO_BYTES if suffix_low in UPLOAD_VIDEO_SUFFIXES else UPLOAD_MAX_IMAGE_BYTES
        )
        max_mb = max_bytes // (1024 * 1024)
        raw = await file.read()
        if len(raw) > max_bytes:
            kind = "vídeo" if suffix_low in UPLOAD_VIDEO_SUFFIXES else "imagen"
            raise HTTPException(400, f"Archivo demasiado grande ({kind}: máx. {max_mb} MB)")
        fname = f"{uuid.uuid4().hex}{suffix_low}"
        dest = upload_dir / fname
        dest.write_bytes(raw)
        public_url = f"/static/uploads/{fname}"
        return {"url": public_url, "filename": fname, "path": str(dest)}
