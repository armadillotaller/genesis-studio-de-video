"""Motor de edición fotográfica básica — Pillow + numpy, sin modelos pesados.

Foto-IA-1: auto_color, smart_contrast, structure, sharpen, cinematic_grade, bw_dramatic
Foto-IA-3: exposure, curves, hsl_basic, dehaze_basic, denoise_basic, vignette, grain, matte, glow, skin_refine_basic
Foto-IA-4: preset (cadenas no destructivas)
"""
from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

__all__ = [
    "apply_action",
    "apply_plan",
    "SUPPORTED_ACTIONS",
    "PRESET_IDS",
    "ACTION_DESCRIPTIONS",
    "ACTION_PARAMS_REFERENCE",
]

SUPPORTED_ACTIONS = frozenset({
    "auto_color",
    "smart_contrast",
    "structure",
    "sharpen",
    "cinematic_grade",
    "bw_dramatic",
    "exposure",
    "curves",
    "hsl_basic",
    "dehaze_basic",
    "denoise_basic",
    "vignette",
    "grain",
    "matte",
    "glow",
    "skin_refine_basic",
    "preset",
})

PRESET_IDS = frozenset({
    "cinematic_editorial",
    "portrait_clean",
    "flat_photo_rescue",
    "vintage_archive",
    "product_crisp",
})

MAX_PIXELS = 36_000_000

ACTION_DESCRIPTIONS: dict[str, str] = {
    "auto_color": "Balance automático de color y exposición por canal",
    "smart_contrast": "Contraste local sin quemar altas luces (stretch de luminancia)",
    "structure": "Microcontraste tipo Luminar Structure (detalles de mediana escala)",
    "sharpen": "Nitidez clásica (unsharp mask)",
    "cinematic_grade": "Preset editorial: curva S + split tone + grano + viñeta",
    "bw_dramatic": "Blanco y negro dramático con mixer de canales y curva",
    "exposure": "Exposición global y ajuste de luces/sombras/blancos/negros",
    "curves": "Curva S: contraste suave, medio o fuerte",
    "hsl_basic": "Saturación, vibrance y balance de blancos (temp/tint)",
    "dehaze_basic": "Dehaze por canal oscuro (DCP, sin red neuronal)",
    "denoise_basic": "Reducción de ruido suave (Pillow; OpenCV opcional si está instalado)",
    "vignette": "Viñeta oscura en bordes",
    "grain": "Grano fílmico",
    "matte": "Look matte (levantar negros)",
    "glow": "Glow suave tipo Orton",
    "skin_refine_basic": "Suavizado de piel preservando textura (sin GFPGAN/CodeFormer)",
    "preset": "Preset encadenado (varias acciones en un solo archivo de salida)",
}

PRESET_DESCRIPTIONS: dict[str, str] = {
    "cinematic_editorial": "Contraste + grade + matte + grano + viñeta suaves",
    "portrait_clean": "Auto color + piel suave + nitidez ligera + vibrance",
    "flat_photo_rescue": "Sombras + contraste + curvas + estructura",
    "vintage_archive": "Matte + grano + viñeta + curvas soft + saturación baja",
    "product_crisp": "Auto color + nitidez + contraste + vibrance",
}

ACTION_PARAMS_REFERENCE: dict[str, dict[str, str]] = {
    "auto_color": {"clip": "float 0–2 (default 0.5)"},
    "smart_contrast": {"strength": "float 0.5–2.0 (default 1.0)"},
    "structure": {"radius": "float px (default 30)", "strength": "float 0–1 (default 0.45)"},
    "sharpen": {"radius": "float (default 1.2)", "percent": "int (default 130)", "threshold": "int (default 3)"},
    "cinematic_grade": {
        "contrast": "float", "warm_shadows": "float 0–0.3", "cool_highlights": "float 0–0.2",
        "grain": "int 0–20", "vignette": "float 0–0.6",
    },
    "bw_dramatic": {"r_weight": "float", "g_weight": "float", "b_weight": "float"},
    "exposure": {
        "exposure": "float EV aprox -1..1 (default 0)",
        "highlights": "float -1..1 (default 0)", "shadows": "float -1..1 (default 0)",
        "whites": "float -1..1 (default 0)", "blacks": "float -1..1 (default 0)",
    },
    "curves": {"preset": "soft | medium | strong (default medium)"},
    "hsl_basic": {
        "saturation": "float 0–2 (default 1)", "vibrance": "float 0–1 (default 0.2)",
        "temperature": "float -1..1 cálido/frío (default 0)", "tint": "float -1..1 (default 0)",
    },
    "dehaze_basic": {"strength": "float 0–1 (default 0.65)", "omega": "float 0.8–0.99 (default 0.95)"},
    "denoise_basic": {"strength": "float 0–1 (default 0.45)"},
    "vignette": {"strength": "float 0–1 (default 0.35)", "feather": "float 1–2 (default 1.6)"},
    "grain": {"amount": "int 1–30 (default 12)"},
    "matte": {"lift": "float 0–0.2 negros (default 0.08)"},
    "glow": {"radius": "float px (default 18)", "opacity": "float 0–1 (default 0.35)"},
    "skin_refine_basic": {"strength": "float 0–1 (default 0.35)"},
    "preset": {"preset": "cinematic_editorial | portrait_clean | flat_photo_rescue | vintage_archive | product_crisp"},
}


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
    return lut[arr]


def _build_curve(pts: list[tuple[int, int]]) -> np.ndarray:
    xs = np.array([p[0] for p in pts], dtype=float)
    ys = np.array([p[1] for p in pts], dtype=float)
    return np.interp(np.arange(256), xs, ys).clip(0, 255).astype(np.uint8)


def _vignette(arr: np.ndarray, strength: float = 0.35, feather: float = 1.6) -> np.ndarray:
    h, w = arr.shape[:2]
    y = np.linspace(-1, 1, h)
    x = np.linspace(-1, 1, w)
    xv, yv = np.meshgrid(x, y)
    dist = np.sqrt(xv ** 2 + yv ** 2) / np.sqrt(2)
    mask = 1.0 - strength * dist ** feather
    mask = np.clip(mask, 0, 1)[..., np.newaxis]
    return (arr.astype(np.float32) * mask).clip(0, 255).astype(np.uint8)


def _add_grain(arr: np.ndarray, amount: int = 10) -> np.ndarray:
    rng = np.random.default_rng()
    noise = rng.integers(-amount, amount + 1, arr.shape, dtype=np.int16)
    return np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def _blur_rgb(arr: np.ndarray, radius: float) -> np.ndarray:
    im = Image.fromarray(arr.astype(np.uint8), "RGB")
    blurred = im.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(blurred, dtype=np.float32)


def _luminance(arr: np.ndarray) -> np.ndarray:
    return (
        0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    ) / 255.0


def _optional_cv2_denoise(arr: np.ndarray, strength: float) -> np.ndarray | None:
    try:
        import cv2  # noqa: WPS433 — opcional si face-crops u otro módulo lo instaló
    except ImportError:
        return None
    h = max(3, int(10 * strength))
    h = h if h % 2 == 1 else h + 1
    bgr = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2BGR)
    den = cv2.fastNlMeansDenoisingColored(bgr, None, h, h, 7, 21)
    return cv2.cvtColor(den, cv2.COLOR_BGR2RGB)


def _face_soft_mask(im: Image.Image) -> np.ndarray | None:
    """Máscara facial suave si MediaPipe está disponible; si no, None."""
    try:
        import mediapipe as mp  # noqa: WPS433
    except ImportError:
        return None
    w, h = im.size
    arr = np.zeros((h, w), dtype=np.float32)
    with mp.solutions.face_detection.FaceDetection(
        model_selection=1, min_detection_confidence=0.4
    ) as detector:
        results = detector.process(np.asarray(im))
        if not results.detections:
            return None
        for det in results.detections:
            bb = det.location_data.relative_bounding_box
            x0 = int(max(0, bb.xmin * w))
            y0 = int(max(0, bb.ymin * h))
            x1 = int(min(w, (bb.xmin + bb.width) * w * 1.15))
            y1 = int(min(h, (bb.ymin + bb.height) * h * 1.25))
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            rx, ry = max(1, (x1 - x0) // 2), max(1, (y1 - y0) // 2)
            yy, xx = np.ogrid[:h, :w]
            ellipse = ((xx - cx) / (rx * 1.1)) ** 2 + ((yy - cy) / (ry * 1.1)) ** 2
            arr = np.maximum(arr, np.clip(1.0 - ellipse, 0, 1).astype(np.float32))
    return arr if arr.max() > 0.01 else None


# ── Foto-IA-1 ───────────────────────────────────────────────────────────────

def _auto_color(im: Image.Image, clip: float = 0.5) -> Image.Image:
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
    ycbcr = im.convert("YCbCr")
    y, cb, cr = ycbcr.split()
    y_arr = np.asarray(y, dtype=np.float32)
    clip = 0.3 * strength
    lo = np.percentile(y_arr, clip)
    hi = np.percentile(y_arr, 100.0 - clip)
    if hi > lo:
        y_arr = (y_arr - lo) / (hi - lo) * 255.0
    y_arr = np.clip(y_arr, 0, 255).astype(np.uint8)
    y_new = Image.fromarray(y_arr, "L")
    return Image.merge("YCbCr", (y_new, cb, cr)).convert("RGB")


def _structure(im: Image.Image, radius: float = 30.0, strength: float = 0.45) -> Image.Image:
    blurred = im.filter(ImageFilter.GaussianBlur(radius=radius))
    arr = np.asarray(im, dtype=np.float32)
    blur_arr = np.asarray(blurred, dtype=np.float32)
    out = arr + strength * (arr - blur_arr)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _sharpen(im: Image.Image, radius: float = 1.2, percent: int = 130, threshold: int = 3) -> Image.Image:
    return im.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))


def _cinematic_grade(
    im: Image.Image,
    contrast: float = 1.0,
    warm_shadows: float = 0.12,
    cool_highlights: float = 0.08,
    grain: int = 8,
    vignette: float = 0.30,
) -> Image.Image:
    s_curve = _build_curve([
        (0, 0), (32, 24), (96, 88), (128, 128), (160, 168), (224, 232), (255, 255)
    ])
    arr = np.asarray(im, dtype=np.uint8)
    arr = _lut_apply(arr, s_curve)
    flt = arr.astype(np.float32)
    lum = flt.mean(axis=2, keepdims=True) / 255.0
    shadow_mask = (1.0 - lum) ** 2
    flt[..., 0] += warm_shadows * 255 * shadow_mask[..., 0]
    flt[..., 1] += warm_shadows * 0.45 * 255 * shadow_mask[..., 0]
    flt[..., 2] -= warm_shadows * 0.6 * 255 * shadow_mask[..., 0]
    hi_mask = lum ** 2
    flt[..., 0] -= cool_highlights * 255 * hi_mask[..., 0]
    flt[..., 2] += cool_highlights * 255 * hi_mask[..., 0]
    arr = np.clip(flt, 0, 255).astype(np.uint8)
    if grain > 0:
        arr = _add_grain(arr, grain)
    if vignette > 0:
        arr = _vignette(arr, vignette)
    return Image.fromarray(arr, "RGB")


def _bw_dramatic(
    im: Image.Image,
    r_weight: float = 0.30,
    g_weight: float = 0.50,
    b_weight: float = 0.20,
) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32)
    total = r_weight + g_weight + b_weight
    gray = (
        arr[..., 0] * (r_weight / total)
        + arr[..., 1] * (g_weight / total)
        + arr[..., 2] * (b_weight / total)
    )
    gray = np.clip(gray, 0, 255).astype(np.uint8)
    drama_curve = _build_curve([
        (0, 0), (20, 5), (80, 60), (128, 128), (176, 196), (235, 250), (255, 255)
    ])
    gray = drama_curve[gray]
    rgb = np.stack([gray, gray, gray], axis=2)
    return Image.fromarray(rgb, "RGB")


# ── Foto-IA-3 Develop ligero ────────────────────────────────────────────────

def _exposure(
    im: Image.Image,
    exposure: float = 0.0,
    highlights: float = 0.0,
    shadows: float = 0.0,
    whites: float = 0.0,
    blacks: float = 0.0,
) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32)
    arr *= 2.0 ** (exposure * 0.35)
    lum = _luminance(arr)
    hi_m = np.clip((lum - 0.55) / 0.45, 0, 1)[..., np.newaxis]
    sh_m = np.clip((0.45 - lum) / 0.45, 0, 1)[..., np.newaxis]
    wh_m = np.clip((lum - 0.82) / 0.18, 0, 1)[..., np.newaxis]
    bl_m = np.clip((0.18 - lum) / 0.18, 0, 1)[..., np.newaxis]
    arr = arr * (1.0 + highlights * 0.35 * hi_m)
    arr = arr * (1.0 + shadows * 0.40 * sh_m)
    arr = arr * (1.0 + whites * 0.25 * wh_m)
    arr = arr * (1.0 + blacks * 0.30 * bl_m)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


_CURVE_PRESETS: dict[str, list[tuple[int, int]]] = {
    "soft": [(0, 0), (48, 42), (128, 132), (208, 214), (255, 255)],
    "medium": [(0, 0), (32, 24), (96, 88), (128, 128), (160, 168), (224, 232), (255, 255)],
    "strong": [(0, 0), (24, 8), (80, 55), (128, 128), (176, 200), (230, 248), (255, 255)],
}


def _curves(im: Image.Image, preset: str = "medium") -> Image.Image:
    key = (preset or "medium").strip().lower()
    if key not in _CURVE_PRESETS:
        key = "medium"
    lut = _build_curve(_CURVE_PRESETS[key])
    arr = np.asarray(im, dtype=np.uint8)
    return Image.fromarray(_lut_apply(arr, lut), "RGB")


def _hsl_basic(
    im: Image.Image,
    saturation: float = 1.0,
    vibrance: float = 0.2,
    temperature: float = 0.0,
    tint: float = 0.0,
) -> Image.Image:
    out = im
    if abs(saturation - 1.0) > 0.01:
        out = ImageEnhance.Color(out).enhance(float(np.clip(saturation, 0, 2)))
    arr = np.asarray(out, dtype=np.float32)
    if vibrance > 0:
        hsv = np.asarray(out.convert("HSV"), dtype=np.float32)
        sat = hsv[..., 1] / 255.0
        boost = (1.0 - sat) * vibrance * 0.5
        hsv[..., 1] = np.clip(hsv[..., 1] * (1.0 + boost), 0, 255)
        arr = np.asarray(Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB"), dtype=np.float32)
    if abs(temperature) > 0.01 or abs(tint) > 0.01:
        arr[..., 0] = np.clip(arr[..., 0] + temperature * 28 - tint * 8, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] + tint * 12, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] - temperature * 28 - tint * 6, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def _dehaze_basic(im: Image.Image, strength: float = 0.65, omega: float = 0.95) -> Image.Image:
    """Dark channel prior simplificado (He et al.) — solo numpy/Pillow."""
    arr = np.asarray(im, dtype=np.float32) / 255.0
    min_rgb = arr.min(axis=2)
    k = 15
    dc = np.asarray(
        Image.fromarray((min_rgb * 255).astype(np.uint8), "L").filter(ImageFilter.MinFilter(k)),
        dtype=np.float32,
    ) / 255.0
    A = float(np.percentile(dc, 99.5))
    A = max(A, 0.05)
    t = 1.0 - omega * (dc / A)
    t = np.clip(t, 0.12, 1.0)
    recovered = (arr - A) / t[..., np.newaxis] + A
    recovered = np.clip(recovered, 0, 1)
    blend = float(np.clip(strength, 0, 1))
    out = arr * (1.0 - blend) + recovered * blend
    return Image.fromarray((out * 255).astype(np.uint8), "RGB")


def _denoise_basic(im: Image.Image, strength: float = 0.45) -> Image.Image:
    arr = np.asarray(im, dtype=np.uint8)
    s = float(np.clip(strength, 0, 1))
    cv2_out = _optional_cv2_denoise(arr, s)
    if cv2_out is not None:
        if s < 1.0:
            arr = (arr.astype(np.float32) * (1 - s) + cv2_out.astype(np.float32) * s).astype(np.uint8)
        else:
            arr = cv2_out.astype(np.uint8)
    else:
        radius = 0.8 + s * 1.4
        low = _blur_rgb(arr.astype(np.float32), radius)
        arr_f = arr.astype(np.float32)
        out = arr_f * (1.0 - s * 0.65) + low * (s * 0.65)
        arr = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def _vignette_action(im: Image.Image, strength: float = 0.35, feather: float = 1.6) -> Image.Image:
    arr = np.asarray(im, dtype=np.uint8)
    arr = _vignette(arr, float(np.clip(strength, 0, 1)), float(np.clip(feather, 1.0, 2.5)))
    return Image.fromarray(arr, "RGB")


def _grain_action(im: Image.Image, amount: int = 12) -> Image.Image:
    arr = np.asarray(im, dtype=np.uint8)
    arr = _add_grain(arr, int(np.clip(amount, 1, 30)))
    return Image.fromarray(arr, "RGB")


def _matte(im: Image.Image, lift: float = 0.08) -> Image.Image:
    lift_px = int(np.clip(lift, 0, 0.2) * 255)
    lut = _build_curve([(0, lift_px), (32, lift_px + 8), (128, 128), (255, 255)])
    arr = np.asarray(im, dtype=np.uint8)
    return Image.fromarray(_lut_apply(arr, lut), "RGB")


def _glow(im: Image.Image, radius: float = 18.0, opacity: float = 0.35) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32)
    blurred = np.asarray(
        im.filter(ImageFilter.GaussianBlur(radius=radius)), dtype=np.float32
    )
    op = float(np.clip(opacity, 0, 1))
    screen = 255.0 - (1.0 - arr / 255.0) * (1.0 - blurred / 255.0) * 255.0
    out = arr * (1.0 - op) + screen * op
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _skin_refine_basic(im: Image.Image, strength: float = 0.35) -> Image.Image:
    s = float(np.clip(strength, 0, 1))
    arr = np.asarray(im, dtype=np.float32)
    low = _blur_rgb(arr, 6.0)
    high = arr - low
    low_smooth = _blur_rgb(low, 4.0 + s * 4.0)
    refined = low_smooth + high
    mask = _face_soft_mask(im)
    if mask is None:
        out = arr * (1.0 - s * 0.25) + refined * (s * 0.25)
    else:
        m = mask[..., np.newaxis]
        out = arr * (1.0 - m * s) + refined * (m * s)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


# ── presets encadenados (Foto-IA-4) ─────────────────────────────────────────

# Lista de pasos: (action_id, params)
PRESET_CHAINS: dict[str, list[tuple[str, dict[str, Any]]]] = {
    "cinematic_editorial": [
        ("smart_contrast", {"strength": 1.05}),
        ("cinematic_grade", {"grain": 4, "vignette": 0.12, "warm_shadows": 0.10}),
        ("matte", {"lift": 0.05}),
        ("grain", {"amount": 8}),
        ("vignette", {"strength": 0.20, "feather": 1.5}),
    ],
    "portrait_clean": [
        ("auto_color", {}),
        ("skin_refine_basic", {"strength": 0.22}),
        ("sharpen", {"percent": 115, "radius": 1.0, "threshold": 3}),
        ("hsl_basic", {"vibrance": 0.15, "saturation": 1.02}),
    ],
    "flat_photo_rescue": [
        ("exposure", {"shadows": 0.28, "exposure": 0.12, "highlights": -0.08}),
        ("smart_contrast", {"strength": 1.12}),
        ("curves", {"preset": "medium"}),
        ("structure", {"strength": 0.32, "radius": 22.0}),
    ],
    "vintage_archive": [
        ("matte", {"lift": 0.07}),
        ("grain", {"amount": 14}),
        ("vignette", {"strength": 0.28}),
        ("curves", {"preset": "soft"}),
        ("hsl_basic", {"saturation": 0.88, "vibrance": 0.0}),
    ],
    "product_crisp": [
        ("auto_color", {}),
        ("sharpen", {"percent": 140, "radius": 1.1}),
        ("smart_contrast", {"strength": 1.0}),
        ("hsl_basic", {"vibrance": 0.18, "saturation": 1.05}),
    ],
}


def _apply_step(im: Image.Image, action_id: str, step_params: dict[str, Any]) -> Image.Image:
    fn = _ACTIONS[action_id]
    sig = inspect.signature(fn)
    valid_keys = set(sig.parameters.keys()) - {"im"}
    filtered = {k: v for k, v in step_params.items() if k in valid_keys}
    return fn(im, **filtered)


def _run_preset(im: Image.Image, preset_id: str) -> tuple[Image.Image, list[dict[str, Any]]]:
    pid = (preset_id or "").strip().lower()
    if pid not in PRESET_CHAINS:
        raise ValueError(
            f"Preset '{preset_id}' no existe. Disponibles: {sorted(PRESET_IDS)}"
        )
    steps_log: list[dict[str, Any]] = []
    current = im
    for step_action, step_params in PRESET_CHAINS[pid]:
        if step_action not in _ACTIONS:
            raise ValueError(f"Paso de preset inválido: {step_action}")
        current = _apply_step(current, step_action, step_params)
        steps_log.append({"action": step_action, "params": step_params})
    return current, steps_log


# ── dispatcher ─────────────────────────────────────────────────────────────

_ACTIONS: dict[str, Any] = {
    "auto_color": _auto_color,
    "smart_contrast": _smart_contrast,
    "structure": _structure,
    "sharpen": _sharpen,
    "cinematic_grade": _cinematic_grade,
    "bw_dramatic": _bw_dramatic,
    "exposure": _exposure,
    "curves": _curves,
    "hsl_basic": _hsl_basic,
    "dehaze_basic": _dehaze_basic,
    "denoise_basic": _denoise_basic,
    "vignette": _vignette_action,
    "grain": _grain_action,
    "matte": _matte,
    "glow": _glow,
    "skin_refine_basic": _skin_refine_basic,
}


def apply_action(
    src: Path,
    dest: Path,
    action: str,
    params: dict | None = None,
) -> dict:
    action = (action or "").strip().lower()
    if action not in SUPPORTED_ACTIONS:
        raise ValueError(f"Acción no soportada: '{action}'. Disponibles: {sorted(SUPPORTED_ACTIONS)}")

    params = params or {}
    im = Image.open(src)
    im = _to_rgb(im)
    _guard_size(im)

    if action == "preset":
        preset_id = (params.get("preset") or "").strip().lower()
        im_out, steps_log = _run_preset(im, preset_id)
        meta = _save(im_out, dest)
        meta["action"] = "preset"
        meta["params_applied"] = {"preset": preset_id}
        meta["preset_steps"] = steps_log
        return meta

    fn = _ACTIONS[action]
    sig = inspect.signature(fn)
    valid_keys = set(sig.parameters.keys()) - {"im"}
    filtered = {k: v for k, v in params.items() if k in valid_keys}
    im_out = fn(im, **filtered)

    meta = _save(im_out, dest)
    meta["action"] = action
    meta["params_applied"] = filtered
    return meta


def apply_plan(
    src: Path,
    dest: Path,
    steps: list[dict[str, Any]],
) -> dict:
    """Ejecuta un plan secuencial (Director Visual 1) → un único PNG de salida."""
    if not steps:
        raise ValueError("El plan no puede estar vacío.")

    im = Image.open(src)
    im = _to_rgb(im)
    _guard_size(im)

    steps_applied: list[dict[str, Any]] = []
    current = im

    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError(f"Paso {i + 1} inválido: debe ser un objeto con action y params.")
        action = (step.get("action") or "").strip().lower()
        params = step.get("params") if isinstance(step.get("params"), dict) else {}

        if action not in SUPPORTED_ACTIONS:
            raise ValueError(
                f"Paso {i + 1}: acción '{action}' no permitida. "
                f"Disponibles: {sorted(SUPPORTED_ACTIONS)}"
            )

        if action == "preset":
            preset_id = (params.get("preset") or "").strip().lower()
            if preset_id not in PRESET_IDS:
                raise ValueError(
                    f"Paso {i + 1}: preset '{preset_id}' no existe. "
                    f"Disponibles: {sorted(PRESET_IDS)}"
                )
            current, sub_steps = _run_preset(current, preset_id)
            steps_applied.append({"action": "preset", "params": {"preset": preset_id}})
            steps_applied.extend(sub_steps)
            continue

        if action not in _ACTIONS:
            raise ValueError(f"Paso {i + 1}: acción '{action}' sin implementación.")
        filtered = {
            k: v
            for k, v in params.items()
            if k in (set(inspect.signature(_ACTIONS[action]).parameters.keys()) - {"im"})
        }
        current = _apply_step(current, action, filtered)
        steps_applied.append({"action": action, "params": filtered})

    meta = _save(current, dest)
    meta["action"] = "director_plan"
    meta["steps_applied"] = steps_applied
    meta["plan_steps"] = len(steps)
    return meta
