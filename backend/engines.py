"""Engine abstraction for Génesis video generation.

Supports two backends:
  - hf_space: HuggingFace Space (FrameAI4687/Omni-Video-Factory) via gradio_client
  - local_comfyui: User's own ComfyUI server via HTTP API
  - mock: Built-in placeholder for UI demo when no real engine is available
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import uuid
from pathlib import Path
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

# Sample placeholder videos used in mock mode so the UI can be exercised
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
    """Runtime engine configuration, mutable at runtime via /api/engine/config."""

    def __init__(self) -> None:
        self.mode: str = os.environ.get("ENGINE_MODE", "mock")  # mock | hf_space | local_comfyui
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

    def update(self, mode: Optional[str] = None, hf_token: Optional[str] = None,
               comfyui_url: Optional[str] = None, hf_space_id: Optional[str] = None) -> None:
        if mode and mode in {"mock", "hf_space", "local_comfyui"}:
            self.mode = mode
        if hf_token is not None:
            self.hf_token = hf_token or None
        if comfyui_url is not None:
            self.comfyui_url = comfyui_url or None
        if hf_space_id:
            self.hf_space_id = hf_space_id


config = EngineConfig()


async def check_connection() -> dict:
    """Lightweight connectivity check for the active engine."""
    if config.mode == "mock":
        return {"mode": "mock", "connected": True, "detail": "Mock engine (placeholder videos)"}

    if config.mode == "hf_space":
        url = f"https://huggingface.co/api/spaces/{config.hf_space_id}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(url)
                if r.status_code == 200:
                    data = r.json()
                    runtime = (data.get("runtime") or {}).get("stage", "UNKNOWN")
                    return {
                        "mode": "hf_space",
                        "connected": True,
                        "detail": f"Space alive · stage={runtime}",
                        "space_id": config.hf_space_id,
                    }
                return {"mode": "hf_space", "connected": False, "detail": f"HF status {r.status_code}"}
        except Exception as e:  # pragma: no cover
            return {"mode": "hf_space", "connected": False, "detail": str(e)}

    if config.mode == "local_comfyui":
        if not config.comfyui_url:
            return {"mode": "local_comfyui", "connected": False, "detail": "COMFYUI_URL no configurado"}
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{config.comfyui_url.rstrip('/')}/system_stats")
                if r.status_code == 200:
                    return {"mode": "local_comfyui", "connected": True, "detail": "ComfyUI alcanzable"}
                return {"mode": "local_comfyui", "connected": False, "detail": f"HTTP {r.status_code}"}
        except Exception as e:
            return {"mode": "local_comfyui", "connected": False, "detail": str(e)}

    return {"mode": config.mode, "connected": False, "detail": "modo desconocido"}


# ---------------------------------------------------------------------------
# Generation entry points
# ---------------------------------------------------------------------------

async def generate(job_type: str, params: dict, progress_cb) -> dict:
    """Run a generation. Returns dict {video_url, meta}."""
    mode = config.mode
    logger.info("Generation request job_type=%s mode=%s", job_type, mode)

    if mode == "hf_space":
        try:
            return await _generate_hf(job_type, params, progress_cb)
        except Exception as e:
            logger.exception("HF Space generation failed, falling back to mock")
            return await _generate_mock(job_type, params, progress_cb,
                                        note=f"Fallback mock (HF error: {e})")

    if mode == "local_comfyui":
        try:
            return await _generate_comfyui(job_type, params, progress_cb)
        except Exception as e:
            logger.exception("ComfyUI generation failed, falling back to mock")
            return await _generate_mock(job_type, params, progress_cb,
                                        note=f"Fallback mock (ComfyUI error: {e})")

    return await _generate_mock(job_type, params, progress_cb)


async def _generate_mock(job_type: str, params: dict, progress_cb, note: str = "Mock engine") -> dict:
    """Simulated generation: stage updates + delay + returns a sample video URL."""
    stages = [
        ("loading_model", "Cargando modelo OmniVideo..."),
        ("encoding_prompt", "Codificando prompt..."),
        ("denoising", "Difusión (denoising) en curso..."),
        ("decoding", "Decodificando frames..."),
        ("encoding_video", "Ensamblando MP4..."),
    ]
    total = len(stages)
    for i, (stage, msg) in enumerate(stages):
        pct = int(((i + 1) / total) * 95)
        await progress_cb(stage=stage, message=msg, progress=pct)
        await asyncio.sleep(1.2)
    video_url = random.choice(SAMPLE_VIDEOS)
    await progress_cb(stage="complete", message="Listo", progress=100)
    return {
        "video_url": video_url,
        "meta": {"engine": "mock", "note": note, "job_type": job_type, "params": params},
    }


async def _generate_hf(job_type: str, params: dict, progress_cb) -> dict:
    """Call HuggingFace Space via gradio_client (sync, run in thread)."""
    await progress_cb(stage="queued", message="Encolando en HF Space ZeroGPU...", progress=5)

    def _sync_call() -> Any:
        from gradio_client import Client, handle_file  # noqa: WPS433
        client = Client(config.hf_space_id, hf_token=config.hf_token)
        if job_type == "i2v":
            return client.predict(
                handle_file(params["image_path"]),
                params.get("prompt", ""),
                params.get("resolution", 512),
                params.get("seconds_per_scene", 3),
                params.get("scene_count", 1),
                api_name="/generate_i2v",
            )
        if job_type == "t2v":
            return client.predict(
                params.get("prompt", ""),
                params.get("resolution", 512),
                params.get("seconds_per_scene", 3),
                params.get("scene_count", 1),
                api_name="/generate_t2v",
            )
        if job_type == "extend":
            return client.predict(
                handle_file(params["video_path"]),
                params.get("prompt", ""),
                params.get("seconds_per_scene", 3),
                api_name="/generate_extend",
            )
        raise ValueError(f"Unknown job_type {job_type}")

    await progress_cb(stage="processing", message="HF Space generando...", progress=40)
    result = await asyncio.to_thread(_sync_call)
    await progress_cb(stage="complete", message="HF Space respondió", progress=100)

    # gradio results may be a path/dict/tuple. Normalise.
    video_path = result if isinstance(result, str) else (result.get("video") if isinstance(result, dict) else result[0])
    return {"video_url": video_path, "meta": {"engine": "hf_space", "raw": str(result)[:500]}}


async def _generate_comfyui(job_type: str, params: dict, progress_cb) -> dict:
    """Submit a workflow to user's local ComfyUI server and poll for the result."""
    base = config.comfyui_url.rstrip("/")
    workflow = _build_comfyui_workflow(job_type, params)
    client_id = uuid.uuid4().hex

    await progress_cb(stage="queued", message="Enviando workflow a ComfyUI local...", progress=10)

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{base}/prompt", json={"prompt": workflow, "client_id": client_id})
        resp.raise_for_status()
        prompt_id = resp.json().get("prompt_id")

        # Poll history
        for attempt in range(180):  # ~6 min max
            await asyncio.sleep(2)
            hist = await client.get(f"{base}/history/{prompt_id}")
            if hist.status_code == 200 and hist.json():
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                # find video file in outputs
                for node_id, out in outputs.items():
                    if "gifs" in out or "videos" in out:
                        files = out.get("gifs") or out.get("videos") or []
                        if files:
                            f = files[0]
                            video_url = f"{base}/view?filename={f['filename']}&subfolder={f.get('subfolder', '')}&type={f.get('type', 'output')}"
                            await progress_cb(stage="complete", message="ComfyUI completó", progress=100)
                            return {"video_url": video_url, "meta": {"engine": "local_comfyui", "prompt_id": prompt_id}}
                break
            await progress_cb(stage="processing", message=f"Esperando ComfyUI ({attempt*2}s)...", progress=min(20 + attempt, 90))

    raise RuntimeError("Timeout esperando ComfyUI (no se encontró video en outputs)")


def _build_comfyui_workflow(job_type: str, params: dict) -> dict:
    """Load workflow template from /app/backend/workflows/<job_type>.json and inject params.

    The user can replace these JSON templates with their own uncensored workflows
    (LoRAs, AnimateDiff, SVD-XT, etc.) without touching the Python code.
    """
    template_path = Path(__file__).parent / "workflows" / f"{job_type}.json"
    if not template_path.exists():
        raise FileNotFoundError(
            f"No existe workflow template {template_path}. "
            "Coloca tu JSON de ComfyUI (con tus LoRAs) en backend/workflows/"
        )
    workflow = json.loads(template_path.read_text())
    # Best-effort injection of common slots so the template stays portable.
    for node in workflow.values():
        inputs = node.get("inputs", {})
        if "text" in inputs and node.get("class_type", "").startswith("CLIPTextEncode"):
            inputs["text"] = params.get("prompt", inputs["text"])
        if "image" in inputs and job_type == "i2v" and params.get("image_path"):
            inputs["image"] = params["image_path"]
    return workflow
