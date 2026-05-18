"""Génesis backend — Omni-Video-Factory inspired video generation API."""
from __future__ import annotations

import asyncio
import functools
import logging
import os
import shutil
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.cors import CORSMiddleware

# load_dotenv MUST run before any local module import that reads os.environ at module level
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import camera_angle_engine
import character_pipeline
import engines
import local_image_lab
import lora_civitai_sync
import lora_inspector
import lora_params
import tagger_service
import trainer_engine
import flux_anatomy_lora_bootstrap
import narrative_ollama
import narrative_prompt_engine
import ollama_bridge

STATIC_DIR = ROOT_DIR / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
VIDEO_DIR = STATIC_DIR / "videos"
# Carpeta grande de referencias / entrenamiento (gitignored vía backend/data/). Opcional: GENESIS_DATASETS_DIR apunta a otra ruta (ej. D:\IA_DATASETS\entrenamiento) sin mover archivos.
DATASETS_DIR = Path(os.environ.get("GENESIS_DATASETS_DIR", str(ROOT_DIR / "data" / "datasets"))).expanduser().resolve()
for d in (UPLOAD_DIR, VIDEO_DIR, DATASETS_DIR):
    d.mkdir(parents=True, exist_ok=True)
camera_angle_engine._ensure_dirs()
LORA_LIBRARY_DIR = (ROOT_DIR / "data" / "loras" / "library").resolve()
LORA_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)

mongo_url = (os.environ.get("MONGO_URL") or "").strip()
mongo_client: AsyncIOMotorClient | None
if mongo_url:
    mongo_client = AsyncIOMotorClient(mongo_url)
    db = mongo_client[os.environ.get("DB_NAME", "genesis").strip() or "genesis"]
else:
    mongo_client = None
    from local_store import LocalDB

    _local_path = ROOT_DIR / os.environ.get("LOCAL_DATA_PATH", "data/local_genesis.json")
    db = LocalDB(_local_path)

app = FastAPI(title="Génesis API")
api = APIRouter(prefix="/api")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/media/camera", StaticFiles(directory=str(camera_angle_engine.OUTPUT_DIR)), name="camera_angle_media")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("genesis")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class EngineConfigUpdate(BaseModel):
    mode: Optional[str] = None
    hf_token: Optional[str] = None
    comfyui_url: Optional[str] = None
    hf_space_id: Optional[str] = None
    hf_api_name: Optional[str] = None


class GenerateI2VRequest(BaseModel):
    image_url: str  # path/URL from /api/upload
    image_urls: list[str] = Field(default_factory=list)
    prompt: str = ""
    auto_prompt: bool = False
    resolution: int = 512
    seconds_per_scene: int = 3
    scene_count: int = 1
    aspect_ratio: str = "auto"
    model: str = "OmniVideo"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
    age_lora_name: Optional[str] = None
    age_lora_strength: float = 0.0
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


class GenerateT2VRequest(BaseModel):
    prompts: list[str] = Field(default_factory=list)
    resolution: int = 512
    seconds_per_scene: int = 3
    scene_count: int = 1
    aspect_ratio: str = "16:9"
    model: str = "OmniVideo"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
    age_lora_name: Optional[str] = None
    age_lora_strength: float = 0.0
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


class GenerateExtendRequest(BaseModel):
    video_url: str
    prompt: str = ""
    seconds_per_scene: int = 3
    model: str = "OmniVideo"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
    age_lora_name: Optional[str] = None
    age_lora_strength: float = 0.0
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


class GenerateFluxImageRequest(BaseModel):
    """Imagen texto→imagen con FLUX (HF Inference API o diffusers local).

    Modelos por defecto vienen de variables de entorno en el servidor (ver flux_image_service).
    """

    prompt: str
    flux_mode: Literal["hf_api", "local"] = "hf_api"
    width: int = Field(512, ge=256, le=1536)
    height: int = Field(512, ge=256, le=1536)
    steps: int = Field(4, ge=1, le=50)
    hf_model: str = ""
    local_model: str = ""
    illustration_style_id: str = Field(
        "",
        description="Preset Illustration Styles (Fooocus/Easy-Use). Enriquece el prompt, no lo sustituye.",
    )
    illustration_engine: Literal["flux", "comfyui"] = Field(
        "flux",
        description="flux = HF/local FLUX (por defecto). comfyui = workflow illustration_styles (SDXL).",
    )


class PrepareDatasetBody(BaseModel):
    """Preparar carpeta bajo DATASETS_DIR (p. ej. entrenamiento) para Kohya."""

    path: str = "entrenamiento"
    organize_folders: bool = False
    default_repeat: int = Field(50, ge=1, le=999)
    tag_captions: bool = True
    overwrite_captions: bool = False


class SculptorRequest(BaseModel):
    """Escultor de cuerpo: inpaint con máscara + LoRA sliders."""
    image_url: str
    mask_dataurl: str = ""
    prompt: str = "same person, same pose, high quality, detailed"
    negative_prompt: str = "low quality, blurry, distorted, watermark, different person"
    denoise_strength: float = Field(0.65, ge=0.0, le=1.0)
    resolution: int = 512
    loras: list[dict] = Field(default_factory=list)


class KohyaLaunchBody(BaseModel):
    train_data_subpath: str = "entrenamiento"
    output_name: str = "genesis_lora"
    max_train_steps: int = Field(2000, ge=100, le=100_000)
    pretrained_model_name_or_path: str = "runwayml/stable-diffusion-v1-5"
    network_dim: int = Field(16, ge=4, le=128)
    run_caption_first: bool = True
    caption_overwrite: bool = False


class SculptorBindingsBody(BaseModel):
    bindings: dict[str, Optional[str]] = Field(default_factory=dict)


class LoraOrganizeBody(BaseModel):
    """Sincronizar biblioteca LoRA con Civitai (hash SHA-256) y reorganizar carpetas."""

    apply: bool = False
    max_files: int = Field(150, ge=1, le=5000)
    delay_seconds: float = Field(0.12, ge=0.0, le=2.0)
    skip_sorted: bool = True
    hash_workers: int = Field(8, ge=1, le=32)


class JobOut(BaseModel):
    id: str
    type: str
    status: str
    stage: str = ""
    message: str = ""
    progress: int = 0
    prompt: str = ""
    video_url: str = ""
    thumbnail_url: str = ""
    params: dict = {}
    engine: str = ""
    error: str = ""
    created_at: str
    updated_at: str


class CharacterOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    image_urls: list[str] = Field(default_factory=list)
    created_at: str
    updated_at: str = ""
    character_slug: str = ""
    character_type: str = "person"
    trigger_word: str = ""
    notes_physical: str = ""
    notes_style: str = ""
    notes: str = ""
    status: str = "solo_referencias"
    error_message: str = ""
    dataset_relative: str = ""
    raw_image_count: int = 0
    selected_image_count: int = 0
    train_ready: bool = False
    lora_library_filename: Optional[str] = None
    training_pid: Optional[int] = None
    training_log_path: Optional[str] = None
    dataset_root_abs: str = ""
    training_versions: list[dict] = Field(default_factory=list)


class CreateCharacterBody(BaseModel):
    name: str = Field("", min_length=1)
    character_type: Literal["person", "animal", "cartoon", "creature", "object"] = "person"
    trigger_word: str = ""
    notes_physical: str = ""
    notes_style: str = ""
    notes: str = ""
    image_urls: list[str] = Field(default_factory=list)


class UpdateCharacterBody(BaseModel):
    name: Optional[str] = None
    character_type: Optional[Literal["person", "animal", "cartoon", "creature", "object"]] = None
    trigger_word: Optional[str] = None
    notes_physical: Optional[str] = None
    notes_style: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class ImportFolderBody(BaseModel):
    source_path: str = Field(..., min_length=3)


class SyncSelectionBody(BaseModel):
    use_all_raw: bool = True
    filenames: list[str] = Field(default_factory=list)


class PrepareCharacterDatasetBody(BaseModel):
    repeat: int = Field(50, ge=1, le=999)
    overwrite_captions: bool = False


class TrainCharacterLoraBody(BaseModel):
    output_name: str = ""
    max_train_steps: int = Field(2000, ge=100, le=100_000)
    pretrained_model_name_or_path: str = "runwayml/stable-diffusion-v1-5"
    network_dim: int = Field(16, ge=4, le=128)
    run_caption_first: bool = True
    caption_overwrite: bool = False


class RegisterCharacterLoraBody(BaseModel):
    safetensors_name: str = ""


class CameraAngleGenerateBody(BaseModel):
    image_url: str = Field(..., min_length=4)
    preset_id: str = Field(..., min_length=1)
    framing: str = Field("medium", description="close_up | medium | full_body | wide_shot")
    engine_mode: Optional[str] = Field(
        None,
        description="mock | fal | replicate | custom_endpoint | comfyui (legacy local)",
    )
    character_id: Optional[str] = None


class CameraAngleAttachBody(BaseModel):
    character_id: str = Field(..., min_length=1)


class OllamaChatMessageBody(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = ""


class OllamaProxyChatBody(BaseModel):
    """Chat vía Ollama local. Las imágenes deben ser rutas /static/uploads/... devueltas por /api/upload."""

    base_url: Optional[str] = Field(None, description="Sobrescribe OLLAMA_BASE_URL; solo localhost permitido")
    model: str = Field(
        "",
        description="Nombre en Ollama (p. ej. hf.co/HauhauCS/Gemma-4-E2B-Uncensored-HauhauCS-Aggressive:IQ3_M). Vacío → OLLAMA_DEFAULT_MODEL o el recomendado en ollama_bridge.",
    )
    messages: list[OllamaChatMessageBody]
    reference_image_urls: list[str] = Field(default_factory=list)
    target_image_urls: list[str] = Field(default_factory=list)


class NarrativeChatBody(BaseModel):
    """Motor textual Génesis: usa NARRATIVE_PROMPT_MODEL_ID y fallback si el primario falla."""

    base_url: Optional[str] = None
    messages: list[OllamaChatMessageBody]
    reference_image_urls: list[str] = Field(default_factory=list)
    target_image_urls: list[str] = Field(default_factory=list)
    model_override: str = Field("", description="Si no vacío, sustituye al primario (sin pasar por .env)")


class NarrativePromptVisualBody(BaseModel):
    """Entradas comunes del Prompt Director (fotografía / serie / briefings)."""

    instruction: str = ""
    subject_image_urls: list[str] = Field(default_factory=list)
    style_reference_urls: list[str] = Field(default_factory=list)
    location_context_urls: list[str] = Field(default_factory=list)
    model: str = Field("", description="Vacío → NARRATIVE_PROMPT_MODEL_ID")
    character_id: Optional[str] = Field(None, description="Opcional: añade image_urls de la ficha personaje como sujeto")


class NarrativePromptGenerateBody(BaseModel):
    messages: list[OllamaChatMessageBody]
    subject_image_urls: list[str] = Field(default_factory=list)
    style_reference_urls: list[str] = Field(default_factory=list)
    location_context_urls: list[str] = Field(default_factory=list)
    model: str = ""
    character_id: Optional[str] = None


class NarrativePromptSceneBody(NarrativePromptVisualBody):
    tone: str = "editorial"
    scene_count: int = Field(6, ge=1, le=32)


class NarrativePromptSeriesBody(NarrativePromptVisualBody):
    series_title: str = ""
    episodes_hint: int = Field(5, ge=1, le=80)


class NarrativePromptImagePromptBody(NarrativePromptVisualBody):
    goal: str = ""


class NarrativePromptVideoPromptBody(NarrativePromptVisualBody):
    duration_seconds_hint: int = Field(20, ge=3, le=900)


class GenerateCharStillRequest(BaseModel):
    character_id: str
    prompt: str = ""


class GenerateCharReplaceRequest(BaseModel):
    character_id: str
    video_url: str
    prompt: str = ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _char_update(character_id: str, patch: dict) -> None:
    patch = {k: v for k, v in patch.items() if v is not None}
    patch["updated_at"] = now_iso()
    await db.characters.update_one({"id": character_id}, {"$set": patch})


def _unique_character_slug_from_name(name: str) -> str:
    base = character_pipeline.slugify(name)
    slug = base
    n = 2
    while (DATASETS_DIR / "characters" / slug).exists():
        slug = f"{base}_{n}"
        n += 1
    return slug


def _copy_static_urls_to_raw(urls: list[str], raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for u in urls:
        try:
            path = Path(_abs_path_from_url(u))
        except Exception:
            continue
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}:
            dest = raw_dir / f"ref_{uuid.uuid4().hex[:12]}_{path.name}"
            shutil.copy2(path, dest)


def _build_character_out(doc: dict) -> CharacterOut:
    d = dict(doc)
    slug = (d.get("character_slug") or character_pipeline.slugify(d.get("name") or "character")).strip()
    d["character_slug"] = slug
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    d.setdefault("character_type", "person")
    d.setdefault("trigger_word", slug.replace("_", " "))
    st = d.get("status") or "solo_referencias"
    if st not in ("solo_referencias", "dataset_preparado", "entrenando", "lora_listo", "error", "archivado"):
        st = "solo_referencias"
    d["status"] = st
    d.setdefault("dataset_relative", character_pipeline.character_rel_dir(slug))
    d["dataset_root_abs"] = str(root)
    try:
        d["raw_image_count"] = character_pipeline.count_images(root / "raw")
        d["selected_image_count"] = character_pipeline.count_images(root / "selected")
        tr = root / "train"
        d["train_ready"] = tr.is_dir() and any(tr.iterdir())
    except Exception:
        d["raw_image_count"] = int(d.get("raw_image_count") or 0)
        d["selected_image_count"] = int(d.get("selected_image_count") or 0)
        d["train_ready"] = bool(d.get("train_ready"))
    d.setdefault("training_versions", d.get("training_versions") or [])
    d.setdefault("image_urls", d.get("image_urls") or [])
    d.setdefault("created_at", d.get("created_at") or now_iso())
    d.setdefault("updated_at", d.get("updated_at") or d.get("created_at") or now_iso())
    return CharacterOut.model_validate(d)


async def _create_job(job_type: str, prompt: str, params: dict) -> dict:
    job = {
        "id": str(uuid.uuid4()),
        "type": job_type,
        "status": "queued",
        "stage": "queued",
        "message": "En cola",
        "progress": 0,
        "prompt": prompt,
        "params": params,
        "video_url": "",
        "thumbnail_url": params.get("image_url", ""),
        "engine": engines.config.mode,
        "error": "",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    await db.jobs.insert_one(job.copy())
    return job


async def _update_job(job_id: str, **fields) -> None:
    fields["updated_at"] = now_iso()
    await db.jobs.update_one({"id": job_id}, {"$set": fields})


def _publish_video_url_for_job(job_id: str, raw: str) -> str:
    """Publica salida de generación (vídeo o imagen) en /static para el navegador."""
    return _publish_generation_asset(job_id, raw)


def _publish_generation_asset(job_id: str, raw: str) -> str:
    """Copia o descarga a /static/uploads o /static/videos; nunca rutas C:\\ ni view ComfyUI crudo."""
    raw = (raw or "").strip()
    if not raw:
        return ""
    if raw.startswith("/static/"):
        return raw

    image_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
    video_ext = {".mp4", ".webm", ".mov", ".mkv", ".avi", ".m4v"}

    if raw.startswith("http://") or raw.startswith("https://"):
        # Mock / URLs públicas: no re-descargar (p. ej. sample videos de demostración).
        if "/view?filename=" not in raw and "127.0.0.1" not in raw and "localhost" not in raw:
            return raw
        import httpx

        with httpx.Client(timeout=120.0, follow_redirects=True) as cli:
            r = cli.get(raw)
            r.raise_for_status()
            ct = (r.headers.get("content-type") or "").lower()
            data = r.content
        low = raw.lower()
        if "filename=" in low:
            part = low.split("filename=", 1)[1].split("&", 1)[0]
            suf = Path(part).suffix.lower()
        else:
            suf = ""
        if not suf:
            if "image" in ct:
                suf = ".png"
            elif "video" in ct or "gif" in ct:
                suf = ".mp4"
            else:
                suf = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".mp4"
        if suf in image_ext:
            dest = UPLOAD_DIR / f"sculptor_{job_id}{suf}"
        else:
            dest = VIDEO_DIR / f"{job_id}{suf if suf in video_ext else '.mp4'}"
        dest.write_bytes(data)
        folder = "uploads" if dest.parent == UPLOAD_DIR else "videos"
        return f"/static/{folder}/{dest.name}"

    src = Path(raw)
    if not src.is_file():
        raise RuntimeError(
            "El provider devolvió una ruta que no existe o no es accesible desde el servidor: " + raw[:400]
        )
    suf = (src.suffix or ".mp4").lower()
    if suf in image_ext:
        dest = UPLOAD_DIR / f"sculptor_{job_id}{suf}"
        shutil.copy2(src, dest)
        return f"/static/uploads/{dest.name}"
    if suf not in video_ext:
        suf = ".mp4"
    dest = VIDEO_DIR / f"{job_id}{suf}"
    shutil.copy2(src, dest)
    return f"/static/videos/{dest.name}"


async def _run_generation(job_id: str, job_type: str, params: dict) -> None:
    async def progress_cb(stage: str, message: str, progress: int):
        await _update_job(job_id, status="running", stage=stage, message=message, progress=progress)

    await _reload_engine_from_db()
    if job_type == "i2v":
        print("[I2V] run_generation start", job_id, "engine=", engines.config.mode, flush=True)
    if job_type == "sculptor":
        print("[SCULPTOR] run_generation start", job_id, "engine=", engines.config.mode, flush=True)
    try:
        await _update_job(job_id, status="running", stage="starting", message="Iniciando", progress=2)
        if job_type == "flux_image":
            style_id = (params.get("illustration_style_id") or "").strip()
            engine = (params.get("illustration_engine") or "flux").strip().lower()
            if style_id and engine == "comfyui":
                from illustration_styles.service import run_comfy_illustration

                result = await run_comfy_illustration(
                    user_prompt=(params.get("prompt") or "").strip(),
                    style_id=style_id,
                    image_path=params.get("image_path"),
                    width=int(params.get("width") or 1024),
                    height=int(params.get("height") or 1024),
                )
                raw_url = (result.get("image_url") or "").strip()
                pub = raw_url
                if raw_url.startswith("http"):
                    import httpx

                    name = f"illus_{uuid.uuid4().hex}.png"
                    dest = UPLOAD_DIR / name
                    async with httpx.AsyncClient(timeout=120.0) as cli:
                        r = await cli.get(raw_url)
                        r.raise_for_status()
                        dest.write_bytes(r.content)
                    pub = f"/static/uploads/{name}"
                result["image_url"] = pub
            else:
                import flux_image_service

                result = await flux_image_service.run_flux_job(params, progress_cb, UPLOAD_DIR)
            done: dict = {
                "status": "completed",
                "stage": "complete",
                "message": result.get("message") or "Listo",
                "progress": 100,
                "video_url": "",
                "thumbnail_url": result.get("image_url", ""),
                "engine": (result.get("meta") or {}).get("engine", "flux"),
            }
            if result.get("meta"):
                done["params"] = {**params, "flux_meta": result["meta"]}
            await _update_job(job_id, **done)
            return
        result = await engines.generate(job_type, params, progress_cb)
        raw_video = (result.get("video_url") or "").strip()
        pub_video = ""
        if raw_video and job_type in {"i2v", "t2v", "extend", "sculptor"}:
            try:
                if engines.config.mode == "mock" and raw_video.startswith(("http://", "https://")):
                    pub_video = raw_video
                else:
                    pub_video = _publish_video_url_for_job(job_id, raw_video)
            except Exception as e:
                logger.exception("publish video asset job=%s", job_id)
                await _update_job(
                    job_id,
                    status="failed",
                    stage="error",
                    message=str(e),
                    error=str(e),
                    progress=100,
                )
                return
        done: dict = {
            "status": "completed",
            "stage": "complete",
            "message": result.get("message") or "Listo",
            "progress": 100,
            "video_url": pub_video or raw_video,
            "engine": result.get("meta", {}).get("engine", engines.config.mode),
        }
        if result.get("thumbnail_url"):
            done["thumbnail_url"] = result["thumbnail_url"]
        if job_type == "sculptor" and not (done.get("video_url") or "").strip():
            await _update_job(
                job_id,
                status="failed",
                stage="error",
                message="Escultor: el motor no devolvió imagen ni vídeo (revisa ComfyUI, máscara y workflow).",
                error="empty_sculptor_output",
                progress=100,
            )
            return
        if job_type in {"i2v", "t2v", "extend"} and not (done.get("video_url") or "").strip():
            if job_type == "i2v":
                print("[I2V] result empty_video_url job=", job_id, flush=True)
            await _update_job(
                job_id,
                status="failed",
                stage="error",
                message="El motor no devolvió URL de vídeo (revisa HF Space / ComfyUI o el endpoint Gradio).",
                error="empty_video_url",
                progress=100,
            )
            return
        if job_type == "i2v":
            vu = (done.get("video_url") or "")[:160]
            print("[I2V] result ok job=", job_id, "video_url_prefix=", vu, flush=True)
        if job_type == "sculptor":
            print(
                "[SCULPTOR] result summary",
                job_id,
                "status=completed",
                "video_url=",
                (done.get("video_url") or "")[:120],
                flush=True,
            )
        await _update_job(job_id, **done)
    except Exception as e:
        logger.exception("Job %s failed", job_id)
        if job_type == "i2v":
            print("[I2V] result exception job=", job_id, "err=", str(e)[:300], flush=True)
        if job_type == "sculptor":
            print("[SCULPTOR] result exception", job_id, str(e)[:400], flush=True)
        await _update_job(job_id, status="failed", stage="error", message=str(e), error=str(e))


# ---------------------------------------------------------------------------
# Routes — engine
# ---------------------------------------------------------------------------

@api.get("/")
async def root():
    return {"app": "Génesis", "version": "0.1.0"}


@api.get("/engine/config")
async def get_engine_config():
    # Load persisted config on every read so hot-reloads don't lose state
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)
    return engines.config.to_dict()


@api.post("/engine/config")
async def update_engine_config(payload: EngineConfigUpdate):
    engines.config.update(
        mode=payload.mode,
        hf_token=payload.hf_token,
        comfyui_url=payload.comfyui_url,
        hf_space_id=payload.hf_space_id,
        hf_api_name=payload.hf_api_name,
    )
    # Persist so it survives backend reloads
    doc = {
        "mode": engines.config.mode,
        "hf_space_id": engines.config.hf_space_id,
        "hf_token": engines.config.hf_token,
        "comfyui_url": engines.config.comfyui_url,
        "hf_api_name": engines.config.hf_api_name or "",
    }
    await db.engine_config.update_one({"_id": "singleton"}, {"$set": doc}, upsert=True)
    return engines.config.to_dict()


@api.get("/engine/status")
async def engine_status():
    # Also reload from DB in case another worker updated it
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)
    status = await engines.check_connection()
    return {**status, **engines.config.to_dict()}


@api.get("/engine/models")
async def engine_models():
    """List available LoRAs, checkpoints and VAEs on the connected ComfyUI."""
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)
    return await engines.list_models()


# ---------------------------------------------------------------------------
# Routes — biblioteca LoRA (metadatos + previews + vínculos Escultor)
# ---------------------------------------------------------------------------


@api.get("/loras/library")
async def loras_library(enrich_civitai: bool = False):
    """Escanea GENESIS_LORA_SCAN_DIRS y devuelve display_name, trigger, categoría, preview_rel."""
    roots = lora_inspector.get_lora_scan_roots()
    items = await asyncio.to_thread(lora_inspector.scan_lora_library, enrich_civitai=enrich_civitai)
    return {
        "items": items,
        "roots": [str(r) for r in roots],
        "configured": bool(roots),
        "hint": "Define GENESIS_LORA_SCAN_DIRS con la ruta a tus loras (p. ej. ComfyUI/models/loras). "
        "Si existe backend/data/loras/library se escanea también (bootstrap LoRA anatomía FLUX). "
        "Opcional: CIVITAI_API_KEY + enrich_civitai=true para enriquecer sin metadatos.",
    }


@api.get("/loras/preview")
async def loras_preview(root_index: int, rel: str):
    """Sirve un .png/.jpg junto al .safetensors (relativo a la raíz escaneada)."""
    roots = lora_inspector.get_lora_scan_roots()
    if root_index < 0 or root_index >= len(roots):
        raise HTTPException(400, "root_index inválido o sin carpetas configuradas")
    target = lora_inspector.resolve_preview_path(roots[root_index], rel)
    if not target:
        raise HTTPException(404, "Vista previa no encontrada")
    media = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(target.suffix.lower(), "application/octet-stream")
    return FileResponse(target, media_type=media)


@api.get("/loras/sculptor-bindings")
async def loras_sculptor_bindings_get():
    return {"bindings": lora_inspector.load_sculptor_bindings(ROOT_DIR)}


@api.put("/loras/sculptor-bindings")
async def loras_sculptor_bindings_put(body: SculptorBindingsBody):
    merged = lora_inspector.save_sculptor_bindings(ROOT_DIR, body.bindings)
    return {"bindings": merged}


@api.get("/loras/flux-anatomy-bootstrap/status")
async def loras_flux_anatomy_bootstrap_status():
    """Estado del LoRA anatomía FLUX (biblioteca local + último informe de instalación)."""
    dest = flux_anatomy_lora_bootstrap.anatomy_lora_dest_path()
    exists = dest.is_file()
    return {
        "bootstrap_enabled": flux_anatomy_lora_bootstrap.flux_anatomy_bootstrap_enabled(),
        "url": os.environ.get("GENESIS_FLUX_ANATOMY_LORA_URL") or flux_anatomy_lora_bootstrap.DEFAULT_ANATOMY_LORA_URL,
        "dest_path": str(dest),
        "expected_sha256": (os.environ.get("GENESIS_FLUX_ANATOMY_LORA_SHA256") or "").strip() or None,
        "downloaded": exists,
        "size_bytes": dest.stat().st_size if exists else None,
        "basename": dest.name,
        "library_dir": str(flux_anatomy_lora_bootstrap.LORA_LIBRARY_DIR),
    }


@api.post("/loras/flux-anatomy-bootstrap/refresh")
async def loras_flux_anatomy_bootstrap_refresh():
    """Fuerza re-descarga del LoRA de anatomía (informe en cuerpo de respuesta)."""
    r = await asyncio.to_thread(flux_anatomy_lora_bootstrap.ensure_flux_anatomy_lora_downloaded, True)
    lora_inspector.clear_lora_basename_index()
    return r


@api.post("/loras/organize-sync")
async def loras_organize_sync(body: LoraOrganizeBody):
    """Planifica o ejecuta reorganización por hash Civitai (ver backend/lora_civitai_sync.py)."""
    return await asyncio.to_thread(
        lora_civitai_sync.organize_library,
        apply=body.apply,
        max_files=body.max_files,
        delay_seconds=body.delay_seconds,
        skip_sorted=body.skip_sorted,
        hash_workers=body.hash_workers,
    )


# ---------------------------------------------------------------------------
# Routes — datasets locales (referencias / entrenamiento, gitignored)
# ---------------------------------------------------------------------------


def _datasets_resolve_subpath(rel: str) -> Path:
    base = DATASETS_DIR.resolve()
    raw = (rel or "").strip().replace("\\", "/").strip("/")
    if ".." in raw.split("/"):
        raise HTTPException(400, "Ruta no válida")
    target = (base / raw).resolve() if raw else base
    try:
        target.relative_to(base)
    except ValueError as e:
        raise HTTPException(400, "Ruta fuera del directorio de datasets") from e
    return target


@api.get("/datasets/info")
async def datasets_info():
    """Ruta raíz donde deben vivir las carpetas de referencias (p. ej. entrenamiento/)."""
    base = DATASETS_DIR.resolve()
    return {
        "root": str(base),
        "exists": base.is_dir(),
        "recommended_training_folder": str(base / "entrenamiento"),
    }


@api.get("/datasets/browse")
async def datasets_browse(path: str = ""):
    """Lista hijos directos de una subcarpeta bajo DATASETS_DIR (solo lectura)."""
    p = _datasets_resolve_subpath(path)
    if not p.exists():
        rel = "" if path.strip() == "" else path.strip().replace("\\", "/")
        return {"root": str(DATASETS_DIR.resolve()), "path": rel, "exists": False, "entries": []}
    if p.is_file():
        rel = str(p.relative_to(DATASETS_DIR.resolve())).replace("\\", "/") if p != DATASETS_DIR.resolve() else ""
        return {"root": str(DATASETS_DIR.resolve()), "path": rel, "exists": True, "file": True, "entries": []}

    rel_base = "" if p == DATASETS_DIR.resolve() else str(p.relative_to(DATASETS_DIR.resolve())).replace("\\", "/")
    entries: list[dict] = []
    try:
        children = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
    except OSError as e:
        raise HTTPException(500, f"No se puede leer la carpeta: {e}") from e

    for ch in children[:500]:
        try:
            is_dir = ch.is_dir()
        except OSError:
            continue
        sub_rel = f"{rel_base}/{ch.name}" if rel_base else ch.name
        img_est = None
        if is_dir:
            n = 0
            try:
                for sub in ch.iterdir():
                    if not sub.is_file():
                        continue
                    if sub.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}:
                        n += 1
                        if n >= 500:
                            n = "500+"
                            break
            except OSError:
                n = "?"
            img_est = n
        entries.append({
            "name": ch.name,
            "path": sub_rel.replace("\\", "/"),
            "dir": is_dir,
            "image_count_estimate": img_est,
        })

    return {
        "root": str(DATASETS_DIR.resolve()),
        "path": rel_base,
        "exists": True,
        "entries": entries,
    }


def _scan_training_images_sync(root: Path, max_images: int = 50_000) -> tuple[int, dict[str, int], bool]:
    """Cuenta imágenes bajo root agrupando por primer nivel de subcarpeta. Solo lectura."""
    img_ext = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".heic", ".heif"}
    total = 0
    truncated = False
    by_top: dict[str, int] = defaultdict(int)
    root_res = root.resolve()
    for dirpath, _dirnames, filenames in os.walk(root_res, topdown=True):
        try:
            rel = Path(dirpath).resolve().relative_to(root_res)
        except ValueError:
            continue
        bucket = rel.parts[0] if rel.parts else "__en_raiz__"
        for fn in filenames:
            if total >= max_images:
                truncated = True
                break
            if Path(fn).suffix.lower() not in img_ext:
                continue
            fp = Path(dirpath) / fn
            try:
                if fp.is_file():
                    total += 1
                    by_top[bucket] += 1
            except OSError:
                continue
        if truncated:
            break
    ordered = dict(sorted(by_top.items(), key=lambda x: (-x[1], x[0].lower())))
    return total, ordered, truncated


@api.get("/datasets/training-summary")
async def datasets_training_summary(path: str = "entrenamiento"):
    """Resumen de imágenes para planificar entrenamiento LoRA (no entrena solo)."""
    rel = (path or "").strip() or "entrenamiento"
    root = _datasets_resolve_subpath(rel)
    if not root.is_dir():
        return {
            "relative_path": rel.replace("\\", "/"),
            "root_abs": str(root),
            "exists": False,
            "total_images": 0,
            "by_top_level_folder": {},
            "truncated": False,
            "max_scan": 50_000,
        }
    total, by_top, truncated = await asyncio.to_thread(_scan_training_images_sync, root, 50_000)
    return {
        "relative_path": rel.replace("\\", "/"),
        "root_abs": str(root.resolve()),
        "exists": True,
        "total_images": total,
        "by_top_level_folder": by_top,
        "truncated": truncated,
        "max_scan": 50_000,
    }


@api.post("/datasets/prepare")
async def datasets_prepare(body: PrepareDatasetBody):
    """Organiza nombres estilo Kohya y/o genera captions .txt por imagen."""
    rel = (body.path or "").strip() or "entrenamiento"
    root = _datasets_resolve_subpath(rel)
    if not root.is_dir():
        raise HTTPException(400, f"No existe la carpeta: {root}")

    organized: list[str] = []
    if body.organize_folders:
        organized = await asyncio.to_thread(tagger_service.organize_kohya_folders, root, body.default_repeat)

    tagging: dict = {}
    if body.tag_captions:
        tagging = await asyncio.to_thread(
            functools.partial(tagger_service.run_tagging, root, overwrite=body.overwrite_captions)
        )

    return {
        "path": rel.replace("\\", "/"),
        "root_abs": str(root.resolve()),
        "organized": organized,
        "tagging": tagging,
    }


@api.get("/training/kohya-status")
async def training_kohya_status():
    """Ruta entrenamiento por defecto, sd-scripts, accelerate."""
    check = trainer_engine.self_check()
    out_dir = trainer_engine.default_output_dir(DATASETS_DIR.resolve())
    return {
        **check,
        "output_dir": str(out_dir),
        "datasets_dir": str(DATASETS_DIR.resolve()),
        "hint": "Define GENESIS_SD_SCRIPTS_DIR apuntando al clon de kohya-ss/sd-scripts donde está train_network.py.",
    }


@api.post("/training/kohya-launch")
async def training_kohya_launch(body: KohyaLaunchBody):
    """Tagger (subcarpetas → .txt) y luego train_network.py vía accelerate (en trainer_engine)."""
    rel = (body.train_data_subpath or "").strip() or "entrenamiento"
    train_root = _datasets_resolve_subpath(rel)
    if not train_root.is_dir():
        raise HTTPException(400, f"Carpeta de dataset no existe: {train_root}")

    out_dir = trainer_engine.default_output_dir(DATASETS_DIR.resolve())
    name = (body.output_name or "genesis_lora").strip().replace(" ", "_") or "genesis_lora"
    run_train = functools.partial(
        trainer_engine.launch_kohya_training,
        train_data_dir=train_root,
        output_dir=out_dir,
        output_name=name,
        max_train_steps=body.max_train_steps,
        pretrained_model_name_or_path=body.pretrained_model_name_or_path.strip(),
        network_dim=body.network_dim,
        run_tagging_first=body.run_caption_first,
        caption_overwrite=body.caption_overwrite,
    )
    result = await asyncio.to_thread(run_train)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "No se pudo lanzar el entrenamiento"))
    return result

@api.post("/upload")
async def upload(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix or ".bin"
    if suffix.lower() not in {
        ".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".heif",
        ".mp4", ".mov", ".webm",
    }:
        raise HTTPException(400, "Tipo de archivo no soportado")
    fname = f"{uuid.uuid4().hex}{suffix.lower()}"
    dest = UPLOAD_DIR / fname
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    public_url = f"/static/uploads/{fname}"
    return {"url": public_url, "filename": fname, "path": str(dest)}


@api.get("/process/image-capabilities")
async def image_capabilities():
    """Efectos y límites del laboratorio local (Pillow), sin servicios externos."""
    return {
        "engine": "local_pillow",
        "effects": sorted(local_image_lab.ALLOWED_EFFECTS),
        "max_side_default": 4096,
        "note": "Upscale 4K aproximado por reescalado LANCZOS. Para calidad máxima usa ComfyUI en tu PC (modelos RealESRGAN, etc.).",
    }


@api.post("/process/image-upscale")
async def process_image_upscale(
    file: UploadFile = File(...),
    max_side: int = Form(4096),
):
    """Escala la imagen para que el lado largo sea max_side (LANCZOS). Solo local."""
    suffix = (Path(file.filename or "").suffix or ".png").lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(400, "Solo PNG, JPEG o WebP")
    raw = await file.read()
    if len(raw) > 50 * 1024 * 1024:
        raise HTTPException(400, "Archivo demasiado grande (máx. 50 MB)")
    in_name = f"lab_in_{uuid.uuid4().hex}{suffix}"
    out_name = f"lab_up_{uuid.uuid4().hex}.png"
    inp = UPLOAD_DIR / in_name
    outp = UPLOAD_DIR / out_name
    inp.write_bytes(raw)
    try:

        def _run():
            return local_image_lab.run_upscale(inp, outp, max_side=max_side)

        meta = await asyncio.to_thread(_run)
    except ValueError as e:
        inp.unlink(missing_ok=True)
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        inp.unlink(missing_ok=True)
        outp.unlink(missing_ok=True)
        logger.exception("image-upscale")
        raise HTTPException(500, str(e)) from e
    inp.unlink(missing_ok=True)
    return {"url": f"/static/uploads/{out_name}", **meta}


@api.post("/process/image-effect")
async def process_image_effect(
    file: UploadFile = File(...),
    effect: str = Form(...),
):
    """Filtros locales (Pillow). Ver /api/process/image-capabilities."""
    suffix = (Path(file.filename or "").suffix or ".png").lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(400, "Solo PNG, JPEG o WebP")
    raw = await file.read()
    if len(raw) > 50 * 1024 * 1024:
        raise HTTPException(400, "Archivo demasiado grande (máx. 50 MB)")
    in_name = f"lab_in_{uuid.uuid4().hex}{suffix}"
    out_name = f"lab_fx_{uuid.uuid4().hex}.png"
    inp = UPLOAD_DIR / in_name
    outp = UPLOAD_DIR / out_name
    inp.write_bytes(raw)
    try:

        def _run():
            return local_image_lab.run_effect(inp, outp, effect)

        meta = await asyncio.to_thread(_run)
    except ValueError as e:
        inp.unlink(missing_ok=True)
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        inp.unlink(missing_ok=True)
        outp.unlink(missing_ok=True)
        logger.exception("image-effect")
        raise HTTPException(500, str(e)) from e
    inp.unlink(missing_ok=True)
    return {"url": f"/static/uploads/{out_name}", **meta}


# ---------------------------------------------------------------------------
# Routes — personajes (ficha maestra + dataset + Kohya + biblioteca LoRA)
# ---------------------------------------------------------------------------


async def _get_character_or_404(character_id: str) -> dict:
    doc = await db.characters.find_one({"id": character_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Personaje no encontrado")
    return doc


@api.post("/characters", response_model=CharacterOut)
async def create_character(body: CreateCharacterBody):
    name = (body.name or "").strip()
    if not name:
        raise HTTPException(400, "El nombre es obligatorio")
    slug = _unique_character_slug_from_name(name)
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    character_pipeline.ensure_character_tree(root)
    tw = (body.trigger_word or "").strip() or slug.replace("_", " ")
    notes_legacy = (body.notes or "").strip()
    phys = (body.notes_physical or "").strip() or notes_legacy
    style = (body.notes_style or "").strip()
    urls = [u.strip() for u in body.image_urls if u and str(u).strip()]
    _copy_static_urls_to_raw(urls, root / "raw")
    doc = {
        "id": str(uuid.uuid4()),
        "name": name,
        "character_slug": slug,
        "character_type": body.character_type,
        "trigger_word": tw,
        "notes_physical": phys,
        "notes_style": style,
        "notes": notes_legacy,
        "image_urls": urls,
        "status": "solo_referencias",
        "error_message": "",
        "dataset_relative": character_pipeline.character_rel_dir(slug),
        "training_versions": [],
        "lora_library_filename": None,
        "training_pid": None,
        "training_log_path": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    await db.characters.insert_one(doc.copy())
    return _build_character_out(doc)


@api.get("/characters", response_model=list[CharacterOut])
async def list_characters(limit: int = 200):
    cur = db.characters.find({}, {"_id": 0}).sort("created_at", -1)
    items = await cur.to_list(length=limit)
    return [_build_character_out(c) for c in items]


@api.get("/characters/{character_id}", response_model=CharacterOut)
async def get_character(character_id: str):
    doc = await _get_character_or_404(character_id)
    return _build_character_out(doc)


@api.patch("/characters/{character_id}", response_model=CharacterOut)
async def patch_character(character_id: str, body: UpdateCharacterBody):
    doc = await _get_character_or_404(character_id)
    patch = body.model_dump(exclude_unset=True)
    if not patch:
        return _build_character_out(doc)
    await _char_update(character_id, patch)
    doc = await _get_character_or_404(character_id)
    return _build_character_out(doc)


@api.delete("/characters/{character_id}")
async def delete_character(character_id: str):
    doc = await db.characters.find_one({"id": character_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Personaje no encontrado")
    slug = (doc.get("character_slug") or "").strip()
    res = await db.characters.delete_one({"id": character_id})
    deleted = getattr(res, "deleted_count", 0) or 0
    if not deleted:
        raise HTTPException(404, "Personaje no encontrado")
    if slug:
        root = character_pipeline.character_root(DATASETS_DIR, slug)
        if root.is_dir():
            try:
                shutil.rmtree(root, ignore_errors=True)
            except Exception:
                pass
    return {"deleted": True}


@api.post("/characters/{character_id}/import-folder")
async def character_import_folder(character_id: str, body: ImportFolderBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    if not slug:
        raise HTTPException(400, "Personaje sin slug")
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    raw = root / "raw"
    src = Path(body.source_path.strip()).expanduser()
    rep = character_pipeline.import_folder_to_raw(src, raw)
    if not rep.get("ok"):
        await _char_update(character_id, {"status": "error", "error_message": rep.get("error", "import")})
        raise HTTPException(400, rep.get("error", "Import fallido"))
    await _char_update(
        character_id,
        {"status": "solo_referencias", "error_message": "", "last_import_report": rep},
    )
    return rep


@api.post("/characters/{character_id}/upload-images")
async def character_upload_images(character_id: str, files: list[UploadFile] = File(...)):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    raw = root / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    saved_urls: list[str] = []
    for up in files[:80]:
        suf = Path(up.filename or "").suffix.lower() or ".jpg"
        if suf not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}:
            continue
        fname = f"{uuid.uuid4().hex}{suf}"
        dest = UPLOAD_DIR / fname
        with dest.open("wb") as out:
            shutil.copyfileobj(up.file, out)
        public_url = f"/static/uploads/{fname}"
        shutil.copy2(dest, raw / f"up_{fname}")
        saved_urls.append(public_url)
    cur_urls = list(doc.get("image_urls") or [])
    cur_urls.extend(saved_urls)
    await _char_update(character_id, {"image_urls": cur_urls, "status": "solo_referencias", "error_message": ""})
    return {"urls": saved_urls, "count": len(saved_urls)}


@api.post("/characters/{character_id}/sync-selection", response_model=CharacterOut)
async def character_sync_selection(character_id: str, body: SyncSelectionBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    raw, selected = root / "raw", root / "selected"
    if body.use_all_raw:
        character_pipeline.sync_selected_from_raw(raw, selected, None)
    else:
        character_pipeline.sync_selected_from_raw(raw, selected, body.filenames)
    await _char_update(character_id, {"status": "solo_referencias", "error_message": ""})
    return _build_character_out(await _get_character_or_404(character_id))


@api.post("/characters/{character_id}/prepare-dataset", response_model=CharacterOut)
async def character_prepare_dataset(character_id: str, body: PrepareCharacterDatasetBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    tw = (doc.get("trigger_word") or slug).strip()
    ctype = doc.get("character_type") or "person"
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    prep = character_pipeline.prepare_kohya_train_tree(
        root,
        trigger_word=tw,
        character_slug=slug,
        character_type=str(ctype),
        repeat=body.repeat,
        overwrite_captions=body.overwrite_captions,
    )
    if not prep.get("ok"):
        await _char_update(character_id, {"status": "error", "error_message": prep.get("error", "prepare")})
        raise HTTPException(400, prep.get("error", "No se pudo preparar el dataset"))
    await _char_update(character_id, {"status": "dataset_preparado", "error_message": "", "last_prepare": prep})
    return _build_character_out(await _get_character_or_404(character_id))


@api.post("/characters/{character_id}/train-lora")
async def character_train_lora(character_id: str, body: TrainCharacterLoraBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    train_root = root / "train"
    if not train_root.is_dir() or not any(train_root.iterdir()):
        raise HTTPException(400, "Primero prepara el dataset (train/ vacío).")
    out_dir = root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = (body.output_name or "").strip().replace(" ", "_") or f"lora_{slug}"
    run_train = functools.partial(
        trainer_engine.launch_kohya_training,
        train_data_dir=train_root,
        output_dir=out_dir,
        output_name=name,
        max_train_steps=body.max_train_steps,
        pretrained_model_name_or_path=body.pretrained_model_name_or_path.strip(),
        network_dim=body.network_dim,
        run_tagging_first=body.run_caption_first,
        caption_overwrite=body.caption_overwrite,
    )
    result = await asyncio.to_thread(run_train)
    if not result.get("ok"):
        await _char_update(
            character_id,
            {"status": "error", "error_message": result.get("error", "Kohya"), "training_pid": None},
        )
        raise HTTPException(400, result.get("error", "No se pudo lanzar Kohya"))
    pid = int(result.get("pid") or 0)
    log_path = result.get("log_path") or ""
    versions = list(doc.get("training_versions") or [])
    versions.append(
        {
            "started_at": now_iso(),
            "pid": pid,
            "log_path": log_path,
            "output_dir": str(out_dir),
            "output_name": name,
        }
    )
    await _char_update(
        character_id,
        {
            "status": "entrenando",
            "error_message": "",
            "training_pid": pid,
            "training_log_path": log_path,
            "training_versions": versions,
            "last_output_name": name,
        },
    )
    return result


@api.get("/characters/{character_id}/training-status")
async def character_training_status(character_id: str):
    doc = await _get_character_or_404(character_id)
    pid = int(doc.get("training_pid") or 0)
    log_path = Path(doc.get("training_log_path") or "")
    alive = character_pipeline.pid_alive(pid) if pid else False
    tail = character_pipeline.tail_file(log_path) if log_path.is_file() else ""
    slug = (doc.get("character_slug") or "").strip()
    out_dir = character_pipeline.character_root(DATASETS_DIR, slug) / "output"
    newest = character_pipeline.newest_safetensors(out_dir)
    return {
        "pid": pid or None,
        "process_running": alive,
        "log_tail": tail[-8000:] if tail else "",
        "log_path": str(log_path) if log_path else "",
        "newest_output_safetensors": newest.name if newest else None,
        "output_dir": str(out_dir),
    }


@api.post("/characters/{character_id}/register-lora", response_model=CharacterOut)
async def character_register_lora(character_id: str, body: RegisterCharacterLoraBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    out_dir = root / "output"
    name_filter = (body.safetensors_name or "").strip()
    src = out_dir / name_filter if name_filter.endswith(".safetensors") else None
    if src and not src.is_file():
        src = None
    if not src:
        src = character_pipeline.newest_safetensors(out_dir)
    if not src or not src.is_file():
        raise HTTPException(400, "No hay ningún .safetensors en la carpeta output del personaje.")
    tw = (doc.get("trigger_word") or slug).strip()
    tw_list = [tw] if tw else []
    sidecar = {
        "type": "character_identity",
        "display_name": doc.get("name") or slug,
        "character_slug": slug,
        "character_type": doc.get("character_type") or "person",
        "trigger_word": tw,
        "trigger_words": tw_list,
        "dataset_path": str((root).resolve()),
        "training_output_path": str(out_dir.resolve()),
        "lora_path": "",
        "created_at": now_iso(),
        "source": "kohya_trainer",
        "content_tier": "sfw",
        "library_folder": "characters",
        "notes": (doc.get("notes_physical") or "") + (" | " + doc.get("notes_style") if doc.get("notes_style") else ""),
    }
    dest_name = f"{slug}_{src.stem}.safetensors" if src.stem.lower() != slug.lower() else src.name
    reg = character_pipeline.register_lora_to_library(
        safetensors_src=src,
        library_dir=LORA_LIBRARY_DIR,
        sidecar=sidecar,
        dest_filename=dest_name,
    )
    lora_fn = Path(reg["library_path"]).name
    versions = list(doc.get("training_versions") or [])
    versions.append({"registered_at": now_iso(), "lora_library_filename": lora_fn, "sidecar": reg.get("sidecar_path")})
    await _char_update(
        character_id,
        {
            "status": "lora_listo",
            "lora_library_filename": lora_fn,
            "error_message": "",
            "training_versions": versions,
        },
    )
    lora_inspector.clear_lora_basename_index()
    return _build_character_out(await _get_character_or_404(character_id))


# ---------------------------------------------------------------------------
# Routes — Cámara IA / multiángulo
# ---------------------------------------------------------------------------


async def _run_camera_background(job_id: str) -> None:
    j = camera_angle_engine.load_job(job_id)
    if j:
        await camera_angle_engine.run_job(j)


@api.get("/camera-angle/status")
async def camera_angle_status():
    return camera_angle_engine.get_status()


@api.get("/camera-angle/presets")
async def camera_angle_presets():
    return {
        "presets": camera_angle_engine.list_presets(),
        "framing_options": list(camera_angle_engine.FRAMING_OPTIONS.keys()),
    }


@api.post("/camera-angle/generate")
async def camera_angle_generate(body: CameraAngleGenerateBody, background: BackgroundTasks):
    try:
        camera_angle_engine._preset_by_id(body.preset_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if body.framing not in camera_angle_engine.FRAMING_OPTIONS:
        raise HTTPException(400, "framing inválido")
    allowed_modes = {"mock", "fal", "replicate", "custom_endpoint", "comfyui"}
    if body.engine_mode and body.engine_mode.strip().lower() not in allowed_modes:
        raise HTTPException(400, "engine_mode no soportado")
    raw_url = (body.image_url or "").strip()
    inp = _abs_path_from_url(raw_url)
    if raw_url.startswith(("http://", "https://")):
        if not raw_url:
            raise HTTPException(400, "image_url inválido")
    elif not Path(inp).is_file():
        raise HTTPException(400, "No se encontró el fichero de imagen (sube vía /api/upload o usa una URL /static/...)")

    job = camera_angle_engine.create_job_record(
        image_url=body.image_url,
        input_abs_path=inp,
        preset_id=body.preset_id,
        framing=body.framing,
        engine_mode=body.engine_mode,
        character_id=body.character_id,
    )
    background.add_task(_run_camera_background, job["id"])
    return job


@api.get("/camera-angle/jobs/{job_id}")
async def camera_angle_get_job(job_id: str):
    j = camera_angle_engine.load_job(job_id)
    if not j:
        raise HTTPException(404, "Job no encontrado")
    return j


@api.get("/camera-angle/results")
async def camera_angle_results(limit: int = 40):
    return {"jobs": camera_angle_engine.list_results(limit)}


@api.post("/camera-angle/jobs/{job_id}/attach-character")
async def camera_angle_attach(job_id: str, body: CameraAngleAttachBody):
    job = camera_angle_engine.load_job(job_id)
    if not job:
        raise HTTPException(404, "Job no encontrado")
    if job.get("status") != "completed":
        raise HTTPException(400, "El job no está completado")
    urls = job.get("result_urls") or []
    if not urls:
        raise HTTPException(400, "Sin URLs de resultado")
    url = urls[0]
    doc = await _get_character_or_404(body.character_id)
    slug = (doc.get("character_slug") or "").strip()
    cur = list(doc.get("image_urls") or [])
    if url not in cur:
        cur.append(url)
    await _char_update(body.character_id, {"image_urls": cur, "status": "solo_referencias", "error_message": ""})
    if slug:
        root = character_pipeline.character_root(DATASETS_DIR, slug)
        raw = root / "raw"
        try:
            _copy_static_urls_to_raw([url], raw)
        except Exception:
            logger.warning("camera attach: no se pudo copiar a raw del personaje", exc_info=True)
    return {"ok": True, "image_urls": cur}


# ---------------------------------------------------------------------------
# Routes — Ollama (Copiloto / Gemma vía hf.co en Ollama)
# ---------------------------------------------------------------------------


@api.get("/ollama/status")
async def ollama_status():
    """Config por defecto y enlace a la tarjeta HF del modelo recomendado."""
    return {
        "default_base_url": ollama_bridge.DEFAULT_OLLAMA,
        "default_model": ollama_bridge.default_chat_model(),
        "hf_model_card": ollama_bridge.GEMMA_HF_CARD,
        "ollama_run_hint": f"ollama run {ollama_bridge.DEFAULT_OLLAMA_HF_MODEL}",
        "note": "Instala el modelo en tu PC con Ollama (descarga desde Hugging Face vía registro hf.co). Génesis solo hace de proxy a localhost.",
    }


@api.get("/ollama/tags")
async def ollama_tags_route(base_url: Optional[str] = None):
    try:
        b = ollama_bridge.normalize_base(base_url or "")
        ollama_bridge.assert_safe_ollama_base(b)
        data = await ollama_bridge.fetch_tags(b)
        return {"base_url": b, **data}
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except httpx.HTTPError as e:
        raise HTTPException(502, f"No se pudo contactar con Ollama: {e}") from e


@api.post("/ollama/chat")
async def ollama_chat_route(body: OllamaProxyChatBody):
    if not body.messages:
        raise HTTPException(400, "messages no puede estar vacío")
    try:
        b = ollama_bridge.normalize_base(body.base_url or "")
        ollama_bridge.assert_safe_ollama_base(b)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    model = (body.model or "").strip() or ollama_bridge.default_chat_model()
    msgs = [m.model_dump() for m in body.messages]
    try:
        raw = await ollama_bridge.chat_completion(
            base=b,
            model=model,
            messages=msgs,
            reference_image_urls=list(body.reference_image_urls or []),
            target_image_urls=list(body.target_image_urls or []),
            static_root=STATIC_DIR,
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except RuntimeError as e:
        raise HTTPException(502, str(e)) from e
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Error de red con Ollama: {e}") from e
    except Exception as e:
        logger.exception("ollama chat")
        raise HTTPException(502, str(e)) from e
    return {
        "message": ollama_bridge.extract_message_text(raw),
        "model": ollama_bridge.extract_model(raw) or model,
        "done": bool(raw.get("done")),
    }


# ---------------------------------------------------------------------------
# Routes — Motor textual (Narrative / Ollama + fallback)
# ---------------------------------------------------------------------------


@api.get("/narrative/ollama-health")
async def narrative_ollama_health(base_url: Optional[str] = None):
    """Sonda rápida /api/generate al primario y al fallback (timeouts vía NARRATIVE_OLLAMA_PROBE_TIMEOUT_SEC)."""
    try:
        b = narrative_ollama.narrative_base(base_url)
        ollama_bridge.assert_safe_ollama_base(b)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    primary = narrative_ollama.primary_narrative_model()
    fb = narrative_ollama.fallback_narrative_model()
    ok_p, err_p = await narrative_ollama.probe_generate(b, primary)
    ok_f, err_f = await narrative_ollama.probe_generate(b, fb)
    effective = primary if ok_p else (fb if ok_f else None)
    return {
        "base_url": b,
        "primary_model": primary,
        "primary_ok": ok_p,
        "primary_error": err_p or None,
        "fallback_model": fb,
        "fallback_ok": ok_f,
        "fallback_error": err_f or None,
        "effective_model": effective,
    }


@api.post("/narrative/chat")
async def narrative_chat_route(body: NarrativeChatBody):
    if not body.messages:
        raise HTTPException(400, "messages no puede estar vacío")
    try:
        b = narrative_ollama.narrative_base(body.base_url)
        ollama_bridge.assert_safe_ollama_base(b)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    msgs = [m.model_dump() for m in body.messages]
    try:
        raw, used = await narrative_ollama.chat_with_fallback(
            base=b,
            messages=msgs,
            reference_image_urls=list(body.reference_image_urls or []),
            target_image_urls=list(body.target_image_urls or []),
            static_root=STATIC_DIR,
            model_override=body.model_override,
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except RuntimeError as e:
        raise HTTPException(502, str(e)) from e
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Error de red con Ollama: {e}") from e
    except Exception as e:
        logger.exception("narrative chat")
        raise HTTPException(502, str(e)) from e
    return {
        "message": ollama_bridge.extract_message_text(raw),
        "model": ollama_bridge.extract_model(raw) or used,
        "ollama_model_used": used,
        "done": bool(raw.get("done")),
    }


async def _merge_character_subject_urls(character_id: Optional[str], subject: list[str]) -> list[str]:
    if not character_id:
        return list(subject or [])
    doc = await _get_character_or_404(character_id)
    from_char = [u for u in (doc.get("image_urls") or []) if isinstance(u, str) and u.strip()]
    return from_char + list(subject or [])


# ---------------------------------------------------------------------------
# Routes — Prompt Director (narrativa / prompts; sin generación de píxeles)
# ---------------------------------------------------------------------------


@api.get("/narrative-prompt/status")
async def narrative_prompt_status():
    return narrative_prompt_engine.get_status()


@api.get("/narrative-prompt/presets")
async def narrative_prompt_presets():
    return narrative_prompt_engine.list_presets()


@api.get("/narrative-prompt/llama-health")
async def narrative_prompt_llama_health():
    return await narrative_prompt_engine.probe_llama_server()


@api.post("/narrative-prompt/generate")
async def narrative_prompt_generate(body: NarrativePromptGenerateBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    return await narrative_prompt_engine.run_generate(
        model=body.model,
        messages=[m.model_dump() for m in body.messages],
        subject_image_urls=subj,
        style_reference_urls=list(body.style_reference_urls or []),
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
    )


@api.post("/narrative-prompt/scene")
async def narrative_prompt_scene(body: NarrativePromptSceneBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    extra = narrative_prompt_engine.scene_extra(body.tone, body.scene_count)
    return await narrative_prompt_engine.run_director(
        "scene",
        model=body.model,
        instruction=body.instruction,
        subject_image_urls=subj,
        style_reference_urls=list(body.style_reference_urls or []),
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )


@api.post("/narrative-prompt/series")
async def narrative_prompt_series(body: NarrativePromptSeriesBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    extra = narrative_prompt_engine.series_extra(body.series_title, body.episodes_hint)
    return await narrative_prompt_engine.run_director(
        "series",
        model=body.model,
        instruction=body.instruction,
        subject_image_urls=subj,
        style_reference_urls=list(body.style_reference_urls or []),
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )


@api.post("/narrative-prompt/image-prompt")
async def narrative_prompt_image_prompt(body: NarrativePromptImagePromptBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    instr = body.instruction.strip()
    if body.goal.strip():
        instr = (instr + "\n\nObjetivo creativo explícito:\n" + body.goal.strip()).strip()
    return await narrative_prompt_engine.run_director(
        "image_prompt",
        model=body.model,
        instruction=instr or body.goal or "serie fotográfica",
        subject_image_urls=subj,
        style_reference_urls=list(body.style_reference_urls or []),
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
    )


@api.post("/narrative-prompt/video-prompt")
async def narrative_prompt_video_prompt(body: NarrativePromptVideoPromptBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    extra = narrative_prompt_engine.video_extra(body.duration_seconds_hint)
    return await narrative_prompt_engine.run_director(
        "video_prompt",
        model=body.model,
        instruction=body.instruction or "pieza audiovisual",
        subject_image_urls=subj,
        style_reference_urls=list(body.style_reference_urls or []),
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )


# ---------------------------------------------------------------------------
# Routes — generation
# ---------------------------------------------------------------------------


async def _reload_engine_from_db() -> None:
    """Align in-memory engines.config with Mongo (same as /api/engine/status)."""
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)


def _abs_path_from_url(url: str) -> str:
    if url.startswith("/static/"):
        return str(STATIC_DIR / url.replace("/static/", "", 1))
    if url.startswith("/media/camera/"):
        rel = url.replace("/media/camera/", "", 1).lstrip("/")
        return str(camera_angle_engine.OUTPUT_DIR / rel)
    return url


@api.post("/generate/i2v", response_model=JobOut)
async def generate_i2v(req: GenerateI2VRequest, background: BackgroundTasks):
    print(
        "[I2V] request received",
        {"image_url": (req.image_url or "")[:120], "prompt_len": len(req.prompt or ""), "model": req.model},
        flush=True,
    )
    await _reload_engine_from_db()
    params = lora_params.merge_lora_params(req.model_dump())
    image_urls = [u for u in (req.image_urls or []) if u]
    if not image_urls:
        image_urls = [req.image_url]
    params["image_urls"] = image_urls
    params["image_path"] = _abs_path_from_url(req.image_url)
    params["image_paths"] = [_abs_path_from_url(u) for u in image_urls]
    job = await _create_job("i2v", req.prompt, params)
    print("[I2V] job created", job["id"], "engine_mode=", engines.config.mode, flush=True)
    background.add_task(_run_generation, job["id"], "i2v", params)
    return JobOut(**job)


@api.post("/generate/t2v", response_model=JobOut)
async def generate_t2v(req: GenerateT2VRequest, background: BackgroundTasks):
    await _reload_engine_from_db()
    params = lora_params.merge_lora_params(req.model_dump())
    params["prompt"] = "\n".join(req.prompts) if req.prompts else ""
    job = await _create_job("t2v", params["prompt"], params)
    background.add_task(_run_generation, job["id"], "t2v", params)
    return JobOut(**job)


@api.post("/generate/extend", response_model=JobOut)
async def generate_extend(req: GenerateExtendRequest, background: BackgroundTasks):
    await _reload_engine_from_db()
    params = lora_params.merge_lora_params(req.model_dump())
    params["video_path"] = _abs_path_from_url(req.video_url)
    job = await _create_job("extend", req.prompt, params)
    background.add_task(_run_generation, job["id"], "extend", params)
    return JobOut(**job)


@api.get("/illustration-styles")
async def list_illustration_styles():
    """Catálogo Illustration Styles (mapeo a presets Fooocus de ComfyUI-Easy-Use)."""
    from illustration_styles.service import list_styles_for_api

    return list_styles_for_api()


@api.post("/generate/flux-image", response_model=JobOut)
async def generate_flux_image(req: GenerateFluxImageRequest, background: BackgroundTasks):
    """FLUX texto→imagen: flux_mode hf_api (Hugging Face) o local (diffusers + torch)."""
    params = req.model_dump()
    sid = (params.get("illustration_style_id") or "").strip()
    if sid:
        from illustration_styles.prompt_merge import merge_for_style_id

        merged = merge_for_style_id((params.get("prompt") or "").strip(), sid)
        params["_illustration_preview"] = {
            "merged_prompt": merged["prompt"],
            "negative_prompt": merged.get("negative_prompt") or "",
            "fooocus_style_names": merged.get("fooocus_style_names") or [],
        }
    job = await _create_job("flux_image", req.prompt.strip(), params)
    background.add_task(_run_generation, job["id"], "flux_image", params)
    return JobOut(**job)


@api.post("/generate/sculptor", response_model=JobOut)
async def generate_sculptor(req: SculptorRequest, background: BackgroundTasks):
    """Escultor: inpaint con máscara pintada + slider LoRAs."""
    import base64

    await _reload_engine_from_db()
    print(
        "[SCULPTOR] request received",
        {
            "image_url": (req.image_url or "")[:120],
            "mask_len": len(req.mask_dataurl or ""),
            "loras": len(req.loras or []),
            "engine_mode": engines.config.mode,
        },
        flush=True,
    )
    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen de entrada no encontrada. Sube la foto de nuevo.")
    # Guardar máscara dataURL como PNG temporal
    mask_data = (req.mask_dataurl or "").strip()
    if mask_data:
        if "," in mask_data:
            mask_data = mask_data.split(",", 1)[1]
        raw = base64.b64decode(mask_data)
        mask_name = f"mask_{uuid.uuid4().hex}.png"
        mask_path = UPLOAD_DIR / mask_name
        mask_path.write_bytes(raw)
        params["mask_path"] = str(mask_path)
        params["mask_url"] = f"/static/uploads/{mask_name}"
    if params.get("loras"):
        params["loras"] = [l for l in params["loras"] if l.get("name")]
    params["prompt"] = lora_inspector.augment_prompt_with_lora_triggers(
        params.get("prompt") or "",
        params.get("loras") or [],
    )
    job = await _create_job("sculptor", params["prompt"], params)
    print("[SCULPTOR] job created", job["id"], "engine=", engines.config.mode, flush=True)
    background.add_task(_run_generation, job["id"], "sculptor", params)
    return JobOut(**job)


# ---------------------------------------------------------------------------
# Routes — jobs / gallery
# ---------------------------------------------------------------------------

@api.get("/jobs", response_model=list[JobOut])
async def list_jobs(limit: int = 50):
    cursor = db.jobs.find({}, {"_id": 0}).sort("created_at", -1).limit(limit)
    items = await cursor.to_list(length=limit)
    return [JobOut(**i) for i in items]


@api.get("/jobs/{job_id}", response_model=JobOut)
async def get_job(job_id: str):
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(404, "Job no encontrado")
    return JobOut(**job)


@api.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    res = await db.jobs.delete_one({"id": job_id})
    if not res.deleted_count:
        raise HTTPException(404, "Job no encontrado")
    return {"deleted": True}


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup_flux_anatomy_lora():
    try:
        flux_anatomy_lora_bootstrap.LORA_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
        r = flux_anatomy_lora_bootstrap.ensure_flux_anatomy_lora_downloaded(force=False)
        if r.get("ok"):
            lora_inspector.clear_lora_basename_index()
    except Exception as e:
        logger.warning("Startup LoRA anatomía FLUX: %s", e)


@app.on_event("shutdown")
async def _shutdown():
    if mongo_client is not None:
        mongo_client.close()
