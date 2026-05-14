"""Auto-captioning y utilidades de dataset para entrenamiento Kohya (sin GPU propia)."""
from __future__ import annotations

import os
import re
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}

# Carpeta estilo Kohya "123_nombreConcepto"
_REPEAT_PREFIX = re.compile(r"^(\d+)_(.+)$")


def folder_trigger(folder_name: str) -> str:
    """'100_estudio' → 'estudio'; 'ropa_roja' → 'ropa_roja'."""
    m = _REPEAT_PREFIX.match(folder_name.strip())
    return m.group(2) if m else folder_name.strip()


def organize_kohya_folders(training_root: Path, default_repeat: int = 50) -> list[str]:
    """Renombra solo subcarpetas de primer nivel sin prefijo numérico Kohya."""
    renames: list[str] = []
    if not training_root.is_dir():
        return renames
    for ch in sorted(training_root.iterdir(), key=lambda p: p.name.lower()):
        if not ch.is_dir():
            continue
        name = ch.name
        if _REPEAT_PREFIX.match(name):
            continue
        new_name = f"{int(default_repeat)}_{name}"
        dest = training_root / new_name
        if dest.exists():
            renames.append(f"omitido (destino existe): {name}")
            continue
        ch.rename(dest)
        renames.append(f"{name} → {new_name}")
    return renames


def run_tagging(root: Path, *, overwrite: bool = False, caption_prefix: str = "") -> dict[str, int | str]:
    """Crea .txt junto a cada imagen; primera carpeta del path relativo como etiqueta base.

    caption_prefix: texto a anteponer (p. ej. tipo de personaje + coma) antes del trigger.
    """
    written = 0
    skipped = 0
    root = root.resolve()
    if not root.is_dir():
        return {"error": "not_a_directory", "captions_written": 0, "captions_skipped": 0}

    prefix = (caption_prefix or "").strip()
    if prefix and not prefix.endswith(","):
        prefix = prefix.rstrip() + ", "

    for dirpath, _dirnames, filenames in os.walk(root):
        dp = Path(dirpath)
        try:
            rel = dp.relative_to(root)
        except ValueError:
            continue
        parts = rel.parts
        bucket = parts[0] if parts else "dataset"
        trigger = folder_trigger(bucket)
        base_tags = f"{prefix}{trigger}, highly detailed, sharp focus, 8k uhd"

        for fn in filenames:
            suf = Path(fn).suffix.lower()
            if suf not in IMAGE_EXT:
                continue
            img_path = dp / fn
            txt_path = img_path.with_suffix(".txt")
            if txt_path.exists() and not overwrite:
                skipped += 1
                continue
            try:
                txt_path.write_text(base_tags, encoding="utf-8")
                written += 1
            except OSError:
                continue

    return {"captions_written": written, "captions_skipped": skipped}
