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
    logger.info("Generation job_type=%s mode=%s", job_type, mode)

    if mode == "local_comfyui" and not (config.comfyui_url or "").strip():
        raise RuntimeError(
            "Motor local_comfyui activo pero falta COMFYUI_URL. "
            "Configúralo en Ajustes → Motor (ComfyUI local) o variable de entorno COMFYUI_URL."
        )

    if mode == "hf_space":
        if job_type == "sculptor":
            raise RuntimeError(
                "Escultor requiere motor local_comfyui (ComfyUI + workflow sculptor.json). "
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

    if mode == "local_comfyui":
        return await _generate_comfyui(job_type, params, progress_cb)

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
    # Omni-Video-Factory /_submit_i2v: (status, {video: path}, …)
    if isinstance(result, (list, tuple)) and len(result) >= 2:
        preferred = _hf_coerce_media_path(result[1])
        if preferred:
            return preferred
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
        raw_preview = repr(result)[:600]
        meta["hint"] = raw_preview
        logger.error("HF sin URL de vídeo reconocible. summary=%s", _hf_response_summary(result))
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

async def _generate_comfyui(job_type: str, params: dict, progress_cb) -> dict:
    base = config.comfyui_url
    if not base:
        raise RuntimeError("COMFYUI_URL no configurado")

    template_path = Path(__file__).parent / "workflows" / f"{job_type}.json"
    if not template_path.exists():
        raise FileNotFoundError(f"Workflow template no encontrado: {template_path}")
    workflow = json.loads(template_path.read_text())
    # Remove _comment field if present (ComfyUI rejects unknown keys)
    workflow.pop("_comment", None)

    async with httpx.AsyncClient(timeout=120.0) as cli:
        models = await _fetch_models(cli, base)

        # 1. Upload media to ComfyUI input/
        if job_type in {"i2v", "sculptor"} and params.get("image_path"):
            await progress_cb(stage="uploading", message="Subiendo imagen a ComfyUI...", progress=8)
            uploaded = await _comfy_upload_image(cli, base, params["image_path"])
            _inject_source_image(workflow, uploaded)
        if job_type == "extend" and params.get("video_path"):
            await progress_cb(stage="uploading", message="Subiendo video a ComfyUI...", progress=10)
            uploaded = await _comfy_upload_image(cli, base, params["video_path"])
            _inject_video(workflow, uploaded)

        # 2a. Upload mask for sculptor
        if job_type == "sculptor" and params.get("mask_path"):
            await progress_cb(stage="uploading", message="Subiendo máscara a ComfyUI...", progress=12)
            mask_uploaded = await _comfy_upload_image(cli, base, params["mask_path"])
            _inject_mask(workflow, mask_uploaded)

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
        if params.get("denoise_strength") is not None:
            _inject_denoise(workflow, float(params["denoise_strength"]))
        _randomize_seeds(workflow)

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
        max_attempts = 1350 if job_type == "i2v" else 360  # 45 min / 12 min
        last_pct = 15
        for attempt in range(max_attempts):
            await asyncio.sleep(2)
            hist = await cli.get(f"{base}/history/{prompt_id}")
            if hist.status_code == 200 and hist.json().get(prompt_id):
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                video_url = _extract_comfy_output_url(base, outputs, job_type)
                if video_url:
                    await progress_cb(stage="complete", message="ComfyUI completó", progress=100)
                    return {"video_url": video_url,
                            "meta": {"engine": "local_comfyui", "prompt_id": prompt_id,
                                     "comfyui_url": base, "outputs_nodes": list(outputs.keys())}}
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
    fname = Path(local_path).name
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
    prefer_image = job_type == "sculptor"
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
# Workflow mutation helpers
# ---------------------------------------------------------------------------

def _inject_source_image(workflow: dict, filename: str) -> None:
    """LoadImage de entrada (no el nodo de máscara)."""
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "LoadImage":
            continue
        title = (node.get("_meta", {}).get("title", "") or "").lower()
        if "mask" not in title:
            node["inputs"]["image"] = filename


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


def _inject_resolution(workflow: dict, params: dict) -> None:
    """Map UI resolution (384/512/720/1024) to width/height honouring aspect ratio.

    Wan 2.2 native is 832x480 (16:9). We snap to multiples of 16.
    """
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
    rw, rh = ratio_map.get(ar, (16, 9))
    if rw >= rh:
        h = short_side
        w = int(round(short_side * rw / rh))
    else:
        w = short_side
        h = int(round(short_side * rh / rw))
    # Snap to /16
    w = (w // 16) * 16
    h = (h // 16) * 16

    # Sculptor = image inpaint, always 1 frame — don't override num_frames
    is_sculptor = params.get("job_type") == "sculptor" or params.get("_sculptor_mode")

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


def _inject_loras(workflow: dict, params: dict) -> None:
    """Inject up to 5 LoRAs into WanVideoLoraSelectMulti (preferred)
    or fall back to a single WanVideoLoraSelect / LoraLoader.
    """
    loras_list = params.get("loras")  # optional list of {name, strength}
    if not loras_list:
        if params.get("lora_name"):
            loras_list = [{"name": params["lora_name"],
                           "strength": float(params.get("lora_strength", 1.0))}]
    if not loras_list:
        return

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct == "WanVideoLoraSelectMulti":
            inp = node.setdefault("inputs", {})
            for i in range(5):
                if i < len(loras_list):
                    inp[f"lora_{i}"] = loras_list[i]["name"]
                    inp[f"strength_{i}"] = float(loras_list[i].get("strength", 1.0))
                else:
                    inp[f"lora_{i}"] = "none"
                    inp[f"strength_{i}"] = 1.0
            return
        if ct == "WanVideoLoraSelect":
            node["inputs"]["lora"] = loras_list[0]["name"]
            node["inputs"]["strength"] = float(loras_list[0].get("strength", 1.0))
            return
        if "LoraLoader" in ct:
            inp = node.setdefault("inputs", {})
            inp["lora_name"] = loras_list[0]["name"]
            s = float(loras_list[0].get("strength", 1.0))
            for k in ("strength", "strength_model", "strength_clip"):
                if k in inp:
                    inp[k] = s
            return



def _randomize_seeds(workflow: dict) -> None:
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        inp = node.get("inputs", {})
        if "Seed" in ct or "seed" in inp:
            cur = inp.get("seed")
            if cur in (-1, 0, None):
                inp["seed"] = random.randint(1, 2**31 - 1)
