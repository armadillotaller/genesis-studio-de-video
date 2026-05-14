"""Procesamiento de imagen solo local (Pillow). Sin APIs de terceros."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ALLOWED_EFFECTS = frozenset({"bw", "filmgrain", "sharpen", "vintage", "bloom", "vivid", "lowlight"})
MAX_SIDE_CAP = 8192
MAX_PIXELS = 36_000_000


def _to_rgb(im: Image.Image) -> Image.Image:
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        return bg
    if im.mode != "RGB":
        return im.convert("RGB")
    return im


def run_upscale(src: Path, dest: Path, max_side: int = 4096) -> dict:
    max_side = max(640, min(int(max_side), MAX_SIDE_CAP))
    im = Image.open(src)
    im = _to_rgb(im)
    w, h = im.size
    if w * h > MAX_PIXELS:
        raise ValueError("Imagen de entrada demasiado grande (píxeles)")
    longest = max(w, h)
    if longest < max_side:
        scale = max_side / longest
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    elif longest > max_side:
        scale = max_side / longest
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    if im.width * im.height > MAX_PIXELS:
        raise ValueError("Resultado demasiado grande; reduce max_side")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG", optimize=True)
    return {"width": im.width, "height": im.height, "format": "png"}


def run_effect(src: Path, dest: Path, effect: str) -> dict:
    e = (effect or "").strip().lower()
    if e not in ALLOWED_EFFECTS:
        raise ValueError(f"Efecto no soportado: {effect}")
    im = Image.open(src)
    im = _to_rgb(im)

    if e == "bw":
        im = ImageOps.grayscale(im).convert("RGB")
    elif e == "filmgrain":
        im = ImageEnhance.Sharpness(im).enhance(0.92)
        arr = np.asarray(im, dtype=np.int16)
        noise = np.random.randint(-18, 18, arr.shape, dtype=np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        im = Image.fromarray(arr, mode="RGB")
    elif e == "sharpen":
        im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=130, threshold=3))
    elif e == "vintage":
        im = ImageOps.colorize(ImageOps.grayscale(im), "#3d2b1f", "#f4e4c1")
        im = ImageEnhance.Color(im).enhance(0.85)
        im = ImageEnhance.Contrast(im).enhance(1.08)
    elif e == "bloom":
        blur = im.filter(ImageFilter.GaussianBlur(radius=4))
        im = Image.blend(im, blur, 0.22)
        im = ImageEnhance.Brightness(im).enhance(1.05)
    elif e == "vivid":
        im = ImageEnhance.Color(im).enhance(1.35)
        im = ImageEnhance.Contrast(im).enhance(1.12)
    elif e == "lowlight":
        im = ImageEnhance.Brightness(im).enhance(0.78)
        im = ImageEnhance.Contrast(im).enhance(1.15)

    if im.width * im.height > MAX_PIXELS:
        raise ValueError("Imagen demasiado grande")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG", optimize=True)
    return {"width": im.width, "height": im.height, "format": "png", "effect": e}
