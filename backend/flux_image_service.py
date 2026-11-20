"""Generación de imagen con FLUX (API Hugging Face Inference o diffusers local).

- hf_api: POST a api-inference.huggingface.co (requiere HF_TOKEN).
- local: FluxPipeline en GPU/CPU si tienes torch+diffusers instalados.

Modelo por defecto: checkpoint comunitario sin las restricciones de contenido del FLUX
oficial BFL (sustituye con GENESIS_FLUX_HF_MODEL / GENESIS_FLUX_LOCAL_MODEL si quieres otro).

Filtros API: GENESIS_FLUX_RELAX_FILTERS y GENESIS_FLUX_HF_PARAMETER_MERGE afinan parámetros
enviados al Inference API; Hugging Face puede seguir moderando en servidor (no controlable
100% desde el cliente). Máximo control: modo local + modelo que alojes tú.

Reintentos HF: ante 429/5xx transitorios se reintenta con backoff (GENESIS_FLUX_HF_MAX_ATTEMPTS, etc.);
opcional GENESIS_FLUX_HF_FALLBACK_MODEL si el modelo principal falla de forma estable.

Uso solo lawful / adultos consensuado según tu jurisdicción.
"""
from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import random
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import httpx

import flux_hf_circuit
from continuity_metadata import continuity_seed_from_params, mark_continuity_reference_metadata_only

logger = logging.getLogger(__name__)

# Checkpoint merge comunitario (NSFW-ready); acepta licencias en HF si el modelo es gated.
_DEFAULT_FLUX_ID = os.environ.get("GENESIS_FLUX_DEFAULT_MODEL", "shauray/FLUX-UNCENSORED-merged").strip()
DEFAULT_HF_MODEL = os.environ.get("GENESIS_FLUX_HF_MODEL", _DEFAULT_FLUX_ID).strip()
# Fallback NSFW-ready: el FLUX oficial BFL (schnell) filtra desnudos y rompe el laboratorio adulto.
DEFAULT_HF_FALLBACK = (
    os.environ.get("GENESIS_FLUX_HF_FALLBACK_MODEL", "aoxo/flux.1dev-abliterated").strip()
)
DEFAULT_LOCAL_MODEL = os.environ.get("GENESIS_FLUX_LOCAL_MODEL", DEFAULT_HF_MODEL).strip()


def _hf_inference_urls(model_id: str) -> list[str]:
    """Router HF (actual); legacy api-inference solo si se pide explícitamente."""
    router = f"https://router.huggingface.co/hf-inference/models/{model_id}"
    if (os.environ.get("GENESIS_FLUX_HF_USE_LEGACY_API") or "").strip().lower() in ("1", "true", "yes"):
        legacy = f"https://api-inference.huggingface.co/models/{model_id}"
        return [legacy, router]
    return [router]


def _truthy_env(name: str, default: bool = True) -> bool:
    v = (os.environ.get(name) or "").strip().lower()
    if not v:
        return default
    return v not in ("0", "false", "no", "off")


def _hf_build_parameters(
    width: int,
    height: int,
    steps: int,
    model_id: str = "",
    seed: int | None = None,
) -> dict[str, Any]:
    """Parámetros para el cuerpo `parameters` del Inference API (ampliables por env)."""
    params_dict: dict[str, Any] = {"width": width, "height": height}
    if seed is not None:
        params_dict["seed"] = seed
    mid = (model_id or "").lower()
    bfl_official = mid.startswith("black-forest-labs/") or "/flux.1" in mid
    if steps and steps != 4 and not bfl_official:
        params_dict["num_inference_steps"] = max(1, min(int(steps), 50))

    merge_raw = (os.environ.get("GENESIS_FLUX_HF_PARAMETER_MERGE") or "").strip()
    if merge_raw:
        try:
            extra = json.loads(merge_raw)
            if isinstance(extra, dict):
                params_dict.update(extra)
            else:
                logger.warning("GENESIS_FLUX_HF_PARAMETER_MERGE debe ser un objeto JSON; se ignora")
        except json.JSONDecodeError:
            logger.warning("GENESIS_FLUX_HF_PARAMETER_MERGE no es JSON válido; se ignora")

    # Router HF + FLUX BFL no aceptan flags tipo Fal (safety_tolerance rompe la llamada).
    if _truthy_env("GENESIS_FLUX_RELAX_FILTERS", True) and not bfl_official:
        tol = int(os.environ.get("GENESIS_FLUX_API_SAFETY_TOLERANCE", "6"))
        params_dict.setdefault("safety_tolerance", max(0, min(tol, 10)))
        params_dict.setdefault("enable_safety_checker", False)
        params_dict.setdefault("safety_check", False)

    return params_dict


def _hf_token() -> str:
    import engines

    return (engines.config.hf_token or os.environ.get("HF_TOKEN") or "").strip()


def _local_flux_dir() -> Path:
    raw = (os.environ.get("GENESIS_FLUX_LOCAL_DIR") or "").strip()
    return Path(raw) if raw else Path(__file__).resolve().parent / "data" / "flux-local"


def _local_flux_ready() -> bool:
    dest = _local_flux_dir()
    return (dest / "model_index.json").is_file()


def _generate_via_inference_client(
    prompt: str,
    width: int,
    height: int,
    model_id: str,
    token: str,
) -> bytes:
    """Nueva API Hugging Face Inference Providers (fal-ai / together / auto)."""
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
        os.environ.pop(key, None)
    from huggingface_hub import InferenceClient

    provider = (os.environ.get("GENESIS_FLUX_HF_PROVIDER") or "auto").strip() or "auto"
    client = InferenceClient(api_key=token, provider=provider)
    image = client.text_to_image(prompt, model=model_id, width=width, height=height)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


async def _generate_hf_bytes(
    prompt: str,
    width: int,
    height: int,
    model_id: str,
    steps: int,
    progress_cb: Callable[[str, str, int], Awaitable[None]] | None = None,
    seed: int | None = None,
) -> bytes:
    token = _hf_token()
    if not token:
        raise RuntimeError("Falta HF_TOKEN (o token en el motor) para usar FLUX vía Hugging Face Inference API.")

    headers = {"Authorization": f"Bearer {token}"}
    max_attempts = max(1, min(int(os.environ.get("GENESIS_FLUX_HF_MAX_ATTEMPTS", "5")), 25))
    base_delay = max(0.5, float(os.environ.get("GENESIS_FLUX_HF_RETRY_BASE_SEC", "2.0")))
    retryable = {408, 429, 500, 502, 503, 504}

    fb = (os.environ.get("GENESIS_FLUX_HF_FALLBACK_MODEL") or DEFAULT_HF_FALLBACK).strip()
    candidates: list[str] = [model_id]
    if fb and fb != model_id:
        candidates.append(fb)

    timeout = httpx.Timeout(300.0, connect=45.0, read=300.0)
    last_detail = "sin respuesta"

    async with httpx.AsyncClient(timeout=timeout) as cli:
        for idx_mid, mid in enumerate(candidates):
            if idx_mid > 0 and progress_cb:
                await progress_cb(
                    stage="flux",
                    message=f"Cambiando a modelo alternativo: {mid.split('/')[-1]}…",
                    progress=48,
                )
            for attempt in range(max_attempts):
                params_dict = _hf_build_parameters(width, height, steps, mid, seed=seed)
                payload = {"inputs": prompt, "parameters": params_dict}
                r = None
                urls = _hf_inference_urls(mid)
                for url in urls:
                    try:
                        r = await cli.post(url, headers=headers, json=payload)
                    except httpx.TimeoutException as e:
                        last_detail = f"timeout: {e}"
                        r = None
                        break
                    except httpx.RequestError as e:
                        last_detail = str(e)
                        r = None
                        break
                    if r.status_code == 200:
                        break
                    if r.status_code in (404, 410) and url != urls[-1]:
                        continue
                    break
                if r is None:
                    if attempt < max_attempts - 1:
                        delay = base_delay * (2**attempt) + random.uniform(0, 0.75)
                        await asyncio.sleep(delay)
                    continue

                if r.status_code == 200:
                    if mid != model_id:
                        logger.info("HF Inference OK usando modelo alternativo: %s", mid)
                        if progress_cb:
                            await progress_cb(
                                stage="flux",
                                message=f"HF OK con modelo alternativo: {mid.split('/')[-1]}",
                                progress=88,
                            )
                    return r.content

                detail = (r.text or "")[:800] or r.reason_phrase
                last_detail = f"{r.status_code}: {detail}"

                if r.status_code not in retryable:
                    logger.warning("HF Inference %s no reintentable (model=%s)", r.status_code, mid)
                    unsupported = r.status_code in (400, 404, 410) and (
                        "not supported" in (detail or "").lower()
                        or "deprecated" in (detail or "").lower()
                        or r.status_code in (404, 410)
                    )
                    if unsupported:
                        short = mid.split("/")[-1]
                        try:
                            if progress_cb:
                                await progress_cb(
                                    stage="flux",
                                    message=f"HF serverless no sirve {short}; probando Inference Providers…",
                                    progress=40,
                                )
                            raw = await asyncio.to_thread(
                                _generate_via_inference_client, prompt, width, height, mid, token
                            )
                            logger.info("HF Inference Providers OK model=%s", mid)
                            return raw
                        except Exception as e:
                            last_detail = f"{r.status_code}: {detail} | providers: {e}"[:800]
                            logger.warning("HF Inference Providers falló model=%s: %s", mid, e)
                    break

                if attempt < max_attempts - 1:
                    delay = base_delay * (2**attempt) + random.uniform(0, 0.75)
                    short = mid.split("/")[-1]
                    logger.warning(
                        "HF Inference %s model=%s intento %s/%s; reintento en %.1fs",
                        r.status_code,
                        mid,
                        attempt + 1,
                        max_attempts,
                        delay,
                    )
                    if progress_cb:
                        await progress_cb(
                            stage="flux",
                            message=(
                                f"HF {r.status_code} ({short}) intento {attempt + 1}/{max_attempts}. "
                                f"Próximo reintento en {delay:.1f}s…"
                            ),
                            progress=min(45, 15 + attempt * 5),
                        )
                    await asyncio.sleep(delay)
                else:
                    logger.warning("HF Inference agotados reintentos (%s) para %s", max_attempts, mid)
                    if progress_cb and len(candidates) > 1 and mid == candidates[0]:
                        await progress_cb(
                            stage="flux",
                            message=f"HF agotado en {short}; probando modelo alternativo…",
                            progress=50,
                        )

    raise RuntimeError(
        "Hugging Face Inference falló tras reintentos y modelos probados. "
        "Último detalle: "
        + last_detail
        + " — Prueba modo local, otro modelo (GENESIS_FLUX_HF_MODEL), o "
        "GENESIS_FLUX_HF_FALLBACK_MODEL más estable (p. ej. aoxo/flux.1dev-abliterated)."
    )


def _generate_local_bytes(
    prompt: str,
    width: int,
    height: int,
    model_id: str,
    steps: int,
    seed: int | None = None,
) -> bytes:
    try:
        import torch
        from diffusers import FluxPipeline
    except ImportError as e:
        raise RuntimeError(
            "Modo local FLUX requiere paquetes: pip install torch diffusers accelerate safetensors sentencepiece"
        ) from e

    mid = model_id or DEFAULT_LOCAL_MODEL
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    logger.info("FLUX local cargando modelo %s dtype=%s cuda=%s", mid, dtype, torch.cuda.is_available())
    load_kw: dict[str, Any] = {"torch_dtype": dtype}
    # FLUX en diffusers suele no traer safety_checker SD1.5; kwargs extra se ignoran si no aplican.
    if _truthy_env("GENESIS_FLUX_DISABLE_SAFETY", True):
        load_kw["safety_checker"] = None
        load_kw["requires_safety_checker"] = False
    try:
        pipe = FluxPipeline.from_pretrained(mid, **load_kw)
    except Exception as e:
        logger.info("FLUX from_pretrained sin opciones de seguridad (%s); reintento mínimo", e)
        pipe = FluxPipeline.from_pretrained(mid, torch_dtype=dtype)

    if _truthy_env("GENESIS_FLUX_LOCAL_ATTACH_ANATOMY_LORA", True):
        import flux_anatomy_lora_bootstrap as fab

        apath = fab.anatomy_lora_dest_path()
        if apath.is_file():
            adapter = "genesis_flux_anatomy"
            try:
                pipe.load_lora_weights(str(apath), adapter_name=adapter)
                sc = float(os.environ.get("GENESIS_FLUX_ANATOMY_LORA_SCALE", "0.9"))
                pipe.fuse_lora(
                    lora_scale=max(0.0, min(sc, 2.0)),
                    components=["transformer"],
                    adapter_names=[adapter],
                )
                logger.info("FLUX local: LoRA anatomía fusionado (scale=%s)", sc)
            except Exception as e:
                logger.warning("FLUX local: no se fusionó LoRA anatomía: %s", e)
                try:
                    pipe.unload_lora_weights()
                except Exception:
                    pass

    if torch.cuda.is_available():
        gpu_id = 0
        try:
            import gpu_select

            picked = gpu_select.torch_device_index()
            if picked is not None:
                gpu_id = picked
                torch.cuda.set_device(picked)
        except Exception:
            gpu_id = 0
        try:
            pipe.enable_model_cpu_offload(gpu_id=gpu_id)
        except TypeError:
            pipe.enable_model_cpu_offload()
    else:
        pipe.to("cpu")
    steps = max(1, min(int(steps), 50))
    pipe_kw: dict[str, Any] = {
        "prompt": prompt,
        "width": max(256, min(int(width), 1536)),
        "height": max(256, min(int(height), 1536)),
        "num_inference_steps": steps,
        "guidance_scale": 0.0,
    }
    if seed is not None:
        gen_device = "cuda" if torch.cuda.is_available() else "cpu"
        pipe_kw["generator"] = torch.Generator(device=gen_device).manual_seed(seed)
        logger.info("FLUX local continuity seed=%s", seed)
    image = pipe(**pipe_kw).images[0]
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


async def run_flux_job(
    params: dict,
    progress_cb: Callable[[str, str, int], Awaitable[None]],
    upload_dir: Path,
) -> dict[str, Any]:
    prompt = (params.get("prompt") or "").strip()
    if not prompt:
        raise ValueError("Prompt vacío")

    style_id = (params.get("illustration_style_id") or "").strip()
    illustration_meta: dict[str, Any] = {}
    if style_id:
        from illustration_styles.service import append_negative_for_hf, build_flux_params

        built = build_flux_params(prompt, style_id)
        user_prompt = prompt
        prompt = built["prompt"]
        illustration_meta = {
            "illustration_style_id": style_id,
            "user_prompt": user_prompt,
            "merged_prompt": prompt,
            "fooocus_source": built.get("illustration_meta"),
        }
        neg = (built.get("negative_prompt") or "").strip()
        if (params.get("flux_mode") or "hf_api").strip().lower() == "hf_api":
            prompt = append_negative_for_hf(prompt, neg)
        elif neg:
            prompt = f"{prompt}\n\nNegative prompt: {neg}"

    mode = (params.get("flux_mode") or "hf_api").strip().lower()
    if mode not in {"hf_api", "local"}:
        raise ValueError("flux_mode debe ser hf_api o local")

    w = int(params.get("width") or 512)
    h = int(params.get("height") or 512)
    steps = int(params.get("steps") or 4)
    hf_model = (params.get("hf_model") or DEFAULT_HF_MODEL).strip()
    local_model = (params.get("local_model") or DEFAULT_LOCAL_MODEL).strip()
    continuity_seed = continuity_seed_from_params(params)
    mark_continuity_reference_metadata_only(params)

    await progress_cb(stage="flux", message="Generando con FLUX…", progress=12)

    if mode == "hf_api":
        await flux_hf_circuit.hf_circuit_check_or_raise()
        try:
            raw = await _generate_hf_bytes(
                prompt, w, h, hf_model, steps, progress_cb=progress_cb, seed=continuity_seed,
            )
            await flux_hf_circuit.hf_circuit_on_success()
        except Exception as e:
            if flux_hf_circuit.is_transient_hf_error(str(e)):
                await flux_hf_circuit.hf_circuit_on_transient_failure()
            if _local_flux_ready():
                logger.warning("HF Inference falló; usando copia local FLUX: %s", e)
                if progress_cb:
                    await progress_cb(stage="flux", message="Nube HF no sirve este modelo; usando copia local…", progress=20)
                local_path = str(_local_flux_dir())
                raw = await asyncio.to_thread(
                    _generate_local_bytes, prompt, w, h, local_path, steps, continuity_seed,
                )
                mode = "local"
                local_model = local_path
            else:
                raise
    else:
        raw = await asyncio.to_thread(
            _generate_local_bytes, prompt, w, h, local_model, steps, continuity_seed,
        )

    if len(raw) < 100:
        raise RuntimeError("Respuesta demasiado pequeña; no parece una imagen PNG.")

    ext = ".png"
    if raw[:3] == b"\xff\xd8\xff":
        ext = ".jpg"
    elif raw[:8] == b"\x89PNG\r\n\x1a\n":
        ext = ".png"
    name = f"flux_{uuid.uuid4().hex}{ext}"
    dest = upload_dir / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    url = f"/static/uploads/{name}"
    await progress_cb(stage="complete", message="Listo", progress=100)
    meta: dict[str, Any] = {"engine": f"flux_{mode}", "model": hf_model if mode == "hf_api" else local_model}
    if continuity_seed is not None:
        meta["continuity_seed_applied"] = continuity_seed
    if illustration_meta:
        meta.update(illustration_meta)
    return {
        "image_url": url,
        "message": "Listo",
        "meta": meta,
    }
