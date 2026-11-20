"""Enganche opt-in al Space Qwen-Image 2.1 uncensored.

Nunca se usa solo. Klein local sigue siendo el camino por defecto.
Las fotos salen del PC (identidad / nudes) hacia Hugging Face ZeroGPU.
"""
from __future__ import annotations

import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Callable

import httpx

logger = logging.getLogger(__name__)

SPACE_ID = os.environ.get(
    "GENESIS_QWEN21_SPACE_ID",
    "wank3r/qwen-image-2.1-uncensored-aio-loras-2",
)
API_NAME = "/generate"
NONE_LORA = "None (Base Uncensored)"
TURBO_LORA = "Viggle Turbo (4-Step Acceleration)"
PHOTO_LORA = "Natural Exposure (Photorealism)"
MODE_EDIT = "Edit Image (1 Ref)"
MODE_MULTI = "Multi-Image Reference (1-6 Refs)"
MODE_SWAP = "Transform & Swap (2 Refs)"
SIZE_SQUARE = "Square · 1:1 (1024x1024)"
SIZE_PORTRAIT = "Portrait · 9:16 (768x1344)"
SIZE_LANDSCAPE = "Landscape · 16:9 (1344x768)"
NEGATIVE = (
    "cartoon, anime, deformed, extra limbs, extra heads, "
    "penis coming out of a mouth, penis from a shoulder, penis from an arm"
)
PARAM_ORDER = [
    "prompt",
    "negative_prompt",
    "mode",
    "ref_image_1",
    "ref_image_2",
    "multi_refs",
    "lora_1",
    "lora_1_strength",
    "custom_repo_1",
    "custom_file_1",
    "lora_2",
    "lora_2_strength",
    "custom_repo_2",
    "custom_file_2",
    "lora_3",
    "lora_3_strength",
    "custom_repo_3",
    "custom_file_3",
    "lora_4",
    "lora_4_strength",
    "custom_repo_4",
    "custom_file_4",
    "aspect_ratio",
    "enhance_mode",
    "cfg_scale",
    "steps",
    "seed",
    "randomize_seed",
    "pe_api_key",
    "pe_model",
    "pe_base_url",
]
UPLOADS = Path(__file__).resolve().parent / "static" / "uploads"
QUOTA_KEYS = (
    "zerogpu",
    "zero gpu",
    "quota",
    "cuota",
    "no gpu",
    "gpu quota",
    "exceeded",
    "limit reached",
    "rate limit",
    "too many requests",
)


def pick_mode(params: dict) -> str:
    identities = [p for p in (params.get("identity_paths") or []) if p]
    if not identities and params.get("image_path"):
        identities = [params["image_path"]]
    guide = (params.get("guide_path") or "").strip()
    pairing = (params.get("pairing") or "").strip()
    if pairing in {"chica_chica", "chica_chico", "chico_chico"} and guide:
        return MODE_SWAP
    if len(identities) >= 2 or (guide and pairing == "yo"):
        return MODE_MULTI
    return MODE_EDIT


def pick_aspect(image_path: str) -> str:
    path = Path(image_path or "")
    if not path.is_file():
        return SIZE_PORTRAIT
    try:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
    except Exception:
        return SIZE_PORTRAIT
    if w <= 0 or h <= 0:
        return SIZE_PORTRAIT
    ratio = w / h
    if ratio >= 1.25:
        return SIZE_LANDSCAPE
    if ratio <= 0.8:
        return SIZE_PORTRAIT
    return SIZE_SQUARE


def pick_lora(quality: str) -> tuple[str, float, int]:
    if (quality or "").strip() == "rapida":
        return TURBO_LORA, 1.0, 4
    return PHOTO_LORA, 0.8, 30


def packed_values(params: dict, handle_file: Callable[[str], Any] | None = None) -> dict[str, Any]:
    prompt = (params.get("prompt") or params.get("user_prompt") or "").strip()[:4000]
    identities = [p for p in (params.get("identity_paths") or []) if p]
    if not identities and params.get("image_path"):
        identities = [str(params["image_path"])]
    guide = (params.get("guide_path") or "").strip()
    mode = pick_mode(params)
    lora_name, lora_w, steps = pick_lora(params.get("quality") or "calidad")
    ref1 = identities[0] if identities else ""
    ref2 = ""
    multi: list[str] = []
    if mode == MODE_SWAP:
        ref2 = guide or (identities[1] if len(identities) > 1 else "")
    elif mode == MODE_MULTI:
        multi = list(identities[:6])
        if guide and guide not in multi and len(multi) < 6:
            multi.append(guide)
    hf = handle_file or (lambda p: p)

    def maybe(path: str):
        return hf(path) if path else None

    return {
        "prompt": prompt,
        "negative_prompt": NEGATIVE,
        "mode": mode,
        "ref_image_1": maybe(ref1),
        "ref_image_2": maybe(ref2),
        "multi_refs": [hf(p) for p in multi] if multi else None,
        "lora_1": lora_name,
        "lora_1_strength": lora_w,
        "custom_repo_1": "",
        "custom_file_1": "",
        "lora_2": NONE_LORA,
        "lora_2_strength": 1.0,
        "custom_repo_2": "",
        "custom_file_2": "",
        "lora_3": NONE_LORA,
        "lora_3_strength": 1.0,
        "custom_repo_3": "",
        "custom_file_3": "",
        "lora_4": NONE_LORA,
        "lora_4_strength": 1.0,
        "custom_repo_4": "",
        "custom_file_4": "",
        "aspect_ratio": pick_aspect(ref1),
        "enhance_mode": "Off",
        "cfg_scale": 1.0,
        "steps": steps,
        "seed": 0,
        "randomize_seed": True,
        "pe_api_key": "",
        "pe_model": "",
        "pe_base_url": "",
    }


def build_predict_args(
    packed: dict[str, Any],
    sig: list[dict] | None = None,
) -> list[Any]:
    if not sig:
        return [packed[k] for k in PARAM_ORDER]
    args: list[Any] = []
    for p in sig:
        name = (p.get("parameter_name") or "").strip()
        low = name.lower()
        if not name or low in {"progress"} or "progress" in low:
            continue
        if name in packed:
            args.append(packed[name])
        else:
            args.append(p.get("parameter_default"))
    return args


def coerce_image_path(result: Any) -> str:
    if result is None:
        return ""
    if isinstance(result, (list, tuple)):
        for item in result:
            found = coerce_image_path(item)
            if found:
                return found
        return ""
    if isinstance(result, dict):
        nested = result.get("image")
        if nested is not None and nested is not result:
            found = coerce_image_path(nested)
            if found:
                return found
        for key in ("path", "name", "url"):
            val = result.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return ""
    raw = getattr(result, "path", None) or getattr(result, "url", None) or getattr(result, "name", None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    if isinstance(result, str) and result.strip():
        return result.strip()
    return ""


def quota_error(exc: BaseException) -> RuntimeError | None:
    err = str(exc).lower()
    if any(k in err for k in QUOTA_KEYS):
        return RuntimeError(
            "Hugging Face no tiene cuota ZeroGPU ahora. Espera unos minutos y reintenta, "
            "o genera en tu PC (Klein local). "
            f"Error original: {str(exc)[:300]}"
        )
    return None


def store_output_image(src: str) -> str:
    src = (src or "").strip()
    if not src:
        raise RuntimeError("Hugging Face no devolvió ninguna foto.")
    UPLOADS.mkdir(parents=True, exist_ok=True)
    suffix = Path(src.split("?", 1)[0]).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        suffix = ".png"
    dest = UPLOADS / f"qwen21_{uuid.uuid4().hex}{suffix}"
    if src.startswith("http://") or src.startswith("https://"):
        with httpx.Client(timeout=120.0, follow_redirects=True) as cli:
            r = cli.get(src)
            r.raise_for_status()
            dest.write_bytes(r.content)
    else:
        path = Path(src)
        if not path.is_file():
            raise RuntimeError(f"Hugging Face devolvió una ruta que no existe: {src[:180]}")
        shutil.copy2(path, dest)
    if dest.stat().st_size < 256:
        raise RuntimeError("La foto de Hugging Face llegó vacía o corrupta.")
    return f"/static/uploads/{dest.name}"


def _hf_token() -> str | None:
    try:
        import engines as engines_mod

        return engines_mod._resolve_hf_token()
    except Exception:
        raw = (os.environ.get("HF_TOKEN") or "").strip()
        return raw or None


def _predict_sync(params: dict) -> dict[str, Any]:
    from gradio_client import Client, handle_file

    token = _hf_token()
    client = Client(SPACE_ID, token=token)
    api = client.view_api(return_format="dict")
    named = api.get("named_endpoints") or {}
    chosen = API_NAME if API_NAME in named else "generate"
    if chosen not in named and "/generate" not in named:
        for key in named:
            if str(key).rstrip("/").endswith("generate"):
                chosen = key
                break
        else:
            raise RuntimeError(
                "El Space de Qwen 2.1 no expone generate. ¿Está arrancando o apagado?"
            )
    if chosen not in named and "/generate" in named:
        chosen = "/generate"
    sig = (named.get(chosen) or {}).get("parameters") or []
    packed = packed_values(params, handle_file)
    args = build_predict_args(packed, sig)
    logger.info(
        "Qwen21 HF predict space=%s api=%s n_args=%s mode=%s lora=%s",
        SPACE_ID,
        chosen,
        len(args),
        packed.get("mode"),
        packed.get("lora_1"),
    )
    result = client.predict(*args, api_name=chosen)
    return {
        "result": result,
        "api_name": chosen,
        "mode": packed.get("mode"),
        "lora": packed.get("lora_1"),
        "steps": packed.get("steps"),
    }


async def generate(params: dict, progress_cb) -> dict:
    import asyncio

    await progress_cb(
        stage="queued",
        message="Enviando tu foto a Hugging Face (sale de tu PC)…",
        progress=8,
    )
    image = (params.get("image_path") or "").strip()
    if not image or not Path(image).is_file():
        raise RuntimeError("No encuentro tu foto para enviarla a Hugging Face.")
    await progress_cb(
        stage="processing",
        message="Esperando al Space Qwen 2.1 (ZeroGPU, puede tardar)…",
        progress=25,
    )
    try:
        pack = await asyncio.wait_for(asyncio.to_thread(_predict_sync, params), timeout=600.0)
    except asyncio.TimeoutError as exc:
        raise RuntimeError("Hugging Face no contestó en 10 minutos.") from exc
    except Exception as exc:
        wrapped = quota_error(exc)
        if wrapped:
            raise wrapped from exc
        raise RuntimeError(f"Hugging Face falló: {str(exc)[:400]}") from exc

    src = coerce_image_path(pack.get("result"))
    if not src:
        raise RuntimeError("Hugging Face contestó pero no trajo ninguna foto.")
    url = await asyncio.to_thread(store_output_image, src)
    await progress_cb(stage="complete", message="Foto lista (Hugging Face)", progress=100)
    return {
        "image_url": url,
        "video_url": url,
        "meta": {
            "engine": "qwen21_hf",
            "space_id": SPACE_ID,
            "api_name": pack.get("api_name"),
            "mode": pack.get("mode"),
            "lora": pack.get("lora"),
            "steps": pack.get("steps"),
            "left_pc": True,
        },
    }
