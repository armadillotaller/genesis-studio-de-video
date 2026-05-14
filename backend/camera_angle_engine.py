"""Foto multiángulo (Cámara IA) — proveedor externo configurable; sin Qwen local ni pesos gigantes.

Modos: mock, fal (fal.ai qwen-image-edit-2511-multiple-angles vía cola queue.fal.run),
replicate/custom_endpoint (pendiente), comfyui (legacy local).

fal: fal_client (AsyncClient.subscribe) contra el modelo configurado en CAMERA_PROVIDER_URL.
Token: CAMERA_PROVIDER_TOKEN o FAL_KEY (sin hardcodear en código).
Imagen /static/...: se resuelve a ruta local; fal recibe URL pública (CAMERA_WEBHOOK_PUBLIC_BASE_URL + ruta)
o URL tras subida al almacenamiento fal (fal_client.upload_file).

Ejemplo curl (cmd.exe, una sola línea):
curl -s -X POST "http://127.0.0.1:8000/api/camera-angle/generate" -H "Content-Type: application/json" -d "{\"image_url\":\"/static/uploads/TU_ARCHIVO.png\",\"preset_id\":\"left_side\",\"framing\":\"medium\",\"engine_mode\":\"fal\"}"
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)

ROOT = Path(__file__).parent.resolve()

ENGINE_MODE = (os.environ.get("CAMERA_ENGINE_MODE") or "mock").strip().lower()
COMFY_WORKFLOW_PATH = Path(
    os.environ.get("CAMERA_COMFYUI_WORKFLOW_PATH") or str(ROOT / "workflows" / "camera_angle.workflow.json")
).expanduser()
OUTPUT_DIR = Path(os.environ.get("CAMERA_OUTPUT_DIR") or str(ROOT / "data" / "camera_outputs")).expanduser().resolve()
JOBS_DIR = OUTPUT_DIR / "jobs"
INPUT_DIR = Path(os.environ.get("CAMERA_INPUT_DIR") or str(ROOT / "static" / "uploads" / "camera")).expanduser().resolve()

PROVIDER_URL = (os.environ.get("CAMERA_PROVIDER_URL") or "").strip().rstrip("/")
PROVIDER_TOKEN = (os.environ.get("CAMERA_PROVIDER_TOKEN") or os.environ.get("FAL_KEY") or "").strip()
WEBHOOK_PUBLIC_BASE = (os.environ.get("CAMERA_WEBHOOK_PUBLIC_BASE_URL") or "").strip().rstrip("/")

PLACEHOLDER_PROMPT = "GENESIS_CAMERA_PROMPT"

# Presets alineados con integración externa (fal / Replicate); el mock refleja el id en pantalla.
PRESETS: list[dict[str, Any]] = [
    {
        "id": "left_side",
        "label": "Lateral izquierda",
        "prompt": "same subject, consistent identity, camera on the left side of the subject, 90 degree profile view",
        "fal_hints": {"horizontal_angle": 270, "vertical_angle": 0, "zoom": 5},
    },
    {
        "id": "right_side",
        "label": "Lateral derecha",
        "prompt": "same subject, consistent identity, camera on the right side of the subject, 90 degree profile view",
        "fal_hints": {"horizontal_angle": 90, "vertical_angle": 0, "zoom": 5},
    },
    {
        "id": "three_quarter_left",
        "label": "Tres cuartos izquierda",
        "prompt": "same subject, consistent identity, three quarter view from camera left",
        "fal_hints": {"horizontal_angle": 315, "vertical_angle": 0, "zoom": 5},
    },
    {
        "id": "three_quarter_right",
        "label": "Tres cuartos derecha",
        "prompt": "same subject, consistent identity, three quarter view from camera right",
        "fal_hints": {"horizontal_angle": 45, "vertical_angle": 0, "zoom": 5},
    },
    {
        "id": "top_down",
        "label": "Cenital / top down",
        "prompt": "same subject, consistent identity, top-down bird eye view looking straight down",
        "fal_hints": {"horizontal_angle": 0, "vertical_angle": 90, "zoom": 4},
    },
    {
        "id": "low_angle",
        "label": "Contrapicado / low angle",
        "prompt": "same subject, consistent identity, low angle hero shot looking up at the subject",
        "fal_hints": {"horizontal_angle": 0, "vertical_angle": -20, "zoom": 6},
    },
    {
        "id": "back_view",
        "label": "Vista trasera",
        "prompt": "same subject, consistent identity, camera behind the subject, back view",
        "fal_hints": {"horizontal_angle": 180, "vertical_angle": 0, "zoom": 5},
    },
    {
        "id": "multiview_sheet",
        "label": "Multi-view sheet",
        "prompt": "same subject, consistent identity, orthographic character sheet with multiple angles in one image",
        "fal_hints": {"horizontal_angle": 0, "vertical_angle": 15, "zoom": 2},
    },
]

FRAMING_OPTIONS: dict[str, str] = {
    "close_up": "close-up framing, face and shoulders",
    "medium": "medium shot, waist up",
    "full_body": "full body shot",
    "wide_shot": "wide shot, subject in environment with negative space",
}

# Texto que se envía a fal como `additional_prompt` (schema del modelo Qwen multi-ángulo).
FAL_ANGLE_PROMPT_BY_PRESET: dict[str, str] = {
    "left_side": "<sks> left side view eye-level shot medium shot",
    "right_side": "<sks> right side view eye-level shot medium shot",
    "three_quarter_left": "<sks> front-left quarter view eye-level shot medium shot",
    "three_quarter_right": "<sks> front-right quarter view eye-level shot medium shot",
    "top_down": "<sks> front view high-angle shot medium shot",
    "low_angle": "<sks> front view low-angle shot medium shot",
    "back_view": "<sks> back view eye-level shot medium shot",
}


def _ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    INPUT_DIR.mkdir(parents=True, exist_ok=True)


def _mask_token() -> str:
    return "(configurado)" if PROVIDER_TOKEN else "(vacío)"


def _fal_auth_token() -> str:
    """API key fal: CAMERA_PROVIDER_TOKEN o FAL_KEY."""
    return (os.environ.get("CAMERA_PROVIDER_TOKEN") or os.environ.get("FAL_KEY") or "").strip()


def _fal_queue_model_id() -> str:
    """Identificador de modelo para queue.fal.run (p. ej. fal-ai/qwen-image-edit-2511-multiple-angles)."""
    mid = (os.environ.get("CAMERA_PROVIDER_URL") or "").strip().strip("/")
    if not mid:
        return "fal-ai/qwen-image-edit-2511-multiple-angles"
    if mid.startswith("https://fal.run/"):
        return mid.replace("https://fal.run/", "").strip("/").split("?", 1)[0]
    if mid.startswith("http://") or mid.startswith("https://"):
        if "queue.fal.run/" in mid:
            return mid.split("queue.fal.run/", 1)[-1].split("?", 1)[0].strip("/")
        raise ValueError(
            "CAMERA_PROVIDER_URL debe ser un id de modelo (fal-ai/...) o https://fal.run/<modelo>"
        )
    return mid


def _public_url_for_static_image(image_url: str) -> Optional[str]:
    """Si hay base pública y la URL es /static/..., construir URL absoluta para fal."""
    if not WEBHOOK_PUBLIC_BASE or not image_url.startswith("/static/"):
        return None
    return f"{WEBHOOK_PUBLIC_BASE.rstrip('/')}{image_url}"


def _fal_extract_images(payload: dict[str, Any]) -> list[str]:
    """Lista de URLs de imagen en la respuesta fal (varias formas posibles)."""
    if not isinstance(payload, dict):
        return []
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    if not isinstance(data, dict):
        return []
    imgs = data.get("images") or []
    out: list[str] = []
    for it in imgs:
        if isinstance(it, dict) and it.get("url"):
            out.append(str(it["url"]))
        elif isinstance(it, str):
            out.append(it)
    return out


def _fal_additional_prompt(job: dict[str, Any]) -> str:
    pid = str(job.get("preset_id") or "")
    base = FAL_ANGLE_PROMPT_BY_PRESET.get(pid)
    if not base:
        p = _preset_by_id(pid)
        base = str(p.get("prompt") or "")
    framing = job.get("framing") or "medium"
    extra = FRAMING_OPTIONS.get(framing, "")
    if extra and extra.lower() not in base.lower():
        return f"{base}, {extra}"
    return base


def _fal_build_queue_input(job: dict[str, Any], image_urls: list[str]) -> dict[str, Any]:
    preset = _preset_by_id(job["preset_id"])
    hints = dict(preset.get("fal_hints") or {})
    return {
        "image_urls": image_urls,
        "horizontal_angle": float(hints.get("horizontal_angle", 0)),
        "vertical_angle": float(hints.get("vertical_angle", 0)),
        "zoom": float(hints.get("zoom", 5)),
        "additional_prompt": _fal_additional_prompt(job),
        "lora_scale": 1.0,
        "num_images": 1,
        "output_format": "png",
        "enable_safety_checker": True,
    }


async def _fal_resolve_image_urls(job: dict[str, Any], token: str) -> tuple[list[str], dict[str, Any]]:
    """Construye image_urls para fal: URL absoluta del cliente, URL pública /static/, o subida a almacenamiento fal."""
    trace: dict[str, Any] = {}
    raw = (job.get("image_url") or "").strip()

    if raw.startswith(("http://", "https://")):
        trace["source"] = "client_absolute_url"
        return [raw], trace

    pub = _public_url_for_static_image(raw)
    if pub:
        trace["source"] = "public_static_compose"
        return [pub], trace

    local = Path(job.get("input_abs_path") or "")
    if not local.is_file():
        raise RuntimeError("Imagen de entrada no encontrada en disco")

    from fal_client import SyncClient

    def _upload() -> str:
        return SyncClient(key=token, default_timeout=120.0).upload_file(local)

    try:
        url = await asyncio.to_thread(_upload)
    except Exception as e:
        logger.exception("fal upload_file")
        raise RuntimeError(
            "Sin CAMERA_WEBHOOK_PUBLIC_BASE_URL accesible desde Internet y la subida del fichero local a fal "
            f"falló ({type(e).__name__}: {e}). Configura la base pública o revisa el token y la red."
        ) from e

    trace["source"] = "fal_storage_upload"
    return [url], trace


async def _fal_run_multiview_queue(
    job: dict[str, Any], token: str, image_urls: list[str]
) -> dict[str, Any]:
    """Cola fal (subscribe): devuelve payload de resultado con URLs de imagen."""
    from fal_client import AsyncClient, FalClientHTTPError, FalClientTimeoutError

    model = _fal_queue_model_id()
    timeout = float(os.environ.get("CAMERA_FAL_TIMEOUT_SEC", "300"))
    inp_body = _fal_build_queue_input(job, image_urls)
    client = AsyncClient(key=token, default_timeout=min(180.0, max(60.0, timeout)))

    try:
        payload = await client.subscribe(
            model,
            {"input": inp_body},
            client_timeout=timeout,
        )
    except FalClientTimeoutError as e:
        rid = getattr(e, "request_id", None)
        raise RuntimeError(
            f"Tiempo de espera agotado en fal (cola o inferencia). request_id={rid!r}"
        ) from e
    except FalClientHTTPError as e:
        raise RuntimeError(f"Error HTTP en fal: {e}") from e

    if not isinstance(payload, dict):
        raise RuntimeError(f"Respuesta fal inesperada (no es objeto JSON): {type(payload).__name__}")

    urls = _fal_extract_images(payload)
    prompt_used = str(payload.get("prompt") or "")
    seed_val = payload.get("seed")
    return {
        "image_urls": urls,
        "prompt": prompt_used,
        "seed": seed_val,
        "raw_keys": list(payload.keys()),
        "raw_response": payload,
    }


async def _fal_execute_job(job: dict[str, Any]) -> None:
    token = _fal_auth_token()
    jid = job["id"]
    image_urls, trace = await _fal_resolve_image_urls(job, token)
    fal_out = await _fal_run_multiview_queue(job, token, image_urls)

    if not fal_out["image_urls"]:
        err_path = OUTPUT_DIR / f"{jid}_fal_error_meta.json"
        err_path.write_text(
            json.dumps(
                {
                    "kind": "genesis.camera_angle.fal.empty_result",
                    "job_id": jid,
                    "queue_model": _fal_queue_model_id(),
                    "image_url_trace": trace,
                    "fal_response": fal_out.get("raw_response"),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        raise RuntimeError(
            f"fal completó la solicitud pero no devolvió imágenes. Metadatos: {err_path.name}"
        )

    out_name = f"{jid}_fal.png"
    dest = OUTPUT_DIR / out_name
    await _download_to_output(fal_out["image_urls"][0], dest)

    meta_path = OUTPUT_DIR / f"{jid}_fal_meta.json"
    meta_save = {
        "kind": "genesis.camera_angle.fal",
        "job_id": jid,
        "preset_id": job.get("preset_id"),
        "framing": job.get("framing"),
        "fal_queue_model": _fal_queue_model_id(),
        "fal_prompt": fal_out.get("prompt"),
        "fal_seed": fal_out.get("seed"),
        "result_image": out_name,
        "source_image_url": job.get("image_url"),
        "image_url_resolution": trace,
    }
    meta_path.write_text(json.dumps(meta_save, indent=2), encoding="utf-8")

    job["status"] = "completed"
    job["result_urls"] = [f"/media/camera/{out_name}"]
    job["error_message"] = ""
    job["meta"] = {
        "engine": "fal",
        "fal_meta_file": meta_path.name,
        "fal_prompt": fal_out.get("prompt"),
        "fal_seed": fal_out.get("seed"),
        "fal_output_urls": fal_out["image_urls"],
        "fal_image_url_source": trace.get("source"),
    }
    save_job(job)


async def _run_fal_job(job: dict[str, Any]) -> None:
    """Punto de entrada fal: configuración, multiview_sheet, y ejecución."""
    try:
        import fal_client  # noqa: F401
    except ImportError:
        job["status"] = "needs_configuration"
        job["error_message"] = (
            "Modo fal requiere el paquete «fal-client» en el entorno Python del backend "
            "(añádelo a requirements e instala dependencias)."
        )
        job["result_urls"] = []
        job["meta"] = {"engine": "fal", "fal_client_installed": False}
        save_job(job)
        return

    if not _fal_auth_token():
        job["status"] = "needs_configuration"
        job["error_message"] = (
            "Modo fal: falta API key. Define CAMERA_PROVIDER_TOKEN o FAL_KEY en el entorno (sin commitear secretos)."
        )
        job["result_urls"] = []
        job["meta"] = {"engine": "fal", "token_configured": False}
        save_job(job)
        return

    if (job.get("preset_id") or "") == "multiview_sheet":
        job["status"] = "needs_configuration"
        job["error_message"] = (
            "El preset «multiview_sheet» requiere varias solicitudes al proveedor o soporte de lote; "
            "no está implementado en esta versión. Elige otro preset o usa mock."
        )
        job["result_urls"] = []
        job["meta"] = {"engine": "fal", "preset_id": "multiview_sheet"}
        save_job(job)
        return

    try:
        _fal_queue_model_id()
    except ValueError as e:
        job["status"] = "needs_configuration"
        job["error_message"] = str(e)
        job["result_urls"] = []
        job["meta"] = {"engine": "fal", "camera_provider_url": PROVIDER_URL or None}
        save_job(job)
        return

    await _fal_execute_job(job)


def get_status() -> dict[str, Any]:
    _ensure_dirs()
    from engines import config as ec

    try:
        import fal_client  # noqa: F401

        fal_pkg = True
    except ImportError:
        fal_pkg = False

    comfy_url = (ec.comfyui_url or os.environ.get("COMFYUI_URL") or "").strip()
    wf_exists = COMFY_WORKFLOW_PATH.is_file()
    return {
        "engine_mode": ENGINE_MODE,
        "camera_provider_url": PROVIDER_URL or None,
        "camera_provider_token": _mask_token(),
        "camera_webhook_public_base_url": WEBHOOK_PUBLIC_BASE or None,
        "comfyui_url_configured": bool(comfy_url),
        "workflow_path": str(COMFY_WORKFLOW_PATH),
        "workflow_file_exists": wf_exists,
        "output_dir": str(OUTPUT_DIR),
        "input_dir": str(INPUT_DIR),
        "fal_client_installed": fal_pkg,
        "modes_supported": ["mock", "fal", "replicate", "custom_endpoint", "comfyui"],
        "notes": {
            "mock": "Placeholder local; no llama a red.",
            "fal": "Cola queue.fal.run + fal_client; CAMERA_PROVIDER_TOKEN o FAL_KEY; "
            "imagen /static/ vía CAMERA_WEBHOOK_PUBLIC_BASE_URL o subida automática a fal.",
            "replicate": "Cliente HTTP pendiente; configurar CAMERA_PROVIDER_URL + token.",
            "custom_endpoint": "POST genérico pendiente; usar CAMERA_PROVIDER_URL.",
            "comfyui": "Legacy: requiere COMFYUI_URL y workflow JSON (no es el camino «solo nube»).",
        },
    }


def list_presets() -> list[dict[str, Any]]:
    # No exponer fal_hints duplicados en listado si se prefiere ligero; aquí ayuda al front futuro.
    return [dict(p) for p in PRESETS]


def _preset_by_id(pid: str) -> dict[str, Any]:
    for p in PRESETS:
        if p["id"] == pid:
            return p
    raise ValueError(f"preset desconocido: {pid}")


def build_prompt(preset_id: str, framing: str) -> str:
    p = _preset_by_id(preset_id)
    frame = FRAMING_OPTIONS.get(framing, FRAMING_OPTIONS["medium"])
    return f"{p['prompt']}, {frame}, high quality, coherent lighting"


def _job_path(job_id: str) -> Path:
    return JOBS_DIR / f"{job_id}.json"


def save_job(job: dict[str, Any]) -> None:
    _ensure_dirs()
    job["updated_at"] = datetime.now(timezone.utc).isoformat()
    _job_path(job["id"]).write_text(json.dumps(job, indent=2), encoding="utf-8")


def load_job(job_id: str) -> Optional[dict[str, Any]]:
    p = _job_path(job_id)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def list_results(limit: int = 30) -> list[dict[str, Any]]:
    _ensure_dirs()
    rows: list[dict[str, Any]] = []
    for p in sorted(JOBS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        try:
            rows.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return rows


def _inject_load_image(workflow: dict[str, Any], filename: str) -> None:
    chosen = False
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        if node.get("class_type") != "LoadImage":
            continue
        title = (node.get("_meta") or {}).get("title", "") or ""
        node.setdefault("inputs", {})["image"] = filename
        chosen = True
        if "genesis" in title.lower():
            return
    if not chosen:
        raise RuntimeError("El workflow no contiene ningún nodo LoadImage")


def _inject_prompt_token(workflow: dict[str, Any], prompt: str) -> bool:
    replaced = False

    def walk(obj: Any) -> None:
        nonlocal replaced
        if isinstance(obj, dict):
            for k, v in list(obj.items()):
                if isinstance(v, str) and PLACEHOLDER_PROMPT in v:
                    obj[k] = v.replace(PLACEHOLDER_PROMPT, prompt)
                    replaced = True
                else:
                    walk(v)
        elif isinstance(obj, list):
            for it in obj:
                walk(it)

    walk(workflow)
    if replaced:
        return True
    from engines import _inject_prompts

    _inject_prompts(workflow, [prompt])
    return True


def _extract_first_image_url(base: str, outputs: dict[str, Any]) -> str:
    for _nid, out in outputs.items():
        for f in out.get("images") or []:
            if isinstance(f, dict) and f.get("filename"):
                return (
                    f"{base}/view?filename={f['filename']}"
                    f"&subfolder={f.get('subfolder', '')}&type={f.get('type', 'output')}"
                )
    return ""


async def _comfy_upload(cli: httpx.AsyncClient, base: str, local_path: str) -> str:
    fname = Path(local_path).name
    with open(local_path, "rb") as fh:
        files = {"image": (fname, fh, "application/octet-stream")}
        data = {"overwrite": "true"}
        r = await cli.post(f"{base}/upload/image", files=files, data=data)
        r.raise_for_status()
    return r.json().get("name", fname)


async def _comfy_execute(base: str, workflow: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from engines import _randomize_seeds

    wf = json.loads(json.dumps(workflow))
    wf.pop("_comment", None)
    _randomize_seeds(wf)
    client_id = uuid.uuid4().hex
    async with httpx.AsyncClient(timeout=180.0) as cli:
        resp = await cli.post(f"{base}/prompt", json={"prompt": wf, "client_id": client_id})
        resp.raise_for_status()
        prompt_id = resp.json().get("prompt_id")
        if not prompt_id:
            raise RuntimeError(f"ComfyUI no devolvió prompt_id: {resp.text[:300]}")

        for _ in range(360):
            await asyncio.sleep(2)
            hist = await cli.get(f"{base}/history/{prompt_id}")
            if hist.status_code == 200 and hist.json().get(prompt_id):
                data = hist.json()[prompt_id]
                outputs = data.get("outputs", {})
                url = _extract_first_image_url(base, outputs)
                if url:
                    return url, {"prompt_id": prompt_id, "outputs": list(outputs.keys())}
                if data.get("status", {}).get("status_str") == "error":
                    msgs = data.get("status", {}).get("messages", [])
                    raise RuntimeError(f"ComfyUI error: {msgs}")
        raise RuntimeError("Timeout esperando imagen en ComfyUI")


async def _download_to_output(url: str, dest: Path) -> None:
    async with httpx.AsyncClient(timeout=120.0) as cli:
        r = await cli.get(url)
        r.raise_for_status()
        dest.write_bytes(r.content)


def _write_mock_sidecar(jid: str, job: dict[str, Any], out_png: str) -> str:
    """Metadatos fake para trazabilidad / futuro cableado con proveedor externo."""
    preset = _preset_by_id(job["preset_id"])
    meta = {
        "kind": "genesis.camera_angle.mock",
        "job_id": jid,
        "preset_id": job["preset_id"],
        "preset_label": preset.get("label"),
        "framing": job.get("framing"),
        "engine_mode": job.get("engine_mode"),
        "planned_provider": {
            "CAMERA_PROVIDER_URL": PROVIDER_URL or None,
            "CAMERA_WEBHOOK_PUBLIC_BASE_URL": WEBHOOK_PUBLIC_BASE or None,
            "fal_hints": preset.get("fal_hints"),
        },
        "warnings": [
            "Salida simulada: no hay inferencia multiángulo local ni llamada a proveedor en esta build.",
        ],
    }
    path = OUTPUT_DIR / f"{jid}_mock_meta.json"
    path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return path.name


async def run_job(job: dict[str, Any]) -> None:
    _ensure_dirs()
    jid = job["id"]
    mode = (job.get("engine_mode") or ENGINE_MODE).lower()
    job["status"] = "running"
    save_job(job)

    try:
        if mode == "fal":
            await _run_fal_job(job)
            return

        if mode in ("replicate", "custom_endpoint"):
            job["status"] = "needs_configuration"
            job["error_message"] = (
                f"Modo «{mode}»: integración HTTP con proveedor externo aún no activada. "
                "Configura CAMERA_PROVIDER_URL (+ token si aplica); hasta entonces usa mock."
            )
            job["result_urls"] = []
            job["meta"] = {
                "engine": mode,
                "provider_url_configured": bool(PROVIDER_URL),
                "token_configured": bool(PROVIDER_TOKEN),
            }
            save_job(job)
            return

        if mode in ("stable_virtual_camera", "qwen_multiangle"):
            job["status"] = "needs_configuration"
            job["error_message"] = (
                f"Modo «{mode}» retirado del camino principal. Usa fal/replicate/custom_endpoint "
                "o comfyui legacy con workflow propio."
            )
            job["result_urls"] = []
            save_job(job)
            return

        if mode == "mock":
            out_name = f"{jid}_mock.png"
            dest = OUTPUT_DIR / out_name
            img = Image.new("RGB", (768, 512), color=(32, 36, 42))
            dr = ImageDraw.Draw(img)
            msg = [
                "GÉNESIS · CÁMARA IA (FOTO MULTIÁNGULO)",
                "MODO MOCK — proveedor externo no llamado",
                f"preset: {job.get('preset_id')}",
                f"framing: {job.get('framing')}",
                "",
                "Siguiente: fal | replicate | custom_endpoint",
                "sin Qwen-Image-Edit local.",
            ]
            y = 24
            for line in msg:
                dr.text((24, y), line, fill=(220, 225, 235))
                y += 28
            img.save(dest, format="PNG")
            meta_name = _write_mock_sidecar(jid, job, out_name)
            job["status"] = "completed"
            job["result_urls"] = [f"/media/camera/{out_name}"]
            job["meta"] = {
                "engine": "mock",
                "mock_metadata_file": meta_name,
                "public_base_hint": WEBHOOK_PUBLIC_BASE or None,
            }
            save_job(job)
            return

        if mode == "comfyui":
            from engines import config as ec

            base = (ec.comfyui_url or os.environ.get("COMFYUI_URL") or "").strip().rstrip("/")
            if not base:
                raise RuntimeError("COMFYUI_URL no configurado en el motor Génesis")
            if not COMFY_WORKFLOW_PATH.is_file():
                raise RuntimeError(f"No existe workflow en {COMFY_WORKFLOW_PATH}")

            workflow = json.loads(COMFY_WORKFLOW_PATH.read_text(encoding="utf-8"))
            prompt = build_prompt(job["preset_id"], job.get("framing") or "medium")
            inp = job.get("input_abs_path") or ""
            if not inp or not Path(inp).is_file():
                raise RuntimeError("Imagen de entrada no encontrada en disco")

            async with httpx.AsyncClient(timeout=180.0) as cli:
                uploaded = await _comfy_upload(cli, base, inp)
            _inject_load_image(workflow, uploaded)
            _inject_prompt_token(workflow, prompt)

            view_url, meta = await _comfy_execute(base, workflow)
            out_name = f"{jid}_out.png"
            dest = OUTPUT_DIR / out_name
            await _download_to_output(view_url, dest)
            job["status"] = "completed"
            job["result_urls"] = [f"/media/camera/{out_name}"]
            job["meta"] = {"engine": "comfyui", "comfy_preview_url": view_url, **meta}
            save_job(job)
            return

        job["status"] = "failed"
        job["error_message"] = f"Modo no soportado: {mode}"
        save_job(job)
    except Exception as e:
        logger.exception("camera-angle job %s", jid)
        job["status"] = "failed"
        job["error_message"] = str(e)[:800]
        save_job(job)


def create_job_record(
    *,
    image_url: str,
    input_abs_path: str,
    preset_id: str,
    framing: str,
    engine_mode: Optional[str],
    character_id: Optional[str],
) -> dict[str, Any]:
    _ensure_dirs()
    jid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    job: dict[str, Any] = {
        "id": jid,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "image_url": image_url,
        "input_abs_path": input_abs_path,
        "preset_id": preset_id,
        "framing": framing,
        "engine_mode": (engine_mode or ENGINE_MODE).lower(),
        "character_id": character_id,
        "result_urls": [],
        "error_message": "",
        "meta": {},
    }
    save_job(job)
    return job
