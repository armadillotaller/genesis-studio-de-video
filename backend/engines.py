"""Engine abstraction for Génesis video generation.

Supports:
  - mock          → placeholder videos for UI demo
  - hf_space      → HuggingFace Space (gradio_client, dynamic endpoint discovery)
  - local_comfyui → user's ComfyUI server (real selfitcamera/ComfyUIVideo workflows
                    with image upload, prompt + LoRA injection)
"""
from __future__ import annotations

import asyncio
import copy
import json
import logging
import os
import random
import re
import time
import uuid
from pathlib import Path
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


def _disable_hf_offline_mode() -> None:
    """The desktop app must be allowed to reach HF when HF Space mode is selected."""
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
        if os.environ.get(key):
            logger.warning("Disabling %s for HF Space generation", key)
            os.environ.pop(key, None)


_disable_hf_offline_mode()


def _resolve_hf_token() -> Optional[str]:
    """Token para gradio_client / HF Hub: config en memoria o HF_TOKEN en entorno."""
    _disable_hf_offline_mode()
    raw = (config.hf_token or os.environ.get("HF_TOKEN") or "").strip()
    return raw or None


def _log_hf_auth_context(*, api_name: str = "", phase: str = "predict") -> None:
    tok = _resolve_hf_token()
    logger.info(
        "HF auth [%s]: HF_TOKEN presente=%s len=%s space_id=%s api_name=%s gradio_token=%s auth_probable=%s",
        phase,
        "SÍ" if tok else "NO",
        len(tok) if tok else 0,
        config.hf_space_id,
        api_name or config.hf_api_name or "(auto)",
        "SÍ" if tok else "NO",
        "SÍ" if tok else "NO (anónima / cuota IP)",
    )


SAMPLE_VIDEOS = [
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerEscapes.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerFun.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerJoyrides.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/SubaruOutbackOnStreetAndDirt.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4",
]


class EngineConfig:
    def __init__(self) -> None:
        self.mode: str = os.environ.get("ENGINE_MODE", "mock")
        self.hf_space_id: str = os.environ.get("HF_SPACE_ID", "FrameAI4687/Omni-Video-Factory")
        self.hf_token: Optional[str] = os.environ.get("HF_TOKEN") or None
        self.hf_api_name: Optional[str] = (
            os.environ.get("GENESIS_HF_API_NAME") or os.environ.get("HF_API_NAME") or ""
        ).strip() or None
        self.comfyui_url: Optional[str] = os.environ.get("COMFYUI_URL") or None

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "hf_space_id": self.hf_space_id,
            "has_hf_token": bool(self.hf_token),
            "hf_api_name": self.hf_api_name or "",
            "comfyui_url": self.comfyui_url or "",
            "available_modes": ["mock", "hf_space", "local_comfyui"],
        }

    def load_from(self, doc: dict) -> None:
        if not doc:
            return
        self.mode = doc.get("mode", self.mode)
        self.hf_space_id = doc.get("hf_space_id", self.hf_space_id)
        if "hf_token" in doc:
            raw = doc.get("hf_token")
            s = str(raw).strip() if raw else ""
            self.hf_token = s or (os.environ.get("HF_TOKEN") or "").strip() or None
        else:
            self.hf_token = self.hf_token or (os.environ.get("HF_TOKEN") or "").strip() or None
        self.comfyui_url = doc.get("comfyui_url") or self.comfyui_url
        if "hf_api_name" in doc:
            raw = doc.get("hf_api_name")
            s = str(raw).strip() if raw is not None else ""
            # Si el doc guardó cadena vacía, no pisar el valor de .env (GENESIS_HF_API_NAME / HF_API_NAME).
            self.hf_api_name = s or (
                os.environ.get("GENESIS_HF_API_NAME") or os.environ.get("HF_API_NAME") or ""
            ).strip() or None

    def update(self, mode=None, hf_token=None, comfyui_url=None, hf_space_id=None, hf_api_name=None) -> None:
        if mode and mode in {"mock", "hf_space", "local_comfyui"}:
            self.mode = mode
        if hf_token is not None:
            self.hf_token = hf_token or None
        if comfyui_url is not None:
            self.comfyui_url = (comfyui_url.rstrip("/") if comfyui_url else None) or None
        if hf_space_id:
            self.hf_space_id = hf_space_id
        if hf_api_name is not None:
            self.hf_api_name = hf_api_name.strip() or None


config = EngineConfig()


async def check_connection() -> dict:
    t0 = time.perf_counter()
    if config.mode == "mock":
        return {"mode": "mock", "connected": True, "detail": "Motor mock (videos de muestra)", "latency_ms": 0}

    if config.mode == "hf_space":
        url = f"https://huggingface.co/api/spaces/{config.hf_space_id}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as cli:
                r = await cli.get(url)
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    runtime = (r.json().get("runtime") or {}).get("stage", "?")
                    return {"mode": "hf_space", "connected": True,
                            "detail": f"Space activo · stage={runtime}",
                            "space_id": config.hf_space_id, "latency_ms": lat}
                return {"mode": "hf_space", "connected": False, "detail": f"HF status {r.status_code}", "latency_ms": lat}
        except Exception as e:
            return {"mode": "hf_space", "connected": False, "detail": str(e), "latency_ms": int((time.perf_counter() - t0) * 1000)}

    if config.mode == "local_comfyui":
        if not config.comfyui_url:
            return {"mode": "local_comfyui", "connected": False, "detail": "COMFYUI_URL no configurado", "latency_ms": 0}
        try:
            async with httpx.AsyncClient(timeout=5.0) as cli:
                r = await cli.get(f"{config.comfyui_url}/system_stats")
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    data = r.json()
                    sys_info = data.get("system", {})
                    gpu = data.get("devices", [{}])[0].get("name", "GPU?")
                    return {"mode": "local_comfyui", "connected": True,
                            "detail": f"ComfyUI OK · {gpu} · {sys_info.get('os', '?')}",
                            "latency_ms": lat}
                return {"mode": "local_comfyui", "connected": False, "detail": f"HTTP {r.status_code}", "latency_ms": lat}
        except Exception as e:
            return {"mode": "local_comfyui", "connected": False, "detail": str(e)[:120], "latency_ms": int((time.perf_counter() - t0) * 1000)}

    return {"mode": config.mode, "connected": False, "detail": "modo desconocido", "latency_ms": 0}


async def list_models() -> dict:
    """Query ComfyUI's /object_info for available models from common folders."""
    if config.mode != "local_comfyui" or not config.comfyui_url:
        return {"loras": [], "checkpoints": [], "vaes": [], "ipadapters": [],
                "diffusion_models": [], "gguf_unets": [], "clip_models": [],
                "note": "Solo disponible en modo local_comfyui"}
    out = {"loras": [], "checkpoints": [], "vaes": [], "ipadapters": [],
           "diffusion_models": [], "gguf_unets": [], "clip_models": []}
    queries = {
        "loras":            ("LoraLoader",              "lora_name"),
        "checkpoints":      ("CheckpointLoaderSimple",  "ckpt_name"),
        "vaes":             ("VAELoader",               "vae_name"),
        "ipadapters":       ("IPAdapterModelLoader",    "ipadapter_file"),
        "diffusion_models": ("UNETLoader",              "unet_name"),
        "gguf_unets":       ("UnetLoaderGGUF",          "unet_name"),
        "clip_models":      ("CLIPLoader",              "clip_name"),
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as cli:
            for key, (node_cls, input_key) in queries.items():
                try:
                    r = await cli.get(f"{config.comfyui_url}/object_info/{node_cls}")
                    if r.status_code != 200:
                        continue
                    node_info = r.json().get(node_cls, {})
                    values = node_info.get("input", {}).get("required", {}).get(input_key, [[]])[0]
                    if isinstance(values, list):
                        out[key] = values
                except Exception:
                    continue
    except Exception as e:
        out["error"] = str(e)
    return out


# ---------------------------------------------------------------------------
# Public entry
# ---------------------------------------------------------------------------

async def generate(job_type: str, params: dict, progress_cb) -> dict:
    mode = config.mode
    force_comfy = bool(params.get("_force_comfyui"))
    logger.info("Generation job_type=%s mode=%s force_comfyui=%s", job_type, mode, force_comfy)

    if force_comfy or mode == "local_comfyui":
        if not (config.comfyui_url or "").strip():
            raise RuntimeError(
                "Motor ComfyUI requerido pero falta COMFYUI_URL. "
                "Arranca ComfyUI desde el launcher de Génesis o configura COMFYUI_URL."
            )
        return await _generate_comfyui(job_type, params, progress_cb)

    if mode == "hf_space":
        if job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
            raise RuntimeError(
                f"{'Edición de identidad' if job_type in {'identity_edit', 'identity_face_auto', 'identity_face_reactor', 'identity_body_edit', 'identity_body_zone_replace', 'character_evolution'} else 'Escultor'} requiere motor "
                "local_comfyui (ComfyUI + workflow local). "
                "HF Space solo sirve para Imagen→Vídeo / Texto→Vídeo. Cambia el motor en Ajustes."
            )
        out = await _generate_hf(job_type, params, progress_cb)
        url = (out.get("video_url") or "").strip()
        if not url:
            api_hint = (out.get("meta") or {}).get("hf_api_name") or config.hf_api_name or "auto"
            raise RuntimeError(
                "Hugging Face respondió pero no hay URL de vídeo reconocible. "
                f"Endpoint Gradio: {api_hint}. "
                "Para FrameAI4687/Omni-Video-Factory use /_submit_i2v (GENESIS_HF_API_NAME en .env), "
                "reinicie el backend y revise la consola (HF response summary)."
            )
        return out

    return await _generate_mock(job_type, params, progress_cb)


# ---------------------------------------------------------------------------
# Mock
# ---------------------------------------------------------------------------

async def _generate_mock(job_type, params, progress_cb, note="Motor mock") -> dict:
    stages = [
        ("loading_model", "Cargando modelo OmniVideo..."),
        ("encoding_prompt", "Codificando prompt..."),
        ("denoising", "Difusión (denoising)..."),
        ("decoding", "Decodificando frames..."),
        ("encoding_video", "Ensamblando MP4..."),
    ]
    for i, (stage, msg) in enumerate(stages):
        await progress_cb(stage=stage, message=msg, progress=int(((i + 1) / len(stages)) * 95))
        await asyncio.sleep(1.2)
    await progress_cb(stage="complete", message="Listo", progress=100)
    return {
        "video_url": random.choice(SAMPLE_VIDEOS),
        "message": "Motor mock activo. No genera vídeo real (solo URL de muestra).",
        "meta": {"engine": "mock", "note": note, "job_type": job_type},
    }


# ---------------------------------------------------------------------------
# HuggingFace Space (gradio_client)
# ---------------------------------------------------------------------------


_VIDEO_EXTS = frozenset({"mp4", "webm", "mov", "mkv", "gif", "avi", "m4v"})


def _media_ext(s: str) -> str:
    base = (s or "").split("?", 1)[0].rstrip("/\\")
    return base.rsplit(".", 1)[-1].lower() if "." in base else ""


def _is_url(s: str) -> bool:
    """True for http(s), POSIX paths, Windows paths, or bare video filenames (not prose)."""
    s = s.strip()
    if not s or " " in s:
        return False
    if s.startswith("http://") or s.startswith("https://"):
        return True
    if s.startswith("/") or s.startswith("./") or s.startswith("../"):
        return _media_ext(s) in _VIDEO_EXTS
    if re.match(r"^[a-zA-Z]:[\\/]", s):
        return _media_ext(s) in _VIDEO_EXTS
    return _media_ext(s) in _VIDEO_EXTS


def _hf_coerce_media_path(value: Any) -> str:
    """Extrae path/URL de str, dict Gradio, FileData (.path / .url), o anidados."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        for item in value:
            inner = _hf_coerce_media_path(item)
            if inner and _is_url(inner):
                return inner
        return ""
    if isinstance(value, dict):
        for k in ("video", "video_url", "url", "path", "name", "file", "filepath", "data"):
            if k not in value:
                continue
            inner = _hf_coerce_media_path(value[k])
            if inner and _is_url(inner):
                return inner
        for v in value.values():
            inner = _hf_coerce_media_path(v)
            if inner and _is_url(inner):
                return inner
        return ""
    for attr in ("path", "url", "name", "video"):
        raw = getattr(value, attr, None)
        if isinstance(raw, str) and raw.strip():
            s = raw.strip()
            if _is_url(s):
                return s
    return ""


def _hf_is_image_url(url: str) -> bool:
    base = (url or "").split("?", 1)[0].lower().rstrip("/")
    return base.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp"))


def _hf_response_summary(result: Any) -> str:
    """Short log line: no tokens, no huge base64."""
    if result is None:
        return "null"
    if isinstance(result, str):
        s = result.strip()
        return f"str len={len(s)} is_url={_is_url(s)}"
    if isinstance(result, (list, tuple)):
        if not result:
            return "list empty"
        t0 = type(result[0]).__name__
        return f"list len={len(result)} first={t0}"
    if isinstance(result, dict):
        keys = list(result.keys())[:24]
        return f"dict keys={keys}"
    t = type(result).__name__
    r = repr(result)
    if len(r) > 240:
        r = r[:240] + "…"
    return f"{t} repr={r}"


async def _hf_probe_http_video(url: str) -> None:
    """Reject image/* or text/html; accept video/* and octet-stream for ambiguous signed URLs."""
    if not url.startswith("http"):
        return
    if _hf_is_image_url(url):
        raise RuntimeError("El provider devolvió imagen/no vídeo (URL con extensión de imagen).")
    path_lower = url.split("?", 1)[0].lower()
    if any(path_lower.endswith(ext) for ext in (".mp4", ".webm", ".mov", ".mkv", ".m4v", ".avi")):
        return
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as cli:
            r = await cli.head(url)
            if r.status_code in (405, 501):
                r = await cli.get(url, headers={"Range": "bytes=0-0"})
            ct = (r.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
            cl = r.headers.get("content-length", "?")
            logger.info("HF URL probe status=%s content-type=%s cl=%s url_prefix=%s", r.status_code, ct, cl, url[:96])
            if ct.startswith("video/"):
                return
            if ct.startswith("image/"):
                raise RuntimeError(f"El provider devolvió imagen/no vídeo (Content-Type: {ct}).")
            if "text/html" in ct:
                raise RuntimeError("El provider devolvió HTML en lugar de vídeo (URL firmada o endpoint incorrecto).")
            if ct in {"", "application/octet-stream", "binary/octet-stream"} or ct.startswith("application/octet-stream"):
                return
            if r.status_code >= 400:
                raise RuntimeError(f"El provider respondió HTTP {r.status_code} al comprobar la URL del vídeo.")
    except RuntimeError:
        raise
    except Exception as e:
        logger.warning("HF URL probe failed (se conserva la URL): %s", str(e)[:200])


def _extract_hf_video_url(result: Any) -> str:
    if result is None:
        return ""

    # Log all items when it's a list so we can see the actual content
    if isinstance(result, (list, tuple)):
        for idx, item in enumerate(result):
            logger.info(
                "HF result[%d] type=%s val=%s",
                idx, type(item).__name__,
                repr(item)[:200] if not isinstance(item, str) else f"str={item[:200]!r}"
            )
        # Try every index, not just index 1
        for item in result:
            candidate = _hf_coerce_media_path(item)
            if candidate and _is_url(candidate):
                return candidate
        # Second pass: accept any string with a video extension (even relative paths)
        for item in result:
            if isinstance(item, str):
                s = item.strip()
                if _media_ext(s) in _VIDEO_EXTS:
                    return s
            raw = getattr(item, "path", None) or getattr(item, "url", None) or getattr(item, "name", None)
            if isinstance(raw, str) and _media_ext(raw) in _VIDEO_EXTS:
                return raw
        return ""

    found = _hf_coerce_media_path(result)
    return found if found and _is_url(found) else ""


def _pick_hf_endpoint(named: dict, job_type: str, forced: Optional[str]) -> str:
    if forced:
        f = forced.strip()
        if f in named:
            return f
        for k in named:
            if k.rstrip("/") == f.rstrip("/") or k.endswith(f.split("/")[-1]):
                return k
        logger.warning("hf_api_name=%r no coincide con ningún endpoint; uso heurística", f)

    # FrameAI4687/Omni-Video-Factory: vídeo real sale de submit_*, no de _generate_*_scenes (solo texto).
    if job_type == "i2v":
        for key in ("/_submit_i2v", "/_submit_i2v_manual"):
            if key in named:
                return key
        for ep_name in named:
            if "_submit_i2v" in ep_name.lower():
                return ep_name
    if job_type == "t2v":
        for key in ("/_submit_t2v", "/_submit_t2v_manual"):
            if key in named:
                return key
        for ep_name in named:
            if "_submit_t2v" in ep_name.lower():
                return ep_name
    if job_type == "extend":
        if "/_submit_v2v" in named:
            return "/_submit_v2v"
        for ep_name in named:
            low = ep_name.lower()
            if "_submit_v2v" in low or ("submit" in low and "v2v" in low):
                return ep_name

    skip_sub = (
        "_generate_i2v_scenes",
        "_generate_t2v_scenes",
        "_on_",
        "_resolution_note",
        "_on_dims_change",
    )
    token_map = {
        "i2v": ["i2v", "img2vid", "image2video", "image_to", "image2vid"],
        "t2v": ["t2v", "text2vid", "text2video", "txt2vid", "text_to"],
        "extend": ["extend", "v2v", "video2video", "continue", "vid2vid"],
    }
    toks = token_map.get(job_type, [])
    for ep_name in named:
        low = ep_name.lower()
        if any(s in low for s in skip_sub):
            continue
        if any(tok in low for tok in toks):
            return ep_name
    if named:
        return next(iter(named))
    raise RuntimeError("HF Space no expone named_endpoints (¿Space apagado o en arranque?)")


def _build_hf_args(sig: list, job_type: str, params: dict, handle_file_fn) -> list[Any]:
    image_path = params.get("image_path")
    video_path = params.get("video_path")
    prompt = (params.get("prompt") or "").strip()
    args: list[Any] = []

    for p in sig:
        pname = (p.get("parameter_name") or "").strip()
        label = (p.get("label") or "").strip()
        default = p.get("parameter_default")
        combined = f"{pname} {label}".lower()
        ptype = ""
        t = p.get("python_type") or p.get("type")
        if isinstance(t, dict):
            ptype = str(t.get("type", "")).lower()
        elif isinstance(t, str):
            ptype = t.lower()
        blob = f"{combined} {ptype}"

        val: Any = None
        if job_type == "i2v" and image_path:
            if any(x in blob for x in ("image", "img", "photo", "frame", "reference", "filepath")):
                val = handle_file_fn(image_path)
        if val is None and job_type == "extend" and video_path:
            if any(x in blob for x in ("video", "mp4", "clip", "movie", "filepath")):
                val = handle_file_fn(video_path)
        if val is None and any(x in blob for x in ("prompt", "positive", "caption", "instruction")):
            if "negative" not in blob:
                val = prompt if prompt else default
        if val is None and "negative" in blob:
            val = params.get("negative_prompt") or default
        if val is None and any(x in blob for x in ("resolution", "width", "height", "size")):
            val = params.get("resolution", 512)
        if val is None and any(x in blob for x in ("second", "duration", "length")):
            val = params.get("seconds_per_scene", 3)
            # Omni-Video-Factory currently exposes duration choices [3, 5].
            # Normalize here too so old jobs/UI state cannot send unsupported values like 6.
            try:
                val = 5 if int(val) >= 4 else 3
            except Exception:
                val = 3
        if val is None and "scene" in blob:
            val = params.get("scene_count", 1)
        if val is None:
            val = default
        args.append(val)

    if job_type == "i2v" and image_path and sig:
        img = handle_file_fn(image_path)
        placed = False
        for i, p in enumerate(sig):
            key = f"{p.get('parameter_name', '')} {p.get('label', '')}".lower()
            if any(x in key for x in ("image", "img", "photo", "frame", "input")):
                args[i] = img
                placed = True
                break
        if not placed:
            args[0] = img

    return args


async def _generate_hf(job_type, params, progress_cb) -> dict:
    await progress_cb(stage="queued", message="Conectando con HF Space…", progress=5)
    forced = config.hf_api_name
    _log_hf_auth_context(api_name=forced or "", phase="pre-connect")

    def _sync() -> dict[str, Any]:
        _disable_hf_offline_mode()
        from gradio_client import Client, handle_file  # noqa: WPS433

        hf_tok = _resolve_hf_token()
        # gradio_client ≥2.x usa el parámetro `token`, no `hf_token`
        client = Client(config.hf_space_id, token=hf_tok)
        api = client.view_api(return_format="dict")
        named = api.get("named_endpoints") or {}
        if not named:
            if api.get("unnamed_endpoints"):
                raise RuntimeError(
                    "Este Space solo publica unnamed_endpoints; hace falta fijar fn_index. "
                    "Usa ComfyUI local o un Space con API nombrada en Gradio."
                )
            raise RuntimeError("No hay API Gradio (¿Space arrancando?). Espera 1–2 min y reintenta.")

        chosen = _pick_hf_endpoint(named, job_type, forced)
        sig = (named.get(chosen) or {}).get("parameters") or []
        _log_hf_auth_context(api_name=chosen, phase="predict")
        logger.info("HF predict space=%s job_type=%s api_name=%s n_params=%d", config.hf_space_id, job_type, chosen, len(sig))

        args = _build_hf_args(sig, job_type, params, handle_file)
        result = client.predict(*args, api_name=chosen)
        return {
            "result": result,
            "api_name": chosen,
            "n_params": len(sig),
            "named_keys": [str(k) for k in list(named.keys())[:24]],
        }

    await progress_cb(stage="processing", message="Esperando al Space (ZeroGPU puede tardar)…", progress=30)
    try:
        pack = await asyncio.wait_for(asyncio.to_thread(_sync), timeout=600.0)
    except asyncio.TimeoutError as e:
        raise RuntimeError("Tiempo de espera agotado (10 min) con Hugging Face.") from e
    except Exception as e:
        err_str = str(e).lower()
        if any(k in err_str for k in ("zerogpu", "zero gpu", "quota", "cuota", "no gpu", "gpu quota",
                                       "exceeded", "limit reached", "rate limit", "too many requests")):
            raise RuntimeError(
                "Proveedor Hugging Face sin cuota ZeroGPU disponible ahora mismo. "
                "Opciones: (1) esperar unos minutos y reintentar, "
                "(2) cambiar a ENGINE_MODE=local_comfyui si tienes ComfyUI local, "
                "(3) usar un Space alternativo con cuota propia. "
                f"Error original HF: {str(e)[:300]}"
            ) from e
        raise

    result = pack["result"]
    logger.info(
        "HF predict ok space=%s api_name=%s n_params=%d named_sample=%s out_type=%s",
        config.hf_space_id,
        pack.get("api_name"),
        pack.get("n_params"),
        pack.get("named_keys"),
        type(result).__name__,
    )
    logger.info("HF response summary: %s", _hf_response_summary(result))

    await progress_cb(stage="decode", message="Interpretando respuesta…", progress=92)
    video_url = _extract_hf_video_url(result)
    meta: dict[str, Any] = {
        "engine": "hf_space",
        "raw_type": type(result).__name__,
        "hf_api_name": pack.get("api_name"),
    }
    if not video_url:
        raw_preview = repr(result)[:800]
        meta["hint"] = raw_preview
        logger.error(
            "HF sin URL de vídeo reconocible. summary=%s full_repr=%s",
            _hf_response_summary(result), raw_preview
        )
        if isinstance(result, str) and result.strip():
            raise RuntimeError(
                f"El Space de HF respondió con texto en lugar de un vídeo. "
                f"Probablemente el Space bloqueó el prompt o no genera vídeo. "
                f"Respuesta recibida:\n\n{result.strip()[:500]}"
            )
        raise RuntimeError(
            "El provider devolvió un formato desconocido (no hay URL/path de vídeo reconocible). "
            "Revisa Motor → HF: «Ruta API Gradio» o prueba otro Space. "
            f"Resumen: {_hf_response_summary(result)}"
        )

    await _hf_probe_http_video(video_url)
    return {"video_url": video_url, "meta": meta}


# ---------------------------------------------------------------------------
# Local ComfyUI — real selfitcamera workflows
# ---------------------------------------------------------------------------

def _probe_frame_count(video_path: str) -> int:
    """Número de fotogramas del vídeo (ffprobe)."""
    import subprocess

    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=nb_frames", "-of", "csv=p=0", video_path,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if r.returncode == 0:
            n = int((r.stdout or "").strip())
            if n > 0:
                return n
    except Exception:
        pass
    return 0


def _extract_last_video_frame(video_path: str) -> str:
    """Último fotograma del clip (para extend vía I2V)."""
    import subprocess

    src = Path(video_path)
    out = src.parent / f"extend_last_{uuid.uuid4().hex}.png"
    n = _probe_frame_count(str(src))
    last_n = max(0, n - 1) if n > 0 else 32
    cmd = [
        "ffmpeg", "-y", "-i", str(src.resolve()),
        "-vf", f"select=eq(n\\,{last_n})",
        "-vframes", "1", "-q:v", "2", str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if r.returncode != 0 or not out.is_file() or out.stat().st_size < 128:
        raise RuntimeError(
            f"No se pudo extraer el último fotograma (ffmpeg): {(r.stderr or r.stdout or '')[:300]}"
        )
    return str(out)


def _concat_videos_ffmpeg(first: str, second: str, out: str) -> None:
    """Une dos MP4 (copy si es posible; si no, re-codifica)."""
    import subprocess

    list_path = Path(out).with_suffix(".concat.txt")

    def _q(p: str) -> str:
        return Path(p).resolve().as_posix().replace("'", "'\\''")

    list_path.write_text(
        f"file '{_q(first)}'\nfile '{_q(second)}'\n",
        encoding="utf-8",
    )
    r = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", out],
        capture_output=True,
        text=True,
        timeout=180,
    )
    list_path.unlink(missing_ok=True)
    outp = Path(out)
    if r.returncode == 0 and outp.is_file() and outp.stat().st_size > 1024:
        return
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", first, "-i", second,
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[outv]",
            "-map", "[outv]", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", out,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=600,
    )


async def _fetch_media_url_to_file(url: str, dest: Path) -> None:
    async with httpx.AsyncClient(timeout=180.0, follow_redirects=True) as cli:
        r = await cli.get(url)
        r.raise_for_status()
        dest.write_bytes(r.content)


async def _comfy_ipadapter_ref_ready(cli: httpx.AsyncClient, base: str, models: dict) -> bool:
    """True si ComfyUI expone nodos IPAdapter usados por flux_image_ref*.json."""
    for node_cls in ("easy ipadapterApply", "IPAdapterModelLoader", "IPAdapterAdvanced"):
        try:
            r = await cli.get(f"{base}/object_info/{node_cls}")
            if r.status_code == 200 and r.json().get(node_cls):
                return True
        except Exception:
            continue
    return bool(models.get("ipadapters"))


def _select_flux_image_workflow_path(wf_dir: Path, params: dict) -> Path:
    refs = params.get("_photo_refs", {})
    subject_refs = refs.get("subject", [])
    pose_refs = refs.get("pose", [])
    style_refs = refs.get("style", [])
    location_refs = refs.get("location", [])
    has_subject = bool(subject_refs)
    has_pose = bool(pose_refs or location_refs)
    has_style = bool(style_refs)
    lora_name = (params.get("lora_name") or "").strip()
    has_lora = bool(lora_name and lora_name.lower() != "none")

    if has_subject and has_pose and has_style and (wf_dir / "flux_image_ref_full.json").exists():
        return wf_dir / "flux_image_ref_full.json"
    if has_subject and has_pose and (wf_dir / "flux_image_ref_pose.json").exists():
        return wf_dir / "flux_image_ref_pose.json"
    if has_pose and not has_subject and (wf_dir / "flux_image_pose.json").exists():
        return wf_dir / "flux_image_pose.json"
    if has_subject and (wf_dir / "flux_image_ref.json").exists():
        return wf_dir / "flux_image_ref.json"
    if has_lora and (wf_dir / "flux_image_lora.json").exists():
        return wf_dir / "flux_image_lora.json"
    return wf_dir / "flux_image.json"


async def _generate_extend_via_i2v(params: dict, progress_cb) -> dict:
    """Extender clip: último frame → I2V → concatenar con el original."""
    video_path = params.get("video_path")
    if not video_path or not Path(video_path).is_file():
        raise FileNotFoundError(f"Vídeo de entrada no encontrado: {video_path}")

    await progress_cb(
        stage="preparing",
        message="Extrayendo último fotograma del clip...",
        progress=6,
    )
    last_frame = _extract_last_video_frame(video_path)

    from continuity_metadata import (
        continuity_reference_url_from_params,
        mark_continuity_video_reference,
    )

    if continuity_reference_url_from_params(params):
        mark_continuity_video_reference(
            params,
            "extend",
            applied=False,
            mode="skipped_no_slot",
            warning="Último fotograma del clip es imagen principal; reference_url no sustituye la base",
        )

    i2v_params = {
        **params,
        "image_path": last_frame,
        "image_paths": [last_frame],
        "job_type": "i2v",
        "_continuity_video_origin": "extend",
        "resolution": int(params.get("resolution", 512)),
        "aspect_ratio": params.get("aspect_ratio", "auto"),
        "scene_count": int(params.get("scene_count", 1)),
    }
    i2v_params.pop("video_path", None)
    i2v_params.pop("video_url", None)
    # Misma ruta de inyección que POST /generate/i2v (sin _force_video_wh).

    await progress_cb(
        stage="generating",
        message="Generando continuación (I2V)...",
        progress=12,
    )
    result = await _generate_comfyui("i2v", i2v_params, progress_cb)

    new_url = (result.get("video_url") or "").strip()
    if not new_url:
        raise RuntimeError("Extend: el motor I2V no devolvió vídeo")

    await progress_cb(
        stage="merging",
        message="Uniendo clip original y continuación...",
        progress=92,
    )
    work_dir = Path(video_path).parent
    cont_path = work_dir / f"_extend_cont_{uuid.uuid4().hex}.mp4"
    await _fetch_media_url_to_file(new_url, cont_path)

    out_path = work_dir / f"_extend_out_{uuid.uuid4().hex}.mp4"
    _concat_videos_ffmpeg(video_path, str(cont_path), str(out_path))

    for tmp in (cont_path, Path(last_frame)):
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass

    meta = dict(result.get("meta") or {})
    meta["extend_method"] = "i2v_last_frame_concat"
    return {"video_url": str(out_path), "meta": meta}


async def _generate_comfyui(job_type: str, params: dict, progress_cb) -> dict:
    base = config.comfyui_url
    if not base:
        raise RuntimeError("COMFYUI_URL no configurado")

    if job_type == "extend":
        return await _generate_extend_via_i2v(params, progress_cb)

    workflow: dict | None = None
    if job_type == "flux_image":
        template_path = None
    else:
        wf_dir = Path(__file__).parent / "workflows"
        if job_type == "identity_face_reactor" and params.get("refine_face"):
            refine_tpl = wf_dir / "identity_face_reactor_refine.json"
            template_path = refine_tpl if refine_tpl.is_file() else wf_dir / f"{job_type}.json"
        else:
            template_path = wf_dir / f"{job_type}.json"
        if not template_path.exists():
            raise FileNotFoundError(f"Workflow template no encontrado: {template_path}")
        workflow = json.loads(template_path.read_text())
        workflow.pop("_comment", None)
        if job_type == "identity_face_reactor":
            params.setdefault("_photo_meta", {})["workflow_template"] = template_path.name
            params["workflow"] = template_path.name

    async with httpx.AsyncClient(timeout=120.0) as cli:
        models = await _fetch_models(cli, base)

        if job_type == "flux_image":
            from continuity_metadata import (
                continuity_reference_url_from_params,
                mark_continuity_reference_applied,
                mark_continuity_reference_upload_failed,
                strip_continuity_subject_ref_for_comfy,
            )

            if continuity_reference_url_from_params(params) and not await _comfy_ipadapter_ref_ready(
                cli, base, models
            ):
                strip_continuity_subject_ref_for_comfy(params)

            wf_dir = Path(__file__).parent / "workflows"
            template_path = _select_flux_image_workflow_path(wf_dir, params)
            if not template_path.exists():
                raise FileNotFoundError(f"Workflow template no encontrado: {template_path}")
            workflow = json.loads(template_path.read_text())
            workflow.pop("_comment", None)
            refs = params.get("_photo_refs", {})
            logger.info(
                "flux_image workflow=%s subject=%d pose=%d style=%d continuity_ref=%s",
                template_path.name,
                len(refs.get("subject") or []),
                len(refs.get("pose") or []),
                len(refs.get("style") or []),
                bool(continuity_reference_url_from_params(params)),
            )
            params.setdefault("_photo_meta", {})["workflow_template"] = template_path.name

        # 1. Upload media to ComfyUI input/
        if job_type in {"i2v", "sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"} and params.get("image_path"):
            await progress_cb(stage="uploading", message="Subiendo imagen a ComfyUI...", progress=8)
            uploaded = await _comfy_upload_image(cli, base, params["image_path"])
            _inject_source_image(workflow, uploaded)

        if job_type in {"i2v", "t2v"} and workflow is not None:
            await _apply_continuity_video_reference(cli, base, workflow, params, job_type, progress_cb)
        if job_type == "extend" and params.get("video_path"):
            wh = _probe_video_dimensions(params["video_path"])
            if wh:
                params["_force_video_wh"] = wh
            await progress_cb(stage="uploading", message="Subiendo video a ComfyUI...", progress=10)
            uploaded = await _comfy_upload_image(cli, base, params["video_path"])
            _inject_video(workflow, uploaded)

        # flux_image: subir referencias reales (sujeto, pose, estilo)
        if job_type == "flux_image":
            refs = params.get("_photo_refs", {})
            server_base = params.get("_server_base", "http://127.0.0.1:8000")

            def _ref_index(params: dict, key: str) -> int:
                try:
                    return max(0, int(params.get(key, 0) or 0))
                except (TypeError, ValueError):
                    return 0

            async def _upload_ref_at_index(ref_list, label, index=0):
                """Descarga y sube la imagen de ref en `index`. Retorna el nombre en ComfyUI."""
                if not ref_list:
                    return None
                idx = min(index, len(ref_list) - 1)
                url = ref_list[idx]
                local = await _download_ref_image(url, base_url=server_base)
                if local and Path(local).exists():
                    await progress_cb(
                        stage="uploading",
                        message=f"Subiendo referencia {label} ({idx + 1}/{len(ref_list)})…",
                        progress=8,
                    )
                    return await _comfy_upload_image(cli, base, local)
                return None

            # Sujeto / identidad
            from continuity_metadata import (
                continuity_reference_url_from_params,
                mark_continuity_reference_applied,
                mark_continuity_reference_upload_failed,
            )

            subject_refs = refs.get("subject", [])
            cref = continuity_reference_url_from_params(params)
            if subject_refs:
                sub_idx = _ref_index(params, "subject_ref_index")
                up = await _upload_ref_at_index(subject_refs, "sujeto", sub_idx)
                if up:
                    _inject_node_image(workflow, up, title_keyword="subject")
                    params.setdefault("_photo_meta", {})["subject_ref_used"] = {
                        "index": sub_idx,
                        "comfy_name": up,
                        "total": len(subject_refs),
                    }
                    if cref and cref in subject_refs:
                        mark_continuity_reference_applied(params)
                elif cref and cref in subject_refs:
                    mark_continuity_reference_upload_failed(params)

            # Pose / composición — per-frame override o lista global
            frame_pose = refs.get("frame_pose")
            if frame_pose:
                pose_refs = [frame_pose]
            else:
                pose_refs = refs.get("pose", []) or refs.get("location", [])
            if pose_refs:
                pose_idx = 0 if frame_pose else _ref_index(params, "pose_ref_index")
                up = await _upload_ref_at_index(pose_refs, "pose", pose_idx)
                if up:
                    _inject_node_image(workflow, up, title_keyword="pose")
                    params.setdefault("_photo_meta", {})["pose_ref_used"] = {
                        "index": pose_idx,
                        "comfy_name": up,
                        "total": len(pose_refs),
                    }

            # Estilo
            style_refs = refs.get("style", [])
            if style_refs:
                style_idx = _ref_index(params, "style_ref_index")
                up = await _upload_ref_at_index(style_refs, "estilo", style_idx)
                if up:
                    _inject_node_image(workflow, up, title_keyword="style")

        # flux_image: subir imagen de entrada para upscale
        if job_type == "upscale" and params.get("image_path"):
            await progress_cb(stage="uploading", message="Subiendo imagen para upscale...", progress=8)
            uploaded = await _comfy_upload_image(cli, base, params["image_path"])
            _inject_source_image(workflow, uploaded)

        # 2a. Upload mask for sculptor / identity edit
        if job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_body_edit", "identity_body_zone_replace"} and params.get("mask_path"):
            await progress_cb(stage="uploading", message="Subiendo máscara a ComfyUI...", progress=12)
            mask_uploaded = await _comfy_upload_image(cli, base, params["mask_path"])
            _inject_mask(workflow, mask_uploaded)

        # 2a-b. Referencia facial (auto face)
        if job_type in {"identity_face_auto", "identity_face_reactor"}:
            server_base = params.get("_server_base", "http://127.0.0.1:8000")
            face_url = (params.get("face_ref_url") or params.get("subject_ref_url") or "").strip()
            if not face_url:
                raise RuntimeError("Cambio de rostro automático requiere referencia de rostro.")
            local_ref = await _download_ref_image(face_url, base_url=server_base)
            if not local_ref or not Path(local_ref).exists():
                raise RuntimeError("No se pudo cargar la referencia de rostro.")
            await progress_cb(
                stage="uploading",
                message="Subiendo referencia de rostro…",
                progress=10,
            )
            ref_uploaded = await _comfy_upload_image(cli, base, local_ref)
            _inject_node_image(workflow, ref_uploaded, title_keyword="face")
            meta_af = params.setdefault("_photo_meta", {})
            meta_af["face_ref_used"] = {"comfy_name": ref_uploaded, "source_url": face_url}

        # 2a-c. Referencia facial (identity edit manual — solo rostro)
        if job_type == "identity_edit":
            server_base = params.get("_server_base", "http://127.0.0.1:8000")
            subject_url = (params.get("subject_ref_url") or "").strip()
            if not subject_url:
                raise RuntimeError(
                    "Edición manual requiere referencia de rostro para retoques faciales."
                )
            local_ref = await _download_ref_image(subject_url, base_url=server_base)
            if not local_ref or not Path(local_ref).exists():
                raise RuntimeError("No se pudo cargar la referencia de rostro.")
            await progress_cb(
                stage="uploading",
                message="Subiendo referencia de rostro…",
                progress=10,
            )
            ref_uploaded = await _comfy_upload_image(cli, base, local_ref)
            _inject_node_image(workflow, ref_uploaded, title_keyword="subject")
            meta_ie = params.setdefault("_photo_meta", {})
            meta_ie["subject_ref_used"] = {
                "comfy_name": ref_uploaded,
                "source_url": subject_url,
            }

        # 2a-d. Referencia corporal (body edit — sin referencia facial)
        if job_type == "identity_body_edit":
            server_base = params.get("_server_base", "http://127.0.0.1:8000")
            body_url = (params.get("body_ref_url") or "").strip()
            if not body_url:
                raise RuntimeError("Edición corporal requiere referencia corporal.")
            if (params.get("subject_ref_url") or "").strip() or (params.get("face_ref_url") or "").strip():
                raise RuntimeError(
                    "Edición corporal no admite referencia facial. Usa «Cambiar rostro automático»."
                )
            local_ref = await _download_ref_image(body_url, base_url=server_base)
            if not local_ref or not Path(local_ref).exists():
                raise RuntimeError("No se pudo cargar la referencia corporal.")
            await progress_cb(
                stage="uploading",
                message="Subiendo referencia corporal…",
                progress=10,
            )
            ref_uploaded = await _comfy_upload_image(cli, base, local_ref)
            _inject_node_image(workflow, ref_uploaded, title_keyword="body")
            meta_be = params.setdefault("_photo_meta", {})
            meta_be["body_ref_used"] = {"comfy_name": ref_uploaded, "source_url": body_url}

        if job_type == "character_evolution":
            server_base = params.get("_server_base", "http://127.0.0.1:8000")
            ref_url = (params.get("reference_image_url") or "").strip()
            if params.get("preserve_identity") and not ref_url:
                ref_url = (params.get("image_url") or "").strip()
            if params.get("preserve_identity") and ref_url:
                local_ref = await _download_ref_image(ref_url, base_url=server_base)
                if not local_ref or not Path(local_ref).exists():
                    raise RuntimeError("No se pudo cargar la referencia de identidad.")
                await progress_cb(
                    stage="uploading",
                    message="Subiendo referencia de identidad…",
                    progress=10,
                )
                ref_uploaded = await _comfy_upload_image(cli, base, local_ref)
                _inject_node_image(workflow, ref_uploaded, title_keyword="subject")
                meta_ce = params.setdefault("_photo_meta", {})
                meta_ce["reference_image_used"] = {
                    "comfy_name": ref_uploaded,
                    "source_url": ref_url,
                }

        if job_type == "identity_body_zone_replace":
            server_base = params.get("_server_base", "http://127.0.0.1:8000")
            src_url = (params.get("source_image_url") or "").strip()
            if not src_url:
                raise RuntimeError("Reemplazar zona corporal requiere imagen fuente.")
            local_src = await _download_ref_image(src_url, base_url=server_base)
            if not local_src or not Path(local_src).exists():
                raise RuntimeError("No se pudo cargar la imagen fuente de zona.")
            await progress_cb(
                stage="uploading",
                message="Subiendo imagen fuente de zona…",
                progress=10,
            )
            src_uploaded = await _comfy_upload_image(cli, base, local_src)
            _inject_node_image(workflow, src_uploaded, title_keyword="zone")
            meta_z = params.setdefault("_photo_meta", {})
            meta_z["source_image_used"] = {"comfy_name": src_uploaded, "source_url": src_url}

        # 2b. Inject prompt(s) + LoRA(s) + model + resolution + seeds
        params.setdefault("job_type", job_type)  # expose to _inject_resolution etc.
        prompts = params.get("prompts") or [params.get("prompt", "")]
        prompts = [p for p in prompts if p and p.strip()]
        if prompts:
            _inject_prompts(workflow, prompts)
        if params.get("negative_prompt"):
            _inject_negative_prompt(workflow, params["negative_prompt"])
        _inject_resolution(workflow, params)
        _inject_model(workflow, params, models)
        _inject_loras(workflow, params)
        _adapt_unet_loaders(workflow, models, params)
        # Para flux_image: inyectar checkpoint, steps, CFG dinámicamente
        if job_type in {"flux_image", "identity_edit", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
            _inject_ipadapter_strengths(workflow, params)
            _inject_checkpoint(workflow, params, models)
            if job_type == "flux_image":
                _inject_steps_cfg(workflow, params)
        if job_type == "identity_face_auto":
            _inject_faceid_strengths(workflow, params)
            _inject_checkpoint(workflow, params, models)
        if job_type == "identity_face_reactor":
            _inject_reactor_params(workflow, params)
        if params.get("denoise_strength") is not None:
            _inject_denoise(workflow, float(params["denoise_strength"]))
        _inject_continuity_seed(workflow, params)
        _randomize_seeds(workflow, respect_fixed=True)

        # 3. Submit
        client_id = uuid.uuid4().hex
        await progress_cb(stage="queued", message="Workflow enviado a ComfyUI", progress=15)
        try:
            resp = await cli.post(f"{base}/prompt", json={"prompt": workflow, "client_id": client_id})
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            body = e.response.text[:600]
            raise RuntimeError(f"ComfyUI /prompt error {e.response.status_code}: {body}") from e
        prompt_id = resp.json().get("prompt_id")
        if not prompt_id:
            raise RuntimeError(f"ComfyUI no devolvió prompt_id: {resp.text[:300]}")

        # 4. Poll history
        # I2V VAE decode can be slow on consumer GPUs (49 frames ≈ 20-30 min)
        max_attempts = 1350 if job_type in ("i2v", "t2v", "extend") else 360  # 45 min video / 12 min otros
        last_pct = 15
        for attempt in range(max_attempts):
            await asyncio.sleep(2)
            hist = await cli.get(f"{base}/history/{prompt_id}")
            if hist.status_code == 200 and hist.json().get(prompt_id):
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                media_url = _extract_comfy_output_url(base, outputs, job_type)
                if media_url:
                    await progress_cb(stage="complete", message="ComfyUI completó", progress=100)
                    is_image_job = job_type in {"flux_image", "upscale", "sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}
                    result_key = "image_url" if is_image_job else "video_url"
                    meta_out: dict = {
                        "engine": "local_comfyui",
                        "prompt_id": prompt_id,
                        "comfyui_url": base,
                        "outputs_nodes": list(outputs.keys()),
                        "job_type": job_type,
                    }
                    from continuity_metadata import continuity_seed_from_params as _cseed_fp

                    cseed = _cseed_fp(params)
                    if cseed is not None:
                        meta_out["continuity_seed_applied"] = cseed
                    return {
                        result_key: media_url,
                        "video_url": media_url,  # compatibilidad legacy
                        "meta": meta_out,
                    }
                if data.get("status", {}).get("status_str") == "error":
                    msgs = data.get("status", {}).get("messages", [])
                    raise RuntimeError(f"ComfyUI error: {msgs}")

            try:
                q = await cli.get(f"{base}/queue")
                if q.status_code == 200:
                    qd = q.json()
                    running = len(qd.get("queue_running", []))
                    pending = len(qd.get("queue_pending", []))
                    last_pct = min(90, last_pct + 1)
                    await progress_cb(
                        stage="processing",
                        message=f"Generando · cola: {running} en curso, {pending} pendientes",
                        progress=last_pct,
                    )
            except Exception:
                pass

    limit = "45 min" if job_type == "i2v" else "12 min"
    raise RuntimeError(f"Timeout esperando ComfyUI ({limit} sin salida)")


async def _fetch_models(cli: httpx.AsyncClient, base: str) -> dict:
    """Fetch available model lists in parallel (LoRA + Unet + GGUF unet + checkpoints)."""
    out = {"diffusion_models": [], "gguf_unets": [], "loras": [], "checkpoints": []}
    queries = {
        "diffusion_models": ("UNETLoader", "unet_name"),
        "gguf_unets":       ("UnetLoaderGGUF", "unet_name"),
        "loras":            ("LoraLoader", "lora_name"),
        "checkpoints":      ("CheckpointLoaderSimple", "ckpt_name"),
    }
    for key, (node_cls, input_key) in queries.items():
        try:
            r = await cli.get(f"{base}/object_info/{node_cls}")
            if r.status_code == 200:
                vals = r.json().get(node_cls, {}).get("input", {}).get("required", {}).get(input_key, [[]])[0]
                if isinstance(vals, list):
                    out[key] = vals
        except Exception:
            continue
    return out


def _adapt_unet_loaders(workflow: dict, models: dict, params: dict) -> None:
    """If the workflow uses UnetLoaderGGUF nodes pointing to files not on disk,
    swap them in-place to UNETLoader using the user's safetensors equivalents.

    Strategy:
      - For each UnetLoaderGGUF node: read its title (HIGH / LOW / single)
      - Pick the best matching diffusion_models file by name keywords
      - If user has explicit overrides in params['unet_high']/['unet_low']/['unet'], use them
      - Replace class_type to UNETLoader and inputs to {unet_name, weight_dtype}
    """
    gguf_unets = models.get("gguf_unets", []) or []
    diffusion_models = models.get("diffusion_models", []) or []

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct != "UnetLoaderGGUF":
            continue
        current = node.get("inputs", {}).get("unet_name", "")
        title = (node.get("_meta", {}).get("title", "") or "").lower()

        # If the referenced GGUF already exists on user's disk, keep it
        if current and current in gguf_unets:
            continue

        # Find role: high noise / low noise / single
        role = "high" if "high" in title else "low" if "low" in title else "single"
        chosen = _pick_diffusion_model(diffusion_models, role, params)
        if not chosen:
            # No replacement found — leave as-is so error from ComfyUI is descriptive
            continue

        node["class_type"] = "UNETLoader"
        node["inputs"] = {"unet_name": chosen, "weight_dtype": params.get("weight_dtype", "default")}
        logger.info("Adapted UnetLoaderGGUF[%s] → UNETLoader(%s) [role=%s]",
                    node.get("_meta", {}).get("title", "?"), chosen, role)


def _pick_diffusion_model(diffusion_models: list[str], role: str, params: dict) -> Optional[str]:
    """Pick a Wan-family model from diffusion_models matching the role.

    role ∈ {"high", "low", "single"}. Explicit overrides via params win.
    """
    if role == "high" and params.get("unet_high"):
        return params["unet_high"]
    if role == "low" and params.get("unet_low"):
        return params["unet_low"]
    if params.get("unet"):
        return params["unet"]

    # Auto-detection by filename keywords
    def score(name: str) -> int:
        n = name.lower()
        s = 0
        if role == "high" and "high" in n:
            s += 100
        if role == "low" and "low" in n:
            s += 100
        if role == "single" and ("ti2v" in n or "5b" in n):
            s += 50
        if "wan2.2" in n or "wan22" in n:
            s += 30
        if "t2v" in n or "i2v" in n or "ti2v" in n:
            s += 10
        if "fun_camera" in n or "animate" in n or "fun_control" in n or "fun_inpaint" in n:
            s -= 30
        # Prefer smaller variants for typical 8GB cards
        if "5b" in n:
            s += 5
        if "fp8" in n:
            s += 3
        if "bf16" in n:
            s += 1
        return s

    if not diffusion_models:
        return None
    ranked = sorted(diffusion_models, key=score, reverse=True)
    best = ranked[0]
    return best if score(best) > 0 else (ranked[0] if ranked else None)


async def _comfy_upload_image(cli: httpx.AsyncClient, base: str, local_path: str) -> str:
    """Sube imagen o vídeo al directorio input/ de ComfyUI."""
    src = Path(local_path)
    if not src.is_file():
        raise FileNotFoundError(f"Archivo no encontrado: {local_path}")
    if src.stat().st_size < 256:
        raise ValueError(
            f"Archivo demasiado pequeño ({src.stat().st_size} bytes): {src.name}. "
            "Sube un vídeo/imagen válido."
        )
    fname = src.name
    suffix = src.suffix.lower()
    is_video = suffix in {".mp4", ".webm", ".mov", ".avi", ".mkv", ".m4v", ".gif"}

    # Vídeos: copia directa a input/ (más fiable que upload/image para OpenCV)
    if is_video:
        import shutil
        comfy_input = Path(base.replace("http://127.0.0.1:8188", "").replace("http://localhost:8188", ""))
        # Resolver ruta input de ComfyUI desde env o ruta portable por defecto
        input_dir = Path(os.environ.get("COMFYUI_INPUT_DIR", r"D:\ComfyUI_Portable\ComfyUI\input"))
        if not input_dir.is_dir():
            input_dir = Path(__file__).resolve().parents[2] / "ComfyUI" / "input"
        dest = input_dir / fname
        shutil.copy2(src, dest)
        return fname

    with open(local_path, "rb") as fh:
        files = {"image": (fname, fh, "application/octet-stream")}
        data = {"overwrite": "true"}
        r = await cli.post(f"{base}/upload/image", files=files, data=data)
        r.raise_for_status()
    return r.json().get("name", fname)


def _extract_video_url(base: str, outputs: dict) -> str:
    return _extract_comfy_output_url(base, outputs, "i2v")


def _extract_comfy_output_url(base: str, outputs: dict, job_type: str) -> str:
    """Extrae URL view de ComfyUI (vídeo o imagen según job)."""
    prefer_image = job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution", "flux_image", "upscale"}
    image_ext = (".png", ".jpg", ".jpeg", ".webp")
    video_ext = (".mp4", ".webm", ".mov", ".gif", ".avi", ".m4v")
    found_image = ""
    found_video = ""
    for _node_id, out in outputs.items():
        for key in ("gifs", "videos", "images"):
            for f in out.get(key) or []:
                if not isinstance(f, dict) or not f.get("filename"):
                    continue
                fn = f["filename"].lower()
                url = (
                    f"{base}/view?filename={f['filename']}"
                    f"&subfolder={f.get('subfolder', '')}&type={f.get('type', 'output')}"
                )
                if fn.endswith(image_ext):
                    found_image = found_image or url
                elif fn.endswith(video_ext) or key in ("gifs", "videos"):
                    found_video = found_video or url
                elif key == "images":
                    found_image = found_image or url
    if prefer_image:
        return found_image or found_video
    return found_video or found_image


# ---------------------------------------------------------------------------
# Continuity video reference (7E — sin tocar workflows; slot secundario si existe)
# ---------------------------------------------------------------------------

async def _apply_continuity_video_reference(
    cli: httpx.AsyncClient,
    base: str,
    workflow: dict,
    params: dict,
    job_type: str,
    progress_cb,
) -> None:
    from continuity_metadata import (
        append_continuity_video_prompt_hint,
        continuity_reference_url_from_params,
        mark_continuity_video_reference,
        workflow_has_secondary_image_slot,
    )

    cref = continuity_reference_url_from_params(params)
    if not cref:
        return

    origin = (params.get("_continuity_video_origin") or job_type or "").strip()

    if origin == "extend":
        append_continuity_video_prompt_hint(params, job_type="extend")
        return

    if job_type == "t2v":
        mark_continuity_video_reference(
            params,
            "t2v",
            applied=False,
            mode="metadata_only",
            warning="T2V sin slot de imagen; continuidad en metadata y prompt",
        )
        append_continuity_video_prompt_hint(params, job_type="t2v")
        return

    if job_type != "i2v":
        return

    if workflow_has_secondary_image_slot(workflow):
        server_base = params.get("_server_base", "http://127.0.0.1:8000")
        local = await _download_ref_image(cref, base_url=server_base)
        if local and Path(local).exists():
            await progress_cb(
                stage="uploading",
                message="Subiendo referencia de continuidad (secundaria)...",
                progress=9,
            )
            uploaded = await _comfy_upload_image(cli, base, local)
            _inject_ref_image(workflow, uploaded)
            mark_continuity_video_reference(params, "i2v", applied=True, mode="secondary_ref")
        else:
            mark_continuity_video_reference(
                params,
                "i2v",
                applied=False,
                mode="skipped_missing_dependency",
                warning="No se pudo obtener la imagen de referencia de continuidad",
            )
    else:
        mark_continuity_video_reference(
            params,
            "i2v",
            applied=False,
            mode="skipped_no_slot",
            warning="Workflow I2V sin nodo LoadImage de referencia secundaria",
        )

    append_continuity_video_prompt_hint(params, job_type="i2v")


# ---------------------------------------------------------------------------
# Workflow mutation helpers
# ---------------------------------------------------------------------------

def _inject_source_image(workflow: dict, filename: str) -> None:
    """LoadImage de entrada (no el nodo de máscara ni de referencia)."""
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "LoadImage":
            continue
        title = (node.get("_meta", {}).get("title", "") or "").lower()
        if "mask" not in title and "reference" not in title and "ref" not in title:
            node["inputs"]["image"] = filename


def _inject_ref_image(workflow: dict, filename: str) -> None:
    """Inyecta imagen de referencia en el nodo LoadImage marcado como 'Reference' (legacy)."""
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "LoadImage":
            continue
        title = (node.get("_meta", {}).get("title", "") or "").lower()
        if "reference" in title or "ref" in title:
            node["inputs"]["image"] = filename
            return


def _inject_node_image(workflow: dict, filename: str, title_keyword: str) -> None:
    """Inyecta una imagen en el nodo LoadImage cuyo título contiene title_keyword.

    Usado para referencias multi-tipo:
      title_keyword='subject' → "Reference Subject"
      title_keyword='pose'    → "Reference Pose"
      title_keyword='style'   → "Reference Style"
    """
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "LoadImage":
            continue
        title = (node.get("_meta", {}).get("title", "") or "").lower()
        if title_keyword.lower() in title:
            node["inputs"]["image"] = filename
            return


async def _download_ref_image(ref_url: str, base_url: str = "http://127.0.0.1:8000") -> Optional[str]:
    """Descarga o localiza una imagen de referencia y devuelve el path local.

    ref_url puede ser:
    - URL relativa /static/uploads/xxx.png → busca en disco directamente
    - URL absoluta http://... → descarga temporal
    """
    import tempfile
    if not ref_url:
        return None

    # Ruta estática local
    if ref_url.startswith("/static/uploads/"):
        fname = ref_url.split("/")[-1]
        local = Path(__file__).parent / "static" / "uploads" / fname
        if local.exists():
            return str(local)

    # URL absoluta
    if ref_url.startswith("http"):
        try:
            async with httpx.AsyncClient(timeout=30.0) as cli:
                r = await cli.get(ref_url)
                if r.status_code == 200:
                    suffix = Path(ref_url.split("?")[0]).suffix or ".png"
                    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                    tmp.write(r.content)
                    tmp.close()
                    return tmp.name
        except Exception as e:
            logger.warning("No se pudo descargar referencia %s: %s", ref_url, e)

    return None


def _inject_image(workflow: dict, filename: str) -> None:
    _inject_source_image(workflow, filename)


def _inject_mask(workflow: dict, filename: str) -> None:
    """Point the mask LoadImage node (title contains 'mask') to the uploaded mask file."""
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        title = (node.get("_meta", {}).get("title", "") or "").lower()
        if ct == "LoadImage" and "mask" in title:
            node["inputs"]["image"] = filename
            return


def _inject_negative_prompt(workflow: dict, neg: str) -> None:
    if not neg:
        return
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct == "WanVideoTextEncode" and "negative_prompt" in node.get("inputs", {}):
            node["inputs"]["negative_prompt"] = neg
        elif ct == "CLIPTextEncode":
            title = (node.get("_meta", {}).get("title", "") or "").lower()
            if "negative" in title:
                node["inputs"]["text"] = neg


def _inject_denoise(workflow: dict, strength: float) -> None:
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        inp = node.get("inputs", {})
        if "denoise_strength" in inp:
            inp["denoise_strength"] = strength
        if "denoise" in inp:
            inp["denoise"] = strength


def _inject_video(workflow: dict, filename: str) -> None:
    for node in workflow.values():
        if isinstance(node, dict) and node.get("class_type") in {"VHS_LoadVideo", "LoadVideo", "VHS_LoadVideoPath"}:
            node["inputs"]["video"] = filename


def _inject_prompts(workflow: dict, prompts: list[str]) -> None:
    """Inject prompts into BOTH old CLIPTextEncode positives AND WanVideoTextEncode.

    For multi-scene prompts: joins with newlines as a single positive prompt
    (WanVideoTextEncode takes a single string). The previous per-scene routing
    was specific to selfitcamera's PainterLongVideo node.
    """
    full = "\n".join(p for p in prompts if p and p.strip())
    if not full:
        return

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct == "WanVideoTextEncode":
            node["inputs"]["positive_prompt"] = full
        elif ct == "CLIPTextEncode":
            title = (node.get("_meta", {}).get("title", "") or "").lower()
            if "negative" not in title:
                node["inputs"]["text"] = full


def _probe_video_dimensions(path: str) -> tuple[int, int] | None:
    """Lee ancho/alto del vídeo para alinear VACE + LoadVideo en extend."""
    import subprocess

    try:
        import cv2
        cap = cv2.VideoCapture(path)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        cap.release()
        if w > 0 and h > 0:
            return ((w // 16) * 16, (h // 16) * 16)
    except Exception:
        pass
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height", "-of", "json", path,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode == 0:
            data = json.loads(r.stdout)
            streams = data.get("streams") or []
            if streams:
                w = int(streams[0].get("width") or 0)
                h = int(streams[0].get("height") or 0)
                if w > 0 and h > 0:
                    return ((w // 16) * 16, (h // 16) * 16)
    except Exception:
        logger.debug("ffprobe no disponible para %s", path)
    return (832, 480)


def _wan_video_resize_wh(generation_width: int, generation_height: int) -> tuple[int, int]:
    """Pixel size that WanVideoImageResizeToClosest actually outputs (same formula as the node)."""
    import math

    max_area = max(1, int(generation_width) * int(generation_height))
    aspect_ratio = generation_height / max(1, generation_width)
    lat_h = round(math.sqrt(max_area * aspect_ratio) // 8 // 2 * 2)
    lat_w = round(math.sqrt(max_area / aspect_ratio) // 8 // 2 * 2)
    return int(lat_w * 8), int(lat_h * 8)


def _inject_resolution(workflow: dict, params: dict) -> None:
    """Map UI resolution (384/512/720/1024) to width/height honouring aspect ratio.

    Wan 2.2 native is 832x480 (16:9). We snap to multiples of 16.
    """
    forced = params.get("_force_video_wh")
    # Extend: VACE + VAE tiled encoding are stable at Wan 5B native (832×480).
    if params.get("job_type") == "extend":
        w, h = 832, 480
    elif forced and len(forced) == 2:
        w, h = int(forced[0]), int(forced[1])
    else:
        w = h = 0
    ar = params.get("aspect_ratio", "16:9")
    short_side = int(params.get("resolution", 480))
    # Wan's 5B native is 480p; we clamp the short side accordingly
    if short_side > 720:
        short_side = 720
    seconds = int(params.get("seconds_per_scene", 2))
    # Wan uses ~16 fps, 33 frames ≈ 2s; 49 ≈ 3s; 65 ≈ 4s
    num_frames = {1: 17, 2: 33, 3: 49, 4: 65, 5: 81}.get(seconds, 33)

    ratio_map = {
        "1:1":   (1, 1),
        "16:9":  (16, 9),
        "9:16":  (9, 16),
        "4:3":   (4, 3),
        "auto":  (16, 9),
    }
    if not w or not h:
        rw, rh = ratio_map.get(ar, (16, 9))
        if rw >= rh:
            h = short_side
            w = int(round(short_side * rw / rh))
        else:
            w = short_side
            h = int(round(short_side * rh / rw))
        w = (w // 16) * 16
        h = (h // 16) * 16

    # I2V/Extend: ResizeToClosest snaps to latent grid (e.g. 832×480 → 832×464).
    # EmptyEmbeds must use the same W×H as the resized image or WanVideoSampler seq_len mismatches.
    uses_wan_resize = any(
        isinstance(n, dict) and n.get("class_type") == "WanVideoImageResizeToClosest"
        for n in workflow.values()
    )
    if uses_wan_resize:
        w, h = _wan_video_resize_wh(w, h)

    # Sculptor = image inpaint, always 1 frame — don't override num_frames
    is_sculptor = params.get("job_type") == "sculptor" or params.get("_sculptor_mode")

    # flux_image (SDXL): inject explicit width/height into EmptyLatentImage canvas.
    # _inject_resolution normally targets Wan video nodes only, so SDXL photos were
    # always rendered at the workflow default (1024×1024) regardless of aspect ratio.
    if params.get("job_type") == "flux_image":
        px_w = int(params.get("width") or 0)
        px_h = int(params.get("height") or 0)
        if px_w >= 256 and px_h >= 256:
            for node in workflow.values():
                if isinstance(node, dict) and node.get("class_type") == "EmptyLatentImage":
                    inp = node.setdefault("inputs", {})
                    if not isinstance(inp.get("width"), list):
                        inp["width"] = (px_w // 8) * 8
                    if not isinstance(inp.get("height"), list):
                        inp["height"] = (px_h // 8) * 8
                    logger.info("flux_image EmptyLatentImage canvas → %dx%d", inp["width"], inp["height"])

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct in {"WanVideoImageToVideoEncode", "WanVideoEmptyEmbeds",
                  "WanVideoVACEEncode", "WanVideoImageClipEncode",
                  "WanVideoImageResizeToClosest"}:
            inp = node.setdefault("inputs", {})
            # Only overwrite if the value is a plain number (not a node link)
            if "width" in inp and not isinstance(inp["width"], list):
                inp["width"] = w
            if "height" in inp and not isinstance(inp["height"], list):
                inp["height"] = h
            if "num_frames" in inp and not is_sculptor:
                inp["num_frames"] = num_frames
            if "generation_width" in inp and not isinstance(inp["generation_width"], list):
                inp["generation_width"] = w
            if "generation_height" in inp and not isinstance(inp["generation_height"], list):
                inp["generation_height"] = h

    # Extend: VHS_LoadVideo debe usar las mismas dimensiones que WanVideoVACEEncode
    if params.get("job_type") == "extend":
        vace_wh = None
        for node in workflow.values():
            if isinstance(node, dict) and node.get("class_type") == "WanVideoVACEEncode":
                inp = node.get("inputs", {})
                vw, vh = inp.get("width"), inp.get("height")
                if isinstance(vw, int) and isinstance(vh, int):
                    vace_wh = (vw, vh)
                    break
        if vace_wh:
            for node in workflow.values():
                if isinstance(node, dict) and node.get("class_type") == "VHS_LoadVideo":
                    inp = node.setdefault("inputs", {})
                    inp["custom_width"] = vace_wh[0]
                    inp["custom_height"] = vace_wh[1]
                    if "frame_load_cap" in inp:
                        nf = num_frames
                        inp["frame_load_cap"] = nf


def _inject_model(workflow: dict, params: dict, models: dict) -> None:
    """If user passed unet/unet_high override, point WanVideoModelLoader to it.

    Falls back to the workflow's default model. If that default isn't in the
    user's diffusion_models list, picks `wan2.2_ti2v_5B_fp16` if present.
    """
    override = params.get("unet") or params.get("unet_high")
    diffusion_models = models.get("diffusion_models", []) or []

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") != "WanVideoModelLoader":
            continue
        inp = node.setdefault("inputs", {})
        current = inp.get("model", "")
        target = override or current
        # If target isn't on disk, fall back to ti2v_5B or first available
        if target not in diffusion_models and diffusion_models:
            preferred = next((m for m in diffusion_models if "ti2v_5b" in m.lower() or "ti2v" in m.lower()), None)
            target = preferred or diffusion_models[0]
        if target:
            inp["model"] = target


def _resolve_lora_comfy_name(lora_name: str) -> str:
    """Resolve a bare filename to the ComfyUI-relative path.

    ComfyUI requires the path relative to its loras root (e.g.
    'estilos/fotografia/Estilo_Foto_CyberRealistic_XL.safetensors').
    When the frontend sends just a filename we look it up in the
    GENESIS_LORA_SCAN_DIRS to find the full relative path.
    """
    if not lora_name or lora_name.lower() == "none":
        return lora_name
    # Already contains a path component — use as-is
    if "/" in lora_name or "\\" in lora_name:
        return lora_name
    # Bare filename: search every scan dir for it
    scan_dirs_raw = os.environ.get("GENESIS_LORA_SCAN_DIRS", "")
    scan_dirs = [d.strip() for d in scan_dirs_raw.split(";") if d.strip()]
    for d in scan_dirs:
        root = Path(d)
        if not root.exists():
            continue
        for f in root.rglob(lora_name):
            if f.name.lower() == lora_name.lower():
                rel = f.relative_to(root)
                rel_str = str(rel)  # Keep OS path separators (backslash on Windows)
                # Only return a subpath if there IS a subdirectory
                if os.sep in rel_str:
                    logger.debug("Resolved LoRA '%s' -> '%s'", lora_name, rel_str)
                    return rel_str
                # File is at root of that scan dir — just the filename is fine
                return lora_name
    return lora_name


def _inject_loras(workflow: dict, params: dict) -> None:
    """Inject LoRAs into workflow nodes.

    Priority order:
      1. WanVideoLoraSelectMulti  (Wan video, up to 5)
      2. WanVideoLoraSelect       (Wan video, single)
      3. LoraLoader               (SDXL/flux_image workflows)
    If no LoRA is selected, sets lora_name='none' so the node is a pass-through.
    """
    loras_list = params.get("loras")
    if not loras_list:
        if params.get("lora_name") and params["lora_name"] not in ("", "none"):
            loras_list = [{"name": _resolve_lora_comfy_name(params["lora_name"]),
                           "strength": float(params.get("lora_strength", 1.0))}]

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct == "WanVideoLoraSelectMulti":
            inp = node.setdefault("inputs", {})
            for i in range(5):
                if loras_list and i < len(loras_list):
                    inp[f"lora_{i}"] = loras_list[i]["name"]
                    inp[f"strength_{i}"] = float(loras_list[i].get("strength", 1.0))
                else:
                    inp[f"lora_{i}"] = "none"
                    inp[f"strength_{i}"] = 1.0
            return
        if ct == "WanVideoLoraSelect":
            if loras_list:
                node["inputs"]["lora"] = loras_list[0]["name"]
                node["inputs"]["strength"] = float(loras_list[0].get("strength", 1.0))
            return
        if ct == "LoraLoader":
            inp = node.setdefault("inputs", {})
            if loras_list:
                inp["lora_name"] = loras_list[0]["name"]
                s = float(loras_list[0].get("strength", 1.0))
                inp["strength_model"] = s
                inp["strength_clip"] = s
            # Si no hay loras_list, NO tocar el nodo — el workflow flux_image.json
            # no tiene LoraLoader, y flux_image_lora.json solo se usa cuando hay LoRA.
            return



def _inject_continuity_seed(workflow: dict, params: dict) -> int | None:
    """Fija KSampler/WanVideoSampler seed desde params.continuity.seed (7C-1)."""
    from continuity_metadata import continuity_seed_from_params

    seed = continuity_seed_from_params(params)
    if seed is None:
        return None
    applied = 0
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        inp = node.get("inputs")
        if not isinstance(inp, dict) or "seed" not in inp:
            continue
        inp["seed"] = seed
        applied += 1
    if applied:
        logger.info("continuity seed %s → %d workflow node(s)", seed, applied)
    else:
        logger.warning("continuity seed %s ignored: no seed slot in workflow", seed)
    return seed if applied else None


def _randomize_seeds(workflow: dict, *, respect_fixed: bool = False) -> None:
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        inp = node.get("inputs", {})
        if "Seed" in ct or "seed" in inp:
            cur = inp.get("seed")
            if respect_fixed and cur not in (-1, 0, None):
                continue
            if cur in (-1, 0, None):
                inp["seed"] = random.randint(1, 2**31 - 1)


# Quality presets for flux_image (SDXL photo)
_PHOTO_QUALITY_PRESETS = {
    "fast":    {"steps": 8,  "cfg": 3.0, "sampler_name": "dpmpp_sde",   "scheduler": "karras"},
    "quality": {"steps": 28, "cfg": 6.5, "sampler_name": "dpmpp_2m",    "scheduler": "karras"},
    "ultra":   {"steps": 45, "cfg": 7.0, "sampler_name": "dpmpp_2m_sde","scheduler": "karras"},
}

_PHOTO_REALISTIC_CHECKPOINTS = [
    "juggernaut-xl_v9",
    "juggernautxl_version6",
    "epicrealism",
    "realisticvision",
    "dreamshaper",
]


def _inject_ipadapter_strengths(workflow: dict, params: dict) -> None:
    """Inyecta subject_strength / pose_strength en nodos IP-Adapter del workflow."""
    sub = params.get("subject_strength")
    pose = params.get("pose_strength")
    applied: dict[str, float] = {}

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        inp = node.setdefault("inputs", {})

        if ct == "easy ipadapterApply" or ("ipadapter" in title and "subject" in title):
            if sub is not None:
                w = max(0.1, min(1.5, float(sub)))
                inp["weight"] = w
                applied["identity"] = w
        if ct == "easy ipadapterStyleComposition" or ("composition" in title and "pose" in title):
            if pose is not None:
                w = max(0.1, min(1.5, float(pose)))
                inp["weight_composition"] = w
                applied["composition"] = w

    if applied:
        meta = params.setdefault("_photo_meta", {})
        meta["ipadapter_strengths_applied"] = applied
        logger.info("flux_image ipadapter strengths %s", applied)


def _inject_faceid_strengths(workflow: dict, params: dict) -> None:
    """Inyecta subject_strength en IPAdapterFaceID (weight + weight_faceidv2)."""
    sub = params.get("subject_strength")
    if sub is None:
        return
    w = max(0.2, min(1.2, float(sub)))
    w_fid = max(0.4, min(1.5, float(sub) * 1.1))
    applied = False
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "IPAdapterFaceID":
            continue
        inp = node.setdefault("inputs", {})
        inp["weight"] = w
        inp["weight_faceidv2"] = w_fid
        applied = True
    if applied:
        meta = params.setdefault("_photo_meta", {})
        meta["faceid_strengths_applied"] = {"weight": w, "weight_faceidv2": w_fid}
        meta["node_used"] = "IPAdapterFaceID"
        logger.info("identity_face_auto faceid strengths weight=%s faceidv2=%s", w, w_fid)


def _inject_reactor_params(workflow: dict, params: dict) -> None:
    """Inyecta índices de rostro y restauración opcional en ReActorFaceSwap."""
    restore = (params.get("face_restore_model") or "").strip()
    if not restore and (params.get("refine_face") or params.get("face_restore_enhance")):
        restore = (params.get("_refine_model") or "codeformer-v0.1.0.pth").strip()
    if not restore:
        restore = "none"
    inp_faces = str(params.get("input_faces_index") or "0").strip() or "0"
    src_faces = str(params.get("source_faces_index") or "0").strip() or "0"
    restore_visibility = params.get("face_restore_visibility")
    codeformer_weight = params.get("codeformer_weight")
    applied = False
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "ReActorFaceSwap":
            continue
        inp = node.setdefault("inputs", {})
        inp["input_faces_index"] = inp_faces
        inp["source_faces_index"] = src_faces
        if restore and restore != "none":
            inp["face_restore_model"] = restore
            if restore_visibility is not None:
                inp["face_restore_visibility"] = float(restore_visibility)
            if codeformer_weight is not None:
                inp["codeformer_weight"] = float(codeformer_weight)
        elif restore == "none":
            inp["face_restore_model"] = "none"
        applied = True
    if applied:
        meta = params.setdefault("_photo_meta", {})
        meta["reactor_params_applied"] = {
            "input_faces_index": inp_faces,
            "source_faces_index": src_faces,
            "face_restore_model": restore,
            "face_restore_visibility": restore_visibility,
            "codeformer_weight": codeformer_weight,
        }
        meta["node_used"] = "ReActor"
        logger.info(
            "identity_face_reactor params input_idx=%s source_idx=%s restore=%s",
            inp_faces,
            src_faces,
            restore,
        )


def _inject_checkpoint(workflow: dict, params: dict, models: dict) -> None:
    """Inyecta el checkpoint elegido por el usuario en CheckpointLoaderSimple.

    Prioridad:
      1. params['checkpoint'] — selección explícita del usuario
      2. quality_mode == 'fast' → preferir dreamshaperXL_lightningDPMSDE (rápido)
      3. quality_mode == 'quality'/'ultra' → preferir Juggernaut XL v9 / EpicRealism
      4. Deja el default del workflow intacto si nada disponible
    """
    explicit = (params.get("checkpoint") or "").strip()
    profile_hint = (params.get("_profile_checkpoint_hint") or "").strip().lower()
    checkpoints = models.get("checkpoints", []) or []
    quality_mode = params.get("quality_mode", "quality")

    target = ""

    _HINT_KEYWORDS = {
        "realvis": ["realvisxl", "realvis"],
        "dreamshaper": ["lightningdpmsde", "lightning", "dreamshaper"],
        "juggernaut": ["juggernaut-xl_v9", "juggernautxl_v9", "juggernaut_v9", "juggernaut"],
    }

    # Selección explícita del usuario
    if explicit:
        if explicit in checkpoints:
            target = explicit
        else:
            for c in checkpoints:
                if explicit.lower() in c.lower():
                    target = c
                    break

    if not target and profile_hint in _HINT_KEYWORDS:
        for kw in _HINT_KEYWORDS[profile_hint]:
            for c in checkpoints:
                if kw in c.lower():
                    target = c
                    break
            if target:
                break

    if not target:
        if quality_mode == "fast":
            # Modo rápido: Lightning o DreamShaper turbo
            fast_kws = ["lightningdpmsde", "lightning", "dreamshaper", "turbo"]
            for kw in fast_kws:
                for c in checkpoints:
                    if kw in c.lower():
                        target = c
                        break
                if target:
                    break
        else:
            # Modos quality/ultra: Juggernaut v9 > EpicRealism > cualquier no-Lightning
            priority_kws = ["juggernaut-xl_v9", "juggernautxl_v9", "juggernaut_v9",
                            "epicrealism", "juggernaut"]
            for kw in priority_kws:
                for c in checkpoints:
                    if kw in c.lower():
                        target = c
                        break
                if target:
                    break
            if not target:
                non_lightning = [c for c in checkpoints
                                 if "lightning" not in c.lower() and "turbo" not in c.lower()]
                if non_lightning:
                    target = non_lightning[0]

    if target:
        for node in workflow.values():
            if isinstance(node, dict) and node.get("class_type") == "CheckpointLoaderSimple":
                node["inputs"]["ckpt_name"] = target
                logger.info("flux_image checkpoint mode=%s → %s", quality_mode, target)
                break


def _inject_steps_cfg(workflow: dict, params: dict) -> None:
    """Inyecta steps, CFG, sampler y scheduler en KSampler según quality_mode o valores explícitos."""
    quality_mode = params.get("quality_mode", "quality")
    preset = _PHOTO_QUALITY_PRESETS.get(quality_mode, _PHOTO_QUALITY_PRESETS["quality"])

    steps = int(params.get("steps") or preset["steps"])
    cfg   = float(params.get("cfg")   or preset["cfg"])
    sampler    = params.get("sampler_name") or preset["sampler_name"]
    scheduler  = params.get("scheduler")    or preset["scheduler"]

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "KSampler":
            inp = node.setdefault("inputs", {})
            inp["steps"] = steps
            inp["cfg"]   = cfg
            inp["sampler_name"] = sampler
            inp["scheduler"]    = scheduler
            logger.info("flux_image KSampler steps=%d cfg=%.1f sampler=%s scheduler=%s",
                        steps, cfg, sampler, scheduler)
            break
