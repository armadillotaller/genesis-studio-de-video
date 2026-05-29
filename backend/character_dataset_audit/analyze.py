"""Análisis local de imágenes — Pillow + numpy únicamente. Sin cloud."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".heic", ".heif", ".tif", ".tiff"}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def average_hash(img: Image.Image, size: int = 8) -> str:
    gray = ImageOps.exif_transpose(img).convert("L").resize((size, size), Image.Resampling.LANCZOS)
    pixels = np.array(gray, dtype=np.float32)
    avg = pixels.mean()
    bits = (pixels > avg).astype(np.uint8).flatten()
    return "".join("1" if b else "0" for b in bits)


def hamming(a: str, b: str) -> int:
    if len(a) != len(b):
        return 999
    return sum(x != y for x, y in zip(a, b))


def laplacian_variance(gray: np.ndarray) -> float:
    if gray.size < 16:
        return 0.0
    gy, gx = np.gradient(gray.astype(np.float32))
    lap = gx * gx + gy * gy
    return float(lap.var())


def analyze_image_file(path: Path) -> dict[str, Any]:
    rel = str(path)
    out: dict[str, Any] = {
        "path": rel,
        "filename": path.name,
        "format": path.suffix.lower().lstrip("."),
        "bytes": 0,
        "width": 0,
        "height": 0,
        "orientation": "unknown",
        "corrupt": False,
        "error": "",
        "sha256": "",
        "phash": "",
        "laplacian_var": 0.0,
        "mean_luminance": 0.0,
        "overexposed_ratio": 0.0,
        "too_small": False,
        "quality": [],
        "framing": [],
        "content": [],
    }
    try:
        out["bytes"] = path.stat().st_size
    except OSError as e:
        out["corrupt"] = True
        out["error"] = str(e)
        out["quality"].append("reject_candidate")
        return out

    try:
        out["sha256"] = file_sha256(path)
    except OSError as e:
        out["corrupt"] = True
        out["error"] = str(e)
        out["quality"].append("reject_candidate")
        return out

    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size
            out["width"] = w
            out["height"] = h
            mn = min(w, h)
            out["too_small"] = mn < 512
            ratio = w / h if h else 1.0
            if ratio > 1.15:
                out["orientation"] = "landscape"
            elif ratio < 0.87:
                out["orientation"] = "portrait"
            else:
                out["orientation"] = "square"

            gray = np.array(im.convert("L"), dtype=np.float32)
            out["mean_luminance"] = round(float(gray.mean()), 2)
            out["overexposed_ratio"] = round(float((gray > 250).mean()), 4)
            out["laplacian_var"] = round(laplacian_variance(gray), 2)
            out["phash"] = average_hash(im)

            out["framing"] = _classify_framing(w, h, ratio)
            out["quality"] = _classify_quality(out)
            out["content"] = _classify_content(im, gray, out)
    except Exception as e:
        out["corrupt"] = True
        out["error"] = str(e)[:200]
        out["quality"] = ["reject_candidate"]

    return out


def _classify_framing(w: int, h: int, ratio: float) -> list[str]:
    tags: list[str] = []
    tall = h > w * 1.25
    wide = w > h * 1.25
    if tall and h >= 900:
        tags.extend(["full_body", "standing"])
    elif tall:
        tags.extend(["half_body", "standing"])
    elif wide:
        tags.append("half_body")
    elif 0.85 <= ratio <= 1.15 and min(w, h) >= 700:
        tags.append("face_closeup")
    else:
        tags.append("bust")

    if ratio < 0.95:
        tags.append("front")
    elif ratio > 1.05:
        tags.append("profile")
    else:
        tags.append("three_quarter")
    return list(dict.fromkeys(tags))


def _classify_quality(meta: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    lv = meta.get("laplacian_var") or 0
    lum = meta.get("mean_luminance") or 128
    ovr = meta.get("overexposed_ratio") or 0

    if meta.get("corrupt") or meta.get("too_small"):
        tags.append("reject_candidate")
        return tags

    if lv < 35:
        tags.append("blurred")
    elif lv < 80:
        tags.append("soft")
    else:
        tags.append("sharp")

    if lum < 45:
        tags.append("low_light")
    if ovr > 0.25 or lum > 220:
        tags.append("overexposed")
    if lv > 50 and 50 <= lum <= 200 and ovr < 0.2 and not meta.get("too_small"):
        tags.append("usable")

    if "blurred" in tags and lv < 20:
        tags.append("reject_candidate")
    return list(dict.fromkeys(tags))


def _classify_content(im: Image.Image, gray: np.ndarray, meta: dict[str, Any]) -> list[str]:
    tags: list[str] = ["clothed"]
    # Sin modelo de desnudo: no inferir nude_or_minimal_clothing automáticamente.
    tags.append("clothing_unknown")

    lum = meta.get("mean_luminance") or 128
    std = float(gray.std())
    if std > 55 and lum > 90:
        tags.append("outdoor")
    else:
        tags.append("indoor")

    if meta.get("orientation") == "square" and meta.get("laplacian_var", 0) > 100:
        tags.append("mirror")
    return list(dict.fromkeys(tags))
