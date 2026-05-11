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
import time
import uuid
from pathlib import Path
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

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
        self.comfyui_url: Optional[str] = os.environ.get("COMFYUI_URL") or None

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "hf_space_id": self.hf_space_id,
            "has_hf_token": bool(self.hf_token),
            "comfyui_url": self.comfyui_url or "",
            "available_modes": ["mock", "hf_space", "local_comfyui"],
        }

    def load_from(self, doc: dict) -> None:
        if not doc:
            return
        self.mode = doc.get("mode", self.mode)
        self.hf_space_id = doc.get("hf_space_id", self.hf_space_id)
        self.hf_token = doc.get("hf_token") or self.hf_token
        self.comfyui_url = doc.get("comfyui_url") or self.comfyui_url

    def update(self, mode=None, hf_token=None, comfyui_url=None, hf_space_id=None) -> None:
        if mode and mode in {"mock", "hf_space", "local_comfyui"}:
            self.mode = mode
        if hf_token is not None:
            self.hf_token = hf_token or None
        if comfyui_url is not None:
            self.comfyui_url = (comfyui_url.rstrip("/") if comfyui_url else None) or None
        if hf_space_id:
            self.hf_space_id = hf_space_id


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

    if mode == "hf_space":
        try:
            return await _generate_hf(job_type, params, progress_cb)
        except Exception as e:
            logger.exception("HF Space failed, fallback mock")
            return await _generate_mock(job_type, params, progress_cb, note=f"Fallback mock (HF error: {e})")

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
    return {"video_url": random.choice(SAMPLE_VIDEOS),
            "meta": {"engine": "mock", "note": note, "job_type": job_type}}


# ---------------------------------------------------------------------------
# HuggingFace Space (dynamic endpoint discovery)
# ---------------------------------------------------------------------------

async def _generate_hf(job_type, params, progress_cb) -> dict:
    await progress_cb(stage="queued", message="Conectando con HF Space ZeroGPU...", progress=5)

    def _sync() -> Any:
        from gradio_client import Client, handle_file  # noqa: WPS433
        client = Client(config.hf_space_id, hf_token=config.hf_token)
        api = client.view_api(return_format="dict")  # discovery
        named = api.get("named_endpoints", {})
        # Heuristic: pick endpoint whose name contains the job_type token
        token_map = {"i2v": ["i2v", "image"], "t2v": ["t2v", "text"], "extend": ["extend", "v2v", "video"]}
        chosen = None
        for ep_name in named:
            low = ep_name.lower()
            if any(tok in low for tok in token_map.get(job_type, [])):
                chosen = ep_name
                break
        if not chosen and named:
            chosen = next(iter(named))
        if not chosen:
            raise RuntimeError("HF Space no expone endpoints accesibles")

        # Build args positionally from the endpoint signature, falling back to defaults
        sig = named[chosen].get("parameters", [])
        args = []
        for p in sig:
            label = (p.get("label") or p.get("parameter_name") or "").lower()
            ptype = (p.get("python_type", {}).get("type") or p.get("type") or "").lower()
            if "image" in label or ("file" in ptype and job_type == "i2v"):
                args.append(handle_file(params["image_path"]) if params.get("image_path") else None)
            elif "video" in label and job_type == "extend":
                args.append(handle_file(params["video_path"]) if params.get("video_path") else None)
            elif "prompt" in label or "text" in label:
                args.append(params.get("prompt", ""))
            elif "resolution" in label or "size" in label:
                args.append(params.get("resolution", 512))
            elif "second" in label or "duration" in label:
                args.append(params.get("seconds_per_scene", 3))
            elif "scene" in label or "count" in label:
                args.append(params.get("scene_count", 1))
            else:
                args.append(p.get("parameter_default"))
        return client.predict(*args, api_name=chosen)

    await progress_cb(stage="processing", message="Esperando ZeroGPU...", progress=40)
    result = await asyncio.to_thread(_sync)
    await progress_cb(stage="complete", message="HF Space respondió", progress=100)

    # Normalise result
    if isinstance(result, str):
        video_path = result
    elif isinstance(result, dict):
        video_path = result.get("video") or result.get("url") or next(iter(result.values()), "")
    elif isinstance(result, (list, tuple)) and result:
        first = result[0]
        video_path = first if isinstance(first, str) else (first.get("video") if isinstance(first, dict) else str(first))
    else:
        video_path = ""
    return {"video_url": video_path, "meta": {"engine": "hf_space", "raw_type": type(result).__name__}}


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

    async with httpx.AsyncClient(timeout=120.0) as cli:
        # 0. Discover available models so we can adapt the workflow to what the user has
        models = await _fetch_models(cli, base)
        _adapt_unet_loaders(workflow, models, params)

        # 1. Upload image to ComfyUI input/ if i2v/extend
        if job_type in {"i2v", "extend"} and params.get("image_path"):
            await progress_cb(stage="uploading", message="Subiendo imagen a ComfyUI...", progress=8)
            uploaded_name = await _comfy_upload_image(cli, base, params["image_path"])
            _inject_image(workflow, uploaded_name)
        if job_type == "extend" and params.get("video_path"):
            await progress_cb(stage="uploading", message="Subiendo video a ComfyUI...", progress=10)
            uploaded_video = await _comfy_upload_image(cli, base, params["video_path"])
            _inject_video(workflow, uploaded_video)

        # 2. Inject prompt(s) + LoRA + seeds
        prompts = params.get("prompts") or [params.get("prompt", "")]
        prompts = [p for p in prompts if p and p.strip()]
        if prompts:
            _inject_prompts(workflow, prompts)
        if params.get("lora_name"):
            _inject_lora(workflow, params["lora_name"], float(params.get("lora_strength", 1.0)))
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
        last_pct = 15
        for attempt in range(360):  # ~12 min
            await asyncio.sleep(2)
            hist = await cli.get(f"{base}/history/{prompt_id}")
            if hist.status_code == 200 and hist.json().get(prompt_id):
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                video_url = _extract_video_url(base, outputs)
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

    raise RuntimeError("Timeout esperando ComfyUI (12 min sin salida)")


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
    for _node_id, out in outputs.items():
        for key in ("gifs", "videos", "images"):
            files = out.get(key) or []
            for f in files:
                if isinstance(f, dict) and f.get("filename"):
                    if key == "images" and not f["filename"].lower().endswith((".mp4", ".webm", ".mov", ".gif")):
                        continue
                    return f"{base}/view?filename={f['filename']}&subfolder={f.get('subfolder', '')}&type={f.get('type', 'output')}"
    return ""


# ---------------------------------------------------------------------------
# Workflow mutation helpers
# ---------------------------------------------------------------------------

def _inject_image(workflow: dict, filename: str) -> None:
    for node in workflow.values():
        if node.get("class_type") == "LoadImage":
            node["inputs"]["image"] = filename


def _inject_video(workflow: dict, filename: str) -> None:
    for node in workflow.values():
        if node.get("class_type") in {"VHS_LoadVideo", "LoadVideo"}:
            node["inputs"]["video"] = filename


def _inject_prompts(workflow: dict, prompts: list[str]) -> None:
    """Inject user prompts into CLIPTextEncode nodes (positive only).

    Strategy: collect positive nodes (title doesn't contain 'Negative'),
    sort by node id, and replace text in order. Last prompt fills any extras.
    """
    positives: list[tuple[str, dict]] = []
    for node_id, node in workflow.items():
        if node.get("class_type") == "CLIPTextEncode":
            title = (node.get("_meta", {}).get("title", "") or "").lower()
            if "negative" in title:
                continue
            positives.append((node_id, node))
    positives.sort(key=lambda x: x[0])
    if not positives:
        return
    for i, (_id, node) in enumerate(positives):
        text = prompts[min(i, len(prompts) - 1)]
        if text:
            node["inputs"]["text"] = text


def _inject_lora(workflow: dict, lora_name: str, strength: float) -> None:
    for node in workflow.values():
        ct = node.get("class_type", "")
        if "LoraLoader" in ct or "Lora Loader" in ct:
            inputs = node.get("inputs", {})
            if "lora_name" in inputs:
                inputs["lora_name"] = lora_name
            if "strength_model" in inputs:
                inputs["strength_model"] = strength
            if "strength_clip" in inputs:
                inputs["strength_clip"] = strength
            if "strength" in inputs:
                inputs["strength"] = strength


def _randomize_seeds(workflow: dict) -> None:
    for node in workflow.values():
        ct = node.get("class_type", "")
        inp = node.get("inputs", {})
        if "Seed" in ct or "seed" in inp:
            # Only randomise if it's currently -1 (auto) or 0
            cur = inp.get("seed")
            if cur in (-1, 0, None):
                inp["seed"] = random.randint(1, 2**31 - 1)
