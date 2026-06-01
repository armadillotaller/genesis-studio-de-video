"""Motor de edición fotográfica básica — Pillow + numpy, sin modelos pesados.

Acciones disponibles:
  auto_color      — balance automático por canal (histogram stretch)
  smart_contrast  — contraste local tipo CLAHE sobre luminancia
  structure       — microcontraste (unsharp mask de radio ancho, suave)
  sharpen         — nitidez clásica (unsharp mask estándar)
  cinematic_grade — preset cinemático: curva S + split tone + grano + viñeta
  bw_dramatic     — B&N dramático: mixer de canales + curva de contraste

Todas las funciones siguen la misma firma:
    apply_<action>(src: Path, dest: Path, **params) -> dict
y devuelven un dict con metadatos del resultado.
"""
from __future__ import annotations

import random
import uuid
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

__all__ = ["apply_action", "SUPPORTED_ACTIONS"]

SUPPORTED_ACTIONS = frozenset(
    {"auto_color", "smart_contrast", "structure", "sharpen", "cinematic_grade", "bw_dramatic"}
)

MAX_PIXELS = 36_000_000


# ── helpers ─────────────────────────────────────────────────────────────────

def _to_rgb(im: Image.Image) -> Image.Image:
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        return bg
    return im.convert("RGB") if im.mode != "RGB" else im


def _guard_size(im: Image.Image) -> None:
    if im.width * im.height > MAX_PIXELS:
        raise ValueError("Imagen demasiado grande (más de 36 MP)")


def _save(im: Image.Image, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG", optimize=True)
    return {"width": im.width, "height": im.height, "format": "png", "path": str(dest)}


def _lut_apply(arr: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Aplica una LUT 1D de 256 entradas a todos los canales de arr (H×W×3 uint8)."""
    return lut[arr]


def _build_curve(pts: list[tuple[int, int]]) -> np.ndarray:
    """Interpola una curva de tonos a partir de puntos (x,y) en [0,255]."""
    xs = np.array([p[0] for p in pts], dtype=float)
    ys = np.array([p[1] for p in pts], dtype=float)
    lut = np.interp(np.arange(256), xs, ys).clip(0, 255).astype(np.uint8)
    return lut


def _vignette(arr: np.ndarray, strength: float = 0.35) -> np.ndarray:
    """Añade viñeta oscura en los bordes. strength ∈ [0,1]."""
    h, w = arr.shape[:2]
    y = np.linspace(-1, 1, h)
    x = np.linspace(-1, 1, w)
    xv, yv = np.meshgrid(x, y)
    dist = np.sqrt(xv ** 2 + yv ** 2) / np.sqrt(2)   # 0 = centro, 1 = esquina
    mask = 1.0 - strength * dist ** 1.6
    mask = np.clip(mask, 0, 1)[..., np.newaxis]        # (H, W, 1)
    out = (arr.astype(np.float32) * mask).clip(0, 255).astype(np.uint8)
    return out


def _add_grain(arr: np.ndarray, amount: int = 10) -> np.ndarray:
    rng = np.random.default_rng()
    noise = rng.integers(-amount, amount + 1, arr.shape, dtype=np.int16)
    return np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)


# ── acciones ────────────────────────────────────────────────────────────────

def _auto_color(im: Image.Image, clip: float = 0.5) -> Image.Image:
    """Auto balance de color: stretch por canal con recorte de percentiles."""
    arr = np.asarray(im, dtype=np.float32)
    out = np.empty_like(arr)
    for c in range(3):
        ch = arr[..., c]
        lo = np.percentile(ch, clip)
        hi = np.percentile(ch, 100.0 - clip)
        if hi > lo:
            out[..., c] = (ch - lo) / (hi - lo) * 255.0
        else:
            out[..., c] = ch
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _smart_contrast(im: Image.Image, strength: float = 1.0) -> Image.Image:
    """Contraste local simulado: stretch de luminancia con preservación de color."""
    # Convertir a Lab-like: trabajar sobre luminancia en YCbCr
    ycbcr = im.convert("YCbCr")
    y, cb, cr = ycbcr.split()
    y_arr = np.asarray(y, dtype=np.float32)

    # Percentile stretch sobre luminancia
    clip = 0.3 * strength
    lo = np.percentile(y_arr, clip)
    hi = np.percentile(y_arr, 100.0 - clip)
    if hi > lo:
        y_arr = (y_arr - lo) / (hi - lo) * 255.0
    y_arr = np.clip(y_arr, 0, 255).astype(np.uint8)

    y_new = Image.fromarray(y_arr, "L")
    merged = Image.merge("YCbCr", (y_new, cb, cr))
    return merged.convert("RGB")


def _structure(im: Image.Image, radius: float = 30.0, strength: float = 0.45) -> Image.Image:
    """Microcontraste: realce de detalles medianos con unsharp mask de radio amplio."""
    # Radio grande → capta estructura de mediano escala (≈ Luminar Structure)
    blurred = im.filter(ImageFilter.GaussianBlur(radius=radius))
    arr = np.asarray(im, dtype=np.float32)
    blur_arr = np.asarray(blurred, dtype=np.float32)
    detail = arr - blur_arr           # máscara de detalle
    out = arr + strength * detail
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _sharpen(im: Image.Image, radius: float = 1.2, percent: int = 130, threshold: int = 3) -> Image.Image:
    """Nitidez clásica unsharp mask."""
    return im.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))


def _cinematic_grade(
    im: Image.Image,
    contrast: float = 1.0,
    warm_shadows: float = 0.12,
    cool_highlights: float = 0.08,
    grain: int = 8,
    vignette: float = 0.30,
) -> Image.Image:
    """Preset editorial/cinemático: curva S + split tone cálido/frío + grano + viñeta."""
    # 1. Curva S suave
    s_curve = _build_curve([
        (0, 0), (32, 24), (96, 88), (128, 128), (160, 168), (224, 232), (255, 255)
    ])
    arr = np.asarray(im, dtype=np.uint8)
    arr = _lut_apply(arr, s_curve)

    # 2. Split tone: sombras cálidas (naranja/ámbar), altas luces frías (azul-cian)
    #    Operamos en float, separando sombras y luces por una máscara de luminancia
    flt = arr.astype(np.float32)
    lum = flt.mean(axis=2, keepdims=True) / 255.0   # 0..1

    # Sombras: añadir tono naranja (R+, G+un poco, B-)
    shadow_mask = (1.0 - lum) ** 2
    flt[..., 0] += warm_shadows * 255 * shadow_mask[..., 0]
    flt[..., 1] += warm_shadows * 0.45 * 255 * shadow_mask[..., 0]
    flt[..., 2] -= warm_shadows * 0.6 * 255 * shadow_mask[..., 0]

    # Altas luces: tono frío (R-, B+)
    hi_mask = lum ** 2
    flt[..., 0] -= cool_highlights * 255 * hi_mask[..., 0]
    flt[..., 2] += cool_highlights * 255 * hi_mask[..., 0]

    arr = np.clip(flt, 0, 255).astype(np.uint8)

    # 3. Grano de película
    if grain > 0:
        arr = _add_grain(arr, grain)

    # 4. Viñeta
    if vignette > 0:
        arr = _vignette(arr, vignette)

    return Image.fromarray(arr, "RGB")


def _bw_dramatic(
    im: Image.Image,
    r_weight: float = 0.30,
    g_weight: float = 0.50,
    b_weight: float = 0.20,
) -> Image.Image:
    """B&N dramático con mixer de canales personalizado + curva de contraste."""
    arr = np.asarray(im, dtype=np.float32)

    # Mixer de canales: ponderación personalizada (suma ≈ 1.0)
    total = r_weight + g_weight + b_weight
    gray = (
        arr[..., 0] * (r_weight / total)
        + arr[..., 1] * (g_weight / total)
        + arr[..., 2] * (b_weight / total)
    )
    gray = np.clip(gray, 0, 255).astype(np.uint8)

    # Curva dramática: S más pronunciada
    drama_curve = _build_curve([
        (0, 0), (20, 5), (80, 60), (128, 128), (176, 196), (235, 250), (255, 255)
    ])
    gray = drama_curve[gray]

    # Montar de vuelta como RGB
    rgb = np.stack([gray, gray, gray], axis=2)
    return Image.fromarray(rgb, "RGB")


# ── dispatcher ───────────────────────────────────────────────────────────────

_ACTIONS: dict[str, Any] = {
    "auto_color":      _auto_color,
    "smart_contrast":  _smart_contrast,
    "structure":       _structure,
    "sharpen":         _sharpen,
    "cinematic_grade": _cinematic_grade,
    "bw_dramatic":     _bw_dramatic,
}


def apply_action(
    src: Path,
    dest: Path,
    action: str,
    params: dict | None = None,
) -> dict:
    """Aplica una acción de edición a src y guarda el resultado en dest.

    Args:
        src:    Ruta de la imagen de entrada (PNG/JPEG/WEBP).
        dest:   Ruta de salida (se creará si no existe).
        action: Una de SUPPORTED_ACTIONS.
        params: Parámetros opcionales específicos de la acción.

    Returns:
        Dict con width, height, format, path, action.
    """
    action = (action or "").strip().lower()
    if action not in SUPPORTED_ACTIONS:
        raise ValueError(f"Acción no soportada: '{action}'. Disponibles: {sorted(SUPPORTED_ACTIONS)}")

    params = params or {}

    im = Image.open(src)
    im = _to_rgb(im)
    _guard_size(im)

    fn = _ACTIONS[action]
    # Solo pasar los params que acepta la función
    import inspect
    sig = inspect.signature(fn)
    valid_keys = set(sig.parameters.keys()) - {"im"}
    filtered = {k: v for k, v in params.items() if k in valid_keys}
    im_out = fn(im, **filtered)

    meta = _save(im_out, dest)
    meta["action"] = action
    meta["params_applied"] = filtered
    return meta
