"""MAGI-2 (Sand AI) como motor de vídeo por API — opcional, de pago, en la nube.

Solo se usa cuando el trabajo trae ``_remote_engine == "magi2_api"``. No sustituye
a ComfyUI/Wan: es una opción más junto a «Rápido» y «Calidad».

API oficial de Sand AI (https://platform.sand.ai/docs):
  POST /v1/assets            subida de imagen/vídeo/audio de referencia (multipart)
  POST /v2/generations       crea la generación (model=magi-2), responde 202 + {id}
  GET  /v2/generations/{id}  estado: queued | processing | succeeded | failed | canceled

Límites de Génesis sobre lo que admite la API:
  - 1080p únicamente, clips de 4 a 30 s.
  - Texto→vídeo, imagen→vídeo y referencia→vídeo (hasta 10 imágenes, 5 vídeos, 5 audios).
  - Sin 4K, sin editar ni extender un vídeo, sin primer/último fotograma (la API nativa
    no acepta ``role``).

La creación no es idempotente: nunca se reintenta un POST /v2/generations.
La clave solo viaja en la cabecera Authorization hacia api.sand.ai; nunca se registra
y la descarga del MP4 firmado se hace sin ella.
"""
from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

import httpx

logger = logging.getLogger(__name__)

ENGINE_ID = "magi2_api"
MODEL = "magi-2"
API_BASE = "https://api.sand.ai"
RESOLUTION = "1080p"
MIN_SECONDS = 4
MAX_SECONDS = 30
DEFAULT_SECONDS = 5
MAX_IMAGES = 10
MAX_VIDEOS = 5
MAX_AUDIOS = 5
MAX_TEXT_CHARS = 15_000
ASPECT_RATIOS = ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
DEFAULT_ASPECT = "16:9"
POLL_SECONDS = 10.0
MAX_WAIT_SECONDS = 45 * 60
MAX_POLL_ERRORS = 6

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif"}
VIDEO_EXTS = {".mp4", ".mov"}
AUDIO_EXTS = {".wav", ".mp3"}

ProgressCb = Callable[..., Awaitable[None]]


class MagiApiError(RuntimeError):
    """Error de la API de Sand AI con mensaje ya en español y sin secretos."""


def resolve_api_key(configured: Optional[str] = None) -> str:
    for raw in (configured, os.environ.get("MAGI2_API_KEY"), os.environ.get("SAND_API_KEY")):
        s = str(raw or "").strip()
        if s:
            return s
    return ""


def has_api_key(configured: Optional[str] = None) -> bool:
    return bool(resolve_api_key(configured))


def info() -> dict[str, Any]:
    """Catálogo público del motor para la UI (sin claves)."""
    return {
        "id": ENGINE_ID,
        "label": "MAGI-2 · API 1080p",
        "provider": "Sand AI",
        "model": MODEL,
        "resolution": RESOLUTION,
        "min_seconds": MIN_SECONDS,
        "max_seconds": MAX_SECONDS,
        "default_seconds": DEFAULT_SECONDS,
        "aspect_ratios": list(ASPECT_RATIOS),
        "max_images": MAX_IMAGES,
        "modes": ["t2v", "i2v", "reference"],
        "unsupported": ["4k", "edit", "extend", "first_last_frame"],
        "docs_url": "https://platform.sand.ai/docs/",
    }


def check_minor_block(*texts: str) -> None:
    """Mismo filtro de menores que el resto de Génesis, antes de enviar nada a la nube."""
    from character_evolution import _find_minor_blocked_term

    for t in texts:
        if not t:
            continue
        m = _find_minor_blocked_term(t)
        if m:
            raise MagiApiError(
                f"Contenido no permitido en el prompt («{m.group(0)}»). Revisa el texto."
            )


def normalize_aspect(raw: str, image_path: Optional[str] = None) -> str:
    val = (raw or "").strip()
    if val in ASPECT_RATIOS:
        return val
    if val and val != "auto":
        raise MagiApiError(
            f"Aspecto «{val}» no soportado por MAGI-2 en Génesis. Usa: {', '.join(ASPECT_RATIOS)}."
        )
    if image_path:
        guessed = _aspect_from_image(image_path)
        if guessed:
            return guessed
    return DEFAULT_ASPECT


def _aspect_from_image(path: str) -> str:
    try:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
    except Exception:
        return ""
    if not w or not h:
        return ""
    ratio = w / h
    best = min(
        ASPECT_RATIOS,
        key=lambda a: abs(ratio - int(a.split(":")[0]) / int(a.split(":")[1])),
    )
    return best


def validate_seconds(value: Any) -> int:
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        raise MagiApiError(f"Duración inválida: {value!r}.") from None
    if seconds < MIN_SECONDS or seconds > MAX_SECONDS:
        raise MagiApiError(
            f"MAGI-2 admite clips de {MIN_SECONDS} a {MAX_SECONDS} segundos (has pedido {seconds} s)."
        )
    return seconds


def detect_mode(n_images: int, n_videos: int, n_audios: int) -> str:
    if n_videos or n_audios or n_images > 1:
        return "reference"
    if n_images == 1:
        return "i2v"
    return "t2v"


def build_payload(
    *,
    prompt: str,
    seconds: int,
    aspect_ratio: str,
    image_ids: list[str],
    video_ids: list[str],
    audio_ids: list[str],
    generate_audio: bool = True,
    enhance_prompt: Optional[bool] = None,
    seed: Optional[int] = None,
) -> dict[str, Any]:
    text = (prompt or "").strip()
    if not text:
        raise MagiApiError("MAGI-2 necesita un prompt de texto.")
    if len(text) > MAX_TEXT_CHARS:
        raise MagiApiError(f"El prompt supera los {MAX_TEXT_CHARS} caracteres que admite MAGI-2.")
    if len(image_ids) > MAX_IMAGES:
        raise MagiApiError(f"MAGI-2 admite hasta {MAX_IMAGES} imágenes de referencia.")
    if len(video_ids) > MAX_VIDEOS:
        raise MagiApiError(f"MAGI-2 admite hasta {MAX_VIDEOS} vídeos de referencia.")
    if len(audio_ids) > MAX_AUDIOS:
        raise MagiApiError(f"MAGI-2 admite hasta {MAX_AUDIOS} audios de referencia.")
    parts: list[dict[str, Any]] = [{"type": "text", "text": text}]
    parts += [{"type": "reference_image", "image": {"assetId": i}} for i in image_ids]
    parts += [{"type": "reference_video", "video": {"assetId": i}} for i in video_ids]
    parts += [{"type": "reference_audio", "audio": {"assetId": i}} for i in audio_ids]
    payload: dict[str, Any] = {
        "model": MODEL,
        "parts": parts,
        "duration": int(seconds),
        "aspectRatio": aspect_ratio,
        "resolution": RESOLUTION,
        "generateAudio": bool(generate_audio),
    }
    if enhance_prompt is not None:
        payload["enhancePrompt"] = bool(enhance_prompt)
    if seed is not None and int(seed) >= 0:
        payload["seed"] = min(int(seed), 4294967295)
    return payload


def _error_message(resp: httpx.Response) -> str:
    code = ""
    msg = ""
    try:
        data = resp.json()
        if isinstance(data, dict):
            err = data.get("error") if isinstance(data.get("error"), dict) else data
            code = str(err.get("code") or "")
            msg = str(err.get("message") or "")
    except Exception:
        msg = (resp.text or "")[:200]
    return f"{code} {msg}".strip()


def _http_failure(action: str, resp: httpx.Response) -> MagiApiError:
    detail = _error_message(resp)
    status = resp.status_code
    if status in (401, 403):
        hint = "Clave de Sand AI rechazada o sin acceso al modelo magi-2. Revisa Ajustes → Motores."
    elif status == 402:
        hint = "Sand AI indica falta de saldo o cuota en tu cuenta."
    elif status == 429:
        hint = "Sand AI limita las peticiones (429). Espera un momento y reintenta."
    elif status == 400:
        hint = "Sand AI rechazó los parámetros."
    else:
        hint = f"Sand AI respondió HTTP {status}."
    suffix = f" Detalle: {detail}" if detail else ""
    return MagiApiError(f"{action}: {hint}{suffix}")


def _failure_from_generation(err: Optional[dict]) -> MagiApiError:
    err = err or {}
    code = str(err.get("code") or "")
    msg = str(err.get("message") or "sin detalle")
    low = f"{code} {msg}".lower()
    if "moderat" in low or "safety" in low or "policy" in low or "sensitive" in low:
        return MagiApiError(
            "Sand AI rechazó el contenido por su moderación. "
            "Génesis no la puede saltar; cambia el prompt o las imágenes de referencia, "
            f"o usa un motor local. Detalle: {code} {msg}".strip()
        )
    return MagiApiError(f"MAGI-2 falló: {code} {msg}".strip())


async def upload_asset(client: httpx.AsyncClient, api_key: str, path: str) -> str:
    p = Path(path)
    if not p.is_file():
        raise MagiApiError(f"No se encontró el fichero de referencia: {p.name}")
    ext = p.suffix.lower()
    if ext not in IMAGE_EXTS | VIDEO_EXTS | AUDIO_EXTS:
        raise MagiApiError(f"Formato no admitido por MAGI-2: {ext or 'sin extensión'}.")
    ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    with p.open("rb") as fh:
        resp = await client.post(
            f"{API_BASE}/v1/assets",
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (p.name, fh, ctype)},
        )
    if resp.status_code != 200:
        raise _http_failure(f"Subida de {p.name}", resp)
    try:
        asset_id = int(resp.json()["id"])
    except Exception:
        raise MagiApiError("Sand AI no devolvió un id de asset válido.") from None
    return str(asset_id)


async def create_generation(client: httpx.AsyncClient, api_key: str, payload: dict) -> str:
    # Sin reintentos: un reenvío tras timeout puede crear (y cobrar) una segunda tarea.
    resp = await client.post(
        f"{API_BASE}/v2/generations",
        headers={"Authorization": f"Bearer {api_key}"},
        json=payload,
    )
    if resp.status_code not in (200, 201, 202):
        raise _http_failure("Crear generación", resp)
    try:
        gen_id = str(resp.json()["id"])
    except Exception:
        raise MagiApiError("Sand AI no devolvió el id de la generación.") from None
    return gen_id


async def _download(client: httpx.AsyncClient, url: str) -> str:
    fd, tmp = tempfile.mkstemp(prefix="magi2_", suffix=".mp4")
    os.close(fd)
    try:
        async with client.stream("GET", url, timeout=300.0, follow_redirects=True) as resp:
            if resp.status_code != 200:
                raise MagiApiError(f"No se pudo descargar el vídeo de Sand AI (HTTP {resp.status_code}).")
            with open(tmp, "wb") as out:
                async for chunk in resp.aiter_bytes():
                    out.write(chunk)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    if Path(tmp).stat().st_size < 1024:
        Path(tmp).unlink(missing_ok=True)
        raise MagiApiError("El vídeo descargado de Sand AI está vacío.")
    return tmp


def _local_paths(params: dict, key_paths: str, key_single: str = "") -> list[str]:
    out = [str(p) for p in (params.get(key_paths) or []) if p]
    if not out and key_single and params.get(key_single):
        out = [str(params[key_single])]
    return out


async def generate(
    job_type: str,
    params: dict,
    progress_cb: ProgressCb,
    *,
    api_key: Optional[str] = None,
    client: Optional[httpx.AsyncClient] = None,
    sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
    is_cancelled: Optional[Callable[[str], bool]] = None,
) -> dict:
    """Ejecuta un clip MAGI-2 y devuelve ``{"video_url": <ruta local mp4>, ...}``."""
    key = resolve_api_key(api_key)
    if not key:
        raise MagiApiError(
            "Falta la clave de Sand AI. Pégala en Ajustes → Motores y proveedores → MAGI-2 "
            "(o define MAGI2_API_KEY en backend/.env)."
        )
    if job_type not in {"i2v", "t2v"}:
        raise MagiApiError(
            "MAGI-2 solo sirve para Texto→Vídeo, Imagen→Vídeo y Referencia→Vídeo. "
            "No puede extender ni editar un vídeo; usa el motor local."
        )

    prompt = str(params.get("prompt") or "").strip()
    raw_seconds = params.get("seconds_per_scene")
    seconds = validate_seconds(DEFAULT_SECONDS if raw_seconds is None else raw_seconds)
    check_minor_block(prompt)

    image_paths = _local_paths(params, "image_paths", "image_path")
    video_paths = _local_paths(params, "reference_video_paths")
    audio_paths = _local_paths(params, "reference_audio_paths")
    if job_type == "i2v" and not image_paths:
        raise MagiApiError("Imagen→Vídeo necesita al menos una imagen.")
    aspect = normalize_aspect(str(params.get("aspect_ratio") or ""), image_paths[0] if image_paths else None)
    mode = detect_mode(len(image_paths), len(video_paths), len(audio_paths))

    own_client = client is None
    cli = client or httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=15.0))
    job_id = str(params.get("_job_id") or "")
    try:
        await progress_cb(stage="uploading", message="Subiendo referencias a Sand AI…", progress=5)
        image_ids = [await upload_asset(cli, key, p) for p in image_paths]
        video_ids = [await upload_asset(cli, key, p) for p in video_paths]
        audio_ids = [await upload_asset(cli, key, p) for p in audio_paths]

        payload = build_payload(
            prompt=prompt,
            seconds=seconds,
            aspect_ratio=aspect,
            image_ids=image_ids,
            video_ids=video_ids,
            audio_ids=audio_ids,
            generate_audio=bool(params.get("generate_audio", True)),
            enhance_prompt=params.get("enhance_prompt"),
            seed=params.get("seed"),
        )
        await progress_cb(stage="submitting", message="Enviando a MAGI-2 (1080p)…", progress=12)
        gen_id = await create_generation(cli, key, payload)
        logger.info("MAGI-2 generación creada id=%s modo=%s duración=%ss", gen_id, mode, seconds)

        started = time.monotonic()
        errors = 0
        while True:
            if is_cancelled and job_id and is_cancelled(job_id):
                raise MagiApiError(
                    f"Cancelado en Génesis. La generación {gen_id} puede seguir en Sand AI y facturarse."
                )
            if time.monotonic() - started > MAX_WAIT_SECONDS:
                raise MagiApiError(
                    f"MAGI-2 tardó más de {MAX_WAIT_SECONDS // 60} min. Id de generación: {gen_id}."
                )
            await sleep(POLL_SECONDS)
            try:
                resp = await cli.get(
                    f"{API_BASE}/v2/generations/{gen_id}",
                    headers={"Authorization": f"Bearer {key}"},
                )
            except httpx.HTTPError as exc:
                errors += 1
                if errors > MAX_POLL_ERRORS:
                    raise MagiApiError(f"Se perdió la conexión con Sand AI ({type(exc).__name__}). Id: {gen_id}.") from None
                continue
            if resp.status_code in (429,) or resp.status_code >= 500:
                errors += 1
                if errors > MAX_POLL_ERRORS:
                    raise _http_failure("Consultar generación", resp)
                continue
            if resp.status_code != 200:
                raise _http_failure("Consultar generación", resp)
            errors = 0
            data = resp.json()
            status = str(data.get("status") or "")
            if status == "succeeded":
                video_url = ((data.get("output") or {}).get("videoUrl") or "").strip()
                if not video_url:
                    raise MagiApiError(f"MAGI-2 terminó sin URL de vídeo. Id: {gen_id}.")
                break
            if status == "failed":
                raise _failure_from_generation(data.get("error"))
            if status == "canceled":
                raise MagiApiError(f"La generación {gen_id} fue cancelada en Sand AI.")
            elapsed = time.monotonic() - started
            pct = min(90, 15 + int(75 * elapsed / 300))
            label = "En cola en Sand AI…" if status == "queued" else "MAGI-2 generando…"
            await progress_cb(stage="generating", message=label, progress=pct)

        await progress_cb(stage="downloading", message="Descargando vídeo…", progress=94)
        local_mp4 = await _download(cli, video_url)
    finally:
        if own_client:
            await cli.aclose()

    return {
        "video_url": local_mp4,
        "message": f"MAGI-2 · {seconds} s · {RESOLUTION} · {mode}",
        "meta": {
            "engine": ENGINE_ID,
            "model": MODEL,
            "mode": mode,
            "seconds": seconds,
            "resolution": RESOLUTION,
            "aspect_ratio": aspect,
            "generation_id": gen_id,
            "refs": {"images": len(image_ids), "videos": len(video_ids), "audios": len(audio_ids)},
        },
    }
