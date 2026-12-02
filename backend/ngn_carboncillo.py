"""NGN-01 · Naturalismo gráfico nórdico. Perfiles de carboncillo/grafito sobre ComfyUI local.

El usuario mueve sliders 0-100 (y tres tonales 0-255). Aquí se traducen a:
  - prompt y negativo en inglés compactos (SDXL lee unas 75 palabras),
  - denoise, fuerza de ControlNet y peso de los dos IPAdapter de estilo,
  - postproceso en gris neutro: curva tonal, grano de papel, saturación y envejecimiento.
Los valores son objetivos editoriales del perfil, no calibraciones 1:1 del motor.
"""
from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageFilter, ImageOps

BACKEND = Path(__file__).resolve().parent
STYLES_DIR = BACKEND / "data" / "styles"
NGN_DIR = STYLES_DIR / "ngn-01"
PROFILE_FILE = NGN_DIR / "NGN-01_V1.json"
REFS_DIR = NGN_DIR / "refs"
USER_DIR = STYLES_DIR / "user_profiles"
BUILTIN_ID = "NGN-01"

MAX_PHOTOS = 10
MAX_SIDE = 1216

# clave interna del JSON del perfil -> (id corto de UI, etiqueta, ayuda)
PARAM_DEFS: list[dict[str, str]] = [
    {"id": "realism", "json": "figurative_realism", "label": "Realismo figurativo", "hint": "Anatomía y volumen naturalistas, no caricatura."},
    {"id": "face", "json": "face_identity_fidelity", "label": "Fidelidad rostros", "hint": "Cuánto se protege la cara de la foto."},
    {"id": "composition", "json": "composition_fidelity", "label": "Fidelidad composición", "hint": "Encuadre, pose y objetos tal como en la foto."},
    {"id": "detail", "json": "detail_texture", "label": "Detalle y texturas", "hint": "Materiales, telas, piel, follaje."},
    {"id": "graphite", "json": "graphite_emphasis", "label": "Grafito", "hint": "Peso del lápiz de grafito."},
    {"id": "pen", "json": "fine_pen_emphasis", "label": "Plumilla fina", "hint": "Toques de tinta selectivos."},
    {"id": "strokes", "json": "visible_strokes", "label": "Visibilidad del trazo", "hint": "Se nota la mano que sigue el volumen."},
    {"id": "hatching", "json": "crosshatching", "label": "Rayado cruzado", "hint": "Sombreado con líneas cruzadas."},
    {"id": "contrast", "json": "contrast", "label": "Contraste", "hint": "Separación entre luces y sombras."},
    {"id": "depth", "json": "atmospheric_depth", "label": "Profundidad atmosférica", "hint": "Planos lejanos más suaves y claros."},
    {"id": "softness", "json": "transition_softness", "label": "Suavidad de transiciones", "hint": "Paso entre grises, difuminado."},
    {"id": "grain", "json": "paper_grain", "label": "Grano de papel", "hint": "Textura fina del soporte."},
    {"id": "saturation", "json": "color_saturation", "label": "Saturación", "hint": "0 = gris neutro."},
    {"id": "aging", "json": "artificial_aging", "label": "Envejecimiento", "hint": "0 = papel limpio, sin sepia."},
]
PARAM_IDS = [p["id"] for p in PARAM_DEFS]

TONAL_DEFS: list[dict[str, Any]] = [
    {"id": "shadows", "label": "Sombras", "hint": "Gris de las zonas oscuras (percentil 5).", "min": 0, "max": 255},
    {"id": "midtones", "label": "Tono medio", "hint": "Gris central de la imagen (mediana).", "min": 0, "max": 255},
    {"id": "highlights", "label": "Luces", "hint": "Gris de las zonas claras (percentil 95).", "min": 0, "max": 255},
]
TONAL_IDS = [t["id"] for t in TONAL_DEFS]

MASTER_REFS: list[dict[str, str]] = [
    {"n": "1", "file": "REFERENCIA_01_EINAR_Y_LIV.png", "label": "Referencia 1 · Einar y Liv"},
    {"n": "2", "file": "REFERENCIA_02_LA_CAMARA.png", "label": "Referencia 2 · La cámara"},
]

CHECKPOINT = "dreamshaperXL_lightningDPMSDE.safetensors"
_IMG_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def _clamp(v: Any, lo: float, hi: float, default: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, f))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _spec() -> dict:
    return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))


def builtin_profile() -> dict:
    spec = _spec()
    targets = spec.get("artistic_targets_0_to_100") or {}
    params = {p["id"]: int(round(_clamp(targets.get(p["json"]), 0, 100, 0))) for p in PARAM_DEFS}
    refs = spec.get("references") or []

    def _mean(key: str) -> int:
        vals = [float((r.get("percentiles") or {}).get(key)) for r in refs if (r.get("percentiles") or {}).get(key) is not None]
        return int(round(sum(vals) / len(vals))) if vals else 0

    tonal = {"shadows": _mean("5"), "midtones": _mean("50"), "highlights": _mean("95")}
    return {
        "id": BUILTIN_ID,
        "name": f"{BUILTIN_ID} · {spec.get('name', 'Naturalismo gráfico nórdico')}",
        "version": spec.get("version", "1.0"),
        "builtin": True,
        "params": params,
        "tonal": tonal,
        "tone_map": True,
        "updated_at": "",
    }


def default_values() -> dict:
    p = builtin_profile()
    return {"params": dict(p["params"]), "tonal": dict(p["tonal"]), "tone_map": True}


def normalize(params: dict | None, tonal: dict | None) -> tuple[dict, dict]:
    base = default_values()
    params = params or {}
    tonal = tonal or {}
    out_p = {k: int(round(_clamp(params.get(k), 0, 100, base["params"][k]))) for k in PARAM_IDS}
    out_t = {k: int(round(_clamp(tonal.get(k), 0, 255, base["tonal"][k]))) for k in TONAL_IDS}
    return out_p, out_t


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s[:48] or f"perfil-{uuid.uuid4().hex[:6]}"


def _read_user(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    params, tonal = normalize(data.get("params"), data.get("tonal"))
    return {
        "id": path.stem,
        "name": str(data.get("name") or path.stem)[:80],
        "version": str(data.get("version") or "1.0"),
        "builtin": False,
        "params": params,
        "tonal": tonal,
        "tone_map": bool(data.get("tone_map", True)),
        "updated_at": data.get("updated_at", ""),
    }


def list_profiles() -> list[dict]:
    out = [builtin_profile()]
    if USER_DIR.is_dir():
        rows = [r for r in (_read_user(p) for p in sorted(USER_DIR.glob("*.json"))) if r]
        rows.sort(key=lambda r: r["name"].lower())
        out.extend(rows)
    return out


def get_profile(profile_id: str) -> dict | None:
    if (profile_id or "").strip().upper() == BUILTIN_ID:
        return builtin_profile()
    return next((p for p in list_profiles() if p["id"] == profile_id), None)


def save_profile(name: str, params: dict, tonal: dict, tone_map: bool = True) -> dict:
    name = (name or "").strip()
    if not name:
        raise ValueError("Pon un nombre al perfil.")
    slug = _slug(name)
    if slug.upper() == BUILTIN_ID or name.strip().upper() == BUILTIN_ID:
        raise ValueError("NGN-01 es el perfil base y no se sobrescribe. Guarda con otro nombre.")
    p, t = normalize(params, tonal)
    USER_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "name": name[:80],
        "version": "1.0",
        "based_on": BUILTIN_ID,
        "params": p,
        "tonal": t,
        "tone_map": bool(tone_map),
        "updated_at": _now(),
    }
    (USER_DIR / f"{slug}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return _read_user(USER_DIR / f"{slug}.json") or {}


def delete_profile(profile_id: str) -> bool:
    if (profile_id or "").strip().upper() == BUILTIN_ID:
        raise ValueError("NGN-01 es el perfil base y no se borra.")
    path = USER_DIR / f"{_slug(profile_id)}.json"
    if path.is_file() and path.stem == profile_id:
        path.unlink()
        return True
    return False


# ── Referencias maestras ─────────────────────────────────────────────────────

def reference_path(n: str) -> Path | None:
    row = next((r for r in MASTER_REFS if r["n"] == str(n)), None)
    return (REFS_DIR / row["file"]) if row else None


def references_status() -> list[dict]:
    out = []
    for row in MASTER_REFS:
        path = REFS_DIR / row["file"]
        out.append({"n": row["n"], "label": row["label"], "file": row["file"], "installed": path.is_file()})
    return out


def save_reference(n: str, data: bytes) -> dict:
    path = reference_path(n)
    if path is None:
        raise ValueError("Referencia desconocida (usa 1 o 2).")
    from io import BytesIO

    try:
        img = Image.open(BytesIO(data))
        img.load()
    except Exception as exc:
        raise ValueError("Ese archivo no es una imagen.") from exc
    REFS_DIR.mkdir(parents=True, exist_ok=True)
    ImageOps.exif_transpose(img).convert("RGB").save(path, format="PNG")
    return next(r for r in references_status() if r["n"] == str(n))


def publish_references(upload_dir: Path) -> list[str]:
    """Copia las referencias instaladas a uploads (el motor las descarga de ahí) y devuelve sus URLs."""
    upload_dir.mkdir(parents=True, exist_ok=True)
    urls: list[str] = []
    for row in MASTER_REFS:
        src = REFS_DIR / row["file"]
        if not src.is_file():
            continue
        dest = upload_dir / f"ngn01_ref{row['n']}.png"
        if not dest.is_file() or dest.stat().st_size != src.stat().st_size:
            shutil.copyfile(src, dest)
        urls.append(f"/static/uploads/{dest.name}")
    return urls


# ── Sliders -> motor ─────────────────────────────────────────────────────────

def _level(v: int, steps: list[tuple[int, str]], below: str = "") -> str:
    for threshold, text in steps:
        if v >= threshold:
            return text
    return below


def build_prompts(p: dict) -> tuple[str, str]:
    parts = ["Hand-drawn graphite pencil illustration of the same scene on paper"]
    parts.append(_level(p["realism"], [(70, "naturalistic figurative realism, natural anatomy"), (40, "figurative, lightly simplified forms")], "stylized simplified forms"))
    if p["graphite"] >= 50:
        parts.append("finely worked graphite")
    elif p["graphite"] >= 20:
        parts.append("light graphite")
    if p["pen"] >= 60:
        parts.append("strong ink pen linework")
    elif p["pen"] >= 15:
        parts.append("selective fine pen marks")
    parts.append(_level(p["strokes"], [(60, "visible pencil strokes following the form"), (30, "subtle pencil strokes")], "smooth blended tones, no visible strokes"))
    parts.append(_level(p["hatching"], [(75, "dense crosshatching"), (40, "moderate crosshatching"), (15, "light hatching")], "no crosshatching"))
    parts.append(_level(p["detail"], [(70, "delicate material textures, rich detail"), (40, "moderate detail")], "simplified details"))
    parts.append(_level(p["contrast"], [(75, "strong chiaroscuro, deep controlled blacks"), (45, "atmospheric chiaroscuro")], "low contrast, soft light"))
    if p["depth"] >= 50:
        parts.append("atmospheric depth, distant planes softer")
    parts.append(_level(p["softness"], [(60, "rich gray transitions, soft tonal blends"), (35, "clear tonal steps")], "hard tonal edges"))
    if p["grain"] >= 10:
        parts.append("subtle paper grain")
    if p["aging"] >= 25:
        parts.append("aged paper")
    parts.append("neutral black and white" if p["saturation"] < 15 else "muted tint")
    parts.append("not a photograph, same composition, same faces and identity, no frame, no text")
    positive = ", ".join(x for x in parts if x) + "."

    neg = [
        "photograph", "filtered photo", "photorealistic skin", "plastic skin", "oversharpened",
        "digital noise", "mechanical outlines", "rigid engraving", "distorted anatomy", "altered face",
        "malformed hands", "added objects", "blocked shadows", "frame", "letters", "signature", "text",
    ]
    if p["saturation"] < 15:
        neg += ["color", "sepia"]
    if p["aging"] < 25:
        neg += ["aged paper", "vignette"]
    return positive, ", ".join(neg)


def engine_values(p: dict) -> dict:
    """Los tres números que el motor necesita, a partir de los sliders."""
    d = (
        0.40
        + (p["strokes"] - 75) * 0.0030
        + (p["graphite"] - 75) * 0.0015
        + (p["pen"] - 25) * 0.0010
        + (p["hatching"] - 65) * 0.0015
        + (100 - p["composition"]) * 0.0040
        + (100 - p["face"]) * 0.0030
        - (p["realism"] - 95) * 0.0010
    )
    denoise = round(max(0.22, min(0.62, d)), 3)
    controlnet = round(max(0.5, min(1.0, 0.55 + 0.30 * p["composition"] / 100 + 0.10 * p["face"] / 100)), 3)
    style = round(max(0.3, min(1.0, 0.50 + 0.30 * p["strokes"] / 100 + 0.20 * p["detail"] / 100)), 3)
    return {"denoise": denoise, "controlnet": controlnet, "style": style}


def build_job_params(p: dict, tonal: dict, tone_map: bool, *, source_url: str, style_urls: list[str], width: int, height: int) -> dict:
    positive, negative = build_prompts(p)
    ev = engine_values(p)
    return {
        "prompt": positive,
        "negative_prompt": negative,
        "image_engine": "ngn",
        "checkpoint": CHECKPOINT,
        "quality_mode": "fast",
        "steps": 8,
        "cfg": 2.0,
        "denoise_strength": ev["denoise"],
        "face_detailer": False,
        "width": width,
        "height": height,
        "_photo_refs": {"subject": [source_url], "pose": [], "location": [], "style": list(style_urls), "hints": {}},
        "_force_comfyui": True,
        "_local_only": True,
        "ngn": {
            "profile": BUILTIN_ID,
            "params": p,
            "tonal": tonal,
            "tone_map": bool(tone_map),
            "engine": ev,
            "style_refs": len(style_urls),
        },
    }


def apply_workflow(workflow: dict, params: dict) -> None:
    """Fija ControlNet y pesos de los dos IPAdapter justo antes de enviar a ComfyUI."""
    cfg = params.get("ngn") or {}
    ev = cfg.get("engine") or {}
    n_refs = int(params.get("_ngn_style_injected") or 0)
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        inp = node.setdefault("inputs", {})
        if ct == "ControlNetApplyAdvanced" and ev.get("controlnet") is not None:
            inp["strength"] = float(ev["controlnet"])
        elif ct == "IPAdapterPreciseStyleTransfer":
            total = float(ev.get("style", 0.8))
            each = total * (0.7 if n_refs >= 2 else 1.0)
            wants = n_refs >= (2 if title.endswith(" b") else 1)
            inp["weight"] = round(max(0.0, min(1.0, each)), 3) if wants else 0.0


# ── Fuente y resultado ───────────────────────────────────────────────────────

def prepare_source(src: Path, dest: Path) -> tuple[int, int]:
    """Copia reducida (lado mayor <= MAX_SIDE, múltiplos de 8) para que el motor no se desborde."""
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    w, h = img.size
    scale = min(1.0, MAX_SIDE / max(w, h))
    nw = max(64, int(round(w * scale / 8)) * 8)
    nh = max(64, int(round(h * scale / 8)) * 8)
    if (nw, nh) != (w, h):
        img = img.resize((nw, nh), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="PNG")
    return nw, nh


def _tone_lut(luma: np.ndarray, tonal: dict, contrast: int, strength: float = 0.7) -> np.ndarray:
    p5, p50, p95 = (float(np.percentile(luma, q)) for q in (5, 50, 95))
    p50 = max(p50, p5 + 4)
    p95 = max(p95, p50 + 4)
    t5, t50, t95 = (float(tonal[k]) for k in ("shadows", "midtones", "highlights"))
    t50 = max(t50, t5 + 4)
    t95 = max(t95, t50 + 4)
    e5, e50, e95 = (src + strength * (dst - src) for src, dst in ((p5, t5), (p50, t50), (p95, t95)))
    xs = [0.0, p5, p50, p95, 255.0]
    ys = [0.0, max(e5, 1.0), max(e50, e5 + 2), max(e95, e50 + 2), 255.0]
    for i in range(1, len(xs)):
        if xs[i] <= xs[i - 1]:
            xs[i] = xs[i - 1] + 0.5
        if ys[i] <= ys[i - 1]:
            ys[i] = ys[i - 1] + 0.5
    lut = np.interp(np.arange(256), xs, ys)
    factor = 0.7 + contrast * 0.0043
    mid = ys[2]
    return np.clip(mid + (lut - mid) * factor, 0, 255)


def postprocess(src: Path, dest: Path, p: dict, tonal: dict, tone_map: bool) -> dict:
    """Gris neutro, curva tonal hacia sombras/medio/luces, grano, saturación y envejecimiento."""
    img = Image.open(src).convert("RGB")
    rgb = np.asarray(img).astype(np.float32)
    luma = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    out = luma.copy()
    if tone_map:
        lut = _tone_lut(luma, tonal, p["contrast"])
        out = np.interp(luma, np.arange(256), lut)
    if p["grain"] > 0:
        rng = np.random.default_rng(1234)
        noise = rng.normal(0.0, p["grain"] / 100.0 * 14.0, out.shape).astype(np.float32)
        noise_img = Image.fromarray(np.clip(noise + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
        out = out + (np.asarray(noise_img).astype(np.float32) - 128.0)
    out = np.clip(out, 0, 255)
    result = np.stack([out, out, out], axis=-1)
    if p["saturation"] > 0:
        s = p["saturation"] / 100.0
        result = result + s * (rgb - luma[..., None])
    if p["aging"] > 0:
        a = p["aging"] / 100.0 * 0.55
        paper = np.array([238.0, 224.0, 190.0], dtype=np.float32) / 255.0
        tinted = result * paper
        result = result * (1 - a) + tinted * a
    result = np.clip(result, 0, 255).astype(np.uint8)
    final = Image.fromarray(result, mode="RGB")
    if p["saturation"] == 0 and p["aging"] == 0:
        final = final.convert("L")
    dest.parent.mkdir(parents=True, exist_ok=True)
    final.save(dest, format="PNG")
    g = np.asarray(final.convert("L")).astype(np.float32)
    return {"p5": round(float(np.percentile(g, 5))), "p50": round(float(np.percentile(g, 50))), "p95": round(float(np.percentile(g, 95)))}
