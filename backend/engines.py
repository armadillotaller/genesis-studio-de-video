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
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Optional

import httpx

import comfyui_maintenance as cum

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
        # Génesis es un estudio local: si no se dice otra cosa, ComfyUI.
        # Con "mock" el programa devolvía muestras y no listaba modelos ni LoRAs,
        # que es lo que hacía parecer que nada funcionaba.
        self.mode: str = os.environ.get("ENGINE_MODE", "local_comfyui")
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
        base = (config.comfyui_url or os.environ.get("COMFYUI_URL") or "http://127.0.0.1:8188").strip().rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=5.0) as cli:
                r = await cli.get(f"{base}/system_stats")
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    data = r.json()
                    sys_info = data.get("system", {})
                    import gpu_select

                    active, better = gpu_select.select_comfy_device(data.get("devices") or [])
                    gpu = (active.get("name") or "GPU?").strip()
                    total_mb = int(active.get("vram_total") or 0) // (1024 * 1024)
                    mem = f" · {max(1, round(total_mb / 1024))} GB" if total_mb else ""
                    ram_b = int(sys_info.get("ram_total") or 0)
                    ram = f" · RAM {round(ram_b / (1024 ** 3))} GB" if ram_b else ""
                    detail = f"ComfyUI OK · {gpu}{mem}{ram} · {sys_info.get('os', '?')}"
                    if better:
                        detail += " · no está usando la gráfica grande"
                    return {"mode": "local_comfyui", "connected": True,
                            "detail": detail,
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
    out.update(await asyncio.to_thread(_video_lora_lists, out.get("loras") or []))
    return out


def _video_lora_lists(loras: list[str]) -> dict:
    """LoRA que encajan con el modelo de vídeo instalado (Wan 5B), comprobado por cabecera."""
    import lora_arch

    by_arch: dict[str, list[str]] = {}
    for name in loras:
        by_arch.setdefault(lora_arch.lora_arch_by_comfy_name(name), []).append(name)
    video_5b = by_arch.get("wan_5b", [])
    age_tokens = ("age", "edad", "older", "younger", "aging", "old_", "young")
    return {
        "video_loras": video_5b,
        "video_age_loras": [n for n in video_5b if any(t in n.lower() for t in age_tokens)],
        "video_loras_14b": by_arch.get("wan_14b", []),
    }


# ---------------------------------------------------------------------------
# Public entry
# ---------------------------------------------------------------------------

async def generate(job_type: str, params: dict, progress_cb) -> dict:
    mode = config.mode
    force_comfy = bool(params.get("_force_comfyui"))
    remote_engine = str(params.get("_remote_engine") or "").strip()
    logger.info(
        "Generation job_type=%s mode=%s force_comfyui=%s remote=%s",
        job_type,
        mode,
        force_comfy,
        remote_engine or "-",
    )

    if remote_engine == "qwen21_hf":
        import qwen21_hf_space

        return await qwen21_hf_space.generate(params, progress_cb)

    if force_comfy or mode == "local_comfyui":
        if not (config.comfyui_url or "").strip():
            raise RuntimeError(
                "Motor ComfyUI requerido pero falta COMFYUI_URL. "
                "Arranca ComfyUI desde el launcher de Génesis o configura COMFYUI_URL."
            )
        import comfyui_queue as cq

        job_id = str(params.get("_job_id") or "")
        async with cq.comfyui_slot(job_id, progress_cb=progress_cb):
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
    _concat_many_videos_ffmpeg([first, second], out)


def _concat_many_videos_ffmpeg(paths: list[str], out: str) -> None:
    """Une N MP4 en orden. Copy si los clips son compatibles; si no, re-codifica al tamaño del primero."""
    import subprocess

    if not paths:
        raise RuntimeError("No hay clips que unir")
    list_path = Path(out).with_suffix(".concat.txt")

    def _q(p: str) -> str:
        return Path(p).resolve().as_posix().replace("'", "'\\''")

    list_path.write_text("".join(f"file '{_q(p)}'\n" for p in paths), encoding="utf-8")
    r = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", out],
        capture_output=True,
        text=True,
        timeout=300,
    )
    list_path.unlink(missing_ok=True)
    outp = Path(out)
    if r.returncode == 0 and outp.is_file() and outp.stat().st_size > 1024:
        return
    w, h = _probe_video_dimensions(paths[0]) or (832, 480)
    cmd: list[str] = ["ffmpeg", "-y"]
    for p in paths:
        cmd += ["-i", p]
    scaled = "".join(
        f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=16[v{i}];"
        for i in range(len(paths))
    )
    joined = "".join(f"[v{i}]" for i in range(len(paths)))
    cmd += [
        "-filter_complex", f"{scaled}{joined}concat=n={len(paths)}:v=1:a=0[outv]",
        "-map", "[outv]", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", out,
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=1200)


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


def _alt_photo_engine(job_type: str, params: dict) -> str:
    """Klein enrutado a Lustify/Z-Image: misma tubería que flux_image."""
    if job_type != "klein_edit":
        return ""
    engine = (params.get("_route_engine") or "").strip().lower()
    return engine if engine in {"sdxl", "zimage"} else ""


def _select_flux_image_workflow_path(wf_dir: Path, params: dict) -> Path:
    from photo_ref_slots import resolve_photo_ref_slots

    slots = resolve_photo_ref_slots(params.get("_photo_refs", {}))
    if (params.get("guided_intent") or "") == "illustration_continue" and slots["has_style"]:
        story = wf_dir / "flux_image_story.json"
        if story.exists():
            return story
    engine = (params.get("image_engine") or "").strip()
    if engine == "kontext" and (wf_dir / "kontext_person.json").exists():
        return wf_dir / "kontext_person.json"
    if engine == "z_image_turbo" and (wf_dir / "z_image_turbo.json").exists():
        return wf_dir / "z_image_turbo.json"
    has_subject = slots["has_subject"]
    has_pose = slots["has_pose"]
    has_style = slots["has_style"]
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


MAX_CHAIN_SEGMENTS = 10

_I2V_ANCHOR = (
    "Keep the person in the photo recognizable, same face, correct body, no extra limbs. "
    "Follow the action in the prompt."
)
_I2V_ANCHOR_ADD = (
    "The person already in the photo keeps the same face, the same body, the same clothes and the same place. "
    "Slow motion only. A new person may enter slowly."
)
_I2V_NEGATIVE_EXTRA = (
    "extra limbs, extra arms, extra hands, deformed body, morphing, fused fingers"
)
_I2V_NEGATIVE_ADD = (
    "extra limbs, extra arms, extra hands, deformed body, morphing, fused fingers, "
    "changing her clothes, different outfit on the woman, different location, fast motion, timelapse, rushed movement"
)


# Palabra que el LoRA necesita en el texto para activarse (según su ficha).
_VIDEO_LORA_TRIGGERS = {
    "wan22_i2v_general_nsfw": "nsfwsks",
}


def _add_video_lora_triggers(prompt: str, params: dict) -> str:
    names = [params.get("lora_name") or ""]
    names += [e.get("name") or "" for e in params.get("loras") or [] if isinstance(e, dict)]
    low_prompt = prompt.lower()
    words: list[str] = []
    for raw in names:
        n = raw.lower()
        for key, word in _VIDEO_LORA_TRIGGERS.items():
            if key in n and word not in low_prompt and word not in words:
                words.append(word)
    return " ".join([*words, prompt]).strip() if words else prompt


def _cap_i2v_chain_count(count: int, image_count: int = 0, scene_intent: str = "move") -> int:
    """El número pedido se hace. Antes, meter a alguien lo bajaba a 1 y una sola foto a 2."""
    del image_count, scene_intent
    return max(1, min(MAX_CHAIN_SEGMENTS, int(count or 1)))


def _apply_clips_asked(params: dict) -> None:
    """Si el texto dice «cinco clips» y el botón sigue en 1, manda el texto."""
    from clip_count import clips_asked

    blob = " ".join(
        [str(params.get("prompt") or "")]
        + [str(p) for p in (params.get("segment_prompts") or []) if p]
    )
    asked = clips_asked(blob)
    if not asked:
        return
    current = int(params.get("scene_count") or 1)
    if asked > current:
        params["scene_count"] = asked
        params.setdefault("_photo_meta", {})["clips_from_prompt"] = asked


def _anchor_i2v_prompt(text: str, scene_intent: str = "move") -> str:
    t = (text or "").strip()
    low = t.lower()
    anchor = _I2V_ANCHOR_ADD if (scene_intent or "move") == "add" else _I2V_ANCHOR
    if "same face" in low and ("same clothes" in low or "correct body" in low):
        return t or anchor
    return f"{anchor} {t}".strip()


def _chain_segment_prompts(params: dict, count: int) -> list[str]:
    base_prompt = (params.get("prompt") or "").strip()
    custom = [str(p).strip() for p in (params.get("segment_prompts") or [])]
    out: list[str] = []
    for i in range(count):
        p = custom[i] if i < len(custom) and custom[i] else ""
        out.append(p or base_prompt)
    return out


def _chain_start_image(image_paths: list[str], index: int, previous_last_frame: str | None) -> str:
    """Clip i arranca de la foto i si existe; si no, del último fotograma del clip anterior."""
    if index < len(image_paths):
        return image_paths[index]
    if previous_last_frame:
        return previous_last_frame
    return image_paths[-1]


async def _generate_i2v_chain(params: dict, progress_cb) -> dict:
    """Vídeo largo: N clips I2V seguidos, encadenados por el último fotograma, y montaje final."""
    requested = max(1, min(MAX_CHAIN_SEGMENTS, int(params.get("scene_count") or 1)))
    image_paths = [p for p in (params.get("image_paths") or []) if p and Path(p).is_file()]
    if not image_paths and params.get("image_path") and Path(params["image_path"]).is_file():
        image_paths = [params["image_path"]]
    if not image_paths:
        raise FileNotFoundError("Vídeo largo: no hay imagen de arranque")
    count = _cap_i2v_chain_count(requested, len(image_paths), params.get("scene_intent") or "move")
    if count < requested:
        reason = f"Como máximo {MAX_CHAIN_SEGMENTS} clips. Pediste {requested}."
        params.setdefault("_photo_meta", {})["chain_capped"] = {
            "requested": requested,
            "used": count,
            "reason": reason,
        }

    prompts = _chain_segment_prompts(params, count)
    job_tag = (params.get("_job_id") or uuid.uuid4().hex[:8]).strip()
    work_dir = Path(__file__).parent / "data" / "video_chains" / job_tag
    work_dir.mkdir(parents=True, exist_ok=True)

    clips: list[str] = []
    temp_frames: list[Path] = []
    last_frame: str | None = None
    segment_meta: list[dict] = []
    first_meta: dict = {}

    for i in range(count):
        start_image = _chain_start_image(image_paths, i, last_frame)
        span_lo = 2 + int(i * 88 / count)
        span_hi = 2 + int((i + 1) * 88 / count)

        async def seg_cb(stage: str, message: str, progress: int, _i=i, _lo=span_lo, _hi=span_hi):
            pct = _lo + int((max(0, min(100, progress)) / 100) * (_hi - _lo))
            await progress_cb(
                stage=stage,
                message=f"Clip {_i + 1}/{count} · {message}",
                progress=min(pct, 95),
            )

        seg_params = {
            **params,
            "image_path": start_image,
            "image_paths": [start_image],
            "prompt": prompts[i],
            "prompts": [prompts[i]],
            "scene_count": 1,
            "_chain_segment": i + 1,
            "_job_id": f"{job_tag}_s{i + 1}",
        }
        for k in ("_comfy_prompt_id", "_photo_meta"):
            seg_params.pop(k, None)

        result = await _generate_comfyui("i2v", seg_params, seg_cb)
        url = (result.get("video_url") or "").strip()
        if not url:
            raise RuntimeError(f"Vídeo largo: el clip {i + 1} no devolvió vídeo")
        clip_path = work_dir / f"clip_{i + 1:02d}.mp4"
        if url.startswith(("http://", "https://")):
            await _fetch_media_url_to_file(url, clip_path)
        else:
            clip_path.write_bytes(Path(url).read_bytes())
        clips.append(str(clip_path))
        if not first_meta:
            first_meta = dict(result.get("meta") or {})
        segment_meta.append({
            "index": i + 1,
            "start": "foto" if i < len(image_paths) else "ultimo_fotograma",
            "prompt_id": (result.get("meta") or {}).get("prompt_id"),
        })

        if i + 1 < count and i + 1 >= len(image_paths):
            last_frame = _extract_last_video_frame(str(clip_path))
            temp_frames.append(Path(last_frame))

    await progress_cb(stage="merging", message=f"Montando {count} clips en un solo vídeo…", progress=94)
    out_path = work_dir / f"genesis_long_{job_tag}.mp4"
    await asyncio.to_thread(_concat_many_videos_ffmpeg, clips, str(out_path))

    for tmp in temp_frames:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass

    meta = {
        **first_meta,
        "chain_method": "i2v_last_frame_chain",
        "chain_segments": count,
        "chain_segment_files": clips,
        "chain_segments_meta": segment_meta,
    }
    await progress_cb(stage="complete", message=f"Vídeo largo listo ({count} clips)", progress=100)
    return {"video_url": str(out_path), "meta": meta}


WAN14B_I2V_HIGH = "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"
WAN14B_I2V_LOW = "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"


async def _generate_comfyui(job_type: str, params: dict, progress_cb) -> dict:
    base = config.comfyui_url
    if not base:
        raise RuntimeError("COMFYUI_URL no configurado")

    if job_type == "extend":
        return await _generate_extend_via_i2v(params, progress_cb)

    if job_type == "i2v" and not params.get("_chain_segment"):
        _apply_clips_asked(params)
    if job_type == "i2v" and not params.get("_chain_segment") and int(params.get("scene_count") or 1) > 1:
        return await _generate_i2v_chain(params, progress_cb)

    if job_type == "i2v" and (params.get("scene_intent") or "move") == "add":
        params["video_engine"] = "wan14b"

    workflow: dict | None = None
    photo_alt = _alt_photo_engine(job_type, params)
    if job_type == "flux_image" or photo_alt:
        template_path = None
    else:
        wf_dir = Path(__file__).parent / "workflows"
        if job_type == "identity_face_reactor" and params.get("refine_face"):
            refine_tpl = wf_dir / "identity_face_reactor_refine.json"
            template_path = refine_tpl if refine_tpl.is_file() else wf_dir / f"{job_type}.json"
        elif job_type == "character_evolution" and (
            params.get("mask_path")
            or (params.get("age_mirror_scope") or "").strip() == "subject_select"
        ):
            subj_tpl = wf_dir / "character_evolution_subject.json"
            template_path = subj_tpl if subj_tpl.is_file() else wf_dir / f"{job_type}.json"
        elif job_type == "i2v" and (params.get("video_engine") or "") == "wan14b":
            template_path = wf_dir / "i2v_14b.json"
            if "14b" not in (params.get("unet_high") or "").lower():
                params["unet_high"] = WAN14B_I2V_HIGH
            if "14b" not in (params.get("unet_low") or "").lower():
                params["unet_low"] = WAN14B_I2V_LOW
        else:
            template_path = wf_dir / f"{job_type}.json"
        if not template_path.exists():
            raise FileNotFoundError(f"Workflow template no encontrado: {template_path}")
        workflow = json.loads(template_path.read_text())
        workflow.pop("_comment", None)
        if job_type == "identity_face_reactor":
            params.setdefault("_photo_meta", {})["workflow_template"] = template_path.name
            params["workflow"] = template_path.name
        if job_type == "character_evolution":
            params.setdefault("_photo_meta", {})["workflow_template"] = template_path.name
            params["workflow"] = template_path.name

    async with httpx.AsyncClient(timeout=120.0) as cli:
        models = await _fetch_models(cli, base)

        if job_type == "flux_image" or photo_alt:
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
        if job_type in {"i2v", "motion", "sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution", "klein_edit"} and params.get("image_path") and not photo_alt:
            for _up_key in ("image_path", "face_path", "guide_path", "anatomy_path"):
                raw_up = str(params.get(_up_key) or "").strip()
                if not raw_up or not Path(raw_up).is_file():
                    continue
                baked_up = _bake_upright_photo(raw_up)
                if baked_up and baked_up != raw_up:
                    params[_up_key] = baked_up
                    params.setdefault("_photo_meta", {})["upright_photo"] = True
            if job_type == "klein_edit":
                extras_baked: list[str] = []
                for extra in params.get("identity_extra_paths") or []:
                    if not extra or not Path(extra).is_file():
                        continue
                    baked_extra = _bake_upright_photo(str(extra))
                    extras_baked.append(baked_extra or str(extra))
                params["identity_extra_paths"] = extras_baked

            import klein_edit as _kid

            partner_photo = bool(
                job_type == "klein_edit"
                and params.get("guide_path")
                and _kid.guide_is_partner(params)
            )
            pose_as_primary = bool(
                job_type == "klein_edit"
                and params.get("guide_path")
                and not partner_photo
            )

            await progress_cb(stage="uploading", message="Subiendo imagen a ComfyUI...", progress=8)
            job_tag = (params.get("_job_id") or uuid.uuid4().hex[:8]).strip()
            base_upload = None
            if job_type == "identity_face_reactor":
                src_name = Path(params["image_path"]).name
                base_upload = f"genesis_{job_tag}_base_{src_name}"

            if pose_as_primary:
                # Pose manda la composición; la identidad se encadena después.
                await progress_cb(
                    stage="uploading",
                    message="Subiendo la pose a copiar como escena…",
                    progress=8,
                )
                scene_up = await _comfy_upload_image(cli, base, params["guide_path"])
                _inject_source_image(workflow, scene_up)
                _kid.mark_primary_as_scene(workflow)
                params["_klein_canvas_path"] = params["guide_path"]
                params.setdefault("_photo_meta", {}).setdefault("klein_edit", {})[
                    "primary_slot"
                ] = "pose"

                id_paths: list[str] = []
                face_primary = (
                    str(params.get("face_path") or "").strip()
                    or str(params.get("image_path") or "").strip()
                )
                if face_primary and Path(face_primary).is_file():
                    id_paths.append(face_primary)
                for extra in params.get("identity_extra_paths") or []:
                    if not extra or not Path(extra).is_file():
                        continue
                    if "genesis_id_sheet_" in Path(extra).name:
                        continue
                    if extra not in id_paths:
                        id_paths.append(str(extra))
                if id_paths:
                    await progress_cb(
                        stage="uploading",
                        message=f"Subiendo {len(id_paths)} foto(s) de identidad…",
                        progress=9,
                    )
                for idp in id_paths:
                    id_up = await _comfy_upload_image(cli, base, idp)
                    _kid.attach_identity(workflow, id_up)
                params.setdefault("_photo_meta", {}).setdefault("klein_edit", {})[
                    "identity_extra"
                ] = max(0, len(id_paths) - 1)
            else:
                uploaded = await _comfy_upload_image(
                    cli,
                    base,
                    params["image_path"],
                    upload_as=base_upload,
                )
                _inject_source_image(workflow, uploaded)
                if job_type == "klein_edit":
                    extra_ids = [
                        p for p in (params.get("identity_extra_paths") or [])
                        if p and Path(p).is_file()
                    ]
                    if extra_ids:
                        await progress_cb(
                            stage="uploading",
                            message=(
                                "Subiendo todas tus fotos de referencia…"
                                if params.get("identity_sheet")
                                else f"Subiendo {len(extra_ids)} foto(s) más de ti…"
                            ),
                            progress=9,
                        )
                        for extra in extra_ids:
                            extra_up = await _comfy_upload_image(cli, base, extra)
                            _kid.attach_identity(workflow, extra_up)
                        params.setdefault("_photo_meta", {}).setdefault("klein_edit", {})[
                            "identity_extra"
                        ] = len(extra_ids)
                if job_type == "klein_edit" and params.get("guide_path"):
                    await progress_cb(
                        stage="uploading",
                        message="Subiendo a la pareja…" if partner_photo else "Subiendo la pose a copiar…",
                        progress=10,
                    )
                    guide_uploaded = await _comfy_upload_image(
                        cli, base, params["guide_path"]
                    )
                    if partner_photo:
                        _kid.attach_partner(workflow, guide_uploaded)
                        sheet = str(params.get("partner_sheet_path") or "").strip()
                        if sheet and Path(sheet).is_file():
                            sheet_up = await _comfy_upload_image(cli, base, sheet)
                            _kid.attach_partner(workflow, sheet_up)
                    else:
                        _kid.attach_guide(workflow, guide_uploaded)
            if job_type == "klein_edit" and params.get("anatomy_path"):
                await progress_cb(
                    stage="uploading",
                    message="Subiendo referencia anatómica a ComfyUI...",
                    progress=11,
                )
                anatomy_uploaded = await _comfy_upload_image(
                    cli, base, params["anatomy_path"]
                )
                _kid.attach_anatomy(workflow, anatomy_uploaded)

        if job_type in {"i2v", "t2v"} and workflow is not None:
            await _apply_continuity_video_reference(cli, base, workflow, params, job_type, progress_cb)
        if job_type == "extend" and params.get("video_path"):
            wh = _probe_video_dimensions(params["video_path"])
            if wh:
                params["_force_video_wh"] = wh
            await progress_cb(stage="uploading", message="Subiendo video a ComfyUI...", progress=10)
            uploaded = await _comfy_upload_image(cli, base, params["video_path"])
            _inject_video(workflow, uploaded)
        if job_type == "motion":
            if not params.get("video_path"):
                raise RuntimeError("Control de movimiento necesita un vídeo de movimiento.")
            await progress_cb(stage="uploading", message="Subiendo vídeo de movimiento a ComfyUI...", progress=10)
            uploaded = await _comfy_upload_image(cli, base, params["video_path"])
            _inject_video(workflow, uploaded)
            _apply_motion_control_type(workflow, params)

        # flux_image: subir referencias reales (sujeto, pose, estilo)
        if job_type == "flux_image" or photo_alt:
            refs = params.get("_photo_refs", {})
            server_base = params.get("_server_base", "http://127.0.0.1:8000")

            def _ref_index(params: dict, key: str) -> int:
                try:
                    return max(0, int(params.get(key, 0) or 0))
                except (TypeError, ValueError):
                    return 0

            ref_local_paths: dict[str, str] = {}

            async def _upload_ref_at_index(ref_list, label, index=0):
                """Descarga y sube la imagen de ref en `index`. Retorna el nombre en ComfyUI."""
                if not ref_list:
                    return None
                idx = min(index, len(ref_list) - 1)
                url = ref_list[idx]
                local = await _download_ref_image(url, base_url=server_base)
                if local and Path(local).exists():
                    upright = _bake_upright_photo(str(local))
                    if upright and upright != local:
                        local = upright
                        params.setdefault("_photo_meta", {})["upright_photo"] = True
                    ref_local_paths[label] = str(local)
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
                subject_for_pulid = None
                if len(subject_refs) > 1:
                    import identity_pack

                    locals_id: list[str] = []
                    for url in subject_refs[: identity_pack.MAX_IDENTITY_PHOTOS]:
                        local = await _download_ref_image(url, base_url=server_base)
                        if local and Path(local).is_file():
                            locals_id.append(str(local))
                    if locals_id:
                        if (params.get("image_engine") or "") == "kontext" and params.get("kontext_ref") == "first":
                            best = locals_id[0]
                        elif (params.get("image_engine") or "") == "kontext":
                            best = identity_pack.pick_kontext_reference(locals_id) or locals_id[0]
                        else:
                            best = identity_pack.pulid_face_path(locals_id) or locals_id[0]
                        # Foto completa en el LoadImage compartido (PuLID + cuerpo + ReActor).
                        # Un recorte de cara en ese nodo dejaba el IP-Adapter de cuerpo ciego
                        # y deformaba la pose cuando también hay escena.
                        best = _bake_upright_photo(best) or best
                        face_for_lock = best
                        if (params.get("image_engine") or "") != "kontext":
                            try:
                                from identity_face_auto import crop_primary_face
                                cropped = crop_primary_face(best)
                                if cropped:
                                    face_for_lock = str(cropped)
                            except Exception:
                                pass
                        ref_local_paths["sujeto"] = best
                        params["face_path"] = face_for_lock
                        await progress_cb(
                            stage="uploading",
                            message=f"Identidad: la foto más clara de {len(locals_id)}…",
                            progress=8,
                        )
                        subject_for_pulid = await _comfy_upload_image(cli, base, best)
                        params.setdefault("_photo_meta", {})["identity_face"] = {
                            "count": len(locals_id),
                            "comfy_name": subject_for_pulid,
                            "full_photo": True,
                        }
                if not subject_for_pulid:
                    subject_for_pulid = await _upload_ref_at_index(subject_refs, "sujeto", sub_idx)
                if subject_for_pulid:
                    _inject_node_image(workflow, subject_for_pulid, title_keyword="subject")
                    params.setdefault("_photo_meta", {})["subject_ref_used"] = {
                        "index": sub_idx,
                        "comfy_name": subject_for_pulid,
                        "total": len(subject_refs),
                    }
                    if cref and cref in subject_refs:
                        mark_continuity_reference_applied(params)
                elif cref and cref in subject_refs:
                    mark_continuity_reference_upload_failed(params)

            # Pose / lugar / estilo — el lugar no se tira si ya hay pose
            from photo_ref_slots import resolve_photo_ref_slots

            frame_pose = refs.get("frame_pose")
            slots = resolve_photo_ref_slots(refs)
            pose_refs = [frame_pose] if frame_pose else slots["pose"]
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
                    await _fit_scene_ref(workflow, params, ref_local_paths, progress_cb)
                    await _apply_scene_controlnet(cli, base, workflow, params, models)

            style_refs = slots["style"]
            if style_refs:
                style_idx = _ref_index(params, "style_ref_index")
                up = await _upload_ref_at_index(style_refs, "estilo-lugar", style_idx)
                if up:
                    _inject_node_image(workflow, up, title_keyword="style")
                    params.setdefault("_photo_meta", {})["style_ref_used"] = {
                        "index": style_idx,
                        "comfy_name": up,
                        "total": len(style_refs),
                        "from_location": bool(refs.get("location")) and not bool(refs.get("style")),
                    }
                    if (params.get("guided_intent") or "") == "illustration_continue":
                        extra_idx = 1 if len(style_refs) > 1 else style_idx
                        up_extra = up
                        if extra_idx != style_idx:
                            up_extra = await _upload_ref_at_index(style_refs, "estilo-2", extra_idx) or up
                            params["_story_two_plates"] = True
                        _inject_node_image(workflow, up_extra, title_keyword="look b")
            leftover = slots.get("leftover_style") or []
            if leftover:
                params.setdefault("_photo_meta", {})["style_ref_in_prompt_only"] = True

        # flux_image: subir imagen de entrada para upscale
        if job_type == "upscale" and params.get("image_path"):
            await progress_cb(stage="uploading", message="Subiendo imagen para upscale...", progress=8)
            uploaded = await _comfy_upload_image(cli, base, params["image_path"])
            _inject_source_image(workflow, uploaded)

        # 2a. Upload mask for sculptor / identity edit
        if job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_body_edit", "identity_body_zone_replace", "character_evolution"} and params.get("mask_path"):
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
            job_tag = (params.get("_job_id") or uuid.uuid4().hex[:8]).strip()
            ref_upload_as = (
                f"genesis_{job_tag}_face_{Path(local_ref).name}"
                if job_type == "identity_face_reactor"
                else None
            )
            ref_uploaded = await _comfy_upload_image(
                cli, base, local_ref, upload_as=ref_upload_as
            )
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
            if params.get("preserve_identity") and not ref_url and not params.get("age_mirror_ip_bypass"):
                ref_url = (params.get("image_url") or "").strip()
            if params.get("preserve_identity") and ref_url and not params.get("age_mirror_ip_bypass"):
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
        if job_type in {"i2v", "t2v", "extend"}:
            from video_adult_motion import apply_video_adult_motion

            moved, neg_extra, explicit = apply_video_adult_motion(params.get("prompt") or "")
            params["prompt"] = moved
            if explicit:
                params["_explicit_video_action"] = True
                params["_explicit_video_negative"] = neg_extra
                params.setdefault("_photo_meta", {})["explicit_video_action"] = (
                    "Mamada o corrida: el atajo rápido ignora el texto. Este clip lo sigue y tarda más."
                )
        if job_type == "i2v":
            params["prompt"] = _anchor_i2v_prompt(params.get("prompt") or "", params.get("scene_intent") or "move")
        if job_type in {"i2v", "t2v", "extend"}:
            params["prompt"] = _add_video_lora_triggers(params.get("prompt") or "", params)
        prompts = params.get("prompts") or [params.get("prompt", "")]
        prompts = [p for p in prompts if p and p.strip()]
        if prompts:
            _inject_prompts(workflow, prompts)
        if params.get("negative_prompt"):
            _inject_negative_prompt(workflow, params["negative_prompt"])
        if job_type in {"i2v", "t2v", "extend"}:
            _append_i2v_negative(
                workflow,
                params.get("scene_intent") or "move",
                params.get("_explicit_video_negative") or "",
            )
        _inject_resolution(workflow, params)
        _inject_model(workflow, params, models)
        if not params.get("_comfy_lora_names"):
            if job_type in {"i2v", "t2v", "extend", "motion"} and models.get("wan_loras"):
                params["_comfy_lora_names"] = models["wan_loras"]
            else:
                params["_comfy_lora_names"] = models.get("loras") or []
        _ensure_wan5b_speed_lora(params)
        _inject_loras(workflow, params)
        if job_type == "flux_image" or photo_alt:
            _ensure_sdxl_lora_node(workflow, params)
        _apply_distilled_video_sampler(workflow, params)
        _apply_scene_add_sampler(workflow, params)
        _apply_14b_prompt_sampler(workflow, params)
        _apply_zimage_unet(workflow, params)
        _attach_zimage_lora(workflow, params)
        if job_type == "klein_edit" and not photo_alt:
            import klein_edit

            klein_edit.apply(workflow, params, models)
        else:
            _adapt_unet_loaders(workflow, models, params)
        # Para flux_image: inyectar checkpoint, steps, CFG dinámicamente
        if job_type in {"flux_image", "identity_edit", "identity_body_edit", "identity_body_zone_replace", "character_evolution"} or photo_alt:
            _inject_ipadapter_strengths(workflow, params)
            _inject_checkpoint(workflow, params, models)
            if job_type in {"flux_image", "character_evolution"} or photo_alt:
                _inject_steps_cfg(workflow, params)
        if job_type == "identity_face_auto":
            _inject_faceid_strengths(workflow, params)
            _inject_checkpoint(workflow, params, models)
        if job_type == "identity_face_reactor":
            _inject_reactor_params(workflow, params)
        if params.get("denoise_strength") is not None and (params.get("image_engine") or "") != "kontext":
            if job_type == "flux_image":
                _inject_denoise(workflow, float(params["denoise_strength"]))
            else:
                _inject_denoise(
                    workflow, float(params["denoise_strength"]), title_keyword="Evolution"
                )
        if job_type == "flux_image" and params.get("face_detailer", True):
            await _apply_face_detailer(cli, base, workflow, params)
        if params.get("age_mirror"):
            _apply_age_mirror_workflow(workflow, params)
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
        params["_comfy_prompt_id"] = prompt_id

        # 4. Poll history
        # I2V VAE decode can be slow on consumer GPUs (49 frames ≈ 20-30 min)
        # Wan 14B en 8 GB: un clip de 5 s ha tardado ~57 min. Cortar a los 45 lo marca como error con el vídeo ya hecho.
        # character_evolution: doble KSampler (38+24 pasos) puede superar 30 min en GPU 8 GB
        max_attempts, limit_label, expected_sec = _comfy_poll_budget(job_type, params)
        last_pct = 15
        was_in_queue = False
        left_queue_at: int | None = None
        poll_errors = 0
        cancel_job_id = str(params.get("_job_id") or "")
        for attempt in range(max_attempts):
            if cancel_job_id:
                import comfyui_worker as _cw

                if _cw.is_cancelled(cancel_job_id):
                    raise RuntimeError("Cancelado por ti")
            await asyncio.sleep(2)
            try:
                hist = await cli.get(f"{base}/history/{prompt_id}")
            except httpx.HTTPError as e:
                poll_errors += 1
                if poll_errors >= 8:
                    raise RuntimeError(
                        f"ComfyUI dejó de responder durante la generación ({cum.format_exception_message(e)})"
                    ) from e
                continue
            poll_errors = 0
            if hist.status_code == 200 and hist.json().get(prompt_id):
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                media_url = _extract_comfy_output_url(base, outputs, job_type)
                if media_url:
                    is_image_job = job_type in {"flux_image", "upscale", "sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution", "klein_edit"}
                    result_key = "image_url" if is_image_job else "video_url"
                    meta_out: dict = {
                        "engine": "local_comfyui",
                        "prompt_id": prompt_id,
                        "comfyui_url": base,
                        "outputs_nodes": list(outputs.keys()),
                        "job_type": job_type,
                    }
                    if job_type == "klein_edit" and params.get("image_path"):
                        import klein_edit as _klein_lock_mod

                        lock_user = bool(params.get("_lock_face_after")) or _klein_lock_mod.should_lock_face(params)
                        people: list[tuple[str, str]] = []
                        if lock_user:
                            user_face = (params.get("face_path") or params.get("image_path") or "").strip()
                            if user_face:
                                people.append((user_face, "Midiendo y pegando tu cara…"))
                        if params.get("_lock_second_face") and params.get("guide_path"):
                            people.append((str(params.get("guide_path")), "Midiendo y pegando la cara de la otra…"))
                        people = [(path, msg) for path, msg in people if path and Path(path).is_file()]
                        if cancel_job_id:
                            import comfyui_worker as _cw

                            if _cw.is_cancelled(cancel_job_id):
                                raise RuntimeError("Cancelado por ti")
                        if people:
                            indexes = await _measure_scene_faces(
                                cli, base, media_url, [path for path, _msg in people]
                            )
                            meta_out["face_indexes"] = indexes
                            for (face, msg), idx in zip(people, indexes):
                                locked = await _klein_lock_face(
                                    cli,
                                    base,
                                    media_url,
                                    params,
                                    progress_cb,
                                    face_path=face,
                                    input_faces_index=str(idx),
                                    message=msg,
                                )
                                if locked:
                                    media_url = locked
                                    key = "face_lock" if face != str(params.get("guide_path") or "") else "face_lock_second"
                                    meta_out[key] = "reactor_swap"
                            if "face_lock" not in meta_out and "face_lock_second" not in meta_out:
                                meta_out["face_lock"] = "reactor_failed"
                        else:
                            meta_out["face_lock"] = "skipped_no_guide"
                    await progress_cb(stage="complete", message="ComfyUI completó", progress=100)
                    skipped_loras = (params.get("_photo_meta") or {}).get("video_loras_skipped")
                    if skipped_loras:
                        meta_out["video_loras_skipped"] = skipped_loras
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
                    detail = cum.format_comfy_status_messages(msgs)
                    raise RuntimeError(f"ComfyUI error: {detail}")

            in_queue = False
            try:
                q = await cli.get(f"{base}/queue")
                if q.status_code == 200:
                    qd = q.json()
                    running = qd.get("queue_running", [])
                    pending = qd.get("queue_pending", [])
                    all_ids = [row[1] for row in running if len(row) > 1]
                    all_ids += [row[1] for row in pending if len(row) > 1]
                    in_queue = prompt_id in all_ids
                    run_n = len(running)
                    pend_n = len(pending)
                    if in_queue:
                        was_in_queue = True
                        left_queue_at = None
                    elif was_in_queue and left_queue_at is None:
                        left_queue_at = attempt
                    elapsed = (attempt + 1) * 2
                    time_pct = min(95, 15 + int(elapsed / max(expected_sec, 1) * 78))
                    last_pct = max(last_pct, time_pct)
                    msg = f"Generando · cola: {run_n} en curso, {pend_n} pendientes"
                    if job_type == "klein_edit":
                        msg = "Klein generando el acto · 2–4 min"
                    if elapsed >= 120:
                        msg += f" · {elapsed // 60} min"
                    if (params.get("video_engine") or "") == "wan14b" and elapsed >= 60:
                        msg += " · en 8 GB un clip de Calidad puede tardar una hora"
                    await progress_cb(
                        stage="processing",
                        message=msg,
                        progress=last_pct,
                    )
            except httpx.HTTPError:
                pass

            if left_queue_at is not None and (attempt - left_queue_at) >= 45:
                raise RuntimeError(
                    "ComfyUI terminó el workflow pero no devolvió imagen "
                    f"(prompt {prompt_id[:8]}…). Revisa la consola de ComfyUI."
                )

    still_running = was_in_queue and left_queue_at is None
    detail = f"Timeout esperando ComfyUI ({limit_label} sin salida)"
    if still_running and (params.get("video_engine") or "") == "wan14b":
        detail += (
            ". La gráfica seguía con el clip. En 8 GB Calidad tarda alrededor de una hora"
            f" y esta espera era de {limit_label}."
        )
    raise RuntimeError(detail)


def _comfy_poll_budget(job_type: str, params: dict) -> tuple[int, str, int]:
    """Intentos de sondeo (cada 2 s), etiqueta humana y segundos previstos para la barra."""
    if job_type in ("i2v", "t2v", "extend", "motion"):
        if (params.get("video_engine") or "") == "wan14b":
            return 2700, "90 min", 3600
        return 1350, "45 min", 2700
    if job_type == "character_evolution":
        expected_sec = int(params.get("age_mirror_expected_sec") or 2400)
        max_attempts = max(450, int(expected_sec / 2) + 180)
        return max_attempts, f"{max(12, max_attempts * 2 // 60)} min", expected_sec
    if job_type == "klein_edit":
        return 360, "12 min", 240
    return 360, "12 min", 720


async def _fetch_models(cli: httpx.AsyncClient, base: str) -> dict:
    """Fetch available model lists in parallel (LoRA + Unet + GGUF unet + checkpoints)."""
    out = {"diffusion_models": [], "gguf_unets": [], "loras": [], "checkpoints": []}
    queries = {
        "diffusion_models": ("UNETLoader", "unet_name"),
        "gguf_unets":       ("UnetLoaderGGUF", "unet_name"),
        "loras":            ("LoraLoader", "lora_name"),
        "wan_loras":        ("WanVideoLoraSelectMulti", "lora_0"),
        "wan_models":       ("WanVideoModelLoader", "model"),
        "checkpoints":      ("CheckpointLoaderSimple", "ckpt_name"),
        "controlnets":      ("ControlNetLoader", "control_net_name"),
        "text_encoders":    ("CLIPLoader", "clip_name"),
        "gguf_clips":       ("CLIPLoaderGGUF", "clip_name"),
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


async def _comfy_upload_image(
    cli: httpx.AsyncClient,
    base: str,
    local_path: str,
    *,
    upload_as: str | None = None,
) -> str:
    """Sube imagen o vídeo al directorio input/ de ComfyUI."""
    src = Path(local_path)
    if not src.is_file():
        raise FileNotFoundError(f"Archivo no encontrado: {local_path}")
    if src.stat().st_size < 256:
        raise ValueError(
            f"Archivo demasiado pequeño ({src.stat().st_size} bytes): {src.name}. "
            "Sube un vídeo/imagen válido."
        )
    fname = (upload_as or src.name).strip() or src.name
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
    prefer_image = job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution", "flux_image", "upscale", "klein_edit"}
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
        if (
            "mask" not in title
            and "reference" not in title
            and "ref" not in title
            and "identity" not in title
        ):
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


def _append_i2v_negative(workflow: dict, scene_intent: str = "move", extra: str = "") -> None:
    """El negativo del workflow no frena los brazos de más que inventa el I2V."""
    limb = _I2V_NEGATIVE_ADD if (scene_intent or "move") == "add" else _I2V_NEGATIVE_EXTRA
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        inp = node.get("inputs") or {}
        if ct == "WanVideoTextEncode" and "negative_prompt" in inp:
            key = "negative_prompt"
        elif ct == "CLIPTextEncode" and "negative" in title:
            key = "text"
        else:
            continue
        cur = str(inp.get(key) or "")
        low = cur.lower()
        pieces: list[str] = []
        if "extra limbs" not in low:
            pieces.append(limb)
        if extra and extra.lower() not in low:
            pieces.append(extra)
        if not pieces:
            continue
        inp[key] = (cur.rstrip(", ") + ", " + ", ".join(pieces)).strip(", ")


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


def _inject_denoise(workflow: dict, strength: float, *, title_keyword: str = "") -> None:
    key = (title_keyword or "").strip().lower()
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        inp = node.get("inputs", {})
        if "denoise" not in inp and "denoise_strength" not in inp:
            continue
        if key:
            title = ((node.get("_meta") or {}).get("title") or "").lower()
            if key not in title:
                continue
        if "denoise_strength" in inp:
            inp["denoise_strength"] = strength
        if "denoise" in inp:
            inp["denoise"] = strength


def _apply_age_mirror_workflow(workflow: dict, params: dict) -> None:
    """Espejo de edad: sin IP global, pase principal + armonía anatómica."""
    lora_model_ref = None
    for node_id, node in workflow.items():
        if not isinstance(node, dict):
            continue
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if node.get("class_type") == "LoraLoader" and "age" in title and "slider" in title:
            lora_model_ref = [str(node_id), 0]

    if params.get("age_mirror_ip_bypass") and lora_model_ref:
        for node in workflow.values():
            if not isinstance(node, dict) or node.get("class_type") != "KSampler":
                continue
            title = ((node.get("_meta") or {}).get("title") or "").lower()
            if "evolution" in title:
                node.setdefault("inputs", {})["model"] = lora_model_ref

    refine_denoise = params.get("refine_denoise")
    refine_steps = params.get("refine_steps")
    refine_cfg = params.get("refine_cfg")
    skip_refine = bool(params.get("age_mirror_skip_refine")) or int(refine_steps or 0) <= 0
    save_decode_node = "12" if skip_refine else "17"
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if node.get("class_type") == "KSampler" and "refine" in title and "harmony" in title:
            if skip_refine:
                continue
            inp = node.setdefault("inputs", {})
            if refine_denoise is not None:
                inp["denoise"] = float(refine_denoise)
            if refine_steps is not None:
                inp["steps"] = int(refine_steps)
            if refine_cfg is not None:
                inp["cfg"] = float(refine_cfg)
            if lora_model_ref:
                inp["model"] = lora_model_ref

    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "SaveImage":
            continue
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if "result" in title or "save" in title:
            node.setdefault("inputs", {})["images"] = [save_decode_node, 0]

    meta = params.setdefault("_photo_meta", {})
    meta["age_mirror_ip_bypass"] = bool(params.get("age_mirror_ip_bypass"))
    meta["age_mirror_refine_denoise"] = refine_denoise if not skip_refine else None
    meta["age_mirror_skip_refine"] = skip_refine
    stack = meta.get("engine_stack") or ""
    if skip_refine:
        meta["engine_stack"] = (stack + " · 1 pase (rápido)").strip(" ·")
    elif refine_denoise:
        meta["engine_stack"] = (stack + " · pase armonía anatómica").strip(" ·")


MOTION_CONTROL_TYPES = ("pose", "canny")


def _apply_motion_control_type(workflow: dict, params: dict) -> None:
    """Pose (DWPose) sigue a una persona; Canny copia los contornos de cualquier cosa."""
    kind = (params.get("control_type") or "pose").strip().lower()
    if kind not in MOTION_CONTROL_TYPES:
        kind = "pose"
    params.setdefault("_photo_meta", {})["motion_control"] = kind
    if kind == "pose":
        return
    for node in workflow.values():
        if isinstance(node, dict) and (node.get("_meta") or {}).get("title") == "Motion Control":
            source = node["inputs"]["image"]
            node["class_type"] = "Canny"
            node["inputs"] = {"image": source, "low_threshold": 0.3, "high_threshold": 0.7}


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


async def _fit_scene_ref(workflow: dict, params: dict, ref_local_paths: dict, progress_cb) -> None:
    """Lienzo con la forma de la escena y ReActor apuntando a la cara correcta."""
    import scene_ref_fit

    scene_path = ref_local_paths.get("pose")
    if not scene_path:
        return
    meta = params.setdefault("_photo_meta", {})
    fit = scene_ref_fit.fit_canvas_to_scene(params, scene_path)
    if fit:
        meta["scene_canvas_fit"] = fit
        logger.info("flux_image escena %s → lienzo %s", fit["scene_size"], fit["canvas"])

    subject_path = ref_local_paths.get("sujeto")
    if not subject_path or not scene_ref_fit.workflow_has_reactor(workflow):
        return
    await progress_cb(stage="uploading", message="Buscando la cara a cambiar en la escena…", progress=10)
    target = await asyncio.to_thread(scene_ref_fit.pick_scene_target_face, subject_path, scene_path)
    if not target or target.get("index") is None:
        meta["scene_face_target"] = {"error": (target or {}).get("error", "helper_unavailable")}
        return
    scene_ref_fit.apply_reactor_target(workflow, int(target["index"]))
    meta["scene_face_target"] = {
        "index": int(target["index"]),
        "reason": target.get("reason"),
        "scene_faces": target.get("scene_faces"),
    }
    logger.info(
        "flux_image ReActor cara destino %s/%s (%s)",
        target["index"], target.get("scene_faces"), target.get("reason"),
    )


async def _apply_scene_controlnet(cli, base: str, workflow: dict, params: dict, models: dict) -> None:
    """Pose de la escena fijada con ControlNet; así se puede subir el denoise sin perderla."""
    import scene_controlnet

    meta = params.setdefault("_photo_meta", {})
    cn_name = scene_controlnet.pick_union_controlnet(models.get("controlnets") or [])
    if not cn_name:
        meta["scene_pose_controlnet"] = {"applied": False, "reason": "no_controlnet_model"}
        return
    try:
        r = await cli.get(f"{base}/object_info/{scene_controlnet.POSE_PREPROCESSOR}")
        info = r.json() if r.status_code == 200 else {}
    except Exception:
        info = {}
    if not info.get(scene_controlnet.POSE_PREPROCESSOR):
        meta["scene_pose_controlnet"] = {"applied": False, "reason": "no_pose_node"}
        return
    if not scene_controlnet.inject_pose_controlnet(
        workflow, cn_name, scene_controlnet.preprocessor_defaults(info)
    ):
        meta["scene_pose_controlnet"] = {"applied": False, "reason": "workflow_without_scene_sampler"}
        return
    current = float(params.get("denoise_strength") or 0.0)
    params["denoise_strength"] = max(current, scene_controlnet.SCENE_DENOISE_WITH_POSE)
    meta["scene_pose_controlnet"] = {
        "applied": True,
        "controlnet": cn_name,
        "denoise": params["denoise_strength"],
    }
    logger.info("flux_image pose ControlNet %s · denoise %.2f", cn_name, params["denoise_strength"])


async def _apply_face_detailer(cli, base: str, workflow: dict, params: dict) -> None:
    """Repasa las caras pequeñas (planos de cuerpo entero) con Impact FaceDetailer."""
    import face_detailer

    meta = params.setdefault("_photo_meta", {})
    try:
        fd = await cli.get(f"{base}/object_info/{face_detailer.FACE_DETAILER}")
        prov = await cli.get(f"{base}/object_info/{face_detailer.DETECTOR_PROVIDER}")
        fd_info = fd.json() if fd.status_code == 200 else {}
        prov_info = prov.json() if prov.status_code == 200 else {}
    except Exception:
        fd_info, prov_info = {}, {}
    if not fd_info.get(face_detailer.FACE_DETAILER):
        meta["face_detailer"] = {"applied": False, "reason": "no_node"}
        return
    detector = face_detailer.pick_detector(prov_info)
    if not detector:
        meta["face_detailer"] = {"applied": False, "reason": "no_face_detector"}
        return
    summary = face_detailer.inject_face_detailer(workflow, fd_info, detector)
    meta["face_detailer"] = {"applied": bool(summary), **(summary or {"reason": "workflow_not_supported"})}


def _upright_image(path: str):
    """Píxeles como se ven en pantalla. El móvil guarda el JPEG tumbado y la rotación en EXIF."""
    from PIL import Image, ImageOps

    im = Image.open(path)
    try:
        orient = int((im.getexif() or {}).get(274) or 1)
    except (TypeError, ValueError):
        orient = 1
    upright = ImageOps.exif_transpose(im)
    if upright is None or upright is im:
        return im, orient
    im.close()
    return upright, orient


def _bake_upright_photo(path: str) -> str:
    """Copia en pie, sin etiqueta de rotación, para que ComfyUI y el encuadre vean lo mismo."""
    if not path or not Path(path).is_file():
        return path
    src = Path(path)
    dest = src.with_name(src.stem + "_upright.jpg")
    try:
        if dest.is_file() and dest.stat().st_mtime >= src.stat().st_mtime:
            return str(dest)
        upright, orient = _upright_image(path)
        try:
            if orient == 1:
                return path
            upright.convert("RGB").save(dest, format="JPEG", quality=95)
        finally:
            upright.close()
        return str(dest)
    except Exception:
        logger.debug("No se pudo enderezar %s", path)
        return path


def _nearest_photo_aspect(path: str) -> str | None:
    """La foto manda el encuadre, en la orientación en la que se ve."""
    if not path or not Path(path).is_file():
        return None
    try:
        upright, _orient = _upright_image(path)
        try:
            w, h = upright.size
        finally:
            upright.close()
    except Exception:
        return None
    if w < 8 or h < 8:
        return None
    ratio = w / h
    options = (
        ("1:1", 1 / 1),
        ("4:3", 4 / 3),
        ("3:2", 3 / 2),
        ("16:9", 16 / 9),
        ("3:4", 3 / 4),
        ("2:3", 2 / 3),
        ("9:16", 9 / 16),
    )
    return min(options, key=lambda item: abs(item[1] - ratio))[0]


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
    if (ar or "auto") == "auto" and params.get("job_type") == "i2v":
        photo = _nearest_photo_aspect(params.get("image_path") or "")
        if photo:
            ar = photo
            params.setdefault("_photo_meta", {})["video_aspect"] = photo
    short_side = int(params.get("resolution", 480))
    if (
        params.get("job_type") == "i2v"
        and (params.get("scene_intent") or "move") == "add"
        and int(params.get("seconds_per_scene") or 3) < 5
    ):
        params["seconds_per_scene"] = 5
        params.setdefault("_photo_meta", {})["seconds_raised"] = 5
        seconds = 5
    # 384p en un cuerpo se deshace. El 5B trabaja bien desde 512.
    if params.get("job_type") == "i2v" and short_side < 512:
        short_side = 512
        params.setdefault("_photo_meta", {})["resolution_raised"] = 512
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
        "3:2":   (3, 2),
        "3:4":   (3, 4),
        "2:3":   (2, 3),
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
            zimage = (params.get("image_engine") or "") == "z_image_turbo"
            unet = str(params.get("zimage_unet") or "")
            try:
                import gpu_select

                px_w, px_h = gpu_select.fit_image_canvas(
                    px_w,
                    px_h,
                    zimage=zimage,
                    zimage_bf16="bf16" in unet.lower(),
                )
            except Exception:
                if zimage:
                    longest = max(px_w, px_h)
                    if longest > 1024:
                        scale = 1024 / float(longest)
                        px_w = int(px_w * scale)
                        px_h = int(px_h * scale)
                px_w = max(256, (px_w // 8) * 8)
                px_h = max(256, (px_h // 8) * 8)
            if (params.get("image_engine") or "") == "kontext":
                ratio = px_w / float(max(px_h, 1))
                px_w, px_h = min(
                    (
                        (672, 1568), (688, 1504), (720, 1456), (752, 1392),
                        (800, 1328), (832, 1248), (880, 1184), (944, 1104),
                        (1024, 1024), (1104, 944), (1184, 880), (1248, 832),
                        (1328, 800), (1392, 752), (1456, 720), (1504, 688),
                        (1568, 672),
                    ),
                    key=lambda wh: abs((wh[0] / wh[1]) - ratio),
                )
            params["width"], params["height"] = px_w, px_h
            for node in workflow.values():
                if not isinstance(node, dict):
                    continue
                ct = node.get("class_type")
                if ct in {"EmptyLatentImage", "EmptySD3LatentImage", "ImageScale"}:
                    inp = node.setdefault("inputs", {})
                    if not isinstance(inp.get("width"), list):
                        inp["width"] = (px_w // 8) * 8
                    if not isinstance(inp.get("height"), list):
                        inp["height"] = (px_h // 8) * 8
                    if ct in {"EmptyLatentImage", "EmptySD3LatentImage"}:
                        logger.info(
                            "flux_image %s canvas → %dx%d",
                            ct,
                            inp["width"],
                            inp["height"],
                        )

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
            if "num_frames" in inp and not is_sculptor and not isinstance(inp["num_frames"], list):
                inp["num_frames"] = num_frames
            if "generation_width" in inp and not isinstance(inp["generation_width"], list):
                inp["generation_width"] = w
            if "generation_height" in inp and not isinstance(inp["generation_height"], list):
                inp["generation_height"] = h

    if params.get("job_type") == "motion":
        for node in workflow.values():
            if isinstance(node, dict) and node.get("class_type") == "VHS_LoadVideo":
                node.setdefault("inputs", {})["frame_load_cap"] = num_frames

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
    override_low = params.get("unet_low")
    diffusion_models = models.get("wan_models") or models.get("diffusion_models", []) or []

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") != "WanVideoModelLoader":
            continue
        inp = node.setdefault("inputs", {})
        current = inp.get("model", "")
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        is_low = " low" in f" {title}"
        target = (override_low if is_low else override) or current
        if "14b" in title:
            if diffusion_models and target not in diffusion_models:
                raise RuntimeError(
                    f"Falta el modelo de vídeo Calidad: {target}. "
                    "Descárgalo en ComfyUI/models/diffusion_models o usa el motor Rápido (Wan 5B)."
                )
            inp["model"] = target
            continue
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
    try:
        from nude_catalog import ensure_lora_visible

        linked = ensure_lora_visible(lora_name)
        if linked and linked != lora_name:
            return linked
    except Exception:
        logger.debug("ensure_lora_visible falló para %s", lora_name, exc_info=True)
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


def _match_installed_lora(name: str, installed: list | None) -> str:
    """Devuelve el texto exacto que ComfyUI tiene en el desplegable.

    Wan lista las LoRA con carpeta, p. ej. genesis_nude\\archivo.safetensors.
    El menú manda solo el archivo y ComfyUI lo rechaza.
    """
    if not name or not installed:
        return name
    norm = name.replace("\\", "/").lower()
    bare = norm.rsplit("/", 1)[-1]
    bare_hit = None
    for entry in installed:
        token = (entry or "").replace("\\", "/")
        low = token.lower()
        if low == norm:
            return entry
        if low.rsplit("/", 1)[-1] == bare and bare_hit is None:
            bare_hit = entry
    return bare_hit or name


def _prepare_lora_entries(params: dict) -> list[dict]:
    loras_list = params.get("loras")
    if not loras_list:
        raw = (params.get("lora_name") or "").strip()
        if raw and raw.lower() != "none":
            loras_list = [{"name": raw, "strength": float(params.get("lora_strength", 1.0))}]
        else:
            return []
    installed = params.get("_comfy_lora_names") or []
    is_video = (params.get("job_type") or "") in {"i2v", "t2v", "extend", "motion"}
    ready: list[dict] = []
    skipped: list[dict] = []
    for entry in loras_list:
        raw = (entry.get("name") or "").strip()
        if not raw or raw.lower() == "none":
            continue
        resolved = _match_installed_lora(_resolve_lora_comfy_name(raw), installed)
        if is_video:
            import lora_arch

            unet = params.get("unet_high") or "wan2.2_ti2v_5B_fp16.safetensors"
            arch = lora_arch.lora_arch_by_comfy_name(resolved)
            want = lora_arch.video_arch_for_unet(unet)
            if arch != "unknown" and arch != want:
                skipped.append({
                    "name": resolved,
                    "lora_arch": lora_arch.ARCH_LABELS.get(arch, arch),
                    "model_arch": lora_arch.ARCH_LABELS.get(want, want),
                })
                continue
        item = dict(entry)
        item["name"] = resolved
        ready.append(item)
    if skipped:
        params.setdefault("_photo_meta", {})["video_loras_skipped"] = skipped
        logger.warning("LoRA de vídeo descartadas por arquitectura: %s", skipped)
    return ready


def _apply_zimage_unet(workflow: dict, params: dict) -> None:
    """Cambia el modelo Z-Image del workflow. Los .gguf necesitan el nodo de ComfyUI-GGUF."""
    if (params.get("image_engine") or "") != "z_image_turbo":
        return
    unet = Path(str(params.get("zimage_unet") or "").replace("\\", "/")).name
    if not unet:
        return
    node = workflow.get("1")
    if not isinstance(node, dict) or node.get("class_type") != "UNETLoader":
        return
    if unet.lower().endswith(".gguf"):
        workflow["1"] = {
            "class_type": "UnetLoaderGGUF",
            "_meta": node.get("_meta") or {},
            "inputs": {"unet_name": unet},
        }
    else:
        node.setdefault("inputs", {})["unet_name"] = unet
    params.setdefault("_photo_meta", {})["zimage_unet"] = unet


def _attach_zimage_lora(workflow: dict, params: dict) -> None:
    """Inserta LoraLoader solo si el usuario eligió una LoRA Z-Image."""
    if (params.get("image_engine") or "") != "z_image_turbo":
        return
    raw = (params.get("lora_name") or "").strip()
    if not raw or raw.lower() == "none":
        return
    name = _resolve_lora_comfy_name(raw)
    strength = float(params.get("lora_strength", 0.8) or 0.8)
    workflow["11"] = {
        "class_type": "LoraLoader",
        "_meta": {"title": "LoRA Z-Image"},
        "inputs": {
            "model": ["1", 0],
            "clip": ["2", 0],
            "lora_name": name,
            "strength_model": strength,
            "strength_clip": strength,
        },
    }
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") == "ModelSamplingAuraFlow":
            node.setdefault("inputs", {})["model"] = ["11", 0]
        if node.get("class_type") == "CLIPTextEncode":
            title = ((node.get("_meta") or {}).get("title") or "").lower()
            if "negative" not in title:
                node.setdefault("inputs", {})["clip"] = ["11", 1]


_DISTILLED_LORA_TOKENS = ("turbo", "lightx2v", "4step", "lightning")


def _pick_wan5b_turbo(installed: list) -> str:
    """La Turbo de TI2V 5B, preferiendo rank 64 frente a la adaptive."""
    best = ""
    for name in installed or []:
        low = (name or "").lower()
        if "turbo" not in low or "14b" in low or "a14b" in low:
            continue
        if "5b" not in low and "ti2v" not in low:
            continue
        if not best or ("rank_64" in low and "adaptive" in best.lower()):
            best = name
    return best


def _drop_distilled_video_loras(params: dict) -> None:
    """El atajo de 4 pasos pega el vídeo a la foto. Para meter a alguien hay que quitarlo."""
    if _is_distilled_video_lora(params.get("lora_name") or ""):
        params["lora_name"] = None
    if _is_distilled_video_lora(params.get("age_lora_name") or ""):
        params["age_lora_name"] = None
    if params.get("loras"):
        params["loras"] = [
            e for e in params["loras"]
            if not (isinstance(e, dict) and _is_distilled_video_lora(e.get("name") or ""))
        ]


def _apply_scene_add_sampler(workflow: dict, params: dict) -> None:
    """15 pasos y CFG 6 en el 5B: el texto pesa. El 14B lleva su propio ajuste."""
    if (params.get("video_engine") or "") == "wan14b":
        return
    explicit = bool(params.get("_explicit_video_action"))
    if (params.get("scene_intent") or "move") != "add" and not explicit:
        return
    if (params.get("job_type") or "") not in {"i2v", "t2v", "extend"}:
        return
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "WanVideoSampler":
            continue
        inp = node.setdefault("inputs", {})
        if "start_step" in inp:
            continue
        inp["steps"] = 15
        inp["cfg"] = 6.0
        if not isinstance(inp.get("shift"), (int, float)):
            inp["shift"] = 5.0
    reason = "explicit_action" if explicit and (params.get("scene_intent") or "move") != "add" else "scene_add"
    params.setdefault("_photo_meta", {})["video_sampler"] = {
        "steps": 15,
        "cfg": 6.0,
        "reason": reason,
    }
    if not explicit or (params.get("scene_intent") or "move") == "add":
        params.setdefault("_photo_meta", {})["scene_intent"] = "add"


def _apply_14b_prompt_sampler(workflow: dict, params: dict) -> None:
    """El 14B de Calidad obedece el texto.

    El atajo Lightx2v a 4 pasos y CFG 1 deja el negativo mudo y no puede
    inventar a una persona. El tramo de ruido alto va sin esa LoRA y a CFG 3.5,
    que es el valor de referencia del I2V 14B. El tramo bajo conserva la LoRA
    y CFG 1 para cerrar el clip en 8 GB.

    «Meter a alguien» y una mamada o corrida usan ese tramo: si no, el texto
    no mete la polla en la boca y el semen sale como agua. Con «Mover la foto»
    en cualquier otra acción el 14B va con Lightx2v en los dos tramos, 6 pasos,
    CFG 1 y shift 5: así los LoRA Wan 14B mandan.
    """
    if (params.get("video_engine") or "") != "wan14b":
        return
    if (params.get("job_type") or "") not in {"i2v", "t2v", "extend"}:
        return
    explicit = bool(params.get("_explicit_video_action"))
    if (params.get("scene_intent") or "move") != "add" and not explicit:
        for node in workflow.values():
            if not isinstance(node, dict) or node.get("class_type") != "WanVideoSampler":
                continue
            inp = node.setdefault("inputs", {})
            if "start_step" not in inp:
                continue
            inp["steps"] = 6
            inp["cfg"] = 1.0
            inp["shift"] = 5.0
            if int(inp.get("start_step") or 0) == 0:
                inp["end_step"] = 3
            else:
                inp["start_step"] = 3
                inp["end_step"] = -1
        params.setdefault("_photo_meta", {})["video_sampler"] = {
            "steps": 6,
            "cfg": 1.0,
            "shift": 5.0,
            "reason": "wan14b_lightning",
        }
        return
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if node.get("class_type") == "WanVideoLoraSelect" and "speed lora high" in title:
            # Este nodo solo acepta un archivo de la lista. 'none' rechaza el envío.
            # Fuerza 0 deja el 14B de ruido alto sin el atajo de 4 pasos.
            node.setdefault("inputs", {})["strength"] = 0.0
        if node.get("class_type") != "WanVideoSampler" or "start_step" not in (node.get("inputs") or {}):
            continue
        inp = node.setdefault("inputs", {})
        inp["steps"] = 8
        inp["shift"] = 5.0
        if int(inp.get("start_step") or 0) == 0:
            inp["cfg"] = 3.5
            inp["end_step"] = 2
        else:
            inp["cfg"] = 1.0
            inp["start_step"] = 2
            inp["end_step"] = -1
    reason = "explicit_action" if explicit and (params.get("scene_intent") or "move") != "add" else "wan14b_prompt"
    params.setdefault("_photo_meta", {})["video_sampler"] = {
        "steps": 8,
        "high_cfg": 3.5,
        "low_cfg": 1.0,
        "reason": reason,
    }


def _ensure_wan5b_speed_lora(params: dict) -> None:
    """El motor Rápido (Wan 5B) lleva su LoRA Turbo sola, como el 14B lleva Lightx2v.

    Sin ella el workflow hace 15 pasos a CFG 6 y, si el usuario la añade a mano
    sin cambiar el CFG, la imagen se derrite.
    «Meter a alguien» no lleva esa LoRA: a 4 pasos el texto no puede crear una persona.
    """
    if (params.get("scene_intent") or "move") == "add" or params.get("_explicit_video_action"):
        _drop_distilled_video_loras(params)
        return
    if (params.get("job_type") or "") not in {"i2v", "t2v", "extend"}:
        return
    if (params.get("video_engine") or "") == "wan14b":
        return
    if "14b" in (params.get("unet_high") or "").lower():
        return
    names: list[str] = []
    for key in ("lora_name", "age_lora_name"):
        raw = (params.get(key) or "").strip()
        if raw and raw.lower() != "none":
            names.append(raw)
    for entry in params.get("loras") or []:
        if isinstance(entry, dict):
            raw = (entry.get("name") or "").strip()
            if raw and raw.lower() != "none":
                names.append(raw)
    if any(_is_distilled_video_lora(n) for n in names):
        return
    turbo = _pick_wan5b_turbo(params.get("_comfy_lora_names") or [])
    if not turbo:
        return
    loras = [dict(e) for e in (params.get("loras") or []) if isinstance(e, dict)]
    if not loras:
        raw = (params.get("lora_name") or "").strip()
        if raw and raw.lower() != "none":
            loras.append({"name": raw, "strength": float(params.get("lora_strength") or 1.0)})
    loras.insert(0, {"name": turbo, "strength": 1.0, "role": "speed"})
    params["loras"] = loras
    params.setdefault("_photo_meta", {})["wan5b_speed_lora"] = turbo


def _is_distilled_video_lora(name: str) -> bool:
    low = (name or "").lower()
    return any(tok in low for tok in _DISTILLED_LORA_TOKENS)


def _apply_distilled_video_sampler(workflow: dict, params: dict) -> None:
    """Una LoRA Turbo de Wan está destilada a 4 pasos y CFG 1.

    El workflow 5B trae 15 pasos y CFG 6, que es lo correcto sin esa LoRA.
    Con ella puesta, ese CFG derrite la imagen en manchas de color.
    El sampler partido del 14B (start_step) ya va a CFG 1 y no se toca.
    """
    names: list[str] = []
    for key in ("lora_name", "age_lora_name"):
        raw = (params.get(key) or "").strip()
        if raw:
            names.append(raw)
    for entry in params.get("loras") or []:
        if isinstance(entry, dict):
            raw = (entry.get("name") or "").strip()
            if raw:
                names.append(raw)
    if not any(_is_distilled_video_lora(n) for n in names):
        return
    tuned = False
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "WanVideoSampler":
            continue
        inp = node.setdefault("inputs", {})
        if "start_step" in inp:
            continue
        inp["steps"] = 4
        inp["cfg"] = 1.0
        if not isinstance(inp.get("shift"), (int, float)):
            inp["shift"] = 5.0
        tuned = True
    if tuned:
        params.setdefault("_photo_meta", {})["video_sampler"] = {
            "steps": 4,
            "cfg": 1.0,
            "reason": "lora_turbo",
        }


def _ensure_sdxl_lora_node(workflow: dict, params: dict) -> None:
    """Si hay LoRA de acto y el workflow SDXL no tiene LoraLoader, la encaja tras el checkpoint."""
    raw = (params.get("lora_name") or "").strip()
    if not raw or raw.lower() == "none":
        return
    if any(
        isinstance(node, dict) and node.get("class_type") == "LoraLoader"
        for node in workflow.values()
    ):
        return
    ckpt_id = next(
        (
            str(key)
            for key, node in workflow.items()
            if isinstance(node, dict) and node.get("class_type") == "CheckpointLoaderSimple"
        ),
        "",
    )
    if not ckpt_id:
        return
    numeric = [int(key) for key in workflow if str(key).isdigit()]
    node_id = str((max(numeric) + 1) if numeric else 90)
    name = _resolve_lora_comfy_name(raw)
    strength = float(params.get("lora_strength", 0.85) or 0.85)
    workflow[node_id] = {
        "class_type": "LoraLoader",
        "_meta": {"title": "LoRA acto"},
        "inputs": {
            "model": [ckpt_id, 0],
            "clip": [ckpt_id, 1],
            "lora_name": name,
            "strength_model": strength,
            "strength_clip": strength,
        },
    }
    for key, node in workflow.items():
        if str(key) == node_id or not isinstance(node, dict):
            continue
        inputs = node.setdefault("inputs", {})
        for field, link in list(inputs.items()):
            if link == [ckpt_id, 0] and field == "model":
                inputs[field] = [node_id, 0]
            elif link == [ckpt_id, 1] and field == "clip":
                inputs[field] = [node_id, 1]


def _inject_loras(workflow: dict, params: dict) -> None:
    """Inject LoRAs into workflow nodes.

    Priority order:
      1. WanVideoLoraSelectMulti  (Wan video, up to 5)
      2. WanVideoLoraSelect       (Wan video, single)
      3. LoraLoader               (SDXL/flux_image workflows)
    If no LoRA is selected, sets lora_name='none' so the node is a pass-through.
    """
    loras_list = _prepare_lora_entries(params)

    installed = params.get("_comfy_lora_names") or []
    for node in workflow.values():
        if isinstance(node, dict) and node.get("class_type") == "WanVideoLoraSelect" \
                and "fijo" in ((node.get("_meta") or {}).get("title") or "").lower():
            inp = node.setdefault("inputs", {})
            inp["lora"] = _match_installed_lora(inp.get("lora", ""), installed)

    multi_nodes = [
        n for n in workflow.values()
        if isinstance(n, dict) and n.get("class_type") == "WanVideoLoraSelectMulti"
    ]
    import lora_arch

    for node in multi_nodes:
        inp = node.setdefault("inputs", {})
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        noise = "high" if "high" in title else "low" if "low" in title else ""
        for i in range(5):
            if loras_list and i < len(loras_list):
                name = loras_list[i]["name"]
                pair = lora_arch.wan_noise_pair(name, installed) if noise else None
                if pair:
                    name = pair[0] if noise == "high" else pair[1]
                inp[f"lora_{i}"] = name
                inp[f"strength_{i}"] = float(loras_list[i].get("strength", 1.0))
            else:
                inp[f"lora_{i}"] = "none"
                inp[f"strength_{i}"] = 1.0
    if multi_nodes:
        return

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        if ct == "WanVideoLoraSelect":
            if "fijo" in ((node.get("_meta") or {}).get("title") or "").lower():
                continue
            if loras_list:
                node["inputs"]["lora"] = loras_list[0]["name"]
                node["inputs"]["strength"] = float(loras_list[0].get("strength", 1.0))
            return
        if ct == "LoraLoader":
            pass  # múltiples LoraLoader: ver bloque tras el bucle

    lora_loaders = sorted(
        [
            (k, n)
            for k, n in workflow.items()
            if isinstance(n, dict) and n.get("class_type") == "LoraLoader"
        ],
        key=lambda x: int(x[0]) if str(x[0]).isdigit() else str(x[0]),
    )
    installed = params.get("_comfy_lora_names") or []

    def _norm_lora_name(raw: str) -> str:
        try:
            import character_evolution as cev

            resolved = cev.match_comfy_lora_name(raw, installed) if installed else raw
            if installed and resolved not in installed:
                bare = resolved.replace("\\", "/").rsplit("/", 1)[-1].lower()
                for n in installed:
                    if (n or "").replace("\\", "/").rsplit("/", 1)[-1].lower() == bare:
                        return n
            return resolved
        except Exception:
            return raw

    def _lora_loader_role(node: dict) -> str | None:
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if "age" in title and "slider" in title:
            return "age"
        if "identity" in title:
            return "identity"
        return None

    if len(lora_loaders) > 1 and loras_list:
        by_role: dict[str, dict] = {}
        unroled: list[dict] = []
        for entry in loras_list:
            role = (entry.get("role") or "").strip().lower()
            if role in {"age", "identity"}:
                by_role[role] = entry
            else:
                unroled.append(entry)
        if not by_role and unroled:
            if len(unroled) == 1:
                by_role["age"] = unroled[0]
            else:
                by_role["identity"] = unroled[0]
                by_role["age"] = unroled[1]

        for _, node in lora_loaders:
            role = _lora_loader_role(node)
            inp = node.setdefault("inputs", {})
            entry = by_role.get(role or "")
            if not entry:
                inp["strength_model"] = 0.0
                inp["strength_clip"] = 0.0
                continue
            inp["lora_name"] = _norm_lora_name(entry["name"])
            s = float(entry.get("strength", 1.0))
            inp["strength_model"] = s
            inp["strength_clip"] = s
        return

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") != "LoraLoader":
            continue
        inp = node.setdefault("inputs", {})
        if loras_list:
            inp["lora_name"] = _norm_lora_name(loras_list[0]["name"])
            s = float(loras_list[0].get("strength", 1.0))
            inp["strength_model"] = s
            inp["strength_clip"] = s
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
    end_at = params.get("ipadapter_end_at")
    applied: dict[str, float] = {}

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        ct = node.get("class_type", "")
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        inp = node.setdefault("inputs", {})

        is_pulid_apply = (
            ct in {"easy pulIDApply", "easy pulIDApplyADV", "ApplyPulid", "ApplyPulidAdvanced"}
            or "pulid" in title
        )
        is_faceid_apply = (
            not is_pulid_apply
            and ct == "easy ipadapterApply"
            and "faceid" in title
        )
        is_body_apply = ct == "easy ipadapterApply" and "subject body" in title
        is_pose_apply = (
            not is_faceid_apply
            and not is_body_apply
            and ct == "easy ipadapterApply"
            and ("pose" in title or ("composition" in title and "subject" not in title))
        )
        is_style_apply = (
            ct == "easy ipadapterApply"
            and not is_pose_apply
            and not is_faceid_apply
            and not is_body_apply
            and ("location" in title or ("style" in title and "subject" not in title))
        )
        is_identity_apply = (
            not is_pose_apply
            and not is_style_apply
            and not is_faceid_apply
            and not is_pulid_apply
            and not is_body_apply
            and (ct == "easy ipadapterApply" or ("ipadapter" in title and "subject" in title))
        )
        is_style_comp = (
            ct == "easy ipadapterStyleComposition"
            or "style + pose" in title
        )

        if is_pulid_apply:
            if sub is not None:
                w = max(0.3, min(1.6, float(sub)))
                inp["weight"] = w
                applied["identity"] = w
                applied["pulid"] = w
        elif is_faceid_apply:
            if sub is not None:
                w = max(0.2, min(1.4, float(sub)))
                inp["weight"] = w
                inp["weight_faceidv2"] = max(0.5, min(1.5, w * 1.15))
                applied["identity"] = w
                applied["faceid_v2"] = float(inp["weight_faceidv2"])
        elif is_body_apply:
            body = params.get("body_strength")
            if body is not None:
                bw = max(0.0, min(1.0, float(body)))
                inp["weight"] = bw
                if "lora_strength" in inp:
                    inp["lora_strength"] = 0.0 if bw <= 0 else max(0.05, min(0.6, bw))
                applied["body"] = bw
        elif is_pose_apply:
            if pose is not None:
                w = max(0.1, min(1.5, float(pose)))
                inp["weight"] = w
                applied["composition"] = w
        elif is_style_apply:
            style_w = params.get("style_strength")
            if style_w is not None:
                sw = max(0.05, min(1.2, float(style_w)))
                if "extra" in title:
                    if params.get("_story_two_plates"):
                        sw = max(0.05, min(1.2, sw * 0.6))
                    else:
                        sw = 0.05
                inp["weight"] = sw
                applied["style_extra" if "extra" in title else "style"] = sw
        elif is_identity_apply:
            if sub is not None:
                w = max(0.1, min(1.5, float(sub)))
                inp["weight"] = w
                applied["identity"] = w
            if end_at is not None and "end_at" in inp:
                inp["end_at"] = max(0.35, min(1.0, float(end_at)))
                applied["end_at"] = float(end_at)
            if params.get("age_mirror") and "use_tiled" in inp:
                inp["use_tiled"] = True
        if is_style_comp:
            if pose is not None:
                w = max(0.1, min(1.5, float(pose)))
                inp["weight_composition"] = w
                applied["composition"] = w
            style_w = params.get("style_strength")
            if style_w is not None and "weight_style" in inp:
                sw = max(0.05, min(1.2, float(style_w)))
                inp["weight_style"] = sw
                applied["style"] = sw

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
    if restore == "none":
        for node in workflow.values():
            if isinstance(node, dict) and node.get("class_type") == "ReActorFaceBoost":
                node.setdefault("inputs", {})["enabled"] = False
    job_id = (params.get("_job_id") or "").strip()
    for node in workflow.values():
        if not isinstance(node, dict) or node.get("class_type") != "SaveImage":
            continue
        title = (node.get("_meta", {}).get("title") or "").lower()
        if "save" in title or node.get("class_type") == "SaveImage":
            prefix = node.setdefault("inputs", {}).get("filename_prefix") or "genesis_identity_face_reactor"
            if job_id:
                node.setdefault("inputs", {})["filename_prefix"] = f"{prefix}_{job_id[:8]}"
            break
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


async def _measure_scene_faces(
    cli: httpx.AsyncClient,
    base: str,
    scene_url: str,
    subject_paths: list[str],
) -> list[int]:
    """Qué cara generada corresponde a cada foto, por parecido. Si no se puede medir, por tamaño."""
    fallback = list(range(len(subject_paths)))
    if not subject_paths:
        return []
    try:
        raw = await cli.get(scene_url, timeout=60.0)
        raw.raise_for_status()
    except Exception as exc:
        logger.warning("no se pudo bajar la escena para medir caras: %s", exc)
        return fallback
    suffix = ".jpg" if ".jpg" in scene_url.lower() else ".png"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(raw.content)
        scene_path = tmp.name
    try:
        from scene_ref_fit import _comfy_python, _helper

        py = _comfy_python()
        helper = _helper()
        if py is None or not helper.is_file():
            return fallback
        proc = await asyncio.to_thread(
            __import__("subprocess").run,
            [str(py), str(helper), "--assign", scene_path, *subject_paths],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip().startswith("{")]
        if not lines:
            logger.warning("medir caras sin salida: %s", (proc.stderr or "")[-300:])
            return fallback
        data = json.loads(lines[-1])
        got = data.get("assignments")
        if not isinstance(got, list) or len(got) != len(subject_paths):
            return fallback
        logger.info("caras medidas %s escena=%s", got, data.get("scene_faces"))
        return [int(item) for item in got]
    except Exception as exc:
        logger.warning("medir caras falló: %s", exc)
        return fallback
    finally:
        Path(scene_path).unlink(missing_ok=True)


async def _klein_lock_face(
    cli: httpx.AsyncClient,
    base: str,
    klein_url: str,
    params: dict,
    progress_cb,
    *,
    face_path: str = "",
    input_faces_index: str = "0",
    message: str = "Pegando la cara de la foto…",
) -> str:
    """Pega una cara medida. Sin GFPGAN. Si ReActor devuelve negro, se descarta."""
    face_path = (face_path or params.get("face_path") or params.get("image_path") or "").strip()
    if not face_path or not Path(face_path).is_file():
        return ""
    restore = "none"
    wf_path = Path(__file__).parent / "workflows" / "identity_face_reactor.json"
    if not wf_path.is_file():
        return ""
    face_src = face_path
    try:
        from identity_face_auto import crop_primary_face

        cropped = await asyncio.to_thread(crop_primary_face, face_path)
        if cropped:
            face_src = str(cropped)
            params.setdefault("_photo_meta", {})["face_crop"] = face_src
    except Exception:
        logger.debug("klein face crop omitido", exc_info=True)
    try:
        await progress_cb(
            stage="processing",
            message=message,
            progress=88,
        )
        await cum.free_vram(base, wait_sec=3.0)
        raw = await cli.get(klein_url, timeout=60.0)
        raw.raise_for_status()
        suffix = ".png"
        if ".jpg" in klein_url.lower():
            suffix = ".jpg"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(raw.content)
            tmp_path = tmp.name
        try:
            scene_name = await _comfy_upload_image(
                cli, base, tmp_path, upload_as=f"klein_lock_{uuid.uuid4().hex[:8]}{suffix}"
            )
            face_name = await _comfy_upload_image(cli, base, face_src)
        finally:
            Path(tmp_path).unlink(missing_ok=True)
        workflow = json.loads(wf_path.read_text(encoding="utf-8"))
        workflow.pop("_comment", None)
        _inject_source_image(workflow, scene_name)
        _inject_node_image(workflow, face_name, title_keyword="face")
        params["face_restore_model"] = restore
        params["face_restore_visibility"] = 0.0
        params["codeformer_weight"] = 0.0
        params["input_faces_index"] = str(input_faces_index or "0")
        params["source_faces_index"] = "0"
        _inject_reactor_params(workflow, params)
        locked = await _submit_and_wait_image(cli, base, workflow, progress_cb, seconds=180)
        if not locked:
            return ""
        checked = await cli.get(locked, timeout=60.0)
        checked.raise_for_status()
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as out:
            out.write(checked.content)
            out_path = out.name
        try:
            from identity_face_auto import is_output_mostly_black
            from identity_face_reactor import is_reactor_nsfw_block_output

            blocked = is_reactor_nsfw_block_output(Path(out_path)) or is_output_mostly_black(Path(out_path))
        finally:
            Path(out_path).unlink(missing_ok=True)
        if blocked:
            logger.warning("cara pegada descartada: ReActor devolvió negro")
            return ""
        return locked
    except Exception as exc:
        logger.warning("klein face lock falló: %s", exc)
        return ""


async def _submit_and_wait_image(
    cli: httpx.AsyncClient,
    base: str,
    workflow: dict,
    progress_cb,
    *,
    seconds: int = 180,
) -> str:
    client_id = uuid.uuid4().hex
    resp = await cli.post(f"{base}/prompt", json={"prompt": workflow, "client_id": client_id})
    resp.raise_for_status()
    prompt_id = (resp.json() or {}).get("prompt_id")
    if not prompt_id:
        return ""
    attempts = max(8, seconds // 2)
    for attempt in range(attempts):
        await asyncio.sleep(2)
        hist = await cli.get(f"{base}/history/{prompt_id}")
        if hist.status_code != 200:
            continue
        data = (hist.json() or {}).get(prompt_id) or {}
        url = _extract_comfy_output_url(base, data.get("outputs") or {}, "klein_edit")
        if url:
            return url
        if data.get("status", {}).get("status_str") == "error":
            raise RuntimeError(
                cum.format_comfy_status_messages(data.get("status", {}).get("messages", []))
            )
        if attempt % 5 == 0:
            await progress_cb(
                stage="processing",
                message="Pegando tu cara (ReActor)…",
                progress=min(98, 88 + attempt),
            )
    return ""


def _photo_checkpoint_ok(name: str) -> bool:
    """Las fotos salen de un workflow SDXL. Natural Sin RC1 es SD 1.5 y rompe la imagen."""
    return "naturalsin" not in (name or "").lower()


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
    age_mirror = bool(params.get("age_mirror") or params.get("job_type") == "character_evolution")

    target = ""

    _HINT_KEYWORDS = {
        "realvis": ["realvisxl", "realvis"],
        "dreamshaper": ["lightningdpmsde", "lightning", "dreamshaper"],
        "juggernaut": ["juggernaut-xl_v9", "juggernautxl_v9", "juggernaut_v9", "juggernaut"],
    }

    # Selección explícita del usuario
    if explicit:
        if explicit in checkpoints and _photo_checkpoint_ok(explicit):
            target = explicit
        else:
            for c in checkpoints:
                if explicit.lower() in c.lower() and _photo_checkpoint_ok(c):
                    target = c
                    break

    if not target and profile_hint in _HINT_KEYWORDS:
        for kw in _HINT_KEYWORDS[profile_hint]:
            for c in checkpoints:
                if kw in c.lower() and _photo_checkpoint_ok(c):
                    target = c
                    break
            if target:
                break

    if not target and age_mirror:
        try:
            import character_evolution as cev

            target = cev.pick_age_mirror_checkpoint(checkpoints, preferred=explicit) or ""
        except Exception:
            target = ""

    if not target:
        if quality_mode == "fast" and not age_mirror:
            # Modo rápido: Lightning o DreamShaper turbo
            fast_kws = ["lightningdpmsde", "lightning", "dreamshaper", "turbo"]
            for kw in fast_kws:
                for c in checkpoints:
                    if kw in c.lower() and _photo_checkpoint_ok(c):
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
                    if kw in c.lower() and _photo_checkpoint_ok(c):
                        target = c
                        break
                if target:
                    break
            if not target:
                non_lightning = [c for c in checkpoints
                                 if "lightning" not in c.lower() and "turbo" not in c.lower()
                                 and _photo_checkpoint_ok(c)]
                if non_lightning:
                    target = non_lightning[0]

    if target:
        for node in workflow.values():
            if isinstance(node, dict) and node.get("class_type") == "CheckpointLoaderSimple":
                node["inputs"]["ckpt_name"] = target
                logger.info("flux_image checkpoint mode=%s → %s", quality_mode, target)
                break


def _workflow_checkpoint_name(workflow: dict) -> str:
    for node in workflow.values():
        if isinstance(node, dict) and node.get("class_type") == "CheckpointLoaderSimple":
            return str((node.get("inputs") or {}).get("ckpt_name") or "")
    return ""


def _checkpoint_sampler_recipe(name: str) -> dict | None:
    """Pasos y CFG que ese checkpoint aguanta. Lightning a 28 pasos solo quema tiempo."""
    n = (name or "").lower()
    if not n:
        return None
    if "zimage" in n or "z_image" in n or "z-image" in n:
        return {"steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "reason": "zimage_turbo"}
    if "lustify" in n and "inpaint" not in n:
        # Ficha de Lustify: DPM++ 2M SDE Karras, ~30 pasos, CFG 2.5–4.5.
        return {"steps": 30, "cfg": 3.5, "sampler_name": "dpmpp_2m_sde", "scheduler": "karras", "reason": "lustify"}
    if any(tok in n for tok in ("lightning", "turbo", "lcm")):
        baked_sde = "dpmsde" in n or "sde" in n
        return {
            "steps": 8,
            "cfg": 2.0,
            "sampler_name": "dpmpp_sde" if baked_sde else "euler",
            "scheduler": "karras" if baked_sde else "sgm_uniform",
            "reason": "lightning",
        }
    return None


def _inject_steps_cfg(workflow: dict, params: dict) -> None:
    """Inyecta steps, CFG, sampler y scheduler según el modelo, no solo el modo de calidad."""
    quality_mode = params.get("quality_mode", "quality")
    preset = _PHOTO_QUALITY_PRESETS.get(quality_mode, _PHOTO_QUALITY_PRESETS["quality"])
    age_mirror = bool(params.get("age_mirror") or params.get("job_type") == "character_evolution")
    ckpt = (params.get("checkpoint") or "").strip() or _workflow_checkpoint_name(workflow)
    recipe = None if age_mirror else _checkpoint_sampler_recipe(ckpt)

    if (params.get("image_engine") or "") == "z_image_turbo":
        steps, cfg = 8, 1.0
        sampler, scheduler = "euler", "simple"
        reason = "zimage_turbo"
    elif (params.get("image_engine") or "") == "kontext":
        steps, cfg = 20, 1.0
        sampler, scheduler = "euler", "simple"
        reason = "kontext"
    elif recipe:
        requested_steps = int(params.get("steps") or 0)
        requested_cfg = float(params.get("cfg") or 0)
        steps = recipe["steps"] if requested_steps <= 0 or requested_steps > recipe["steps"] + 2 else requested_steps
        cfg = recipe["cfg"] if requested_cfg <= 0 or requested_cfg > 3 else requested_cfg
        sampler = params.get("sampler_name") or recipe["sampler_name"]
        scheduler = params.get("scheduler") or recipe["scheduler"]
        reason = recipe["reason"]
    else:
        steps = int(params.get("steps") or preset["steps"])
        cfg   = float(params.get("cfg")   or preset["cfg"])
        sampler    = params.get("sampler_name") or preset["sampler_name"]
        scheduler  = params.get("scheduler")    or preset["scheduler"]
        reason = quality_mode

    if recipe or (params.get("image_engine") or "") in {"z_image_turbo", "kontext"}:
        params.setdefault("_photo_meta", {})["photo_sampler"] = {
            "steps": steps,
            "cfg": cfg,
            "reason": reason,
            "checkpoint": ckpt,
        }

    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") != "KSampler":
            continue
        title = ((node.get("_meta") or {}).get("title") or "").lower()
        if "refine" in title and "harmony" in title:
            continue
        inp = node.setdefault("inputs", {})
        inp["steps"] = steps
        inp["cfg"]   = cfg
        inp["sampler_name"] = sampler
        inp["scheduler"]    = scheduler
        logger.info(
            "KSampler steps=%d cfg=%.1f sampler=%s scheduler=%s title=%s",
            steps, cfg, sampler, scheduler, title[:40],
        )
        break
