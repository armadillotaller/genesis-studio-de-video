"""Génesis backend — Omni-Video-Factory inspired video generation API."""
from __future__ import annotations

import asyncio
import functools
import io
import logging
import os
import random
import re
import shutil
import time
import uuid
import zipfile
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
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware

# load_dotenv MUST run before any local module import that reads os.environ at module level
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env", override=True)

import narrative_prompt_engine as _npe_bootstrap

_npe_bootstrap.apply_persisted_engine_mode()

import camera_angle_engine
import character_pipeline
import character_dataset_audit
from model_catalog.builder import build_catalog as build_model_catalog, load_catalog as load_model_catalog, save_catalog as save_model_catalog, write_report as write_model_catalog_report
import engines
import local_image_lab
import lora_civitai_sync
import lora_inspector
import lora_params
import tagger_service
from continuity_director_context import build_director_continuity_extra, merge_continuity_style_url
from continuity_metadata import (
    apply_continuity_reference_to_photo_params,
    attach_continuity_from_dict,
    prime_continuity_video_reference_metadata,
)
import trainer_engine
import flux_anatomy_lora_bootstrap
import age_mirror_lora_bootstrap
import comfyui_maintenance as cum
import narrative_ollama
import narrative_prompt_engine
import assistant_context as ac
import visual_director as vd
import edit_history as edit_hist
import ollama_bridge
from providers import estimate_cost_placeholder, list_registry, test_connection_placeholder
import job_reconcile as jr
from schemas.evolution import (
    AgeMirrorSubjectPreviewRequest,
    CharacterEvolutionBatchRequest,
    CharacterEvolutionRequest,
    CharacterEvolutionVideoRequest,
)
from routes.jobs import register_jobs_routes
from routes.upload import register_upload_routes
from routes.ollama import register_ollama_routes
from routes.assistant import register_assistant_routes
from routes.age_mirror import AgeMirrorDeps, register_age_mirror_routes, resume_interrupted_age_mirror_batches
from routes.queue import register_queue_routes
from routes.visual_profiles import register_visual_profile_routes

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


class ProviderTestRequest(BaseModel):
    provider_id: str
    base_url: str = ""
    model: str = ""
    has_api_key: bool = False


class ContinuityMetadataFields(BaseModel):
    """Metadata opcional de perfil de continuidad (7B) — no altera generación si está vacío."""

    continuity_profile_id: str = ""
    continuity_profile_name: str = ""
    continuity_locks: dict[str, bool] = Field(default_factory=dict)
    continuity_seed: Optional[int] = Field(None, ge=0)
    continuity_reference_url: str = ""
    continuity_negative_notes: str = ""


class GenerateI2VRequest(ContinuityMetadataFields):
    image_url: str  # path/URL from /api/upload
    image_urls: list[str] = Field(default_factory=list)
    prompt: str = ""
    segment_prompts: list[str] = Field(default_factory=list)
    auto_prompt: bool = False
    resolution: int = 512
    seconds_per_scene: int = 3
    scene_count: int = Field(1, ge=1, le=10)
    aspect_ratio: str = "auto"
    model: str = "OmniVideo"
    scene_intent: Literal["move", "add"] = "move"
    video_engine: Literal["wan5b", "wan14b"] = "wan5b"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
    age_lora_name: Optional[str] = None
    age_lora_strength: float = 0.0
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


class GenerateT2VRequest(ContinuityMetadataFields):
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


class GenerateExtendRequest(ContinuityMetadataFields):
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


class GenerateMotionRequest(BaseModel):
    """Control de movimiento: la foto se mueve como el vídeo de referencia (Wan Fun Control 5B)."""

    image_url: str
    video_url: str
    prompt: str = ""
    control_type: Literal["pose", "canny"] = "pose"
    resolution: int = Field(512, ge=256, le=720)
    seconds_per_scene: int = Field(3, ge=1, le=5)
    aspect_ratio: str = "auto"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0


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


class GeneratePhotoRequest(ContinuityMetadataFields):
    """Módulo Crear Fotografía — texto + referencias múltiples → imagen."""

    prompt: str = ""
    narrative: str = ""  # relato largo / brief visual
    subject_refs: list[str] = Field(default_factory=list)   # URLs /static/uploads/...
    pose_refs: list[str] = Field(default_factory=list)
    location_refs: list[str] = Field(default_factory=list)
    style_refs: list[str] = Field(default_factory=list)
    style_preset: str = ""
    painting_style_prompt: str = ""  # prompt artístico desde ILLUSTRATION_PROMPTS o Fooocus
    painting_negative_prompt: str = "" # negative prompt de Fooocus
    fooocus_style_name: str = ""       # nombre del estilo Fooocus seleccionado (logging)
    color_mode: Literal["color", "bw"] = "color"
    aspect_ratio: str = "1:1"
    output_count: int = Field(1, ge=1, le=24)
    width: int = Field(1024, ge=256, le=1536)
    height: int = Field(1024, ge=256, le=1536)
    steps: int = Field(0, ge=0, le=150)   # 0 = auto según quality_mode
    cfg: float = Field(0.0, ge=0.0, le=30.0)  # 0 = auto según quality_mode
    quality_mode: Literal["fast", "quality", "ultra"] = "quality"
    checkpoint: str = ""        # nombre exacto del .safetensors o "" para auto
    lora_name: str = ""
    lora_strength: float = 1.0
    subject_strength: float = 0.8
    pose_strength: float = 0.7
    location_strength: float = 0.6
    style_strength: float = 0.7
    flux_mode: str = "hf_api"
    hf_model: str = ""
    composition_hint: str = ""  # libre | portrait | medium_shot | full_body | product | landscape
    visual_profile: str = "auto"  # auto | realista | rapido | retrato | referencias | personaje_lora | privado_local
    image_engine: str = ""  # "" | sdxl | z_image_turbo (menú Nude)
    zimage_unet: str = ""  # modelo Z-Image distinto del Turbo, p. ej. la versión NSFW en .gguf
    image_intent: str = "normal"
    character_id: str = ""
    allow_auto_privado_routing: bool = True  # adulto → privado_local sin tener que marcar nada
    subject_ref_index: int = Field(0, ge=0, le=23)
    pose_ref_index: int = Field(0, ge=0, le=23)
    style_ref_index: int = Field(0, ge=0, le=23)
    guided_intent: str = ""  # illustration_continue = láminas + frase, lienzo nuevo
    series_id: str = ""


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


class IdentityFaceAutoRequest(BaseModel):
    """Cambio de rostro automático: base + referencia facial, sin máscara manual. LOCAL ONLY."""
    image_url: str
    face_ref_url: str = ""
    subject_ref_url: str = ""  # alias legacy
    identity_strength: float = Field(0.85, ge=0.1, le=1.5)
    denoise_strength: float | None = Field(None, ge=0.2, le=0.85)
    prompt: str = ""
    negative_prompt: str = "low quality, blurry, distorted, watermark, ugly, deformed, extra eyes, wrong face"
    checkpoint: str = ""
    target_face_box: dict[str, float] | None = None
    selection_method: str = Field("auto", pattern="^(auto|manual_box|manual_assisted|none)$")
    input_faces_index: str = "0"


class IdentityFaceSwapRequest(BaseModel):
    """Cambio de rostro real vía ReActor: base + referencia facial. LOCAL ONLY."""
    image_url: str
    face_ref_url: str = ""
    subject_ref_url: str = ""
    face_restore_enhance: bool = False
    refine_face: bool = False
    input_faces_index: str = "0"
    source_faces_index: str = "0"
    target_face_box: dict[str, float] | None = None
    selection_method: str = Field("auto", pattern="^(auto|manual_box|manual_assisted|none)$")


class IdentityFaceDetectRequest(BaseModel):
    """Detección de rostro destino en imagen base (preview UI)."""
    image_url: str
    target_face_box: dict[str, float] | None = None
    selection_method: str = Field("auto", pattern="^(auto|manual_box|manual_assisted|none)$")


class IdentityBodyZoneReplaceRequest(BaseModel):
    """Reemplazar zona corporal: base + fuente + parte + selección auto/manual. LOCAL ONLY."""
    image_url: str
    source_image_url: str = ""
    body_part: str = Field("torso", pattern="^(face|chest|torso|full_body)$")
    selection_method: str = Field("auto", pattern="^(auto|manual_assisted)$")
    manual_rect: dict[str, float] | None = None
    composition_strength: float = Field(0.65, ge=0.1, le=1.2)
    denoise_strength: float | None = Field(None, ge=0.4, le=0.85)
    prompt: str = ""
    negative_prompt: str = "low quality, blurry, distorted, seams, patch, wrong anatomy"
    preserve_pose: bool = True
    preserve_lighting: bool = True
    checkpoint: str = ""


class IdentityBodyZoneMaskPreviewRequest(BaseModel):
    image_url: str
    body_part: str = Field("torso", pattern="^(face|chest|torso|full_body)$")
    selection_method: str = Field("auto", pattern="^(auto|manual_assisted)$")
    manual_rect: dict[str, float] | None = None


class IdentityBodyEditRequest(BaseModel):
    """Edición corporal experimental (legacy): máscara manual + referencia corporal. LOCAL ONLY."""
    image_url: str
    mask_dataurl: str = ""
    body_ref_url: str = ""
    mask_mode: str = Field("torso", pattern="^(torso|full_body)$")
    composition_strength: float = Field(0.65, ge=0.1, le=1.2)
    denoise_strength: float | None = Field(None, ge=0.4, le=0.85)
    prompt: str = ""
    negative_prompt: str = "low quality, blurry, distorted, wrong face on body, deformed anatomy"
    preserve_pose: bool = True
    preserve_lighting: bool = True
    checkpoint: str = ""


class KleinEditRequest(BaseModel):
    """Tu foto + texto → foto editada (Klein local, o Hugging Face si remote_hf)."""
    image_url: str
    identity_urls: list[str] = Field(default_factory=list)
    guide_url: str = ""
    partner_urls: list[str] = Field(default_factory=list)
    anatomy_url: str = ""
    prompt: str = Field("", max_length=4000)
    act: str = Field("libre", max_length=40)
    pairing: str = Field("", max_length=20)
    partner: str = Field("auto", max_length=20)
    pene_size: str = Field("grande", pattern="^(normal|grande)$")
    nipple_size: str = Field("enormes", pattern="^(grandes|enormes|gigantes)$")
    nipple_points: list[list[float]] = Field(default_factory=list)
    role: str = Field("receive", pattern="^(give|receive)$")
    quality: str = Field("calidad", pattern="^(rapida|calidad)$")
    remote_hf: bool = False


class KleinEditSeriesRequest(KleinEditRequest):
    """Sesión de 2–30 fotos con la misma cara, a partir de 1–2 originales."""
    title: str = "Sesión"
    output_count: int = Field(8, ge=2, le=30)
    prompt_mode: Literal["shared", "per_frame"] = "shared"
    frames: list[str] = Field(default_factory=list)


class IdentityEditRequest(BaseModel):
    """Edición manual avanzada: imagen base + máscara + referencia facial. LOCAL ONLY."""
    image_url: str
    mask_dataurl: str = ""
    subject_ref_url: str = ""
    body_ref_url: str = ""
    edit_mode: str = Field("manual", pattern="^(manual|manual_advanced|face_auto)$")
    mask_mode: str = Field("face", pattern="^(face|face_hair)$")
    identity_strength: float = Field(0.85, ge=0.1, le=1.5)
    composition_strength: float = Field(0.25, ge=0.0, le=1.0)
    denoise_strength: float | None = Field(None, ge=0.0, le=1.0)
    prompt: str = ""
    negative_prompt: str = "low quality, blurry, distorted, watermark, different person, wrong face"
    preserve_pose: bool = True
    preserve_lighting: bool = True
    preserve_framing: bool = True
    lora_name: str = ""
    checkpoint: str = ""


class KohyaLaunchBody(BaseModel):
    train_data_subpath: str = "entrenamiento"
    output_name: str = "genesis_lora"
    max_train_steps: int = Field(2000, ge=100, le=100_000)
    pretrained_model_name_or_path: str = ""
    model_family: str = Field("sd15", pattern="^(sd15|sdxl)$")
    network_dim: int = Field(16, ge=4, le=256)
    network_alpha: int | None = Field(None, ge=1, le=256)
    train_batch_size: int = Field(1, ge=1, le=8)
    mixed_precision: str = Field("fp16", pattern="^(fp16|bf16)$")
    run_caption_first: bool = True
    caption_overwrite: bool = False
    learning_rate: float = Field(1e-4, ge=1e-5, le=1e-3)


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
    image_url: str = ""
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
    lora_library_filename: Optional[str] = None


class ImportFolderBody(BaseModel):
    source_path: str = Field(..., min_length=3)


class SyncSelectionBody(BaseModel):
    use_all_raw: bool = True
    filenames: list[str] = Field(default_factory=list)


class PrepareCharacterDatasetBody(BaseModel):
    repeat: int = Field(50, ge=1, le=999)
    overwrite_captions: bool = False


class CharacterDatasetAuditBody(BaseModel):
    source_path: str = Field(..., min_length=3)
    max_images: int = Field(500, ge=10, le=50_000)
    max_train_core: int = Field(120, ge=10, le=500)
    run_prepare: bool = False
    long_edge: int = Field(1536, ge=512, le=2048)
    confirm_large: bool = False
    balanced_folders: bool = False
    per_folder_max: int = Field(10, ge=1, le=100)


class CharacterDatasetPrepareFromAuditBody(BaseModel):
    long_edge: int = Field(1536, ge=512, le=2048)
    partitions: list[str] = Field(default_factory=lambda: ["train_core", "train_optional", "validation"])


class DatasetFolderCropsBody(BaseModel):
    """Recortes locales dentro de carpetas madre existentes — no mueve originales."""

    source_path: str = Field(..., min_length=3)
    folders: list[str] = Field(default_factory=list, description="Vacío = todas las carpetas madre")
    max_per_folder: int = Field(0, ge=0, le=10_000, description="0 = todas las imágenes en raíz de carpeta")
    priority_only: bool = False
    dry_run: bool = False
    skip_existing: bool = True


class TrainCharacterLoraBody(BaseModel):
    output_name: str = ""
    max_train_steps: int = Field(2000, ge=100, le=100_000)
    pretrained_model_name_or_path: str = ""
    model_family: str = Field("sd15", pattern="^(sd15|sdxl)$")
    network_dim: int = Field(16, ge=4, le=256)
    network_alpha: int | None = Field(None, ge=1, le=256)
    train_batch_size: int = Field(1, ge=1, le=8)
    mixed_precision: str = Field("fp16", pattern="^(fp16|bf16)$")
    run_caption_first: bool = True
    caption_overwrite: bool = False
    copy_prepared_partition: str = Field(
        "",
        description="Si se indica (p. ej. train_core), copia prepared/ → train/ antes de lanzar.",
    )
    kohya_repeat: int = Field(50, ge=1, le=999)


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


class ContinuityDirectorInput(BaseModel):
    """Perfil de continuidad opcional para contexto server-side del Director (7D)."""

    profile_id: str = ""
    profile_name: str = ""
    character_name: str = ""
    style_prompt: str = ""
    palette_notes: str = ""
    locks: dict[str, bool] = Field(default_factory=dict)
    seed: Optional[int] = Field(None, ge=0)
    reference_url: str = ""
    negative_notes: str = ""
    reference_mode: Optional[str] = None
    reference_applied: Optional[bool] = None


class NarrativePromptVisualBody(BaseModel):
    """Entradas comunes del Prompt Director (fotografía / serie / briefings)."""

    instruction: str = ""
    subject_image_urls: list[str] = Field(default_factory=list)
    style_reference_urls: list[str] = Field(default_factory=list)
    location_context_urls: list[str] = Field(default_factory=list)
    model: str = Field("", description="Vacío → NARRATIVE_PROMPT_MODEL_ID")
    character_id: Optional[str] = Field(None, description="Opcional: añade image_urls de la ficha personaje como sujeto")
    continuity: Optional[ContinuityDirectorInput] = None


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
    import comfyui_worker as cw

    if cw.is_cancelled(job_id) and fields.get("status") != "cancelled":
        return
    fields["updated_at"] = now_iso()
    await db.jobs.update_one({"id": job_id}, {"$set": fields})


async def _fail_job(job_id: str, message: str, **fields) -> None:
    msg = (message or "").strip() or "Generación fallida (el motor no devolvió detalle)."
    await _update_job(
        job_id,
        status="failed",
        stage="error",
        message=msg,
        error=msg,
        progress=int(fields.pop("progress", 100)),
        **fields,
    )


async def _reconcile_stale_job(doc: dict) -> dict:
    async def _find(jid: str) -> dict | None:
        return await db.jobs.find_one({"id": jid}, {"_id": 0})

    return await jr.reconcile_stale_job(doc, fail_job=_fail_job, find_job=_find)


async def _publish_video_url_for_job(job_id: str, raw: str) -> str:
    """Publica salida de generación (vídeo o imagen) en /static para el navegador."""
    return await _publish_generation_asset(job_id, raw)


async def _publish_generation_asset(job_id: str, raw: str) -> str:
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

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as cli:
            r = await cli.get(raw)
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


async def _dispatch_generation(
    job_id: str,
    job_type: str,
    params: dict,
    background: BackgroundTasks | None = None,
) -> None:
    """Encola en worker ComfyUI o usa BackgroundTasks si el worker está desactivado."""
    import comfyui_worker as cw

    if cw.worker_enabled():
        if not cw.is_started():
            cw.start(_run_generation)
        await cw.enqueue(job_id, job_type, params)
    elif background is not None:
        background.add_task(_run_generation, job_id, job_type, params)
    else:
        asyncio.create_task(_run_generation(job_id, job_type, params))


def _halt_series(s_meta: dict, from_index: int) -> None:
    """Para la sesión: lo ya hecho se queda, el resto no se lanza."""
    from series_batch_engine import save_series

    frames = s_meta.setdefault("frame_results", {})
    total = int(s_meta.get("output_count") or 0)
    for i in range(max(0, from_index), total):
        row = dict(frames.get(str(i)) or {})
        if row.get("status") in {"done", "completed"}:
            continue
        row["status"] = "cancelled"
        row["image_url"] = None
        row["error"] = ""
        frames[str(i)] = row
    s_meta["status"] = "cancelled"
    save_series(s_meta)


async def _wait_job_terminal(job_id: str, timeout_s: float = 2400.0) -> dict | None:
    """Una foto de la sesión: espera a que termine antes de lanzar la siguiente."""
    terminal = {"done", "completed", "error", "failed", "cancelled"}
    deadline = time.monotonic() + timeout_s
    last = None
    while time.monotonic() < deadline:
        last = await db.jobs.find_one({"id": job_id})
        if last and last.get("status") in terminal:
            return last
        await asyncio.sleep(1.5)
    return last


async def _run_generation(job_id: str, job_type: str, params: dict) -> None:
    params["_job_id"] = job_id
    comfy_base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")

    async def progress_cb(stage: str, message: str, progress: int):
        await _update_job(job_id, status="running", stage=stage, message=message, progress=progress)

    await _reload_engine_from_db()
    if job_type == "i2v":
        print("[I2V] run_generation start", job_id, "engine=", engines.config.mode, flush=True)
    if job_type == "sculptor":
        print("[SCULPTOR] run_generation start", job_id, "engine=", engines.config.mode, flush=True)
    if job_type in {"identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
        print(f"[{job_type.upper()}] run_generation start", job_id, "engine=", engines.config.mode, flush=True)
    try:
        await _update_job(job_id, status="running", stage="starting", message="Iniciando", progress=2)
        if job_type == "flux_image":
            style_id = (params.get("illustration_style_id") or "").strip()
            engine = (params.get("illustration_engine") or "flux").strip().lower()

            # Rama ComfyUI local — ruta directa a engines.generate para usar workflows.
            # _force_comfyui=True cuando hay refs visuales: el routing lo decidió generate_photo,
            # no el usuario (independiente del ENGINE_MODE global).
            # Privado local / refs / adulto: NUNCA cloud ni fallback HF
            _photo_meta = params.get("_photo_meta") or {}
            if (engines.config.mode or "").strip() == "local_comfyui":
                params["_force_comfyui"] = True
                params["_local_only"] = True
            _must_stay_local = (
                params.get("_local_only")
                or (params.get("visual_profile") or "").strip().lower() == "privado_local"
                or _photo_meta.get("auto_promoted_privado_local")
                or _photo_meta.get("local_refs_mode")
                or _has_visual_refs_in_params(params)
            )
            if _must_stay_local or params.get("_force_comfyui"):
                if not await _comfyui_is_reachable():
                    raise RuntimeError(
                        "ComfyUI local no responde. Abre Génesis desde Abrir-Génesis.bat "
                        "y espera «ComfyUI OK» en el launcher (ventana ComfyUI · Génesis)."
                    )
                params["_force_comfyui"] = True
                try:
                    from ollama_bridge import release_loaded_models
                    await release_loaded_models()
                except Exception:
                    logger.warning("No pude soltar la IA de texto antes de ComfyUI", exc_info=True)
                result = await engines.generate(job_type, params, progress_cb)
                await _finalize_flux_comfy_job(job_id, params, result)
                return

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

                try:
                    result = await flux_image_service.run_flux_job(params, progress_cb, UPLOAD_DIR)
                except Exception as hf_err:
                    if params.get("_local_only"):
                        raise
                    if not _cloud_error_allows_local_fallback(hf_err, params):
                        raise
                    if not await _comfyui_is_reachable():
                        raise RuntimeError(
                            "El servicio cloud de imagen falló y ComfyUI local no está disponible. "
                            "Arranca ComfyUI desde el launcher de Génesis e inténtalo de nuevo. "
                            f"Detalle cloud: {hf_err}"
                        ) from hf_err
                    logger.warning("HF cloud falló — basculando a ComfyUI local job=%s: %s", job_id, hf_err)
                    await progress_cb(
                        stage="fallback",
                        message="Cloud no disponible — generando en ComfyUI local…",
                        progress=8,
                    )
                    fb_params = _comfy_fallback_params(params, hf_err)
                    comfy_result = await engines.generate(job_type, fb_params, progress_cb)
                    await _finalize_flux_comfy_job(
                        job_id,
                        fb_params,
                        comfy_result,
                        fallback_note="Generado en ComfyUI local (cloud no disponible)",
                    )
                    return
            done: dict = {
                "status": "completed",
                "stage": "complete",
                "message": result.get("message") or "Listo",
                "progress": 100,
                "image_url": result.get("image_url", ""),
                "video_url": "",
                "thumbnail_url": result.get("image_url", ""),
                "engine": (result.get("meta") or {}).get("engine", "flux"),
            }
            if result.get("meta"):
                done["params"] = {**params, "flux_meta": result["meta"]}
            await _update_job(job_id, **done)
            if (done.get("image_url") or "").strip():
                from menu_director import anotar_resultado
                anotar_resultado(job_id, done["image_url"])
            return
        result = await engines.generate(job_type, params, progress_cb)
        meta = result.get("meta") or {}
        raw_video = (result.get("video_url") or "").strip()
        raw_image = (result.get("image_url") or "").strip()
        pub_video = ""
        if raw_video and job_type in {"i2v", "t2v", "extend", "motion", "sculptor"}:
            try:
                if engines.config.mode == "mock" and raw_video.startswith(("http://", "https://")):
                    pub_video = raw_video
                else:
                    pub_video = await _publish_video_url_for_job(job_id, raw_video)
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
        pub_image = ""
        if raw_image or job_type in {"upscale", "sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
            img_src = raw_image or (raw_video if job_type == "upscale" else "")
            if img_src:
                try:
                    pub_image = await _publish_generation_asset(job_id, img_src)
                except Exception as e:
                    logger.warning("publish image asset job=%s: %s", job_id, e)
                    pub_image = img_src if img_src.startswith("/static/") else ""
        done: dict = {
            "status": "completed",
            "stage": "complete",
            "message": result.get("message") or "Listo",
            "progress": 100,
            "video_url": pub_video or raw_video,
            "engine": meta.get("engine", engines.config.mode),
        }
        if pub_image or raw_image:
            done["image_url"] = pub_image or raw_image
            done["thumbnail_url"] = done["image_url"]
        elif result.get("thumbnail_url"):
            done["thumbnail_url"] = result["thumbnail_url"]
        if meta:
            merged_params = {**params, "engine_meta": meta}
            if meta.get("extend_method"):
                merged_params["extend_method"] = meta["extend_method"]
            done["params"] = merged_params
        if job_type in {"sculptor", "identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "character_evolution", "klein_edit"} and not (done.get("image_url") or done.get("video_url") or "").strip():
            label = (
                "Tu foto + texto (Klein)" if job_type == "klein_edit"
                else "Cambio de rostro ReActor" if job_type == "identity_face_reactor"
                else "Cambio de rostro automático" if job_type == "identity_face_auto"
                else "Edición corporal" if job_type == "identity_body_edit"
                else "Evolución de personaje" if job_type == "character_evolution"
                else "Edición de identidad" if job_type == "identity_edit"
                else "Escultor"
            )
            await _update_job(
                job_id,
                status="failed",
                stage="error",
                message=f"{label}: el motor no devolvió imagen (revisa ComfyUI, máscara y workflow).",
                error=f"empty_{job_type}_output",
                progress=100,
            )
            return
        if job_type in {"i2v", "t2v", "extend", "motion"} and not (done.get("video_url") or "").strip():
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
        if job_type in {"identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
            tag = (
                "IDENTITY_FACE_REACTOR" if job_type == "identity_face_reactor"
                else "IDENTITY_FACE_AUTO" if job_type == "identity_face_auto"
                else "IDENTITY_BODY_ZONE" if job_type == "identity_body_zone_replace"
                else "IDENTITY_BODY_EDIT" if job_type == "identity_body_edit"
                else "CHARACTER_EVOLUTION" if job_type == "character_evolution"
                else "IDENTITY_EDIT"
            )
            print(
                f"[{tag}] result summary",
                job_id,
                "status=completed",
                "image_url=",
                (done.get("image_url") or "")[:120],
                flush=True,
            )
            base_path = Path(params.get("image_path") or "")
            out_url = (done.get("image_url") or "").strip()
            out_path = _abs_path_from_url(out_url) if out_url.startswith("/static/") else ""
            if base_path.is_file() and out_path and Path(out_path).is_file():
                import identity_face_auto as ifa

                out_path_obj = Path(out_path)
                visible_score = ifa.compute_visible_change_score(base_path, out_path_obj)
                too_similar, sim_reason = _identity_edit_images_too_similar(base_path, out_path_obj)
                output_black = ifa.is_output_mostly_black(out_path_obj)
                import identity_face_reactor as ifr

                reactor_nsfw_block = (
                    job_type == "identity_face_reactor"
                    and ifr.is_reactor_nsfw_block_output(out_path_obj)
                )
                fail = output_black or too_similar or visible_score < ifa.MIN_VISIBLE_CHANGE_SCORE
                if fail:
                    if output_black:
                        err_code = "generation_black_output"
                        if reactor_nsfw_block:
                            err_code = "reactor_nsfw_blocked"
                            hint = (
                                "ReActor bloqueó la imagen con su filtro NSFW interno "
                                "(salida 512×512 negra). Ejecuta scripts/Patch-ReActor-DisableNSFW.ps1 "
                                "y reinicia ComfyUI (Abrir-Génesis.bat)."
                            )
                        elif job_type == "identity_face_reactor":
                            hint = (
                                "ReActor devolvió una imagen negra. "
                                "Comprueba que la base tenga una cara frontal clara, que la referencia tenga rostro "
                                "y que ReActor detecte ambas caras (prueba detección automática o selección manual)."
                            )
                        elif job_type == "character_evolution":
                            hint = (
                                "ComfyUI devolvió una imagen negra en espejo de edad. "
                                "Revisa VRAM/GPU, la consola de ComfyUI y que la foto base sea válida (JPG/PNG, rostro visible)."
                            )
                        else:
                            hint = (
                                "El motor devolvió una imagen negra. "
                                "Revisa ComfyUI, la imagen base y que el workflow haya terminado sin error."
                            )
                        fail_message = f"Salida inválida: imagen negra. {hint}"
                    elif job_type == "identity_face_reactor":
                        err_code = "face_swap_no_visible_change"
                        hint = "Sube una referencia de rostro más distinta o revisa los índices de cara."
                        fail_message = (
                            f"El cambio de rostro no produjo diferencia visible suficiente "
                            f"(score={visible_score}, {sim_reason or 'low_change'}). {hint}"
                        )
                    elif job_type == "identity_face_auto":
                        err_code = "identity_face_auto_no_visible_change"
                        hint = "Sube referencia más distinta o sube intensidad/denoise."
                        fail_message = (
                            f"El cambio de rostro no produjo diferencia visible suficiente "
                            f"(score={visible_score}, {sim_reason or 'low_change'}). {hint}"
                        )
                    elif job_type == "identity_body_zone_replace":
                        err_code = "body_zone_no_visible_change"
                        hint = "Prueba otra parte, selección manual o imagen fuente más distinta."
                        fail_message = (
                            f"El cambio no produjo diferencia visible suficiente "
                            f"(score={visible_score}, {sim_reason or 'low_change'}). {hint}"
                        )
                    elif job_type == "identity_body_edit":
                        err_code = "identity_body_edit_no_visible_change"
                        hint = "Pinta una zona corporal más amplia o sube referencia corporal distinta."
                        fail_message = (
                            f"El cambio no produjo diferencia visible suficiente "
                            f"(score={visible_score}, {sim_reason or 'low_change'}). {hint}"
                        )
                    else:
                        err_code = "identity_edit_no_visible_change"
                        hint = "Sube referencia más distinta o sube intensidad/denoise."
                        fail_message = (
                            f"El cambio no produjo diferencia visible suficiente "
                            f"(score={visible_score}, {sim_reason or 'low_change'}). {hint}"
                        )
                    await _update_job(
                        job_id,
                        status="failed",
                        stage="error",
                        message=fail_message,
                        error=err_code,
                        progress=100,
                        image_url=done.get("image_url"),
                        thumbnail_url=done.get("thumbnail_url"),
                        params={
                            **params,
                            "engine_meta": meta,
                            "similarity_reason": sim_reason,
                            "visible_change_score": visible_score,
                        },
                    )
                    return
                merged_params = done.get("params") or params
                if isinstance(merged_params, dict):
                    merged_params["visible_change_score"] = visible_score
                    done["params"] = merged_params
        await _update_job(job_id, **done)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        logger.exception("Job %s failed", job_id)
        err_msg = cum.format_exception_message(e)
        from menu_director import etiquetar_fallo_motor
        err_msg = etiquetar_fallo_motor(err_msg)
        if job_type == "i2v":
            print("[I2V] result exception job=", job_id, "err=", err_msg[:300], flush=True)
        if job_type == "sculptor":
            print("[SCULPTOR] result exception", job_id, err_msg[:400], flush=True)
        if job_type in {"identity_edit", "identity_face_auto", "identity_face_reactor", "identity_body_edit", "identity_body_zone_replace", "character_evolution"}:
            print(f"[{job_type.upper()}] result exception", job_id, err_msg[:400], flush=True)
        fail_params = params
        if params.get("_comfy_prompt_id"):
            fail_params = {**params, "engine_meta": {"prompt_id": params["_comfy_prompt_id"]}}
        await _fail_job(job_id, err_msg, params=fail_params)
    finally:
        try:
            await cum.release_vram_for_job(job_type, comfy_base, wait_sec=5.0)
        except Exception as vram_exc:
            logger.warning("release_vram_for_job(%s) falló: %s", job_type, vram_exc)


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


@api.post("/engine/comfyui/start")
async def engine_comfyui_start(restart: bool = False, wait_sec: int = 120):
    """Arranca o reinicia ComfyUI local (Windows) y espera a que responda en :8188."""
    wait_sec = max(30, min(int(wait_sec or 120), 300))
    result = await cum.start_or_restart(
        engines.config.comfyui_url,
        restart=restart,
        max_wait_sec=wait_sec,
    )
    comfy_ok = await _comfyui_is_reachable()
    if not result.get("ok"):
        raise HTTPException(
            422,
            detail={
                "code": "comfyui_start_failed",
                "message": result.get("message") or "ComfyUI no arrancó.",
                "comfyui_url": result.get("comfyui_url") or _comfyui_base_url(),
                "reachable": comfy_ok,
            },
        )
    return {
        **result,
        "reachable": comfy_ok,
        "comfyui_reachable": comfy_ok,
    }


@api.get("/model-updates")
async def model_updates():
    import model_updates as mu

    return mu.list_model_updates()


@api.get("/engine/status")
async def engine_status():
    # Also reload from DB in case another worker updated it
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)
    status = await engines.check_connection()
    comfy_ok = await _comfyui_is_reachable()
    loras: list[str] = []
    checkpoints: list[str] = []
    if comfy_ok:
        checkpoints, loras = await _fetch_comfyui_model_names()
    mode = (status.get("mode") or engines.config.mode or "mock").strip()
    cloud_available = mode == "hf_space" and bool(status.get("connected"))
    import comfyui_queue as cq
    import comfyui_worker as cw
    import flux_image_service as fis

    hf_tok = bool((engines.config.hf_token or os.environ.get("HF_TOKEN") or "").strip())
    return {
        **status,
        **engines.config.to_dict(),
        "comfyui_url": _comfyui_base_url(),
        "comfyui_reachable": comfy_ok,
        "comfyui_queue": cq.queue_status(),
        "comfyui_worker": cw.worker_status(),
        "cloud_available": cloud_available or hf_tok,
        "privado_local_available": comfy_ok,
        "loras_available": comfy_ok and len(loras) > 0,
        "lora_count": len(loras) if comfy_ok else 0,
        "checkpoint_count": len(checkpoints) if comfy_ok else 0,
        "flux_ready": hf_tok or fis._local_flux_ready(),
        "flux_model": fis.DEFAULT_HF_MODEL,
        "flux_fallback": fis.DEFAULT_HF_FALLBACK,
        "hf_token_present": hf_tok,
        "flux_local_ready": fis._local_flux_ready(),
        "flux_local_dir": str(fis._local_flux_dir()),
    }


@api.get("/engine/privado-local-preview")
async def privado_local_preview(
    has_subject: bool = False,
    has_pose: bool = False,
    lora_name: str = "",
    checkpoint: str = "",
    prompt: str = "",
    subject_strength: float = 0.92,
    pose_strength: float = 0.88,
    subject_ref_index: int = 0,
    pose_ref_index: int = 0,
):
    """Resumen del motor/modelo que usaría privado_local (sin generar)."""
    import privado_local_routing

    comfy_ok = await _comfyui_is_reachable()
    ckpts, loras = await _fetch_comfyui_model_names()
    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=checkpoint.strip(),
        user_lora=lora_name.strip(),
        has_subject=has_subject,
        has_pose=has_pose,
    )
    promoted = False
    if prompt.strip():
        from adult_local_detection import detect_adult_local_intent

        promoted = detect_adult_local_intent(prompt)
    return {
        **resolution,
        "comfyui_reachable": comfy_ok,
        "comfyui_url": (engines.config.comfyui_url or "http://127.0.0.1:8188").strip(),
        "auto_would_promote_privado": promoted,
        "cloud_allowed": False,
        "subject_strength": subject_strength,
        "pose_strength": pose_strength,
        "subject_ref_index": subject_ref_index,
        "pose_ref_index": pose_ref_index,
        "multi_person_limitation": (
            "IP-Adapter StyleComposition copia encuadre/postura visual, no acciones "
            "multi-persona complejas. Escenas explícitas con varias personas requieren "
            "workflow especializado (ControlNet pose + inpaint) — pendiente en Génesis."
        ),
    }


@api.get("/engine/models")
async def engine_models():
    """List available LoRAs, checkpoints and VAEs on the connected ComfyUI."""
    doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
    if doc:
        engines.config.load_from(doc)
    return await engines.list_models()


class DirectorIaBody(BaseModel):
    lugar: str = "local"
    modelo: str = ""


class DirectorClaveBody(BaseModel):
    lugar: str = ""
    clave: str = ""


@api.get("/director-ia")
async def director_ia_estado():
    """Qué IA escribe la orden de los menús, y cuáles se pueden elegir."""
    from menu_director import opciones
    return await opciones()


@api.put("/director-ia")
async def director_ia_guardar(body: DirectorIaBody):
    from menu_director import guardar, opciones
    guardar(body.lugar, body.modelo)
    return await opciones()


@api.put("/director-ia/clave")
async def director_ia_clave(body: DirectorClaveBody):
    """Guarda la clave en el backend. La respuesta no la incluye."""
    from menu_director import guardar_clave, opciones
    try:
        guardar_clave(body.lugar, body.clave)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return await opciones()


async def _orden_del_director(
    menu: str,
    texto: str,
    n: int = 1,
    *,
    has_photo: bool = False,
    intent: str = "",
    bw: bool = False,
    contexto: str = "",
    estilo: str = "",
) -> dict:
    """La IA del menú escribe la orden. Si no contesta, la imagen sigue con la frase del usuario."""
    frase = (texto or "").strip()
    if not frase:
        return {}
    from menu_director import pedir_ordenes, respuesta_si_falla
    try:
        return await pedir_ordenes(
            menu=menu,
            texto=frase,
            cantidad=n,
            hay_foto=has_photo,
            intento=intent,
            blanco_y_negro=bw,
            contexto=contexto,
            estilo=estilo,
        )
    except Exception as exc:
        return respuesta_si_falla(exc)


@api.get("/providers/registry")
async def providers_registry():
    """Catálogo público de proveedores (sin secretos)."""
    return {"providers": list_registry(), "hybrid_ready": True, "implementation": "preview"}


@api.post("/providers/test")
async def providers_test(body: ProviderTestRequest):
    """Prueba placeholder — no llama APIs de pago; valida forma y registro."""
    return test_connection_placeholder(
        body.provider_id,
        base_url=body.base_url,
        model=body.model,
        has_api_key=body.has_api_key,
    )


@api.get("/providers/estimate-cost")
async def providers_estimate_cost(provider_id: str, job_kind: str = "text"):
    return estimate_cost_placeholder(provider_id, job_kind)


@api.get("/models/catalog")
async def models_catalog_get():
    """Catálogo local ComfyUI (checkpoints, loras, ipadapter, vídeo) — sin escanear disco en cada request."""
    return load_model_catalog()


@api.post("/models/catalog/refresh")
async def models_catalog_refresh():
    """Reescanea carpetas ComfyUI y actualiza genesis_model_catalog.json."""
    def _run():
        cat = build_model_catalog()
        save_model_catalog(cat)
        write_model_catalog_report(cat)
        return cat

    return await asyncio.to_thread(_run)


# ---------------------------------------------------------------------------
# Routes — biblioteca LoRA (metadatos + previews + vínculos Escultor)
# ---------------------------------------------------------------------------


@api.get("/illustration/catalog")
async def illustration_catalog():
    """LoRAs de ilustración histórica SDXL, separadas del menú Nude."""
    import illustration_catalog as illus

    return await asyncio.to_thread(illus.build_illustration_catalog)


@api.post("/illustration/download")
async def illustration_download():
    """Descarga el pack de ilustración (lápiz, grabado, medieval) en segundo plano."""
    import illustration_catalog as illus

    return illus.start_pack_job("illustration", illus.download_illustration_pack)


@api.get("/space/catalog")
async def space_catalog():
    """LoRAs SDXL de extraterrestres y planetas, aparte de Nude y de la historia."""
    import space_catalog as space

    return await asyncio.to_thread(space.build_space_catalog)


@api.post("/space/download")
async def space_download():
    """Descarga el pack de universo en segundo plano."""
    import illustration_catalog as illus
    import space_catalog as space

    return illus.start_pack_job("space", space.download_space_pack)


@api.get("/future/catalog")
async def future_catalog():
    """LoRAs SDXL de ciudad futurista y mechas, aparte de Nude, historia y universo."""
    import future_catalog as future

    return await asyncio.to_thread(future.build_future_catalog)


@api.post("/future/download")
async def future_download():
    """Descarga el pack de futuro en segundo plano."""
    import future_catalog as future
    import illustration_catalog as illus

    return illus.start_pack_job("future", future.download_future_pack)


@api.get("/nude/catalog")
async def nude_catalog():
    """Modelos y LoRAs del menú Nude, ya filtrados por familia (SDXL, Z-Image, Wan)."""
    import nude_catalog as nude_menu

    return await asyncio.to_thread(nude_menu.build_nude_catalog)


@api.post("/nude/z-image/install")
async def nude_z_image_install():
    """Descarga Z-Image Turbo int8 + codificador FP8 + VAE si faltan."""
    import nude_catalog as nude_menu

    return await asyncio.to_thread(nude_menu.start_z_image_install)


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


@api.get("/loras/example")
async def loras_example(filename: str):
    """Miniatura de lo que hace una LoRA, junto a su archivo."""
    import nude_catalog

    target = lora_inspector.locate_lora_example(
        filename,
        [nude_catalog.comfy_models_dir() / "loras"],
    )
    if not target:
        raise HTTPException(404, "Esta LoRA no tiene foto de ejemplo")
    media = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(target.suffix.lower(), "application/octet-stream")
    return FileResponse(target, media_type=media)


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


@api.get("/loras/age-mirror-bootstrap/status")
async def loras_age_mirror_bootstrap_status():
    """Estado del Age Slider LoRA (Espejo de edad / Escultor)."""
    comfy = age_mirror_lora_bootstrap._comfy_loras_dir()
    lib = age_mirror_lora_bootstrap.LORA_LIBRARY_DIR
    found = age_mirror_lora_bootstrap._find_existing_age_lora(comfy, lib)
    return {
        "bootstrap_enabled": age_mirror_lora_bootstrap.age_mirror_bootstrap_enabled(),
        "url": os.environ.get("GENESIS_AGE_MIRROR_LORA_URL")
        or age_mirror_lora_bootstrap.DEFAULT_AGE_LORA_URL,
        "comfy_loras_dir": str(comfy),
        "library_dir": str(lib),
        "installed": found is not None,
        "path": str(found) if found else None,
        "size_bytes": found.stat().st_size if found else None,
        "basename": found.name if found else None,
        "canonical_names": list(age_mirror_lora_bootstrap.CANONICAL_FILENAMES),
    }


@api.post("/loras/age-mirror-bootstrap/refresh")
async def loras_age_mirror_bootstrap_refresh():
    """Instala o re-enlaza Age Slider LoRA en ComfyUI + biblioteca."""
    r = await asyncio.to_thread(age_mirror_lora_bootstrap.ensure_age_mirror_lora_installed, True)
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
# Routes — LoRA Recommender
# ---------------------------------------------------------------------------

class LoraRecommendRequest(BaseModel):
    prompt: str = ""
    style_preset: str = ""
    painting_style_prompt: str = ""
    color_mode: str = "color"
    has_subject_refs: bool = False
    max_alternatives: int = 4


@api.post("/loras/recommend")
async def loras_recommend(body: LoraRecommendRequest):
    """Recomienda la LoRA más adecuada para una petición de Crear Fotografía."""
    import lora_recommender
    items = await asyncio.to_thread(lora_inspector.scan_lora_library)
    # Añadir preview_url a cada item
    for it in items:
        if it.get("has_preview") and it.get("preview_rel") is not None:
            root_idx = it.get("root_index", 0)
            it["preview_url"] = f"/api/loras/preview?root={root_idx}&rel={it['preview_rel']}"
        else:
            it["preview_url"] = ""
    result = lora_recommender.recommend_loras(
        lora_items=items,
        prompt=body.prompt,
        style_preset=body.style_preset,
        painting_style_prompt=body.painting_style_prompt,
        color_mode=body.color_mode,
        has_subject_refs=body.has_subject_refs,
        max_alternatives=body.max_alternatives,
    )
    return result


# ---------------------------------------------------------------------------
# Routes — LoRA Marketplace (CivitAI + HuggingFace search & download)
# ---------------------------------------------------------------------------

class LoraDownloadRequest(BaseModel):
    url: str
    filename: str
    dest_dir: Optional[str] = None  # si None, usa la primera carpeta de LORA_SCAN_DIRS


@api.get("/loras/marketplace/search")
async def loras_marketplace_search(
    q: str = "",
    source: str = "civitai",
    nsfw: bool = False,
    page: int = 1,
    cursor: str = "",
    limit: int = 20,
):
    """Busca LoRAs en CivitAI o HuggingFace."""
    if source == "civitai":
        params: dict = {
            "types": "LORA",
            "nsfw": str(nsfw).lower(),
            "limit": limit,
            "sort": "Most Downloaded",
        }
        if q:
            params["query"] = q
        if cursor:
            params["cursor"] = cursor
        elif not q:
            params["page"] = page
        # CivitAI cursor pagination: el frontend pasa cursor como string en lugar de page
        url = "https://civitai.com/api/v1/models"
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            r = await client.get(url, params=params, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
            })
            if r.status_code != 200:
                raise HTTPException(502, f"CivitAI API error {r.status_code}: {r.text[:200]}")
            data = r.json()
        items = []
        for m in data.get("items", []):
            version = m.get("modelVersions", [{}])[0]
            files = version.get("files", [])
            safetensor = next((f for f in files if f.get("name", "").endswith(".safetensors")), None)
            preview_url = ""
            imgs = version.get("images", [])
            if imgs:
                preview_url = imgs[0].get("url", "")
            items.append({
                "id": m.get("id"),
                "name": m.get("name", ""),
                "description": (m.get("description") or "")[:200],
                "tags": m.get("tags", []),
                "nsfw": m.get("nsfw", False),
                "downloads": m.get("stats", {}).get("downloadCount", 0),
                "rating": m.get("stats", {}).get("rating", 0),
                "preview_url": preview_url,
                "download_url": safetensor.get("downloadUrl", "") if safetensor else "",
                "filename": safetensor.get("name", "") if safetensor else "",
                "size_mb": round((safetensor.get("sizeKB", 0) or 0) / 1024, 1) if safetensor else 0,
                "source": "civitai",
                "civitai_url": f"https://civitai.com/models/{m.get('id')}",
                "trigger_words": ", ".join(version.get("trainedWords", [])),
            })
        meta = data.get("metadata", {})
        return {
            "items": items,
            "total": meta.get("totalItems", len(items)),
            "nextCursor": meta.get("nextCursor"),
        }

    elif source == "huggingface":
        params = {
            "search": q or "lora",
            "filter": "lora",
            "limit": limit,
            "full": "true",
        }
        url = "https://huggingface.co/api/models"
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            r = await client.get(url, params=params, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
            })
            if r.status_code != 200:
                raise HTTPException(502, f"HuggingFace API error {r.status_code}")
            data = r.json()
        items = []
        for m in data[:limit]:
            model_id = m.get("modelId") or m.get("id", "")
            siblings = m.get("siblings", [])
            safetensor = next((s for s in siblings if s.get("rfilename", "").endswith(".safetensors")), None)
            items.append({
                "id": model_id,
                "name": model_id.split("/")[-1] if "/" in model_id else model_id,
                "description": "",
                "tags": m.get("tags", []),
                "nsfw": False,
                "downloads": m.get("downloads", 0),
                "rating": m.get("likes", 0),
                "preview_url": "",
                "download_url": f"https://huggingface.co/{model_id}/resolve/main/{safetensor['rfilename']}" if safetensor else "",
                "filename": safetensor.get("rfilename", "") if safetensor else "",
                "size_mb": 0,
                "source": "huggingface",
                "hf_url": f"https://huggingface.co/{model_id}",
                "trigger_words": "",
            })
        return {"items": items, "total": len(items)}
    else:
        raise HTTPException(400, "source debe ser 'civitai' o 'huggingface'")


@api.post("/loras/marketplace/download")
async def loras_marketplace_download(body: LoraDownloadRequest):
    """Descarga una LoRA desde una URL y la guarda en la carpeta de LoRAs."""
    import re as _re

    # Determinar carpeta destino
    dest = None
    if body.dest_dir:
        dest = Path(body.dest_dir)
    else:
        roots = lora_inspector.get_lora_scan_roots()
        for root in roots:
            if "comfyui" in str(root).lower() and "loras" in str(root).lower():
                dest = root
                break
        if dest is None and roots:
            dest = roots[0]
    if dest is None:
        dest = ROOT_DIR / "data" / "loras" / "downloads"
    dest.mkdir(parents=True, exist_ok=True)

    # Sanear nombre de archivo
    safe_name = _re.sub(r"[^\w\-_\. ]", "_", body.filename.strip()) or "lora_download.safetensors"
    if not safe_name.endswith((".safetensors", ".pt", ".ckpt")):
        safe_name += ".safetensors"

    out_path = dest / safe_name
    if out_path.exists():
        return {"status": "already_exists", "path": str(out_path), "filename": safe_name}

    # Descarga en thread para no bloquear
    async def _do_download():
        _headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        downloaded = 0
        async with httpx.AsyncClient(timeout=300, follow_redirects=True) as client:
            with open(out_path, "wb") as f:
                async with client.stream("GET", body.url, headers=_headers) as resp:
                    resp.raise_for_status()
                    async for chunk in resp.aiter_bytes(chunk_size=65536):
                        f.write(chunk)
                        downloaded += len(chunk)
        return downloaded

    try:
        downloaded = await _do_download()
        # Invalidar caché de LoRAs
        lora_inspector.clear_lora_basename_index()
        return {
            "status": "ok",
            "path": str(out_path),
            "filename": safe_name,
            "size_mb": round(downloaded / 1048576, 1),
        }
    except Exception as exc:
        if out_path.exists():
            out_path.unlink(missing_ok=True)
        raise HTTPException(500, f"Error descargando LoRA: {exc}") from exc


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


@api.get("/datasets/folder-crops/inventory")
async def datasets_folder_crops_inventory(source_path: str):
    """Lista carpetas madre existentes y subcarpetas de recorte planificadas (local)."""
    src = Path(source_path.strip()).expanduser()
    if not src.is_dir():
        raise HTTPException(400, f"Carpeta no encontrada: {src}")
    from character_dataset_audit.crop_templates import inventory_existing_folders

    inv = await asyncio.to_thread(inventory_existing_folders, src)
    if not inv.get("ok"):
        raise HTTPException(400, inv.get("error", "Inventario fallido"))
    return inv


@api.post("/datasets/folder-crops")
async def datasets_folder_crops_run(body: DatasetFolderCropsBody):
    """Crea subcarpetas recorte/… dentro de cada carpeta madre y genera JPEG sin tocar originales."""
    src = Path(body.source_path.strip()).expanduser()
    if not src.is_dir():
        raise HTTPException(400, f"Carpeta no encontrada: {src}")
    if body.max_per_folder > 500 and not body.dry_run:
        raise HTTPException(
            400,
            "Para más de 500 imágenes por carpeta usa dry_run primero o limita --folders / max_per_folder.",
        )
    from character_dataset_audit.crops import run_folder_crops_pipeline

    folder_names = [f.strip() for f in body.folders if f.strip()] or None

    def _run():
        return run_folder_crops_pipeline(
            src,
            folder_names=folder_names,
            max_per_folder=body.max_per_folder,
            priority_only=body.priority_only,
            skip_existing=body.skip_existing,
            dry_run=body.dry_run,
        )

    report = await asyncio.to_thread(_run)
    if not report.get("ok"):
        raise HTTPException(400, report.get("error", "Recortes fallidos"))
    return report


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
        "hint": "Entrena un LoRA SDXL (Juggernaut) con fotos tuyas de cara y cuerpo. Kohya está en D:\\kohya\\sd-scripts si no defines GENESIS_SD_SCRIPTS_DIR.",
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
    mf = (body.model_family or "sd15").strip().lower()
    pretrained = body.pretrained_model_name_or_path.strip()
    if mf == "sdxl" and not pretrained:
        ck = trainer_engine.resolve_sdxl_checkpoint_path()
        if ck:
            pretrained = str(ck)
    if not pretrained:
        pretrained = (
            str(trainer_engine.resolve_sdxl_checkpoint_path() or "")
            if mf == "sdxl"
            else "runwayml/stable-diffusion-v1-5"
        )
    dim = body.network_dim if body.network_dim else (64 if mf == "sdxl" else 16)
    run_train = functools.partial(
        trainer_engine.launch_kohya_training,
        train_data_dir=train_root,
        output_dir=out_dir,
        output_name=name,
        max_train_steps=body.max_train_steps,
        pretrained_model_name_or_path=pretrained,
        model_family=mf,  # type: ignore[arg-type]
        network_dim=dim,
        network_alpha=body.network_alpha,
        train_batch_size=body.train_batch_size,
        mixed_precision=body.mixed_precision,
        run_tagging_first=body.run_caption_first,
        caption_overwrite=body.caption_overwrite,
        learning_rate=f"{body.learning_rate:.8f}".rstrip("0").rstrip("."),
    )
    result = await asyncio.to_thread(run_train)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "No se pudo lanzar el entrenamiento"))
    return result


@api.post("/training/dataset-images")
async def training_dataset_images(
    files: list[UploadFile] = File(...),
    folder: str = Form("yo"),
):
    """Guarda las fotos del trainer en su propia carpeta, sin mezclar otros datasets."""
    import re

    slug = re.sub(r"[^a-z0-9_]+", "_", (folder or "yo").lower()).strip("_")[:40] or "yo"
    if slug in {"isa", "entrenamiento"}:
        raise HTTPException(400, "Esa carpeta pertenece a otro dataset. Usa otro nombre.")
    dest = _datasets_resolve_subpath(f"entrenamiento/{slug}/50_{slug}")
    dest.mkdir(parents=True, exist_ok=True)
    image_ext = {".png", ".jpg", ".jpeg", ".webp"}
    saved = 0
    skipped = 0

    def _store(raw: bytes, suffix: str) -> None:
        nonlocal saved, skipped
        if saved >= 25:
            skipped += 1
            return
        if suffix not in image_ext or not raw or len(raw) > 25 * 1024 * 1024:
            skipped += 1
            return
        (dest / f"{uuid.uuid4().hex[:12]}{suffix}").write_bytes(raw)
        saved += 1

    for upload in files:
        suffix = (Path(upload.filename or "").suffix or "").lower()
        raw = await upload.read()
        if suffix == ".zip":
            if not raw or len(raw) > 100 * 1024 * 1024:
                skipped += 1
                continue
            try:
                archive = zipfile.ZipFile(io.BytesIO(raw))
            except zipfile.BadZipFile:
                skipped += 1
                continue
            with archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    ext = Path(Path(info.filename).name).suffix.lower()
                    if ext not in image_ext or info.file_size > 25 * 1024 * 1024:
                        continue
                    _store(archive.read(info), ext)
            continue
        _store(raw, suffix)
    if saved == 0:
        raise HTTPException(400, "Sube imágenes PNG, JPEG o WebP, o un ZIP con esas fotos.")
    return {
        "folder": f"entrenamiento/{slug}",
        "saved": saved,
        "skipped": skipped,
        "root": str(dest),
    }


@api.post("/training/publish-lora")
async def training_publish_lora():
    """Copia o enlaza el último LoRA entrenado a la carpeta loras de ComfyUI."""
    result = await asyncio.to_thread(trainer_engine.publish_latest_lora_to_comfy)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "No hay LoRA para instalar"))
    return result


register_upload_routes(api, upload_dir=UPLOAD_DIR)
register_ollama_routes(api, static_root=STATIC_DIR, chat_body_model=OllamaProxyChatBody)
register_assistant_routes(api, static_root=STATIC_DIR)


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
# Routes — image-edit (Foto-IA-1: motor básico tipo Luminar/DaVinci)
# ---------------------------------------------------------------------------

import image_edit_engine as _ied


class ImageEditRequest(BaseModel):
    """Petición de edición fotográfica básica."""
    image_url: str = Field(..., description="URL /static/uploads/... de la imagen a editar")
    action: str = Field(..., description="Ver GET /api/image-edit/capabilities")
    params: dict = Field(default_factory=dict, description="Parámetros opcionales de la acción")


@api.get("/image-edit/capabilities")
async def image_edit_capabilities():
    """Lista las acciones disponibles en el motor de edición fotográfica."""
    return {
        "actions": sorted(_ied.SUPPORTED_ACTIONS),
        "presets": sorted(_ied.PRESET_IDS),
        "preset_descriptions": dict(_ied.PRESET_DESCRIPTIONS),
        "descriptions": dict(_ied.ACTION_DESCRIPTIONS),
        "params_reference": dict(_ied.ACTION_PARAMS_REFERENCE),
        "note": "Motor Pillow+numpy (OpenCV opcional solo para denoise si ya está instalado). Original intacto.",
    }


def _history_from_image_apply(
    original_url: str,
    output_url: str,
    action: str,
    params: dict,
    meta: dict,
) -> dict:
    source = "preset" if action == "preset" else "image_edit_apply"
    preset_id = None
    if action == "preset":
        preset_id = (params.get("preset") or meta.get("params_applied", {}).get("preset") or "").strip() or None
    steps = meta.get("preset_steps") or meta.get("steps_applied") or []
    item = edit_hist.append_item(
        original_url=original_url,
        output_url=output_url,
        source=source,
        action=action if action != "preset" else None,
        preset=preset_id,
        params=params if action != "preset" else {"preset": preset_id},
        steps_applied=steps if isinstance(steps, list) else [],
    )
    return {"edit_id": item["id"], "edit_history_item": item}


@api.get("/image-edit/history")
async def image_edit_history(image_url: Optional[str] = None, limit: int = 100):
    """Historial de ediciones (sidecar JSON). Filtra por original_url si se indica."""
    lim = max(1, min(int(limit or 100), 500))
    items = edit_hist.list_items((image_url or "").strip() or None, limit=lim)
    return {"items": items, "count": len(items)}


@api.post("/image-edit/apply")
async def image_edit_apply(req: ImageEditRequest):
    """Aplica una acción de edición fotográfica a una imagen existente.

    - input:  image_url (/static/uploads/...)
    - output: nueva imagen en /static/uploads/ (el original no se toca)
    - acciones: ver SUPPORTED_ACTIONS en image_edit_engine (Foto-IA-1 + Foto-IA-3 Develop)
    """
    action = (req.action or "").strip().lower()
    if action not in _ied.SUPPORTED_ACTIONS:
        raise HTTPException(
            400,
            f"Acción '{action}' no soportada. Disponibles: {sorted(_ied.SUPPORTED_ACTIONS)}"
        )

    # Resolver ruta local desde URL /static/uploads/...
    url = (req.image_url or "").strip()
    if not url.startswith("/static/uploads/"):
        raise HTTPException(400, "image_url debe empezar por /static/uploads/")

    filename = Path(url).name
    inp = UPLOAD_DIR / filename
    if not inp.exists():
        raise HTTPException(404, f"Imagen no encontrada en uploads: {filename}")

    out_name = f"edit_{action}_{uuid.uuid4().hex}.png"
    outp = UPLOAD_DIR / out_name

    try:
        def _run():
            return _ied.apply_action(inp, outp, action, req.params)

        meta = await asyncio.to_thread(_run)
    except ValueError as e:
        outp.unlink(missing_ok=True)
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        outp.unlink(missing_ok=True)
        logger.exception("image-edit/apply")
        raise HTTPException(500, str(e)) from e

    out_url = f"/static/uploads/{out_name}"
    hist = _history_from_image_apply(req.image_url, out_url, action, req.params, meta)

    return {
        "url": out_url,
        "action": action,
        "params_applied": meta.get("params_applied", {}),
        "width": meta["width"],
        "height": meta["height"],
        "format": meta["format"],
        "original_url": req.image_url,
        **hist,
    }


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


@api.get("/characters/{character_id}/generation-profile")
async def character_generation_profile(character_id: str):
    """Perfil de generación listo para Crear Fotografía — resuelve LoRA + trigger + checkpoint."""
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    trigger = (doc.get("trigger_word") or slug.replace("_", " ")).strip()
    lora_fn = (doc.get("lora_library_filename") or "").strip()
    import character_evolution as cev

    _, comfy_loras = await _fetch_comfyui_model_names()
    if lora_fn and "\\" not in lora_fn and "/" not in lora_fn:
        lora_comfy = cev.match_comfy_lora_name(f"characters\\{lora_fn}", comfy_loras)
    else:
        lora_comfy = cev.match_comfy_lora_name(lora_fn, comfy_loras)
    ckpt = trainer_engine.resolve_sdxl_checkpoint_path()
    thumb = ((doc.get("image_urls") or []) + [""])[0]
    return {
        "character_id": character_id,
        "name": doc.get("name") or slug,
        "slug": slug,
        "trigger": trigger,
        "lora_filename": lora_comfy,
        "lora_weight_default": 0.8,
        "checkpoint_recommended": ckpt.name if ckpt else "",
        "notes_physical": (doc.get("notes_physical") or "").strip(),
        "thumbnail": thumb,
        "status": doc.get("status") or "solo_referencias",
        "has_lora": bool(lora_fn),
    }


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


@api.post("/characters/{character_id}/dataset-audit")
async def character_dataset_audit_run(character_id: str, body: CharacterDatasetAuditBody):
    """Auditoría local de carpeta de fotos — no sube a cloud; no modifica originales."""
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    if not slug:
        raise HTTPException(400, "Personaje sin slug")
    if body.max_images > 500 and not body.confirm_large:
        raise HTTPException(
            400,
            "Para auditar más de 500 imágenes envía confirm_large=true (proceso local largo).",
        )
    src = Path(body.source_path.strip()).expanduser()
    if not src.is_dir():
        raise HTTPException(400, f"Carpeta no encontrada: {src}")
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    character_pipeline.ensure_character_tree(root)
    reports_dir = root / "reports"
    work_dir = root / "work" / "audit"

    def _run():
        return character_dataset_audit.run_audit_pipeline(
            src,
            character_slug=slug,
            work_root=work_dir,
            reports_dir=reports_dir,
            max_images=body.max_images,
            max_train_core=body.max_train_core,
            balanced_folders=body.balanced_folders,
            per_folder_max=body.per_folder_max,
        )

    report = await asyncio.to_thread(_run)
    if not report.get("ok"):
        raise HTTPException(400, report.get("error", "Auditoría fallida"))

    prep_result = None
    if body.run_prepare:
        trigger = (doc.get("trigger_word") or slug).strip()
        prepared_root = root / "prepared"

        def _prep():
            return character_dataset_audit.run_prepare_pipeline(
                report,
                src,
                prepared_root,
                long_edge=body.long_edge,
                trigger=trigger,
            )

        prep_result = await asyncio.to_thread(_prep)

    try:
        repo_reports_dir = ROOT_DIR.parent / "reports"
        repo_reports_dir.mkdir(parents=True, exist_ok=True)
        import json as _json

        summary = {
            "character_slug": slug,
            "generated_at": report.get("generated_at"),
            "partition_stats": report.get("partition_stats"),
            "source_root": report.get("source_root"),
            "detail_path": str((reports_dir / "character_dataset_audit.json").resolve()),
        }
        (repo_reports_dir / "character_dataset_audit.json").write_text(
            _json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass

    await _char_update(
        character_id,
        {
            "last_dataset_audit": {
                "at": report.get("generated_at"),
                "source": str(src),
                "partition_stats": report.get("partition_stats"),
                "report_paths": report.get("report_paths"),
            },
            "error_message": "",
        },
    )
    return {"audit": report, "prepare": prep_result}


@api.get("/characters/{character_id}/dataset-audit/report")
async def character_dataset_audit_report(character_id: str):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    json_path = character_pipeline.character_root(DATASETS_DIR, slug) / "reports" / "character_dataset_audit.json"
    if not json_path.is_file():
        raise HTTPException(404, "No hay informe de auditoría. Ejecuta dataset-audit primero.")
    import json as _json

    return _json.loads(json_path.read_text(encoding="utf-8"))


@api.post("/characters/{character_id}/dataset-audit/prepare")
async def character_dataset_audit_prepare(character_id: str, body: CharacterDatasetPrepareFromAuditBody):
    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    json_path = root / "reports" / "character_dataset_audit.json"
    if not json_path.is_file():
        raise HTTPException(404, "Ejecuta la auditoría antes de preparar copias.")
    import json as _json

    report = _json.loads(json_path.read_text(encoding="utf-8"))
    src = Path(report.get("source_root") or "")
    if not src.is_dir():
        raise HTTPException(400, "source_root del informe no válido")
    trigger = (doc.get("trigger_word") or slug).strip()
    prepared_root = root / "prepared"

    def _prep():
        return character_dataset_audit.run_prepare_pipeline(
            report,
            src,
            prepared_root,
            long_edge=body.long_edge,
            trigger=trigger,
            partitions=body.partitions,
        )

    prep = await asyncio.to_thread(_prep)
    await _char_update(character_id, {"status": "solo_referencias", "last_prepare_audit": prep})
    return prep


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
    tw = (doc.get("trigger_word") or slug).strip()
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    if (body.copy_prepared_partition or "").strip():
        part = body.copy_prepared_partition.strip()
        copy_res = character_pipeline.copy_prepared_to_kohya_tree(
            root,
            prepared_partition=part,
            repeat=body.kohya_repeat,
            trigger_word=tw,
            overwrite=True,
        )
        if not copy_res.get("ok"):
            raise HTTPException(400, copy_res.get("error", "No se pudo copiar prepared → train"))
    train_root = root / "train"
    if not train_root.is_dir() or not any(train_root.iterdir()):
        raise HTTPException(400, "Primero prepara el dataset (train/ vacío).")
    out_dir = root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = (body.output_name or "").strip().replace(" ", "_") or f"lora_{slug}"
    mf = (body.model_family or "sd15").strip().lower()
    pretrained = body.pretrained_model_name_or_path.strip()
    if mf == "sdxl" and not pretrained:
        ck = trainer_engine.resolve_sdxl_checkpoint_path()
        if ck:
            pretrained = str(ck)
    if not pretrained:
        pretrained = (
            str(trainer_engine.resolve_sdxl_checkpoint_path() or "")
            if mf == "sdxl"
            else "runwayml/stable-diffusion-v1-5"
        )
    dim = body.network_dim if body.network_dim else (64 if mf == "sdxl" else 16)
    alpha = body.network_alpha
    run_train = functools.partial(
        trainer_engine.launch_kohya_training,
        train_data_dir=train_root,
        output_dir=out_dir,
        output_name=name,
        max_train_steps=body.max_train_steps,
        pretrained_model_name_or_path=pretrained,
        model_family=mf,  # type: ignore[arg-type]
        network_dim=dim,
        network_alpha=alpha,
        train_batch_size=body.train_batch_size,
        mixed_precision=body.mixed_precision,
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
# Routes — Asistente IA canónico (AssistantTripleMenu → motor real)
# age-mirror-prompt → routes/assistant.py
# ---------------------------------------------------------------------------

class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    current_view: str = ""
    context: dict = Field(default_factory=dict)
    model: str = ""
    provider_id: str = Field(
        default="ollama",
        description="ollama | gemini | qwen_dashscope | mock — cloud sin backend proxy = preview",
    )


@api.post("/assistant/chat")
async def assistant_chat(req: AssistantChatRequest):
    """Motor real del Asistente IA canónico (ASISTENTE-IA-2: contexto por pantalla).

    Ollama local si está disponible; fallback contextual si no.
    suggestions/actions son placeholders (enabled=false); no ejecutan motores.
    """
    view_label = (req.current_view or "").strip() or "global"
    user_msg = req.message.strip()
    ctx = req.context if isinstance(req.context, dict) else {}
    provider_id = (req.provider_id or "ollama").strip().lower() or "ollama"

    if provider_id in ("gemini", "qwen_dashscope"):
        label = "Google Gemini" if provider_id == "gemini" else "Qwen / DashScope"
        key_hint = "GEMINI_API_KEY" if provider_id == "gemini" else "DASHSCOPE_API_KEY"
        text = (
            f"{label} está en modo Preview para el chat del asistente. "
            f"Configura tu clave ({key_hint}) en Ajustes → Motores y proveedores. "
            "Mientras tanto, selecciona «Ollama / Gemma» como proveedor activo para conversar en local."
        )
        suggestions, actions = ac.enrich_response(view_label, user_msg, text, ctx)
        return {
            "text": text,
            "suggestions": suggestions,
            "actions": actions,
            "engine": provider_id,
            "model": "preview",
            "view": ac.normalize_view(view_label),
        }

    if provider_id == "mock":
        text = ac.fallback_response(view_label, user_msg)
        suggestions, actions = ac.enrich_response(view_label, user_msg, text, ctx)
        return {
            "text": text,
            "suggestions": suggestions,
            "actions": actions,
            "engine": "mock",
            "model": "demo",
            "view": ac.normalize_view(view_label),
        }

    system = ac.build_system_prompt(view_label, ctx)

    base = ollama_bridge.normalize_base("")
    used_model = "fallback"
    engine = "mock"
    raw_response = None

    try:
        ollama_bridge.assert_safe_ollama_base(base)
        raw_response, used_model = await ollama_bridge.chat_completion_with_fallback(
            base=base,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            reference_image_urls=[],
            target_image_urls=[],
            static_root=STATIC_DIR,
        )
        engine = "ollama"
    except Exception as _exc:
        logger.warning("assistant/chat: Gemma uncensored no respondió — %s", _exc)

    if raw_response is not None:
        text = ollama_bridge.extract_message_text(raw_response)
    else:
        text = ac.fallback_response(view_label, user_msg)

    suggestions, actions = ac.enrich_response(view_label, user_msg, text, ctx)

    return {
        "text": text,
        "suggestions": suggestions,
        "actions": actions,
        "engine": engine,
        "model": used_model,
        "view": ac.normalize_view(view_label),
    }


class VisualPlanRequest(BaseModel):
    message: str = Field(..., min_length=1)
    view: str = Field(default="effects", description="Pantalla actual (effects, foto, …)")
    image_url: str = Field(default="", description="Requerido si execute=true")
    execute: bool = Field(default=False, description="Si true, aplica el plan sobre image_url")


@api.post("/assistant/visual-plan")
async def assistant_visual_plan(req: VisualPlanRequest):
    """Director Visual 1: planes ejecutables solo con acciones/presets Foto-IA existentes."""
    user_msg = req.message.strip()
    view = (req.view or "effects").strip()

    plan_payload = vd.build_visual_plan(user_msg, view)

    if plan_payload.get("blocked"):
        return plan_payload

    if not req.execute:
        return plan_payload

    if not plan_payload.get("can_execute") or not plan_payload.get("plan"):
        raise HTTPException(
            400,
            plan_payload.get("text") or "No hay un plan ejecutable para este mensaje.",
        )

    url = (req.image_url or "").strip()
    if not url.startswith("/static/uploads/"):
        raise HTTPException(400, "image_url debe empezar por /static/uploads/ cuando execute=true")

    filename = Path(url).name
    inp = UPLOAD_DIR / filename
    if not inp.exists():
        raise HTTPException(404, f"Imagen no encontrada en uploads: {filename}")

    try:
        vd.validate_plan_steps(plan_payload["plan"])
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

    out_name = f"edit_director_{uuid.uuid4().hex}.png"
    outp = UPLOAD_DIR / out_name

    try:

        def _run():
            return _ied.apply_plan(inp, outp, plan_payload["plan"])

        meta = await asyncio.to_thread(_run)
    except ValueError as e:
        outp.unlink(missing_ok=True)
        raise HTTPException(400, str(e)) from e
    except Exception as e:
        outp.unlink(missing_ok=True)
        logger.exception("assistant/visual-plan execute")
        raise HTTPException(500, str(e)) from e

    out_url = f"/static/uploads/{out_name}"
    steps = meta.get("steps_applied", [])
    hist_item = edit_hist.append_item(
        original_url=url,
        output_url=out_url,
        source="visual_director",
        action=None,
        preset=None,
        params={"plan": plan_payload.get("plan", [])},
        steps_applied=steps if isinstance(steps, list) else [],
        intent=plan_payload.get("intent"),
    )

    return {
        **plan_payload,
        "url": out_url,
        "width": meta["width"],
        "height": meta["height"],
        "format": meta["format"],
        "steps_applied": steps,
        "original_url": url,
        "executed": True,
        "edit_id": hist_item["id"],
        "edit_history_item": hist_item,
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


def _continuity_dict_from_body(body: NarrativePromptVisualBody) -> dict:
    if not body.continuity:
        return {}
    return body.continuity.model_dump(exclude_unset=True)


def _director_continuity_bundle(body: NarrativePromptVisualBody) -> tuple[str, dict]:
    cont = _continuity_dict_from_body(body)
    goal = (getattr(body, "goal", None) or "").strip()
    return build_director_continuity_extra(
        cont,
        instruction=(body.instruction or "").strip(),
        goal=goal,
    )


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
    st = narrative_prompt_engine.get_status()
    rt = await narrative_prompt_engine.get_runtimes_status()
    return {**st, **{k: rt[k] for k in (
        "selected_engine",
        "ollama_available",
        "llama_server_exe_found",
        "llama_server_exe_path",
        "llama_server_running",
        "llama_server_available",
        "gguf_model_found",
        "mmproj_found",
        "message",
    ) if k in rt}}


@api.get("/narrative-prompt/runtimes")
async def narrative_prompt_runtimes(deep_scan: bool = False):
    """Detección Ollama, llama-server.exe, GGUF y servicio :8080."""
    return await narrative_prompt_engine.get_runtimes_status(deep_scan=deep_scan)


class NarrativeEngineBody(BaseModel):
    engine_mode: Literal["ollama", "llama_server"]


@api.post("/narrative-prompt/engine")
async def narrative_prompt_set_engine(body: NarrativeEngineBody):
    try:
        return narrative_prompt_engine.set_engine_mode(body.engine_mode)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@api.get("/narrative-prompt/presets")
async def narrative_prompt_presets():
    return narrative_prompt_engine.list_presets()


@api.get("/narrative-prompt/llama-health")
async def narrative_prompt_llama_health():
    probe = await narrative_prompt_engine.probe_llama_server()
    rt = await narrative_prompt_engine.get_runtimes_status()
    return {**probe, **{k: rt[k] for k in (
        "llama_server_exe_found",
        "llama_server_exe_path",
        "gguf_model_found",
        "mmproj_found",
        "llama_server_running",
        "message",
    ) if k in rt}}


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
    cont_extra, cont_meta = _director_continuity_bundle(body)
    subj, style = merge_continuity_style_url(_continuity_dict_from_body(body), subj, list(body.style_reference_urls or []))
    extra = narrative_prompt_engine.scene_extra(body.tone, body.scene_count)
    if cont_extra:
        extra = f"{cont_extra}\n\n{extra}".strip()
    out = await narrative_prompt_engine.run_director(
        "scene",
        model=body.model,
        instruction=body.instruction,
        subject_image_urls=subj,
        style_reference_urls=style,
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )
    if cont_meta:
        out["continuity"] = cont_meta
    return out


@api.post("/narrative-prompt/series")
async def narrative_prompt_series(body: NarrativePromptSeriesBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    cont_extra, cont_meta = _director_continuity_bundle(body)
    subj, style = merge_continuity_style_url(_continuity_dict_from_body(body), subj, list(body.style_reference_urls or []))
    extra = narrative_prompt_engine.series_extra(body.series_title, body.episodes_hint)
    if cont_extra:
        extra = f"{cont_extra}\n\n{extra}".strip()
    out = await narrative_prompt_engine.run_director(
        "series",
        model=body.model,
        instruction=body.instruction,
        subject_image_urls=subj,
        style_reference_urls=style,
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )
    if cont_meta:
        out["continuity"] = cont_meta
    return out


@api.post("/narrative-prompt/image-prompt")
async def narrative_prompt_image_prompt(body: NarrativePromptImagePromptBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    cont_extra, cont_meta = _director_continuity_bundle(body)
    subj, style = merge_continuity_style_url(_continuity_dict_from_body(body), subj, list(body.style_reference_urls or []))
    instr = body.instruction.strip()
    if body.goal.strip():
        instr = (instr + "\n\nObjetivo creativo explícito:\n" + body.goal.strip()).strip()
    out = await narrative_prompt_engine.run_director(
        "image_prompt",
        model=body.model,
        instruction=instr or body.goal or "serie fotográfica",
        subject_image_urls=subj,
        style_reference_urls=style,
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=cont_extra,
    )
    if cont_meta:
        out["continuity"] = cont_meta
    return out


@api.post("/narrative-prompt/video-prompt")
async def narrative_prompt_video_prompt(body: NarrativePromptVideoPromptBody):
    subj = await _merge_character_subject_urls(body.character_id, body.subject_image_urls)
    cont_extra, cont_meta = _director_continuity_bundle(body)
    subj, style = merge_continuity_style_url(_continuity_dict_from_body(body), subj, list(body.style_reference_urls or []))
    extra = narrative_prompt_engine.video_extra(body.duration_seconds_hint)
    if cont_extra:
        extra = f"{cont_extra}\n\n{extra}".strip()
    out = await narrative_prompt_engine.run_director(
        "video_prompt",
        model=body.model,
        instruction=body.instruction or "pieza audiovisual",
        subject_image_urls=subj,
        style_reference_urls=style,
        location_context_urls=list(body.location_context_urls or []),
        static_root=STATIC_DIR,
        extra_context=extra,
    )
    if cont_meta:
        out["continuity"] = cont_meta
    return out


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
    plan_dir = await _orden_del_director(
        "Imagen a vídeo", req.prompt, 1, has_photo=True,
    )
    if plan_dir.get("ordenes"):
        req.prompt = plan_dir["ordenes"][0]
    print(
        "[I2V] request received",
        {"image_url": (req.image_url or "")[:120], "prompt_len": len(req.prompt or ""), "model": req.model},
        flush=True,
    )
    await _reload_engine_from_db()
    params = lora_params.merge_lora_params(req.model_dump())
    attach_continuity_from_dict(params)
    prime_continuity_video_reference_metadata(params, "i2v")
    image_urls = [u for u in (req.image_urls or []) if u]
    if not image_urls:
        image_urls = [req.image_url]
    params["image_urls"] = image_urls
    params["image_path"] = _abs_path_from_url(req.image_url)
    params["image_paths"] = [_abs_path_from_url(u) for u in image_urls]
    engines._apply_clips_asked(params)
    job = await _create_job("i2v", req.prompt, params)
    print("[I2V] job created", job["id"], "engine_mode=", engines.config.mode, flush=True)
    await _dispatch_generation(job["id"], "i2v", params, background)
    return JobOut(**job)


@api.post("/generate/t2v", response_model=JobOut)
async def generate_t2v(req: GenerateT2VRequest, background: BackgroundTasks):
    await _reload_engine_from_db()
    texto_video = "\n".join(p for p in (req.prompts or []) if p)
    plan_dir = await _orden_del_director("Texto a vídeo", texto_video, 1)
    if plan_dir.get("ordenes"):
        req.prompts = [plan_dir["ordenes"][0]]
    params = lora_params.merge_lora_params(req.model_dump())
    attach_continuity_from_dict(params)
    prime_continuity_video_reference_metadata(params, "t2v")
    params["prompt"] = "\n".join(req.prompts) if req.prompts else ""
    job = await _create_job("t2v", params["prompt"], params)
    await _dispatch_generation(job["id"], "t2v", params, background)
    return JobOut(**job)


@api.post("/generate/extend", response_model=JobOut)
async def generate_extend(req: GenerateExtendRequest, background: BackgroundTasks):
    await _reload_engine_from_db()
    plan_dir = await _orden_del_director("Extender un vídeo", req.prompt, 1)
    if plan_dir.get("ordenes"):
        req.prompt = plan_dir["ordenes"][0]
    params = lora_params.merge_lora_params(req.model_dump())
    attach_continuity_from_dict(params)
    prime_continuity_video_reference_metadata(params, "extend")
    params["video_path"] = _abs_path_from_url(req.video_url)
    vp = Path(params["video_path"])
    if not vp.is_file():
        raise HTTPException(400, "Vídeo de entrada no encontrado. Sube un clip válido primero.")
    if vp.stat().st_size < 1024:
        raise HTTPException(
            400,
            f"El archivo de vídeo parece inválido o vacío ({vp.stat().st_size} bytes). "
            "Usa un MP4 real desde Historial o sube de nuevo.",
        )
    job = await _create_job("extend", req.prompt, params)
    await _dispatch_generation(job["id"], "extend", params, background)
    return JobOut(**job)


@api.post("/generate/motion", response_model=JobOut)
async def generate_motion(req: GenerateMotionRequest, background: BackgroundTasks):
    await _reload_engine_from_db()
    plan_dir = await _orden_del_director(
        "Control de movimiento", req.prompt, 1, has_photo=True,
    )
    if plan_dir.get("ordenes"):
        req.prompt = plan_dir["ordenes"][0]
    params = lora_params.merge_lora_params(req.model_dump())
    params["image_path"] = _abs_path_from_url(req.image_url)
    params["video_path"] = _abs_path_from_url(req.video_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Foto de partida no encontrada. Súbela de nuevo.")
    vp = Path(params["video_path"])
    if not vp.is_file() or vp.stat().st_size < 1024:
        raise HTTPException(400, "Vídeo de movimiento no encontrado o vacío. Sube un MP4 válido.")
    job = await _create_job("motion", req.prompt, params)
    await _dispatch_generation(job["id"], "motion", params, background)
    return JobOut(**job)


@api.get("/illustration-styles")
async def list_illustration_styles():
    """Catálogo Illustration Styles (mapeo a presets Fooocus de ComfyUI-Easy-Use)."""
    from illustration_styles.service import list_styles_for_api

    return list_styles_for_api()


@api.get("/fooocus-styles")
async def list_fooocus_styles():
    """275 estilos de Fooocus (ComfyUI-Easy-Use) con prompt positivo y negativo.
    Cada item: { name, prompt, negative_prompt, name_cn, thumbnail? }
    El frontend puede filtrar por categoría usando el prefijo del nombre.
    """
    import json as _json

    styles_path = Path(__file__).parent / "data" / "fooocus_styles.json"
    if not styles_path.exists():
        # Intentar cargar directamente desde ComfyUI si está disponible
        comfyui_path = Path(r"D:\ComfyUI_Portable\ComfyUI\custom_nodes\ComfyUI-Easy-Use\resources\fooocus_styles.json")
        if comfyui_path.exists():
            return _json.loads(comfyui_path.read_text(encoding="utf-8"))
        raise HTTPException(404, "fooocus_styles.json no encontrado. Instala ComfyUI-Easy-Use o copia el archivo a backend/data/.")
    return _json.loads(styles_path.read_text(encoding="utf-8"))


class UpscaleRequest(BaseModel):
    image_url: str  # URL relativa /static/uploads/xxx o generada /api/jobs/xxx/output
    scale: int = Field(4, ge=2, le=8)
    model: str = "RealESRGAN_x4plus.pth"


@api.post("/upscale", response_model=JobOut)
async def upscale_image(req: UpscaleRequest, background: BackgroundTasks):
    """Upscale 4x de imagen generada con Real-ESRGAN vía ComfyUI."""
    params = {
        "image_path": None,   # se resuelve en engines
        "_upscale_url": req.image_url,
        "_upscale_model": req.model,
        "upscale_model": req.model,
    }

    # Resolver path local a partir de la URL
    if req.image_url.startswith("/static/uploads/"):
        fname = req.image_url.split("/")[-1]
        local = Path(__file__).parent / "static" / "uploads" / fname
        if local.exists():
            params["image_path"] = str(local)
    elif req.image_url.startswith("http://127.0.0.1:8188/view"):
        # ComfyUI output URL → descargar a uploads temporales
        import httpx as _httpx, uuid as _uuid
        try:
            async with _httpx.AsyncClient(timeout=30.0) as cli:
                r = await cli.get(req.image_url)
                r.raise_for_status()
                ext = ".png"
                tmp_name = f"upscale_src_{_uuid.uuid4().hex}{ext}"
                tmp_path = Path(__file__).parent / "static" / "uploads" / tmp_name
                tmp_path.write_bytes(r.content)
                params["image_path"] = str(tmp_path)
        except Exception as e:
            raise HTTPException(400, f"No se pudo descargar la imagen para upscale: {e}")

    if not params.get("image_path"):
        raise HTTPException(400, "No se encontró imagen local para upscale. Sube la imagen primero.")

    job = await _create_job("upscale", req.image_url, params)
    await _dispatch_generation(job["id"], "upscale", params, background)
    return JobOut(**job)


@api.get("/upscale/models")
async def list_upscale_models():
    """Lista modelos de upscale disponibles en ComfyUI."""
    try:
        import httpx as _httpx
        comfyui_url = engines.config.comfyui_url or "http://127.0.0.1:8188"
        async with _httpx.AsyncClient(timeout=8.0) as cli:
            r = await cli.get(f"{comfyui_url}/object_info/UpscaleModelLoader")
            if r.status_code == 200:
                node = r.json().get("UpscaleModelLoader", {})
                models = node.get("input", {}).get("required", {}).get("model_name", [[]])[0]
                return {"models": models if isinstance(models, list) else []}
    except Exception as e:
        logger.warning("No se pudo consultar upscale models: %s", e)
    return {"models": []}


# ──────────────────────────────────────────────────────────────────────────────
# Batch Photo Series
# ──────────────────────────────────────────────────────────────────────────────

from series_batch_engine import (
    brief_wants_bw_photograph as _brief_wants_bw_photograph,
    build_master_prompt as _build_master_prompt,
    build_frame_prompts as _build_frame_prompts,
    make_frame_job_params as _make_frame_job_params,
    apply_photo_engine as _apply_photo_engine,
    save_series as _save_series,
    load_series as _load_series,
    update_series as _update_series,
    list_series as _list_series,
    session_frame_user_prompts as _session_frame_user_prompts,
    klein_frame_request_kwargs as _klein_frame_request_kwargs,
    seed_frame_results as _seed_frame_results,
    series_is_complete as _series_is_complete,
    MAX_SERIES_COUNT,
)


class FrameNote(BaseModel):
    note: str = ""


class PhotoSeriesRequest(BaseModel):
    title: str = "Serie sin título"
    master_brief: str = ""
    mode: Literal["variations", "narrative", "shot_list", "pose_gallery"] = "variations"
    output_count: int = Field(4, ge=1, le=30)
    prompt_mode: Literal["shared", "per_frame"] = "shared"
    continuity_strength: float = Field(0.8, ge=0.0, le=1.0)
    variation_strength: float = Field(0.5, ge=0.0, le=1.0)
    frames: list[FrameNote] = Field(default_factory=list)
    # Referencias (igual que GeneratePhotoRequest)
    subject_refs: list[str] = Field(default_factory=list)
    pose_refs: list[str] = Field(default_factory=list)
    location_refs: list[str] = Field(default_factory=list)
    style_refs: list[str] = Field(default_factory=list)
    style_preset: str = ""
    painting_style_prompt: str = ""
    painting_negative_prompt: str = ""
    fooocus_style_name: str = ""
    color_mode: Literal["color", "bw"] = "color"
    aspect_ratio: str = "1:1"
    lora_name: str = ""
    lora_strength: float = 1.0
    quality_mode: Literal["fast", "quality", "ultra"] = "quality"
    checkpoint: str = ""
    visual_profile: str = "auto"
    allow_auto_privado_routing: bool = False
    # Para integración futura con personajes/director
    character_id: Optional[str] = None
    director_output: Optional[dict] = None
    image_intent: str = "normal"


_VALID_VISUAL_PROFILES = frozenset({
    "auto", "realista", "rapido", "retrato", "referencias",
    "personaje_lora", "privado_local",
})


async def _comfyui_is_reachable() -> bool:
    return await cum.is_reachable(engines.config.comfyui_url, timeout=8.0)


def _comfyui_base_url() -> str:
    return cum.normalize_base(engines.config.comfyui_url)


async def _fetch_comfyui_model_names() -> tuple[list[str], list[str]]:
    """Lista checkpoints y LoRAs instalados en ComfyUI (sin depender de ENGINE_MODE)."""
    import privado_local_routing  # noqa: F401 — disponible para preview

    base = (engines.config.comfyui_url or "http://127.0.0.1:8188").strip().rstrip("/")
    if not base:
        return [], []
    try:
        async with httpx.AsyncClient(timeout=8.0) as cli:
            ck_r = await cli.get(f"{base}/object_info/CheckpointLoaderSimple")
            lo_r = await cli.get(f"{base}/object_info/LoraLoader")
            ck_r.raise_for_status()
            lo_r.raise_for_status()
            ck_data = ck_r.json()
            lo_data = lo_r.json()
            checkpoints = (
                ck_data.get("CheckpointLoaderSimple", {})
                .get("input", {})
                .get("required", {})
                .get("ckpt_name", [[]])[0]
            )
            loras = (
                lo_data.get("LoraLoader", {})
                .get("input", {})
                .get("required", {})
                .get("lora_name", [[]])[0]
            )
            return list(checkpoints or []), list(loras or [])
    except Exception:
        return [], []


def _cloud_error_allows_local_fallback(exc: Exception, params: dict | None = None) -> bool:
    """True cuando el fallo cloud de foto permite intentar ComfyUI local."""
    if params:
        meta = params.get("_photo_meta") or {}
        if (
            params.get("_local_only")
            or (params.get("visual_profile") or "").strip().lower() == "privado_local"
            or meta.get("auto_promoted_privado_local")
            or meta.get("local_refs_mode")
            or _has_visual_refs_in_params(params)
        ):
            return False
        from adult_local_detection import detect_adult_local_intent

        if detect_adult_local_intent(params.get("prompt") or params.get("narrative") or ""):
            return False
    msg = str(exc).lower()
    signals = (
        "402", "403", "429", "503", "depleted", "credit", "quota",
        "rate limit", "hugging face inference", "hf inference", "router.huggingface",
        "timeout", "timed out", "connection", "unavailable", "payment required",
    )
    return any(s in msg for s in signals)


def _comfy_fallback_params(params: dict, cloud_error: Exception) -> dict:
    fb = dict(params)
    fb["_force_comfyui"] = True
    meta = dict(fb.get("_photo_meta") or {})
    meta["engine_fallback"] = "cloud_to_comfyui"
    meta["cloud_error"] = str(cloud_error)[:240]
    fb["_photo_meta"] = meta
    profile = (fb.get("visual_profile") or "auto").strip().lower()
    if not fb.get("_profile_checkpoint_hint"):
        hint_map = {
            "realista": "juggernaut",
            "rapido": "dreamshaper",
            "retrato": "realvis",
            "auto": "juggernaut",
        }
        if profile in hint_map:
            fb["_profile_checkpoint_hint"] = hint_map[profile]
    return fb


async def _finalize_flux_comfy_job(
    job_id: str,
    params: dict,
    result: dict,
    *,
    fallback_note: str = "",
) -> None:
    raw_url = (result.get("image_url") or result.get("video_url") or "").strip()
    pub = ""
    if raw_url:
        try:
            pub = await _publish_generation_asset(job_id, raw_url)
        except Exception as _pub_err:
            logger.warning("flux_image comfyui publish failed: %s", _pub_err)
            pub = raw_url
    final_url = pub or raw_url
    msg = fallback_note or "Listo"
    photo_meta = params.get("_photo_meta") or {}
    warn = (photo_meta.get("privado_local_warning") or "").strip()
    if "no se aplica" in warn.lower():
        warn = ""
    if not warn:
        summary = photo_meta.get("pipeline_summary") or {}
        warn = (summary.get("warning") or "").strip()
    if warn and "AVISO" not in msg:
        msg = f"{msg} · AVISO: {warn}"
    done: dict = {
        "status": "completed",
        "stage": "complete",
        "message": msg,
        "progress": 100,
        "image_url": final_url,
        "thumbnail_url": final_url,
        "video_url": "",
        "engine": (result.get("meta") or {}).get("engine", "local_comfyui"),
    }
    out_params = dict(params)
    if result.get("meta"):
        out_params["flux_meta"] = result["meta"]
    done["params"] = out_params
    await _update_job(job_id, **done)
    if final_url:
        from menu_director import anotar_resultado
        anotar_resultado(job_id, final_url)


async def _require_comfyui(error_code: str, message: str) -> None:
    if not await _comfyui_is_reachable():
        raise HTTPException(
            status_code=422,
            detail={
                "error": error_code,
                "message": message,
                "comfyui_url": (engines.config.comfyui_url or "").strip() or None,
            },
        )


def _clean_generation_prompt(text: str) -> str:
    """Quita placeholders [entre corchetes] que confunden al modelo."""
    import re

    t = re.sub(r"\[[^\]]*\]", " ", text or "")
    return re.sub(r"\s+", " ", t).strip()


def _apply_ref_engine_hints(params: dict, *, has_subject: bool, has_pose: bool) -> None:
    """Motor recomendado para imitación identidad + escena (IP-Adapter)."""
    meta = params.setdefault("_photo_meta", {})
    if params.get("quality_mode") == "fast":
        params["quality_mode"] = "quality"
        meta["quality_bumped_for_refs"] = True
    if not (params.get("checkpoint") or "").strip() and not params.get("_keep_adult_checkpoint"):
        params["_profile_checkpoint_hint"] = "juggernaut"
    if has_subject and has_pose:
        wf = "flux_image_ref_pose.json"
        stack = (
            "SDXL Juggernaut XL v9 · img2img escena · PuLID (cara) · "
            "PLUS cuerpo · ReActor"
        )
    elif has_subject:
        wf = "flux_image_ref.json"
        stack = "SDXL Juggernaut XL v9 · PuLID (tu identidad)"
    elif has_pose:
        wf = "flux_image_pose.json"
        stack = "SDXL Juggernaut XL v9 · img2img de la escena"
    else:
        wf = "flux_image_ref.json"
        stack = "SDXL Juggernaut XL v9 · IP-Adapter"
    meta["engine_stack"] = stack
    meta["workflow_template"] = wf


def _has_visual_refs_in_params(params: dict) -> bool:
    refs = params.get("_photo_refs") or {}
    return bool(
        refs.get("subject") or refs.get("pose") or refs.get("location") or refs.get("style")
    )


def _snap_sdxl_wh(width: int, height: int, long_edge: int = 1024) -> tuple[int, int]:
    w, h = max(1, int(width)), max(1, int(height))
    scale = long_edge / max(w, h)
    nw = max(64, int(round(w * scale / 8.0) * 8))
    nh = max(64, int(round(h * scale / 8.0) * 8))
    return min(nw, 1536), min(nh, 1536)


def _fit_photo_canvas_to_subject_ref(params: dict) -> None:
    """Lienzo 1:1 por defecto: usa la escena a imitar si hay; si no, tu foto."""
    try:
        w = int(params.get("width") or 1024)
        h = int(params.get("height") or 1024)
    except (TypeError, ValueError):
        return
    if (w, h) != (1024, 1024):
        return
    refs_all = params.get("_photo_refs") or {}
    pose_refs = list(refs_all.get("pose") or []) or list(refs_all.get("location") or [])
    subject_refs = list(refs_all.get("subject") or [])
    refs = pose_refs or subject_refs
    from_pose = bool(pose_refs)
    if not refs:
        return
    url = str(refs[0] or "")
    name = url.rsplit("/", 1)[-1]
    if not name or ".." in name:
        return
    src = UPLOAD_DIR / name
    if not src.is_file():
        return
    try:
        from PIL import Image

        with Image.open(src) as im:
            iw, ih = im.size
    except Exception:
        return
    if iw < 16 or ih < 16:
        return
    nw, nh = _snap_sdxl_wh(iw, ih)
    params["width"] = nw
    params["height"] = nh
    params["aspect_ratio"] = f"{nw}:{nh}"
    meta = params.setdefault("_photo_meta", {})
    meta["canvas_from_subject_ref"] = not from_pose
    meta["canvas_from_pose_ref"] = from_pose
    meta["canvas_source"] = f"{iw}x{ih}"
    if (
        not from_pose
        and ih >= iw * 1.12
        and not (params.get("composition_hint") or "").strip()
    ):
        params["composition_hint"] = "full_body"
        meta["composition_from_subject"] = "full_body"
        prompt = (params.get("prompt") or "").strip()
        if prompt and "full body" not in prompt.lower() and "full length" not in prompt.lower():
            params["prompt"] = f"full body shot, full length photo, {prompt}"


async def _apply_local_model_selection(
    params: dict,
    *,
    subject_refs: list,
    pose_refs: list,
    location_refs: list,
    lora_name: str,
) -> None:
    """ComfyUI + modelo local compatible. Nunca cloud. Avisa si no hay checkpoint adulto."""
    import privado_local_routing

    await _require_comfyui(
        "local_refs_requires_comfyui",
        "Referencias y contenido privado requieren ComfyUI activo. "
        "Abre Abrir-Génesis.bat y espera «ComfyUI OK» (ventana ComfyUI · Génesis).",
    )
    params["_force_comfyui"] = True
    params["_local_only"] = True
    meta = params.setdefault("_photo_meta", {})
    meta["cloud_allowed"] = False

    ckpts, loras = await _fetch_comfyui_model_names()
    has_subject = bool(subject_refs)
    has_pose = bool(pose_refs or location_refs)
    lora = (lora_name or params.get("lora_name") or "").strip()
    if has_subject or has_pose:
        _apply_ref_engine_hints(params, has_subject=has_subject, has_pose=has_pose)

    from adult_prompt_boost import adult_action_boost as _adult_scene_text

    scene_text = f"{params.get('prompt') or ''} {params.get('narrative') or ''}"
    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=(params.get("checkpoint") or "").strip(),
        user_lora=lora,
        has_subject=has_subject,
        has_pose=has_pose,
        adult_scene=bool(_adult_scene_text(scene_text)),
    )
    if not resolution.get("checkpoint") and not ckpts:
        raise HTTPException(
            400,
            detail={
                "code": "local_no_checkpoint",
                "message": (
                    "No hay checkpoint SDXL compatible en ComfyUI. "
                    "Instala EpicRealism o Juggernaut XL. No se generará en cloud."
                ),
            },
        )
    privado_local_routing.apply_privado_local_to_params(
        params,
        resolution=resolution,
        has_subject=has_subject,
        has_pose=has_pose,
    )


async def _route_privado_local_profile(
    params: dict,
    *,
    subject_refs: list,
    pose_refs: list,
    location_refs: list,
    lora_name: str,
) -> None:
    """Enruta privado_local: ComfyUI obligatorio, modelo local, nunca cloud."""
    params["visual_profile"] = "privado_local"
    meta = params.setdefault("_photo_meta", {})
    meta["visual_profile"] = "privado_local"
    await _apply_local_model_selection(
        params,
        subject_refs=subject_refs,
        pose_refs=pose_refs,
        location_refs=location_refs,
        lora_name=lora_name,
    )


async def _apply_visual_profile_routing(
    visual_profile: str,
    *,
    subject_refs: list,
    pose_refs: list,
    location_refs: list,
    style_refs: list,
    lora_name: str,
    params: dict,
    allow_auto_privado_routing: bool = False,
) -> None:
    """Aplica reglas de routing por perfil visual (Fase 1). Mutates params in-place."""
    from adult_local_detection import resolve_effective_visual_profile

    has_refs = bool(subject_refs or pose_refs or location_refs or style_refs)
    prompt_text = (params.get("prompt") or params.get("narrative") or "").strip()
    allow_kw = bool(
        allow_auto_privado_routing
        or params.get("allow_auto_privado_routing")
    )

    from adult_local_detection import MEDIOS_ILUSTRACION

    style = (
        params.get("style_preset")
        or (params.get("_photo_meta") or {}).get("style_preset")
        or ""
    ).strip().lower()
    effective, promoted, reason = resolve_effective_visual_profile(
        visual_profile,
        prompt=prompt_text,
        narrative=(params.get("narrative") or "").strip(),
        has_refs=has_refs,
        allow_keyword_promotion=allow_kw,
        local_engine=(engines.config.mode or "").strip() == "local_comfyui",
        keep_medium=style in MEDIOS_ILUSTRACION,
    )
    profile = effective if effective in _VALID_VISUAL_PROFILES else "auto"
    if profile not in _VALID_VISUAL_PROFILES:
        profile = "auto"

    params["visual_profile"] = profile
    meta = params.setdefault("_photo_meta", {})
    meta["visual_profile"] = profile
    meta["visual_profile_requested"] = (visual_profile or "auto").strip().lower()
    if promoted:
        meta["auto_promoted_privado_local"] = True
        meta["privado_local_promotion_reason"] = reason

    lora = (lora_name or params.get("lora_name") or "").strip()

    if profile == "privado_local":
        await _route_privado_local_profile(
            params,
            subject_refs=subject_refs,
            pose_refs=pose_refs,
            location_refs=location_refs,
            lora_name=lora,
        )
        return

    if profile == "personaje_lora":
        if not lora:
            raise HTTPException(
                400,
                detail="El perfil Personaje/LoRA requiere seleccionar un LoRA o personaje con LoRA.",
            )
        await _require_comfyui(
            "personaje_lora_requires_comfyui",
            "Personaje/LoRA requiere ComfyUI local. No se envía a cloud.",
        )
        params["_force_comfyui"] = True
        params["_local_only"] = True
        return

    if profile == "referencias":
        if not has_refs:
            # Chip Referencias sin imágenes → degradar a auto (solo prompt)
            profile = "auto"
            params["visual_profile"] = "auto"
            meta["visual_profile"] = "auto"
            meta["referencias_downgraded"] = "sin_imagenes_referencia"
        else:
            meta["local_refs_mode"] = True
            await _apply_local_model_selection(
                params,
                subject_refs=subject_refs,
                pose_refs=pose_refs,
                location_refs=location_refs,
                lora_name=lora,
            )
            return

    if profile == "retrato":
        if has_refs:
            await _require_comfyui(
                "reference_mode_requires_comfyui",
                "Retrato con referencias requiere ComfyUI local.",
            )
            params["_force_comfyui"] = True
        elif await _comfyui_is_reachable():
            params["_force_comfyui"] = True
            params["_profile_checkpoint_hint"] = "realvis"
            meta["retrato_engine"] = "comfyui_local"
        else:
            meta["retrato_engine"] = "cloud_hf_fallback"
            meta["retrato_note"] = "ComfyUI no disponible — usando motor cloud (sin referencias)."
        return

    if profile == "realista":
        if has_refs:
            await _require_comfyui(
                "reference_mode_requires_comfyui",
                "Realista con referencias requiere ComfyUI local.",
            )
            params["_force_comfyui"] = True
        elif await _comfyui_is_reachable() and engines.config.mode == "local_comfyui":
            params["_force_comfyui"] = True
            params["_profile_checkpoint_hint"] = "juggernaut"
        return

    if profile == "rapido":
        if params.get("quality_mode", "quality") != "ultra":
            params["quality_mode"] = "fast"
        if has_refs:
            await _require_comfyui(
                "reference_mode_requires_comfyui",
                "Rápido con referencias requiere ComfyUI local.",
            )
            params["_force_comfyui"] = True
        elif await _comfyui_is_reachable():
            params["_force_comfyui"] = True
            params["_profile_checkpoint_hint"] = "dreamshaper"
        return

    # auto — refs visuales → local obligatorio (nunca cloud)
    if has_refs:
        meta["local_refs_mode"] = True
        await _apply_local_model_selection(
            params,
            subject_refs=subject_refs,
            pose_refs=pose_refs,
            location_refs=location_refs,
            lora_name=lora,
        )
        return

    # auto sin refs: ComfyUI activo → local (HF agotado / estudio privado)
    if await _comfyui_is_reachable():
        params["_force_comfyui"] = True
        if not params.get("_profile_checkpoint_hint"):
            params["_profile_checkpoint_hint"] = "juggernaut"
        meta["auto_engine"] = "comfyui_local"
        return


async def _assert_comfyui_for_visual_refs(
    subject_refs: list,
    pose_refs: list,
    location_refs: list,
    style_refs: list,
) -> bool:
    """Si hay refs visuales, exige ComfyUI activo. Devuelve True cuando hay refs y ComfyUI responde."""
    has_real_refs = bool(subject_refs or pose_refs or location_refs or style_refs)
    if not has_real_refs:
        return False
    await _require_comfyui(
        "reference_mode_requires_comfyui",
        (
            "Las referencias visuales reales requieren ComfyUI local activo. "
            "Arranca ComfyUI desde el launcher de Génesis o reinicia la aplicación "
            "con ComfyUI habilitado. "
            "Si quieres generar sin referencias, elimina las referencias antes de generar."
        ),
    )
    return True


@api.post("/generate/photo-series")
async def generate_photo_series(req: PhotoSeriesRequest, background: BackgroundTasks):
    """Genera una serie de imágenes con continuidad controlada.

    Modos:
    - variations:       mismo concepto, variaciones de pose/encuadre
    - narrative:        secuencia narrativa, escena a escena
    - shot_list:        lista de planos (general→detalle)
    - pose_gallery:     una generación por cada ref de pose (IP-Adapter ComfyUI)
    """
    STYLE_PROMPT_MAP = {
        "bw": "black and white ink drawing, monochrome illustration",
        "photo_bw": "black and white photograph, monochrome, film grain, realistic photo",
        "charcoal": "charcoal drawing, dark sketch, textured paper, dramatic shadows",
        "engraving": "copper engraving, crosshatch lines, old book illustration",
        "ink_blue": "blue ink etching, indigo monochrome, fine linework, aged paper",
        "cyanotype": "cyanotype print, deep blue monochrome, historic photographic process",
        "vintage": "vintage photograph, sepia tones, film grain, analog",
        "pencil": "pencil sketch, graphite drawing, academic study",
        "fine_art": "oil painting, fine art plate, painted canvas",
        "cinematic": "cinematic photography, film still, anamorphic, color graded",
        "line_art": "clean line art, coloring book style, detailed outline, white background",
        "comic": "inked comic panel, western comic art",
    }
    style_suffix = (
        req.painting_style_prompt.strip()
        or STYLE_PROMPT_MAP.get(req.style_preset, "")
    )
    if _brief_wants_bw_photograph(req.style_preset, req.master_brief):
        style_suffix = "black and white photograph, monochrome, film grain, realistic photo"

    canon_seed = 0
    if req.character_id:
        char_doc = await _get_character_or_404(req.character_id)
        from genesis_canon_personaje import refs_para_generar as _canon_refs
        pack = char_doc.get("canon_pack") or {}
        canon_urls = _canon_refs(pack, maximo=4)
        if not canon_urls:
            canon_urls = [
                u for u in (char_doc.get("image_urls") or [])
                if isinstance(u, str) and u.strip()
            ][:4]
        merged_subjects: list[str] = []
        for url in list(canon_urls) + list(req.subject_refs or []):
            if url and url not in merged_subjects:
                merged_subjects.append(url)
        req.subject_refs = merged_subjects[:5]
        try:
            canon_seed = int(pack.get("semilla") or 0)
        except (TypeError, ValueError):
            canon_seed = 0

    if (req.image_intent or "").strip().lower() == "persona" and not req.subject_refs:
        raise HTTPException(
            400,
            "Para un retrato hace falta la foto de la persona, o elige su canónigo.",
        )

    # Pistas de referencia para el master prompt
    ref_hints: list[str] = []
    if req.subject_refs:
        ref_hints.append(f"{len(req.subject_refs)} subject ref{'s' if len(req.subject_refs)>1 else ''}")
    if req.pose_refs:
        ref_hints.append(f"{len(req.pose_refs)} pose ref{'s' if len(req.pose_refs)>1 else ''}")
    if req.location_refs:
        ref_hints.append(f"{len(req.location_refs)} location ref{'s' if len(req.location_refs)>1 else ''}")
    if req.style_refs:
        ref_hints.append(f"{len(req.style_refs)} style ref{'s' if len(req.style_refs)>1 else ''}")

    routing_params: dict = {
        "quality_mode": req.quality_mode,
        "lora_name": req.lora_name,
        "checkpoint": req.checkpoint,
        "prompt": req.master_brief.strip(),
        "narrative": req.master_brief.strip(),
        "style_preset": req.style_preset,
        "_photo_meta": {},
    }
    await _apply_visual_profile_routing(
        req.visual_profile,
        subject_refs=req.subject_refs,
        pose_refs=req.pose_refs,
        location_refs=req.location_refs,
        style_refs=req.style_refs,
        lora_name=req.lora_name,
        params=routing_params,
        allow_auto_privado_routing=req.allow_auto_privado_routing,
    )

    from adult_prompt_boost import (
        apply_adult_prompt_boost as _series_adult_boost,
        clip_scene_line as _clip_scene_line,
        sequence_beats as _sequence_beats,
        spread_beats as _spread_beats,
        strip_censor_negative as _strip_censor_negative,
    )
    from photo_ref_slots import keep_reference_clothes as _keep_series_clothes
    from series_batch_engine import lora_act_line as _series_lora_act

    _, series_boost = _series_adult_boost(req.master_brief or "")
    keep_series_clothes = _keep_series_clothes(
        prompt_boosted=bool(series_boost) or bool(_series_lora_act(req.lora_name or "")),
        checkpoint=req.checkpoint or "",
        lora_name=req.lora_name or "",
    )
    master_prompt = _build_master_prompt(
        base_brief=req.master_brief,
        style_suffix=style_suffix,
        continuity_strength=req.continuity_strength,
        color_mode=req.color_mode,
        ref_hints=ref_hints,
        has_subject=bool(req.subject_refs),
        lora_name=req.lora_name or "",
        keep_clothes=keep_series_clothes,
    )

    output_count = min(MAX_SERIES_COUNT, max(1, int(req.output_count)))
    frame_pose_refs: list[str] = []
    if req.mode == "pose_gallery":
        if not req.pose_refs:
            raise HTTPException(
                400,
                "El modo Álbum de poses requiere al menos una imagen en Pose/Composición.",
            )
        frame_pose_refs = list(req.pose_refs)
        output_count = min(MAX_SERIES_COUNT, len(frame_pose_refs))

    frame_notes = [f.note for f in req.frames]
    if req.prompt_mode == "per_frame":
        user_prompts = _session_frame_user_prompts(
            req.master_brief, "per_frame", frame_notes, output_count
        )
        if (
            not any((p or "").strip() for p in user_prompts)
            and not req.master_brief.strip()
            and not (req.lora_name or "").strip()
        ):
            raise HTTPException(
                400,
                "Escribe un prompt, o marca un LoRA. Con fotos y LoRA el recuadro puede ir vacío.",
            )
        frame_prompts = [
            _build_master_prompt(
                base_brief=up,
                style_suffix=style_suffix,
                continuity_strength=req.continuity_strength,
                color_mode=req.color_mode,
                ref_hints=ref_hints,
                has_subject=bool(req.subject_refs),
                lora_name=req.lora_name or "",
                keep_clothes=keep_series_clothes,
            )
            + f", [FRAME {i + 1} of {output_count}]"
            for i, up in enumerate(user_prompts)
        ]
    else:
        if (
            not req.master_brief.strip()
            and not any((n or "").strip() for n in frame_notes)
            and not (req.lora_name or "").strip()
        ):
            raise HTTPException(
                400,
                "Escribe el prompt de la sesión, o marca un LoRA. Con fotos y LoRA el recuadro puede ir vacío.",
            )
        frame_prompts = _build_frame_prompts(
            master_prompt=master_prompt,
            mode=req.mode,
            frame_notes=frame_notes,
            variation_strength=req.variation_strength,
            output_count=output_count,
        )
        beats = _sequence_beats(req.master_brief)
        if len(beats) >= 2:
            # Un momento por foto. El párrafo entero en cada imagen mezcla todos los actos.
            frame_prompts = [
                _clip_scene_line(
                    bit,
                    has_subject=bool(req.subject_refs),
                    context=req.master_brief,
                )
                for bit in _spread_beats(beats, output_count)
            ]
        elif series_boost:
            frame_prompts = [
                _clip_scene_line(
                    req.master_brief,
                    has_subject=bool(req.subject_refs),
                )
                for _ in range(output_count)
            ]

    from menu_director import cargar_contexto as _ctx_cargar
    from menu_director import es_continuacion as _ctx_seguir
    from menu_director import texto_de_contexto as _ctx_texto
    ctx_serie = _ctx_cargar()
    seguir_serie = _ctx_seguir(req.master_brief or "") and bool(ctx_serie.get("orden") or ctx_serie.get("frase"))
    if (
        seguir_serie
        and not req.subject_refs
        and (ctx_serie.get("image_url") or "")
        and (req.image_intent or "").strip().lower() in {"", "normal", "persona"}
    ):
        req.subject_refs = [str(ctx_serie["image_url"])]
    menu_foto = {
        "persona": "Fotografía de personas",
        "entorno": "Fotografía de un entorno",
        "x": "Fotografía de intimidad",
    }.get((req.image_intent or "").strip().lower(), "Fotografía")
    plan_dir = await _orden_del_director(
        menu_foto,
        req.master_brief,
        output_count,
        has_photo=bool(req.subject_refs or req.character_id),
        intent=req.image_intent,
        bw=(req.color_mode or "") == "bw",
        contexto=_ctx_texto(ctx_serie) if seguir_serie else "",
        estilo=req.style_preset or "",
    )
    if plan_dir.get("ordenes") and not plan_dir.get("fallback"):
        from menu_director import aplicar_parametros as _aplicar_lectura
        frame_prompts = []
        for orden in plan_dir["ordenes"]:
            borrador = {"prompt": orden, "negative_prompt": "", "_photo_meta": {}}
            _aplicar_lectura(borrador, plan_dir, color_mode=req.color_mode, ancho=0, alto=0)
            frame_prompts.append(borrador["prompt"])
        if (req.image_intent or "").strip().lower() not in {"persona", "entorno", "x"}:
            req.image_intent = plan_dir.get("intento") or req.image_intent
    elif plan_dir.get("fallback") and (req.master_brief or "").strip():
        frame_prompts = [(req.master_brief or "").strip() for _ in range(output_count)]

    series_id = uuid.uuid4().hex
    series_meta = {
        "id": series_id,
        "title": req.title,
        "mode": req.mode,
        "job_type": "flux_image",
        "prompt_mode": req.prompt_mode,
        "output_count": output_count,
        "frame_pose_refs": frame_pose_refs,
        "master_brief": req.master_brief,
        "master_prompt": master_prompt,
        "frame_prompts": frame_prompts,
        "frame_notes": frame_notes,
        "continuity_strength": req.continuity_strength,
        "variation_strength": req.variation_strength,
        "style_preset": req.style_preset,
        "painting_style_prompt": req.painting_style_prompt,
        "painting_negative_prompt": _strip_censor_negative(req.painting_negative_prompt),
        "fooocus_style_name": req.fooocus_style_name,
        "color_mode": req.color_mode,
        "aspect_ratio": req.aspect_ratio,
        "lora_name": req.lora_name,
        "lora_strength": req.lora_strength,
        "quality_mode": req.quality_mode,
        "checkpoint": routing_params.get("checkpoint") or req.checkpoint,
        "visual_profile": routing_params.get("visual_profile", "auto"),
        "allow_auto_privado_routing": req.allow_auto_privado_routing,
        "_force_comfyui": routing_params.get("_force_comfyui", False),
        "_local_only": routing_params.get("_local_only", False),
        "_profile_checkpoint_hint": routing_params.get("_profile_checkpoint_hint", ""),
        "_photo_meta": routing_params.get("_photo_meta", {}),
        "subject_refs": req.subject_refs,
        "pose_refs": req.pose_refs,
        "location_refs": req.location_refs,
        "style_refs": req.style_refs,
        "ref_hints": ref_hints,
        "character_id": req.character_id,
        "image_intent": req.image_intent,
        "director_orders": list(frame_prompts if plan_dir.get("ordenes") and not plan_dir.get("fallback") else []),
        "director_lectura": plan_dir.get("lectura") or {},
        "director_locked": bool(plan_dir.get("ordenes")),
        "director_resumen": plan_dir.get("resumen") or "",
        "director_modelo": plan_dir.get("modelo") or "",
        "director_aviso": plan_dir.get("aviso") or "",
        "director_uso": plan_dir.get("uso") or {},
        "continuity_seed": canon_seed or None,
        "job_ids": [],
        "frame_results": _seed_frame_results(len(frame_prompts)),
        "status": "generating",
        "created_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    }
    _save_series(series_meta)

    # Foto tras foto: lanza una, espera a que salga, luego la siguiente.
    async def _run_series(s_id: str, prompts: list[str], s_meta: dict):
        from series_batch_engine import save_series as _sv
        from series_batch_engine import series_cancel_requested
        job_ids: list[str] = []
        for i, fp in enumerate(prompts):
            if series_cancel_requested(s_id):
                _halt_series(s_meta, i)
                return
            try:
                params = _make_frame_job_params(s_meta, i, fp)
                job = await _create_job("flux_image", fp, params)
                job_ids.append(job["id"])
                s_meta["job_ids"] = job_ids
                s_meta["frame_results"][str(i)] = {"job_id": job["id"], "status": "pending", "image_url": None}
                _sv(s_meta)
                await _dispatch_generation(job["id"], "flux_image", params)
                await _wait_job_terminal(job["id"])
                if series_cancel_requested(s_id):
                    _halt_series(s_meta, i + 1)
                    return
            except Exception as e:
                s_meta["frame_results"][str(i)] = {
                    "job_id": s_meta["frame_results"].get(str(i), {}).get("job_id") or "",
                    "status": "error",
                    "image_url": None,
                    "error": str(getattr(e, "detail", None) or e)[:400],
                }
                _sv(s_meta)

    background.add_task(_run_series, series_id, frame_prompts, series_meta)

    return {
        "series_id": series_id,
        "title": req.title,
        "mode": req.mode,
        "output_count": output_count,
        "frame_count": len(frame_prompts),
        "master_prompt": master_prompt,
        "frame_prompts": frame_prompts,
        "status": "generating",
    }


@api.get("/photo-series/{series_id}")
async def get_photo_series(series_id: str):
    """Metadatos completos de una serie."""
    s = _load_series(series_id)
    if not s:
        raise HTTPException(404, f"Serie {series_id} no encontrada")
    return s


@api.post("/photo-series/{series_id}/cancel")
async def cancel_photo_series(series_id: str):
    """Para la sesión y la foto que esté saliendo ahora."""
    import comfyui_worker as cw

    from series_batch_engine import request_series_cancel

    s = _load_series(series_id)
    if not s:
        raise HTTPException(404, f"Serie {series_id} no encontrada")
    request_series_cancel(series_id)
    active = {"running", "queued", "starting"}
    for fr in (s.get("frame_results") or {}).values():
        job_id = str((fr or {}).get("job_id") or "")
        if not job_id:
            continue
        job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
        if not job or (job.get("status") or "") not in active:
            continue
        where = cw.cancel(job_id)
        if where == "running" or not cw.is_started():
            base = _comfyui_base_url()
            if await cum.is_reachable(base, timeout=5.0):
                await cum.interrupt_running(base)
        await _update_job(
            job_id,
            status="cancelled",
            stage="cancelled",
            message="Cancelado por ti",
            error="",
        )
    _halt_series(s, 0)
    return {"cancelled": True, "series_id": series_id}


@api.get("/photo-series/{series_id}/results")
async def get_photo_series_results(series_id: str):
    """Estado y resultados actualizados de la serie (polling endpoint)."""
    s = _load_series(series_id)
    if not s:
        raise HTTPException(404, f"Serie {series_id} no encontrada")

    # Actualizar estado de cada frame consultando jobs
    frame_results = s.get("frame_results", {})
    any_error = False

    _TERMINAL_OK = ("done", "completed")
    _TERMINAL_FAIL = ("error", "failed", "cancelled")

    for idx_str, fr in frame_results.items():
        job_id = fr.get("job_id")
        if not job_id:
            continue
        job_doc = await db.jobs.find_one({"id": job_id})
        if not job_doc:
            continue
        st = job_doc.get("status", "pending")
        fr["status"] = st
        fr["message"] = job_doc.get("message") or ""
        fr["progress"] = int(job_doc.get("progress") or 0)
        if st in _TERMINAL_OK:
            fr["image_url"] = (
                job_doc.get("image_url")
                or (job_doc.get("result") or {}).get("image_url")
                or job_doc.get("video_url")
                or (job_doc.get("result") or {}).get("video_url")
                or ""
            )
        else:
            # No usar thumbnail: es la foto original y parece que ya salió el resultado.
            fr["image_url"] = None
        if st in _TERMINAL_FAIL:
            any_error = True
            fr["error"] = job_doc.get("error") or job_doc.get("message") or ""

    expected = int(s.get("output_count") or 0) or len(frame_results)
    from series_batch_engine import series_cancel_requested
    if series_cancel_requested(series_id) or s.get("status") == "cancelled":
        s["status"] = "cancelled"
    elif _series_is_complete(frame_results, expected):
        done_count_tmp = sum(1 for fr in frame_results.values() if fr.get("status") in _TERMINAL_OK)
        s["status"] = "error" if (done_count_tmp == 0 and any_error) else "done"
    else:
        s["status"] = "generating"
    s["frame_results"] = frame_results
    _save_series(s)

    done_count = sum(1 for fr in frame_results.values() if fr.get("status") in ("done", "completed"))
    running_idx = None
    running_progress = 0
    running_message = ""
    _busy = ("running", "pending", "queued", "waiting")
    for idx_str, fr in sorted(frame_results.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0):
        st = fr.get("status") or "waiting"
        if st not in _busy:
            continue
        running_idx = int(idx_str) if str(idx_str).isdigit() else None
        running_progress = int(fr.get("progress") or 0)
        if st == "running":
            running_message = fr.get("message") or "Generando…"
        elif st in ("pending", "queued") and fr.get("job_id"):
            running_message = "En cola…"
        else:
            running_message = "Siguiente"
        break
    return {
        "series_id": series_id,
        "title": s.get("title"),
        "mode": s.get("mode"),
        "status": s.get("status", "generating"),
        "done_count": done_count,
        "total_count": int(s.get("output_count") or 0) or len(frame_results),
        "current_index": running_idx,
        "current_progress": running_progress,
        "current_message": running_message,
        "frame_results": frame_results,
        "master_prompt": s.get("master_prompt", ""),
        "director_resumen": s.get("director_resumen") or "",
        "director_modelo": s.get("director_modelo") or "",
        "director_aviso": s.get("director_aviso") or "",
        "director_orden": ((s.get("director_orders") or [""])[:1] or [""])[0],
    }


@api.post("/photo-series/{series_id}/rerun-frame/{frame_index}")
async def rerun_series_frame(series_id: str, frame_index: int, background: BackgroundTasks):
    """Re-genera un frame específico de la serie."""
    s = _load_series(series_id)
    if not s:
        raise HTTPException(404, f"Serie {series_id} no encontrada")
    prompts = s.get("frame_prompts", [])
    if frame_index >= len(prompts):
        raise HTTPException(400, f"Frame {frame_index} fuera de rango (serie tiene {len(prompts)} frames)")
    fp = prompts[frame_index]
    job_type = (s.get("job_type") or "flux_image").strip() or "flux_image"
    if job_type == "klein_edit":
        frame_req = KleinEditRequest(**_klein_frame_request_kwargs(s, frame_index))
        if not frame_req.prompt.strip():
            frame_req.prompt = fp
        params = await _prepare_klein_edit_params(frame_req)
        params["_series_id"] = series_id
        params["_frame_index"] = frame_index
    else:
        params = _make_frame_job_params(s, frame_index, fp)
    job = await _create_job(job_type, fp, params)
    job_ids = s.get("job_ids", [])
    job_ids.append(job["id"])
    s["job_ids"] = job_ids
    s["status"] = "generating"
    s["frame_results"][str(frame_index)] = {"job_id": job["id"], "status": "pending", "image_url": None}
    _save_series(s)
    await _dispatch_generation(job["id"], job_type, params, background)
    return {"job_id": job["id"], "frame_index": frame_index, "status": "pending"}


@api.get("/photo-series")
async def list_photo_series():
    """Lista las últimas 50 series."""
    return {"series": _list_series(50)}


# ── Canónigo de personaje ───────────────────────────────────────────────────
class CanonPersonajeRequest(BaseModel):
    """Hoja de personaje a partir de las fotos que ya hay del personaje."""

    subject_refs: list[str] = Field(default_factory=list)   # vacío = las del personaje
    vistas: list[str] = Field(default_factory=list)         # vacío = las 6 habituales
    estilo: str = "comic"
    semilla: Optional[int] = Field(None, ge=0)
    notas_fisicas: str = ""


class CanonAprobarRequest(BaseModel):
    """Las vistas que el autor da por buenas pasan a ser el canónigo."""

    urls: list[str] = Field(default_factory=list)
    semilla: Optional[int] = Field(None, ge=0)
    estilo: str = ""
    vistas: list[str] = Field(default_factory=list)


@api.get("/canon/catalogo")
async def canon_catalogo():
    """Vistas y estilos disponibles para la hoja de personaje."""
    import genesis_canon_personaje as canon

    loras: list[str] = []
    try:
        modelos = await engines.list_models()
        loras = list(modelos.get("loras") or [])
    except Exception:
        pass
    hoja = canon.lora_hoja_disponible(loras)
    return {
        "vistas": canon.VISTAS,
        "vistas_por_defecto": canon.VISTAS_POR_DEFECTO,
        "estilos": canon.ESTILOS,
        "lora_hoja": hoja,
        "lora_hoja_nota": (
            f"Usaré {hoja.replace('.safetensors', '')} para sacar frente, lateral "
            "y espalda en una sola imagen."
            if hoja else
            "Si dejas una LoRA tipo CharacterSheet o TripleView en "
            "ComfyUI/models/loras, la hoja saldrá además en una sola imagen, que "
            "es lo más fiel. El programa la detecta sola; no hay que configurar nada."
        ),
    }


@api.get("/characters/{character_id}/canon")
async def obtener_canon(character_id: str):
    """Canónigo guardado del personaje, si lo tiene, y la última hoja lanzada."""
    doc = await _get_character_or_404(character_id)
    pack = doc.get("canon_pack") or None
    serie = None
    series_id = (doc.get("canon_series_id") or "").strip()
    if series_id:
        from series_batch_engine import load_series

        serie = load_series(series_id)
    jobs: list[dict] = []
    if series_id:
        cursor = db.jobs.find({"params._series_id": series_id}, {"_id": 0}).sort("created_at", 1)
        jobs = await cursor.to_list(length=40)
    return {
        "character_id": character_id,
        "name": doc.get("name") or "",
        "tiene_canon": bool(pack and (pack.get("urls") or [])),
        "canon": pack,
        "canon_series_id": series_id or None,
        "serie": serie,
        "vistas_generadas": [
            {
                "id": j.get("id"),
                "vista": ((j.get("params") or {}).get("_canon_vista") or ""),
                "status": j.get("status"),
                "image_url": j.get("image_url") or j.get("thumbnail_url") or "",
                "error": j.get("error") or "",
            }
            for j in jobs
        ],
    }


@api.post("/characters/{character_id}/canon")
async def crear_canon(
    character_id: str,
    body: CanonPersonajeRequest,
    background: BackgroundTasks,
):
    """Genera la hoja de personaje: una imagen por vista, misma cara, misma semilla."""
    import genesis_canon_personaje as canon

    doc = await _get_character_or_404(character_id)
    refs = [r for r in (body.subject_refs or []) if r] or list(doc.get("image_urls") or [])
    if not refs:
        raise HTTPException(
            422,
            "Este personaje no tiene ninguna foto. Sube 2 o más imágenes suyas antes "
            "de crear el canónigo: son las que sostienen el parecido.",
        )
    await _require_comfyui(
        "canon_requires_comfyui",
        "La hoja de personaje usa las fotos como referencia y eso necesita ComfyUI "
        "local. Arráncalo desde el launcher de Génesis.",
    )

    loras_instaladas: list[str] = []
    try:
        modelos = await engines.list_models()
        loras_instaladas = list(modelos.get("loras") or [])
    except Exception:
        pass

    plan = canon.plan_canon(
        lora_hoja=canon.lora_hoja_disponible(loras_instaladas),
        nombre=doc.get("name") or "",
        notas_fisicas=(body.notas_fisicas or doc.get("notes_physical") or ""),
        trigger=(doc.get("trigger_word") or "") if doc.get("lora_library_filename") else "",
        estilo=body.estilo,
        vistas=body.vistas,
        refs=refs,
        semilla=body.semilla,
    )

    series_id = uuid.uuid4().hex
    lora = (doc.get("lora_library_filename") or "").strip()
    creados: list[dict] = []
    for vista in plan["vistas"]:
        peticion = GeneratePhotoRequest(
            prompt=vista["prompt"],
            subject_refs=refs[:4],
            painting_negative_prompt=plan["negativo"],
            composition_hint=vista["composition_hint"],
            visual_profile="referencias",
            aspect_ratio="2:3",
            quality_mode="quality",
            lora_name=(vista.get("lora") or lora),
            flux_mode="local",
            series_id=series_id,
            continuity_seed=plan["semilla"],
        )
        job = await generate_photo(peticion, background)
        job_dict = job.model_dump() if hasattr(job, "model_dump") else dict(job)
        await db.jobs.update_one(
            {"id": job_dict["id"]},
            {"$set": {"params._canon_vista": vista["id"],
                      "params._canon_character_id": character_id}},
        )
        creados.append({"job_id": job_dict["id"], "vista": vista["id"], "label": vista["label"]})

    await db.characters.update_one(
        {"id": character_id},
        {"$set": {
            "canon_series_id": series_id,
            "canon_semilla": plan["semilla"],
            "canon_estilo": plan["estilo"],
            "updated_at": now_iso(),
        }},
    )
    return {
        "character_id": character_id,
        "series_id": series_id,
        "semilla": plan["semilla"],
        "estilo": plan["estilo"],
        "lora_hoja": plan.get("lora_hoja") or "",
        "vistas": creados,
        "mensaje": (
            f"{len(creados)} vistas en cola, todas con la misma semilla y tus "
            "fotos como referencia. Cuando acaben, elige las buenas y pulsa "
            "«Guardar canónigo»."
        ),
    }


@api.post("/characters/{character_id}/canon/aprobar")
async def aprobar_canon(character_id: str, body: CanonAprobarRequest):
    """Guarda las vistas buenas como canónigo del personaje."""
    import genesis_canon_personaje as canon

    doc = await _get_character_or_404(character_id)
    if not body.urls:
        raise HTTPException(422, "Elige al menos una vista buena para guardar el canónigo.")
    pack = canon.pack_aprobado(
        urls=body.urls,
        semilla=body.semilla or doc.get("canon_semilla") or 0,
        estilo=body.estilo or doc.get("canon_estilo") or "comic",
        vistas=body.vistas,
        notas_fisicas=doc.get("notes_physical") or "",
        trigger=(doc.get("trigger_word") or ""),
    )
    await db.characters.update_one(
        {"id": character_id},
        {"$set": {"canon_pack": pack, "updated_at": now_iso()}},
    )
    return {
        "character_id": character_id,
        "canon": pack,
        "mensaje": (
            "Canónigo guardado. A partir de ahora, al elegir este personaje en el "
            "asistente se usan estas vistas y esta semilla, así que sale igual."
        ),
    }


class AnalizarFotosRequest(BaseModel):
    """Recortar por partes las fotos de cuerpo entero de un personaje."""

    partes: list[str] = Field(default_factory=list)   # vacío = las habituales
    anadir_al_dataset: bool = True
    lado_minimo: int = Field(160, ge=64, le=1024)


@api.get("/partes-cuerpo/catalogo")
async def partes_cuerpo_catalogo():
    """Partes que sabe recortar y si el detector está instalado."""
    import genesis_partes_cuerpo as pcu

    disponible = pcu.mediapipe_disponible()
    return {
        "partes": [{"id": p["id"], "label": p["label"]} for p in pcu.PARTES],
        "partes_por_defecto": pcu.PARTES_POR_DEFECTO,
        "detector_listo": disponible,
        "nota": (
            "Cada recorte se calcula sobre los puntos del cuerpo detectados en "
            "esa foto, así que vale igual de pie, sentado o de lado."
            if disponible else
            "Falta MediaPipe, que es lo que detecta el cuerpo. Instálalo una vez "
            "con: py -m pip install mediapipe"
        ),
    }


@api.post("/characters/{character_id}/analizar-fotos")
async def analizar_fotos_personaje(character_id: str, body: AnalizarFotosRequest):
    """Analiza las fotos del personaje y recorta cara, torso, manos, piernas…

    Los originales no se tocan: los recortes van a su propia carpeta y, si se
    pide, entran además en el dataset de entrenamiento.
    """
    import genesis_partes_cuerpo as pcu

    doc = await _get_character_or_404(character_id)
    slug = (doc.get("character_slug") or "").strip()
    if not slug:
        raise HTTPException(422, "El personaje no tiene carpeta de dataset.")
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    character_pipeline.ensure_character_tree(root)
    raw = root / "raw"

    # Fotos a analizar: las de la ficha y las que ya hubiera en raw.
    rutas: list[Path] = []
    vistas: set[str] = set()
    for url in (doc.get("image_urls") or []):
        nombre = (url or "").rsplit("/", 1)[-1]
        candidata = UPLOAD_DIR / nombre
        if candidata.is_file() and candidata.name not in vistas:
            vistas.add(candidata.name)
            rutas.append(candidata)
    if raw.is_dir():
        for p in sorted(raw.iterdir()):
            if (
                p.is_file()
                and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
                and p.name not in vistas
            ):
                vistas.add(p.name)
                rutas.append(p)
    if not rutas:
        raise HTTPException(
            422,
            "Este personaje no tiene fotos. Súbele primero las fotografías de "
            "cuerpo entero y vuelve a intentarlo.",
        )

    destino = root / "partes"
    informe = await asyncio.to_thread(
        pcu.analizar_fotos,
        rutas,
        destino,
        partes=body.partes,
        lado_minimo=body.lado_minimo,
    )
    if not informe.get("ok"):
        raise HTTPException(422, informe.get("error", "No se pudo analizar."))

    # Los recortes pueden entrar en el dataset: ayudan a que la LoRA aprenda el detalle.
    anadidos = 0
    if body.anadir_al_dataset:
        for carpeta in sorted(destino.iterdir()):
            if not carpeta.is_dir():
                continue
            for recorte in sorted(carpeta.iterdir()):
                if not recorte.is_file():
                    continue
                final = raw / f"parte_{carpeta.name}_{recorte.name}"
                if not final.exists():
                    shutil.copy2(recorte, final)
                    anadidos += 1

    await _char_update(
        character_id,
        {"last_partes": {
            "fotos": informe["fotos"],
            "recortes": informe["recortes"],
            "por_parte": informe["por_parte"],
            "anadidos_al_dataset": anadidos,
            "cuando": now_iso(),
        }},
    )
    sin_persona = informe.get("sin_persona") or []
    return {
        "character_id": character_id,
        "fotos_analizadas": informe["fotos"],
        "recortes": informe["recortes"],
        "por_parte": informe["por_parte"],
        "sin_persona": sin_persona,
        "anadidos_al_dataset": anadidos,
        "carpeta": informe["carpeta"],
        "mensaje": (
            f"{informe['recortes']} recortes de {informe['fotos']} fotos"
            + (f", {anadidos} metidos en el dataset" if anadidos else "")
            + (f". En {len(sin_persona)} foto(s) no he encontrado a nadie."
               if sin_persona else ".")
        ),
    }


class CanonEntrenarRequest(BaseModel):
    """Del canónigo a la LoRA sin pasos manuales."""

    max_train_steps: int = Field(2000, ge=100, le=100_000)
    model_family: str = Field("sdxl", pattern="^(sd15|sdxl)$")
    repeat: int = Field(50, ge=1, le=999)


@api.post("/characters/{character_id}/canon/entrenar")
async def entrenar_desde_canon(character_id: str, body: CanonEntrenarRequest):
    """Canónigo → dataset → Kohya, de una vez.

    Mete las vistas aprobadas junto a las fotos originales, selecciona todo,
    prepara el árbol de Kohya y lanza el entrenamiento. El usuario no tiene que
    tocar ninguna otra pantalla.
    """
    doc = await _get_character_or_404(character_id)
    pack = doc.get("canon_pack") or {}
    urls = [u for u in (pack.get("urls") or []) if u]
    if not urls:
        raise HTTPException(
            422,
            "Este personaje no tiene canónigo guardado. Genera la hoja de "
            "personaje y guarda las vistas buenas antes de entrenar.",
        )

    slug = (doc.get("character_slug") or "").strip()
    if not slug:
        raise HTTPException(422, "El personaje no tiene carpeta de dataset.")
    root = character_pipeline.character_root(DATASETS_DIR, slug)
    character_pipeline.ensure_character_tree(root)
    raw = root / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    # 1) Las vistas aprobadas entran en raw, junto a las fotos que ya había.
    copiadas = 0
    perdidas: list[str] = []
    for url in urls:
        nombre = (url or "").rsplit("/", 1)[-1]
        origen = UPLOAD_DIR / nombre
        if not origen.is_file():
            perdidas.append(url)
            continue
        destino = raw / f"canon_{nombre}"
        if not destino.exists():
            shutil.copy2(origen, destino)
        copiadas += 1
    if not copiadas:
        raise HTTPException(
            422,
            "No he encontrado en disco las imágenes del canónigo. Vuelve a "
            "generar la hoja de personaje.",
        )

    # 2) Todo lo de raw pasa a selected: canónigo + originales.
    seleccion = character_pipeline.sync_selected_from_raw(raw, root / "selected", None)
    total = character_pipeline.count_images(root / "selected")

    # 3) Árbol de Kohya con el trigger del personaje.
    trigger = (doc.get("trigger_word") or slug).strip()
    prep = character_pipeline.prepare_kohya_train_tree(
        root,
        trigger_word=trigger,
        character_slug=slug,
        character_type=str(doc.get("character_type") or "person"),
        repeat=body.repeat,
        overwrite_captions=False,
    )
    if not prep.get("ok"):
        await _char_update(
            character_id,
            {"status": "error", "error_message": prep.get("error", "prepare")},
        )
        raise HTTPException(400, prep.get("error", "No se pudo preparar el dataset"))
    await _char_update(
        character_id,
        {"status": "dataset_preparado", "error_message": "", "last_prepare": prep},
    )

    # 4) Lanzar Kohya con los valores del personaje.
    aviso = ""
    if total < 10:
        aviso = (
            f"Solo hay {total} imágenes. Con menos de 10 la LoRA aprende peor: "
            "añade más vistas al canónigo o más fotos del personaje si el "
            "parecido no te convence."
        )
    try:
        lanzado = await character_train_lora(
            character_id,
            TrainCharacterLoraBody(
                output_name=f"canon_{slug}",
                max_train_steps=body.max_train_steps,
                model_family=body.model_family,
                network_dim=64 if body.model_family == "sdxl" else 16,
                kohya_repeat=body.repeat,
            ),
        )
    except HTTPException as e:
        detalle = e.detail if isinstance(e.detail, str) else str(e.detail)
        raise HTTPException(
            e.status_code,
            f"El dataset está preparado ({total} imágenes) pero Kohya no ha "
            f"arrancado: {detalle}",
        ) from e

    return {
        "character_id": character_id,
        "imagenes_canon": copiadas,
        "imagenes_totales": total,
        "sin_encontrar": perdidas,
        "seleccion": seleccion,
        "entrenamiento": lanzado,
        "aviso": aviso,
        "mensaje": (
            f"Dataset montado con {total} imágenes (canónigo + fotos originales) "
            "y Kohya en marcha. Cuando termine, la LoRA queda registrada en el "
            "personaje y el asistente la usará sola."
        ),
    }


# ── Asistente Crear ─────────────────────────────────────────────────────────
class CrearPlanRequest(BaseModel):
    """Lo mínimo que el asistente necesita preguntar."""

    objetivo: str = "foto"
    origen: str = "nada"
    prompt: str = ""
    estilo: str = ""
    subject_refs: list[str] = Field(default_factory=list)
    lora_name: str = ""
    usar_lora: str = "auto"      # auto | si | no
    output_count: int = Field(1, ge=1, le=30)
    aspect_ratio: str = "2:3"
    color_mode: str = "color"
    foto_tipo: str = ""
    serie: str = "una"
    pose_refs: list[str] = Field(default_factory=list)
    character_id: str = ""


async def _crear_estado_motor() -> dict:
    """Qué hay encendido y qué modelos hay, para no prometer lo imposible."""
    import genesis_crear_plan as _plan

    comfy_ok = await _comfyui_is_reachable()
    engine_mode = (engines.config.mode or "").strip() or "mock"
    checkpoints: list[str] = []
    loras: list[str] = []
    if engine_mode == "local_comfyui":
        try:
            models = await engines.list_models()
            checkpoints = list(models.get("checkpoints") or [])
            loras = list(models.get("loras") or [])
        except Exception:
            pass
    klein_ready = False
    try:
        import klein_edit as _klein

        klein_ready = bool((_klein.status() or {}).get("ready"))
    except Exception:
        pass

    avisos: list[str] = []
    if comfy_ok and engine_mode != "local_comfyui":
        avisos.append(
            "ComfyUI está respondiendo pero el motor de Génesis está en modo "
            f"«{engine_mode}». Pon ENGINE_MODE=local_comfyui en backend/.env: hasta "
            "entonces no se listan tus modelos ni tus LoRAs."
        )
    if not comfy_ok:
        avisos.append(
            "ComfyUI no responde. Arráncalo desde el launcher de Génesis: sin él no "
            "hay desnudo, ni referencias de cara, ni tus modelos."
        )
    return {
        "comfy_ok": comfy_ok,
        "engine_mode": engine_mode,
        "klein_ready": klein_ready,
        "checkpoints": checkpoints,
        "loras": loras,
        "avisos_motor": avisos,
        "_plan_mod": _plan,
    }


@api.get("/crear/opciones")
async def crear_opciones():
    """Preguntas del asistente + qué está realmente disponible ahora mismo."""
    estado = await _crear_estado_motor()
    plan_mod = estado.pop("_plan_mod")
    personajes = await db.characters.find(
        {}, {"_id": 0, "id": 1, "name": 1, "canon_pack": 1, "image_urls": 1,
             "lora_library_filename": 1}
    ).sort("name", 1).to_list(length=200)
    return {
        "objetivos": plan_mod.OBJETIVOS,
        "origenes": plan_mod.ORIGENES,
        "estilos_ilustracion": plan_mod.ESTILOS_ILUSTRACION,
        "personajes": [
            {
                "id": p.get("id"),
                "nombre": p.get("name") or "",
                "tiene_canon": bool((p.get("canon_pack") or {}).get("urls")),
                "tiene_lora": bool(p.get("lora_library_filename")),
                "fotos": len(p.get("image_urls") or []),
                "miniatura": ((p.get("canon_pack") or {}).get("urls")
                              or p.get("image_urls") or [""])[0],
            }
            for p in personajes
        ],
        "estado": estado,
    }


@api.post("/crear/plan")
async def crear_plan(req: CrearPlanRequest):
    """Devuelve el plan explicado y el body exacto para /api/generate/photo."""
    estado = await _crear_estado_motor()
    plan_mod = estado.pop("_plan_mod")

    personaje = None
    if (req.character_id or "").strip():
        import genesis_canon_personaje as canon

        doc = await db.characters.find_one({"id": req.character_id.strip()}, {"_id": 0})
        if not doc:
            raise HTTPException(404, "Personaje no encontrado")
        pack = doc.get("canon_pack") or {}
        personaje = {
            "nombre": doc.get("name") or "",
            "refs": canon.refs_para_generar(pack),
            "semilla": pack.get("semilla") or doc.get("canon_semilla") or 0,
            "notas": pack.get("notas_fisicas") or doc.get("notes_physical") or "",
            "trigger": pack.get("trigger") or doc.get("trigger_word") or "",
            "lora": doc.get("lora_library_filename") or "",
            "tiene_canon": bool(pack.get("urls")),
        }

    plan = plan_mod.build_plan(
        objetivo=req.objetivo,
        origen=req.origen,
        prompt=req.prompt,
        estilo=req.estilo,
        subject_refs=req.subject_refs,
        pose_refs=req.pose_refs,
        serie=req.serie,
        lora_name=req.lora_name,
        usar_lora=req.usar_lora,
        output_count=req.output_count,
        aspect=req.aspect_ratio,
        color=req.color_mode,
        foto_tipo=req.foto_tipo,
        comfy_ok=estado["comfy_ok"],
        klein_ready=estado["klein_ready"],
        personaje=personaje,
        installed_checkpoints=estado["checkpoints"],
        installed_loras=estado["loras"],
    )
    plan["avisos"] = list(estado["avisos_motor"]) + list(plan.get("avisos") or [])
    plan["estado"] = {k: v for k, v in estado.items() if k != "avisos_motor"}
    return plan


@api.post("/generate/photo", response_model=JobOut)
async def generate_photo(req: GeneratePhotoRequest, background: BackgroundTasks):
    """Crear Fotografía: texto + referencias (sujeto/pose/lugar/estilo) → imagen FLUX.

    Las referencias se convierten en descriptores de prompt enriquecido.
    Cuando IPAdapter esté disponible en ComfyUI, el backend usará ese workflow
    directamente; por ahora enruta a FLUX con prompt aumentado.
    """
    if (req.character_id or "").strip():
        char_doc = await _get_character_or_404(req.character_id)
        from genesis_canon_personaje import refs_para_generar as _canon_refs
        pack = char_doc.get("canon_pack") or {}
        canon_urls = _canon_refs(pack, maximo=4) or [
            u for u in (char_doc.get("image_urls") or [])
            if isinstance(u, str) and u.strip()
        ][:4]
        merged: list[str] = []
        for url in list(canon_urls) + list(req.subject_refs or []):
            if url and url not in merged:
                merged.append(url)
        req.subject_refs = merged[:5]
    user_text_early = _clean_generation_prompt((req.narrative or "").strip() or (req.prompt or "").strip())
    from menu_director import cargar_contexto, es_continuacion, texto_de_contexto
    ctx_prev = cargar_contexto()
    seguir_imagen = es_continuacion(user_text_early) and bool(ctx_prev.get("orden") or ctx_prev.get("frase"))
    if (
        seguir_imagen
        and not req.subject_refs
        and (ctx_prev.get("image_url") or "")
        and (req.image_intent or "").strip().lower() in {"", "normal", "persona"}
    ):
        req.subject_refs = [str(ctx_prev["image_url"])]
    if (req.image_intent or "").strip().lower() == "persona" and not req.subject_refs:
        raise HTTPException(
            400,
            "Para un retrato hace falta la foto de la persona, o elige su canónigo.",
        )
    params = req.model_dump()
    if (req.series_id or "").strip():
        params["_series_id"] = req.series_id.strip()

    # Construir prompt final fusionando narrative + prompt + refs + preset
    from series_batch_engine import compose_photo_prompt as _compose_photo_prompt
    from series_batch_engine import lora_act_line as _lora_act_line

    user_text = _clean_generation_prompt(req.narrative.strip() or req.prompt.strip())
    user_wrote = bool(user_text)
    base = _compose_photo_prompt(user_text, req.lora_name or "")
    if not base and (req.lora_name or "").strip():
        base = "same person as the uploaded photo"
    if not base:
        raise HTTPException(
            400,
            "Escribe un prompt, o marca un LoRA. Con fotos y LoRA el recuadro puede ir vacío.",
        )

    # Prefijo de composición: guía al modelo sin sustituir el prompt del usuario
    _COMPOSITION_PREFIX: dict[str, str] = {
        "portrait":    "portrait photo, headshot,",
        "medium_shot": "medium shot photo, torso and face,",
        "full_body":   "full body shot, full length photo,",
        "product":     "product photo, object centered, clean background,",
        "landscape":   "wide scene photo, environment shot, no face required,",
    }
    hint_raw = (req.composition_hint or "").strip().lower()
    has_scene_refs = bool(req.pose_refs or req.location_refs)
    if user_wrote:
        hint_raw = ""
    if hint_raw == "landscape" and (has_scene_refs or req.subject_refs):
        # «Escena» no debe anular cara/pose ni el acto que pide el usuario
        if req.location_refs:
            base = f"same environment as the location reference, {base}"
        else:
            base = f"full scene, {base}"
    else:
        comp_prefix = _COMPOSITION_PREFIX.get(hint_raw, "")
        if comp_prefix:
            base = f"{comp_prefix} {base}"

    ref_hints: list[str] = []
    if req.subject_refs:
        ref_hints.append(f"{len(req.subject_refs)} subject reference{'s' if len(req.subject_refs)>1 else ''}")
    if req.pose_refs:
        ref_hints.append(f"{len(req.pose_refs)} pose reference{'s' if len(req.pose_refs)>1 else ''}")
    if req.location_refs:
        ref_hints.append(f"{len(req.location_refs)} location reference{'s' if len(req.location_refs)>1 else ''}")
    if req.style_refs:
        ref_hints.append(f"{len(req.style_refs)} style reference{'s' if len(req.style_refs)>1 else ''}")

    STYLE_PROMPT_MAP = {
        "bw": "black and white ink drawing, monochrome illustration",
        "photo_bw": "black and white photograph, monochrome, film grain, realistic photo",
        "charcoal": "charcoal drawing, dark sketch, textured paper, dramatic shadows",
        "engraving": "copper engraving, crosshatch lines, old book illustration, high contrast",
        "ink_blue": "blue ink etching, indigo monochrome, fine linework, aged paper, archival",
        "cyanotype": "cyanotype print, deep blue monochrome, historic photographic process",
        "vintage": "vintage photograph, sepia tones, film grain, analog, faded colors",
        "pencil": "pencil sketch, graphite drawing, academic study, cream paper",
        "fine_art": "oil painting, fine art plate, painted canvas",
        "cinematic": "cinematic photography, film still, anamorphic, color graded",
        "line_art": "clean line art, coloring book style, detailed outline, white background",
        "comic": "inked comic panel, western comic art",
    }
    # painting_style_prompt tiene precedencia — es el prompt artístico completo del catálogo
    style_suffix = (
        req.painting_style_prompt.strip()
        or STYLE_PROMPT_MAP.get(req.style_preset, "")
    )
    if _brief_wants_bw_photograph(req.style_preset, params.get("prompt") or ""):
        style_suffix = "black and white photograph, monochrome, film grain, realistic photo"
    bw_suffix = "black and white, monochrome" if req.color_mode == "bw" else ""

    parts = [base]
    if style_suffix:
        parts.append(style_suffix)
    if bw_suffix and "black and white" not in base.lower() and "monochrome" not in (style_suffix.lower()):
        parts.append(bw_suffix)

    # Negative prompt técnico para calidad fotográfica.
    # Incluye términos de composición para evitar el sesgo natural de SDXL
    # hacia primer plano de cara cuando el usuario no lo pide explícitamente.
    composition_hint = (params.get("composition_hint") or "").strip().lower()
    _composition_neg = ""
    if composition_hint in ("", "libre", "free"):
        # Sin selección explícita: suavizar el sesgo de retrato cerrado
        _composition_neg = (
            "face filling entire frame, extreme close-up face only, "
            "tight face crop, head and shoulders only cropped"
        )
    PHOTO_TECHNICAL_NEG = (
        "wax skin, plastic skin, doll face, overprocessed, uncanny valley, "
        "deformed face, distorted eyes, bad anatomy, fake skin texture, "
        "airbrushed, oversmoothed, low quality, blurry, watermark, text, jpeg artifacts, "
        "different person, generic pretty woman, celebrity lookalike, "
        "holding a camera, photographer, camera in hands, dslr, taking a photograph"
        + (", " + _composition_neg if _composition_neg else "")
    )
    neg_parts = [p for p in [req.painting_negative_prompt, PHOTO_TECHNICAL_NEG] if p]
    merged_negative = ", ".join(neg_parts)

    params["prompt"] = ", ".join(p for p in parts if p)
    from adult_prompt_boost import apply_adult_prompt_boost
    from photo_ref_slots import (
        NUDE_OUTPUT_NEGATIVE,
        identity_follow_weights,
        identity_prompt_lock,
        illustration_intent,
        keep_reference_clothes,
        prepare_illustration_plate,
        resolve_photo_ref_slots,
    )

    from adult_prompt_boost import (
        CENSOR_SHAPE_NEGATIVE,
        adult_action_boost as _adult_action,
        clip_scene_line as _clip_scene_line,
        sequence_beats as _sequence_beats,
        strip_censor_negative as _strip_censor_negative,
    )

    plate = illustration_intent(req.guided_intent)
    act = ""
    adult_action = False
    if plate:
        boost_note = ""
    else:
        boosted, boost_note = apply_adult_prompt_boost(params["prompt"])
        params["prompt"] = boosted
        act = _lora_act_line(req.lora_name or "")
        if act:
            boost_note = boost_note or act
        if user_wrote:
            boost_note = boost_note or user_text
        beats = _sequence_beats(user_text)
        scene_src = beats[0] if beats else user_text
        adult_action = bool(_adult_action(scene_src) or _adult_action(user_text))
        if adult_action:
            # El modelo solo lee unas 75 palabras. La frase corta va delante.
            params["prompt"] = _clip_scene_line(
                scene_src,
                has_subject=bool(req.subject_refs),
                context=user_text,
            )
            merged_negative = _strip_censor_negative(merged_negative)
            if CENSOR_SHAPE_NEGATIVE not in merged_negative:
                merged_negative = ", ".join(
                    p for p in [merged_negative, CENSOR_SHAPE_NEGATIVE] if p
                )
    if req.style_refs and req.pose_refs and req.location_refs:
        params["prompt"] = (
            f"{params['prompt']}, match the artistic look of the style reference"
        )
    menu_foto = {
        "persona": "Fotografía de personas",
        "entorno": "Fotografía de un entorno",
        "x": "Fotografía de intimidad",
    }.get((req.image_intent or "").strip().lower(), "Fotografía")
    plan_dir = await _orden_del_director(
        menu_foto,
        user_text,
        max(1, int(req.output_count or 1)),
        has_photo=bool(req.subject_refs or req.character_id),
        intent=req.image_intent,
        bw=(req.color_mode or "") == "bw",
        contexto=texto_de_contexto(ctx_prev) if seguir_imagen else "",
        estilo=req.style_preset or "",
    )
    if plan_dir.get("ordenes") and not plan_dir.get("fallback"):
        from menu_director import prompt_tras_director
        orden, bloqueada = prompt_tras_director(plan_dir, user_text, params.get("prompt") or "")
        params["prompt"] = orden
        params["director_locked"] = bloqueada
        params.setdefault("_photo_meta", {})
        params["_photo_meta"]["director_resumen"] = plan_dir.get("resumen") or ""
        params["_photo_meta"]["director_modelo"] = plan_dir.get("modelo") or ""
        if (req.image_intent or "").strip().lower() not in {"persona", "entorno", "x"}:
            req.image_intent = plan_dir.get("intento") or req.image_intent
    elif plan_dir.get("fallback"):
        from menu_director import prompt_tras_director
        orden, _bloqueada = prompt_tras_director(plan_dir, user_text, params.get("prompt") or "")
        params["prompt"] = orden
        params["director_locked"] = False
    params["flux_mode"] = req.flux_mode or "hf_api"
    params["width"] = req.width
    params["height"] = req.height
    params["steps"] = req.steps or 0    # 0 = auto por quality_mode en engines.py
    params["cfg"] = req.cfg or 0.0
    params["quality_mode"] = req.quality_mode
    params["checkpoint"] = req.checkpoint or ""
    params["hf_model"] = req.hf_model
    params["illustration_style_id"] = ""
    params["illustration_engine"] = "flux"
    params["negative_prompt"] = merged_negative
    params["_photo_meta"] = {
        "fooocus_style": req.fooocus_style_name,
        "style_preset": req.style_preset,
        "painting_style_prompt_used": bool(req.painting_style_prompt),
        "adult_action_boost": boost_note or "",
        "director_resumen": plan_dir.get("resumen") or "",
        "director_modelo": plan_dir.get("modelo") or "",
        "director_aviso": plan_dir.get("aviso") or "",
        "director_fase": plan_dir.get("fase") or "",
        "director_uso": plan_dir.get("uso") or {},
    }
    if plan_dir.get("ordenes") and not plan_dir.get("fallback"):
        from menu_director import aplicar_parametros as _aplicar_lectura
        _aplicar_lectura(
            params,
            plan_dir,
            color_mode=req.color_mode,
            ancho=req.width,
            alto=req.height,
        )
        if style_suffix:
            orden = (params.get("prompt") or "").strip()
            marca = style_suffix.split(",")[0].strip().lower()
            if marca and marca not in orden.lower():
                params["prompt"] = f"{orden}. {style_suffix}" if orden else style_suffix
    adult_selfie_as_pose = (
        bool(req.subject_refs)
        and not req.pose_refs
        and not adult_action
        and (
            bool(act)
            or any(
                tok in f"{req.lora_name or ''} {req.checkpoint or ''}".lower()
                for tok in ("nsfw", "nude", "nudif", "lustify", "explicito", "naked", "xxx")
            )
        )
    )
    params["_photo_refs"] = {
        "subject": req.subject_refs,
        "pose": [req.subject_refs[0]] if adult_selfie_as_pose else req.pose_refs,
        "location": req.location_refs,
        "style": req.style_refs,
        "hints": ref_hints,
    }
    has_identity_or_scene = bool(
        req.subject_refs or req.pose_refs or req.location_refs or req.style_refs
    )
    if (
        (req.image_engine or "").strip() == "z_image_turbo"
        and has_identity_or_scene
        and "nsfw" in (req.zimage_unet or "").lower()
    ):
        params["_keep_adult_checkpoint"] = True

    # ── ROUTING por perfil visual (Fase 1) ─────────────────────────────────
    await _apply_visual_profile_routing(
        req.visual_profile,
        subject_refs=req.subject_refs,
        pose_refs=req.pose_refs,
        location_refs=req.location_refs,
        style_refs=req.style_refs,
        lora_name=req.lora_name,
        params=params,
        allow_auto_privado_routing=req.allow_auto_privado_routing,
    )

    _fit_photo_canvas_to_subject_ref(params)
    slots = resolve_photo_ref_slots(params.get("_photo_refs") or {})
    follow = identity_follow_weights(
        has_subject=slots["has_subject"],
        has_pose=slots["has_pose"],
        has_style=slots["has_style"],
        action_prompt=bool(boost_note),
    )
    params.update(follow)
    if adult_action and req.subject_refs:
        params["face_detailer"] = False
        params["subject_strength"] = 1.0
    elif adult_selfie_as_pose:
        # La selfie no puede clavar la pose: el LoRA hace el acto y el texto rectifica.
        params["denoise_strength"] = 0.70 if user_wrote else 0.58
        follow["denoise_strength"] = params["denoise_strength"]
    if follow:
        params.setdefault("_photo_meta", {})["identity_follow_weights"] = follow
    keep_clothes = keep_reference_clothes(
        prompt_boosted=bool(boost_note),
        checkpoint=(params.get("checkpoint") or req.checkpoint or ""),
        lora_name=req.lora_name or "",
        image_engine_note=req.zimage_unet or "",
    )
    lock = identity_prompt_lock(
        has_subject=slots["has_subject"],
        has_pose=slots["has_pose"],
        keep_clothes=keep_clothes,
    )
    if plate:
        params["face_detailer"] = False
        params.setdefault("_photo_meta", {})["clothes_not_copied"] = False
    elif not keep_clothes:
        neg_now = (params.get("negative_prompt") or "").strip()
        if NUDE_OUTPUT_NEGATIVE not in neg_now:
            params["negative_prompt"] = ", ".join(
                p for p in [neg_now, NUDE_OUTPUT_NEGATIVE] if p
            )
        params.setdefault("_photo_meta", {})["clothes_not_copied"] = True
    from illustration_catalog import destino_artistico as _destino_artistico
    _dest_arte = _destino_artistico(
        plan_dir.get("lectura") or {},
        f"{user_text} {(req.style_preset or '')}",
        hay_foto=bool(req.subject_refs),
    )
    if _dest_arte and (req.image_intent or "").strip().lower() != "x":
        lock = ""
    if lock and not params.get("director_locked"):
        prompt_now = (params.get("prompt") or "").strip()
        if lock[:40].lower() not in prompt_now.lower():
            params["prompt"] = f"{prompt_now}, {lock}" if prompt_now else lock
        params.setdefault("_photo_meta", {})["identity_prompt_lock"] = True

    if (req.image_engine or "").strip() == "z_image_turbo" and has_identity_or_scene and req.image_intent == "x":
        params["image_engine"] = ""
        params.setdefault("_photo_meta", {})["z_image_skipped"] = (
            "El contenido X usa Lustify. Z-Image es para las fotos normales."
        )
        if "nsfw" in (req.zimage_unet or "").lower():
            params["_keep_adult_checkpoint"] = True
            params.setdefault("_photo_meta", {})["nude_checkpoint_kept"] = True
    elif (req.image_engine or "").strip() == "z_image_turbo":
        import nude_catalog as nude_menu

        zi = nude_menu.z_image_status()
        if not zi.get("installed"):
            detail = zi.get("detail") or "Pulsa Preparar en el menú Nude."
            raise HTTPException(
                422,
                f"Z-Image Turbo aún no está en ComfyUI. {detail}",
            )
        params["image_engine"] = "z_image_turbo"
        params["_force_comfyui"] = True
        params["_local_only"] = True
        params["steps"] = 8
        params["cfg"] = 1.0
        chosen_unet = (req.zimage_unet or "").strip() or nude_menu.active_zimage_unet()
        if not (req.zimage_unet or "").strip():
            params["zimage_unet"] = chosen_unet
        if "nsfw" in chosen_unet.lower():
            stack = "LOCAL · Z-Image NSFW · 8 pasos"
        elif "bf16" in chosen_unet.lower():
            stack = "LOCAL · Z-Image Turbo bf16 · 8 pasos"
        else:
            stack = "LOCAL · Z-Image Turbo int8 · 8 pasos"
        meta = params.setdefault("_photo_meta", {})
        meta["workflow_template"] = "z_image_turbo.json"
        meta["engine_stack"] = stack
        meta["visual_profile"] = "privado_local"
        params["visual_profile"] = "privado_local"

    from adult_local_detection import MEDIOS_ILUSTRACION as _MEDIOS_ILUSTRACION
    _style = (req.style_preset or "").strip().lower()
    _estilo_dibujo = False
    _quiere_tecnica = bool(_dest_arte) and (req.image_intent or "").strip().lower() != "x"
    if _quiere_tecnica and _dest_arte.get("motor") == "sdxl" and not (req.lora_name or "").strip():
        params["lora_name"] = _dest_arte["archivo"]
        params["lora_strength"] = _dest_arte["fuerza"]
        if not (req.checkpoint or "").strip():
            params["checkpoint"] = _dest_arte["checkpoint"]
        params["image_engine"] = ""
        params.pop("zimage_unet", None)
        params["steps"] = 8
        params["cfg"] = 2.0
        _estilo_dibujo = True
        meta_arte = params.setdefault("_photo_meta", {})
        meta_arte["engine_stack"] = f"LOCAL · SDXL · {_dest_arte['etiqueta']}"
        meta_arte["workflow_template"] = _dest_arte["workflow"]
    elif _quiere_tecnica and _dest_arte.get("falta") and not req.subject_refs:
        params.setdefault("_photo_meta", {})["director_lectura_aviso"] = (
            f"No hay un modelo de {_dest_arte['falta']} para crear la lámina desde cero. "
            "Con una fotografía, Kontext sí puede transformarla."
        )
    _apply_photo_engine(
        params,
        intent=req.image_intent,
        has_person=bool(req.subject_refs),
        adult=bool(adult_action),
        illustration=bool(plate) or _style in _MEDIOS_ILUSTRACION or _estilo_dibujo,
    )
    _lora_tec = None
    if _quiere_tecnica and req.subject_refs:
        from illustration_catalog import ajuste_artistico as _ajuste_tec
        _lora_tec = _ajuste_tec(plan_dir.get("lectura") or {}, f"{user_text} {_style}")
    # Sin segunda imagen, Kontext ya cambia el medio. ControlNet con poco denoise
    # deja la fotografía. La estructura y el IPAdapter entran cuando hay estilo.
    _con_estructura = bool(_quiere_tecnica and req.subject_refs and req.style_refs)
    if _con_estructura:
        params["image_engine"] = "arte"
        params["kontext_ref"] = "first"
        params.pop("zimage_unet", None)
        if not (req.checkpoint or "").strip():
            params["checkpoint"] = (_lora_tec or {}).get("checkpoint") or "dreamshaperXL_lightningDPMSDE.safetensors"
        if _lora_tec and _lora_tec.get("archivo") and not (req.lora_name or "").strip():
            params["lora_name"] = _lora_tec["archivo"]
            params["lora_strength"] = _lora_tec["fuerza"]
        params.pop("denoise_strength", None)
        params["steps"] = 8
        params["cfg"] = 2.0
        params["style_strength"] = 0.8 if req.style_refs else 0.0
        orden = (params.get("prompt") or "").strip()
        orden = re.sub(
            r"[^.]*\b(same person|identical face|identical hair|identity reference)\b[^.]*\.?\s*",
            " ",
            orden,
            flags=re.I,
        )
        arranque = _dest_arte.get("arranque") or ""
        if arranque and arranque.lower() not in orden.lower() and "change the photograph" not in orden.lower():
            params["prompt"] = f"{arranque} {orden}".strip()
        else:
            params["prompt"] = orden.strip()
        meta_arte = params.setdefault("_photo_meta", {})
        meta_arte["engine_stack"] = f"LOCAL · SDXL · ControlNet · {_dest_arte['etiqueta']}"
        meta_arte["workflow_template"] = "arte_estructura.json"
        if req.style_refs:
            meta_arte["engine_stack"] += " · IPAdapter"
    elif _quiere_tecnica and _dest_arte.get("motor") == "kontext":
        params["image_engine"] = "kontext"
        params["kontext_ref"] = "first"
        params.pop("zimage_unet", None)
        params["checkpoint"] = ""
        params.pop("lora_name", None)
        params.pop("denoise_strength", None)
        params["steps"] = 20
        params["cfg"] = 1.0
        orden = (params.get("prompt") or "").strip()
        orden = re.sub(
            r"[^.]*\b(same person|identical face|identical hair|identity reference)\b[^.]*\.?\s*",
            " ",
            orden,
            flags=re.I,
        )
        arranque = _dest_arte["arranque"]
        if arranque.lower() not in orden.lower() and "change the photograph" not in orden.lower():
            params["prompt"] = f"{arranque} {orden}".strip()
        else:
            params["prompt"] = orden.strip()
        meta_arte = params.setdefault("_photo_meta", {})
        meta_arte["engine_stack"] = f"LOCAL · FLUX Kontext · {_dest_arte['etiqueta']}"
        meta_arte["workflow_template"] = _dest_arte["workflow"]
    if (params.get("image_engine") or "") in {"z_image_turbo", "kontext", "arte"}:
        params["_force_comfyui"] = True
        params["_local_only"] = True

    attach_continuity_from_dict(params)
    apply_continuity_reference_to_photo_params(params)
    if plate:
        cont = params.get("continuity")
        if not isinstance(cont, dict) or cont.get("seed") is None:
            cont = dict(cont) if isinstance(cont, dict) else {}
            cont["seed"] = random.randint(1, 2**31 - 1)
            params["continuity"] = cont

    def _page_params(index: int, count: int) -> dict:
        p = dict(params)
        cont = p.get("continuity")
        if isinstance(cont, dict):
            cont = dict(cont)
            # Varias imágenes del mismo texto: misma persona, pero no la misma foto.
            semilla = cont.get("seed")
            if index and isinstance(semilla, int) and semilla >= 0:
                cont["seed"] = semilla + index
            p["continuity"] = cont
        p["_batch_index"] = index
        if plate:
            prepare_illustration_plate(p, page_index=index, page_count=count)
        return p

    from menu_director import guardar_contexto as _guardar_ctx

    def _recordar(job_id: str) -> None:
        _guardar_ctx({
            "frase": user_text,
            "orden": params.get("prompt") or "",
            "motor": params.get("image_engine") or params.get("checkpoint") or "",
            "intent": req.image_intent,
            "image_url": "",
            "job_id": job_id,
        })

    # Batch: si output_count > 1 se crean N jobs de la misma serie
    if req.output_count > 1:
        jobs_created = []
        for i in range(req.output_count):
            p = _page_params(i, req.output_count)
            j = await _create_job("flux_image", p["prompt"], p)
            if i == 0:
                _recordar(j["id"])
                aviso = (plan_dir.get("aviso") or "").strip()
                if aviso:
                    j["message"] = aviso
                    await _update_job(j["id"], message=aviso)
            await _dispatch_generation(j["id"], "flux_image", p, background)
            jobs_created.append(j)
        return JobOut(**jobs_created[0])

    if plate:
        params = _page_params(0, 1)
    job = await _create_job("flux_image", params["prompt"], params)
    _recordar(job["id"])
    aviso = (plan_dir.get("aviso") or "").strip()
    if aviso:
        job["message"] = aviso
        await _update_job(job["id"], message=aviso)
    await _dispatch_generation(job["id"], "flux_image", params, background)
    return JobOut(**job)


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
    await _dispatch_generation(job["id"], "flux_image", params, background)
    return JobOut(**job)


_IDENTITY_EDIT_ZONE_DEFAULTS: dict[str, dict] = {
    "face": {"denoise": 0.55, "label": "Rostro"},
    "face_hair": {"denoise": 0.58, "label": "Rostro + pelo"},
    "torso": {"denoise": 0.65, "label": "Torso / cuerpo visible"},
    "full_body": {"denoise": 0.72, "label": "Cuerpo completo"},
}
_IDENTITY_EDIT_MIN_MASK_WHITE_PIXELS = 48


def _analyze_identity_edit_mask_png(raw: bytes) -> dict[str, int]:
    """Cuenta píxeles blancos reales en máscara RGB (blanco = zona a inpaint)."""
    from PIL import Image
    import io

    img = Image.open(io.BytesIO(raw)).convert("RGB")
    white = 0
    black = 0
    for r, g, b in img.getdata():
        if r > 200 and g > 200 and b > 200:
            white += 1
        elif r < 40 and g < 40 and b < 40:
            black += 1
    return {
        "width": img.width,
        "height": img.height,
        "white_pixels": white,
        "black_pixels": black,
        "total_pixels": img.width * img.height,
    }


def _identity_edit_images_too_similar(base_path: Path, output_path: Path) -> tuple[bool, str]:
    """True si el output es prácticamente idéntico a la base (hash o diff extremo)."""
    import hashlib
    from PIL import Image

    if not base_path.is_file() or not output_path.is_file():
        return False, ""
    if base_path.stat().st_size == output_path.stat().st_size:
        h_base = hashlib.sha256(base_path.read_bytes()).hexdigest()
        h_out = hashlib.sha256(output_path.read_bytes()).hexdigest()
        if h_base == h_out:
            return True, "hash_identical"

    try:
        base = Image.open(base_path).convert("RGB")
        out = Image.open(output_path).convert("RGB")
        if base.size != out.size:
            out = out.resize(base.size, Image.Resampling.BILINEAR)
        px_b = list(base.getdata())
        px_o = list(out.getdata())
        if not px_b:
            return False, ""
        close = sum(
            1
            for a, b in zip(px_b, px_o)
            if abs(a[0] - b[0]) <= 3 and abs(a[1] - b[1]) <= 3 and abs(a[2] - b[2]) <= 3
        )
        ratio = close / len(px_b)
        if ratio >= 0.985:
            return True, f"pixel_similarity_{ratio:.4f}"
    except Exception:
        return False, ""
    return False, ""


def _identity_edit_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_edit.json").is_file()


def _identity_face_auto_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_face_auto.json").is_file()


def _identity_face_reactor_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_face_reactor.json").is_file()


def _identity_face_reactor_refine_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_face_reactor_refine.json").is_file()


def _identity_body_edit_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_body_edit.json").is_file()


def _identity_body_zone_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "identity_body_zone_replace.json").is_file()


def _character_evolution_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "character_evolution.json").is_file()


def _character_evolution_subject_workflow_ready() -> bool:
    return (Path(__file__).parent / "workflows" / "character_evolution_subject.json").is_file()


def _age_mirror_segmentation_available() -> bool:
    try:
        import cv2  # noqa: F401
        import identity_face_auto as ifa
        return ifa.face_detector_available()
    except ImportError:
        return False
    except Exception:
        return False


def _resolve_batch_item_settings(source_url: str, settings: dict) -> dict:
    """Por foto: solo enmascarar si hay 2+ caras; en solitario usar foto completa (más fiable)."""
    item_settings = dict(settings or {})
    scope = (item_settings.get("age_mirror_scope") or "full_image").strip()
    if scope != "subject_select":
        return item_settings
    path = Path(_abs_path_from_url(source_url))
    if not path.is_file():
        return item_settings
    try:
        import identity_face_auto as ifa

        faces = ifa.detect_faces_on_image(path).get("faces") or []
        if len(faces) <= 1:
            item_settings = {**item_settings, "age_mirror_scope": "full_image"}
            item_settings.pop("target_face_box", None)
            item_settings["_batch_scope_auto"] = "single_face_full_image"
    except Exception:
        pass
    return item_settings


def _downscale_age_mirror_assets(params: dict) -> None:
    """Reduce píxeles de entrada (SDXL ~O(n²)); acelera mucho en GPU 8 GB."""
    max_side = int(params.get("age_mirror_max_side") or 0)
    if max_side <= 0:
        return
    from PIL import Image

    img_path = Path(params.get("image_path") or "")
    if not img_path.is_file():
        return
    with Image.open(img_path) as im:
        w, h = im.size
        if max(w, h) <= max_side:
            params.setdefault("_photo_meta", {})["generation_size"] = {
                "scaled": False,
                "width": w,
                "height": h,
                "max_side": max_side,
            }
            return
        scale = max_side / max(w, h)
        nw = max(512, (int(w * scale) // 8) * 8)
        nh = max(512, (int(h * scale) // 8) * 8)
        resized = im.convert("RGB").resize((nw, nh), Image.LANCZOS)
        tmp_name = f"age_mirror_work_{uuid.uuid4().hex}{img_path.suffix.lower() or '.jpg'}"
        dest = UPLOAD_DIR / tmp_name
        resized.save(dest, quality=92)
        params["image_path"] = str(dest)
        params["image_url"] = f"/static/uploads/{tmp_name}"
        meta = params.setdefault("_photo_meta", {})
        meta["generation_size"] = {
            "scaled": True,
            "original_width": w,
            "original_height": h,
            "width": nw,
            "height": nh,
            "max_side": max_side,
        }
    mask_path = (params.get("mask_path") or "").strip()
    if mask_path:
        mp = Path(mask_path)
        if mp.is_file():
            with Image.open(mp) as mask_im:
                mask_resized = mask_im.resize((nw, nh), Image.NEAREST)
                mask_name = f"age_mirror_mask_work_{uuid.uuid4().hex}.png"
                mask_dest = UPLOAD_DIR / mask_name
                mask_resized.save(mask_dest)
                params["mask_path"] = str(mask_dest)
                params["mask_url"] = f"/static/uploads/{mask_name}"


def _apply_age_mirror_subject_mask(req: CharacterEvolutionRequest, params: dict) -> None:
    """Genera máscara automática de cuerpo si age_mirror_scope=subject_select."""
    scope = (getattr(req, "age_mirror_scope", None) or "full_image").strip()
    params["age_mirror_scope"] = scope
    if scope != "subject_select":
        return
    if not _character_evolution_subject_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "age_mirror_subject_workflow_missing",
                "message": "Falta workflow character_evolution_subject.json para selección de persona.",
            },
        )
    if not _age_mirror_segmentation_available():
        raise HTTPException(
            422,
            detail={
                "code": "age_mirror_segmentation_unavailable",
                "message": "Contorno automático requiere opencv y detector facial.",
            },
        )
    import age_mirror_subject_mask as amsm

    click_xy = None
    box = req.target_face_box
    if isinstance(box, dict) and box.get("_click_x") is not None:
        click_xy = (float(box["_click_x"]), float(box["_click_y"]))
        box = {k: v for k, v in box.items() if not str(k).startswith("_")}

    try:
        mask_meta = amsm.create_subject_mask(
            Path(params["image_path"]),
            face_index=req.target_face_index,
            target_face_box=box,
            click_xy=click_xy,
            uploads_dir=UPLOAD_DIR,
        )
    except ValueError as e:
        raise HTTPException(
            400,
            detail={"code": "age_mirror_subject_mask_failed", "message": str(e)},
        ) from e
    params["mask_path"] = mask_meta["mask_path"]
    params["mask_url"] = mask_meta["mask_url"]
    params.setdefault("_photo_meta", {})["age_mirror_subject_mask"] = mask_meta


def _build_identity_edit_prompt(req: IdentityEditRequest) -> str:
    if (req.prompt or "").strip():
        return req.prompt.strip()
    parts: list[str] = []
    mode = (req.mask_mode or "face").strip().lower()
    if mode in {"face", "face_hair"}:
        parts.append("same person, same face")
    else:
        parts.append("same person, same body proportions")
    if req.preserve_pose:
        parts.append("same pose")
    if req.preserve_lighting:
        parts.append("same lighting")
    if req.preserve_framing:
        parts.append("same framing")
    parts.extend(["high quality", "detailed", "photorealistic"])
    return ", ".join(parts)


async def _prepare_identity_edit_params(req: IdentityEditRequest) -> dict:
    """Edición manual avanzada: solo rostro/pelo + referencia facial. LOCAL ONLY."""
    if not _identity_edit_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "identity_edit_workflow_missing",
                "message": (
                    "Este modo requiere workflow local identity_edit.json (inpaint + IP-Adapter). "
                    "No se enviará a cloud."
                ),
            },
        )
    if req.mask_mode not in {"face", "face_hair"}:
        raise HTTPException(
            422,
            detail={
                "code": "manual_body_zone_not_allowed",
                "message": (
                    "El modo manual solo admite retoques de rostro/pelo. "
                    "Para torso/cuerpo usa «Editar cuerpo / torso experimental»."
                ),
            },
        )
    if (req.body_ref_url or "").strip():
        raise HTTPException(
            422,
            detail={
                "code": "manual_no_body_ref",
                "message": "El modo manual no admite referencia corporal. Usa el modo corporal experimental.",
            },
        )
    if not (req.subject_ref_url or "").strip():
        raise HTTPException(400, "Se requiere referencia de rostro para retoques manuales.")

    await _require_comfyui(
        "identity_edit_requires_comfyui",
        "Edición manual requiere ComfyUI activo. Abre Abrir-Génesis.bat y espera «ComfyUI OK».",
    )

    import base64

    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen base no encontrada. Sube la foto de nuevo.")

    mask_data = (req.mask_dataurl or "").strip()
    if not mask_data:
        raise HTTPException(400, "Se requiere una máscara sobre la zona a sustituir.")
    if "," in mask_data:
        mask_data = mask_data.split(",", 1)[1]
    try:
        raw = base64.b64decode(mask_data, validate=True)
    except Exception as e:
        raise HTTPException(400, f"Máscara inválida (base64): {e}") from e
    if len(raw) < 256:
        raise HTTPException(
            400,
            f"Máscara demasiado pequeña ({len(raw)} bytes). Pinta la zona a modificar (mín. 256 bytes).",
        )
    mask_name = f"mask_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    mask_path.write_bytes(raw)
    mask_stats = _analyze_identity_edit_mask_png(raw)
    if mask_stats["white_pixels"] < _IDENTITY_EDIT_MIN_MASK_WHITE_PIXELS:
        try:
            mask_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise HTTPException(
            400,
            detail={
                "code": "identity_edit_empty_mask",
                "message": (
                    f"Máscara sin zona blanca suficiente ({mask_stats['white_pixels']} px). "
                    "Pinta la zona a modificar: blanco = editar, negro = conservar."
                ),
                "mask_stats": mask_stats,
            },
        )
    params["mask_path"] = str(mask_path)
    params["mask_url"] = f"/static/uploads/{mask_name}"
    params["mask_stats"] = mask_stats

    zone = _IDENTITY_EDIT_ZONE_DEFAULTS.get(req.mask_mode, _IDENTITY_EDIT_ZONE_DEFAULTS["face"])
    if params.get("denoise_strength") is None:
        params["denoise_strength"] = zone["denoise"]

    params["prompt"] = _build_identity_edit_prompt(req)
    params["subject_strength"] = float(req.identity_strength)
    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    params["quality_mode"] = "quality"

    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "manual_advanced",
        "cloud_allowed": False,
        "workflow_template": "identity_edit.json",
        "mask_mode": req.mask_mode,
        "base_image": req.image_url,
        "subject_ref": (req.subject_ref_url or "").strip() or None,
        "body_ref": None,
        "identity_strength": req.identity_strength,
        "composition_strength": req.composition_strength,
        "preserve_pose": req.preserve_pose,
        "preserve_lighting": req.preserve_lighting,
        "preserve_framing": req.preserve_framing,
        "consent_notice": "Solo imágenes propias o consentidas. Uso local privado.",
    })

    ckpts, loras = await _fetch_comfyui_model_names()
    import privado_local_routing

    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=(req.checkpoint or "").strip(),
        user_lora=(req.lora_name or "").strip(),
        has_subject=True,
        has_pose=False,
    )
    if not resolution.get("checkpoint") and not ckpts:
        raise HTTPException(
            400,
            detail={
                "code": "local_no_checkpoint",
                "message": "No hay checkpoint SDXL en ComfyUI. No se generará en cloud.",
            },
        )
    privado_local_routing.apply_privado_local_to_params(
        params,
        resolution=resolution,
        has_subject=True,
        has_pose=False,
    )
    meta["workflow_template"] = "identity_edit.json"
    meta["engine_stack"] = (
        f"LOCAL · {(resolution.get('checkpoint') or 'SDXL').replace('.safetensors', '')} "
        "· inpaint + IP-Adapter PLUS · imagen base preservada"
    )
    return params


async def _prepare_identity_face_auto_params(req: IdentityFaceAutoRequest) -> dict:
    """Cambio de rostro automático con FaceID + máscara detectada. LOCAL ONLY."""
    import identity_face_auto as ifa

    if not _identity_face_auto_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "identity_face_auto_workflow_missing",
                "message": "Falta workflow identity_face_auto.json. No se enviará a cloud.",
            },
        )

    face_ref = (req.face_ref_url or req.subject_ref_url or "").strip()
    if not face_ref:
        raise HTTPException(400, "Se requiere referencia de rostro (propia/consentida).")

    await _require_comfyui(
        "identity_face_auto_requires_comfyui",
        "Cambio de rostro automático requiere ComfyUI activo.",
    )

    faceid_status = await ifa.check_faceid_operational(engines.config.comfyui_url or "")
    if not faceid_status.get("operational"):
        raise HTTPException(
            422,
            detail={
                "code": "faceid_not_operational",
                "message": (
                    "FaceID fuerte no está operativo. "
                    f"{faceid_status.get('block_reason') or 'Revisa ComfyUI IPAdapter FaceID.'}"
                ),
                "faceid_status": faceid_status,
            },
        )

    if not ifa.face_detector_available():
        raise HTTPException(
            422,
            detail={
                "code": "face_detector_missing",
                "message": (
                    "Detección automática de rostro requiere opencv-python-headless. "
                    "Instala: pip install opencv-python-headless — o usa modo manual avanzado."
                ),
            },
        )

    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen base no encontrada.")

    face_ref_path = _abs_path_from_url(face_ref)
    if not Path(face_ref_path).is_file():
        raise HTTPException(400, "Referencia de rostro no encontrada.")

    sel_method = (req.selection_method or "auto").strip().lower()
    hint_rect = req.target_face_box if sel_method in {"manual_box", "manual_assisted"} else None
    try:
        face_target = ifa.resolve_target_face_index(
            Path(params["image_path"]),
            target_face_box=req.target_face_box,
            selection_method=sel_method,
            input_faces_index=req.input_faces_index or "0",
        )
    except ValueError as e:
        code = "base_face_not_detected_in_region" if hint_rect else "base_face_not_detected"
        raise HTTPException(400, detail={"code": code, "message": str(e)}) from e

    ref_faces = ifa.insightface_face_count(Path(face_ref_path))
    if ref_faces is not None and ref_faces < 1:
        raise HTTPException(
            400,
            detail={
                "code": "face_ref_not_detected",
                "message": (
                    "No se detectó rostro en la referencia. "
                    "Sube una foto con la cara clara y bien iluminada."
                ),
            },
        )

    mask_name = f"mask_auto_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    try:
        mask_stats = ifa.generate_auto_face_mask_png(
            Path(params["image_path"]),
            mask_path,
            hint_rect=hint_rect,
            face_index=int(face_target["input_faces_index"]),
        )
    except ValueError as e:
        raise HTTPException(400, detail={"code": "face_not_detected", "message": str(e)}) from e

    params["input_faces_index"] = face_target["input_faces_index"]
    params["target_face_box"] = face_target.get("target_face_box")
    params["selection_method"] = face_target.get("selection_method") or sel_method

    params["mask_path"] = str(mask_path)
    params["mask_url"] = f"/static/uploads/{mask_name}"
    params["mask_stats"] = mask_stats
    params["face_ref_url"] = face_ref
    params["subject_ref_url"] = face_ref
    if params.get("denoise_strength") is None:
        params["denoise_strength"] = 0.52
    params["prompt"] = (req.prompt or "").strip() or (
        "same person, same pose, same lighting, photorealistic face, natural skin, detailed eyes"
    )
    params["subject_strength"] = float(req.identity_strength)
    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    params["quality_mode"] = "quality"

    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "face_auto",
        "cloud_allowed": False,
        "workflow_template": "identity_face_auto.json",
        "base_image": req.image_url,
        "face_ref": face_ref,
        "identity_strength": req.identity_strength,
        "faceid_enabled": True,
        "node_used": faceid_status.get("node_used") or "IPAdapterFaceID",
        "faceid_status": faceid_status,
        "consent_notice": "Solo imágenes propias o consentidas. Uso local privado.",
        "face_detection": face_target.get("face_detection"),
        "target_face_box": face_target.get("target_face_box"),
        "selection_method": face_target.get("selection_method"),
        "input_faces_index": face_target.get("input_faces_index"),
    })

    ckpts, loras = await _fetch_comfyui_model_names()
    import privado_local_routing

    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=(req.checkpoint or "").strip(),
        user_lora="",
        has_subject=True,
        has_pose=False,
    )
    privado_local_routing.apply_privado_local_to_params(
        params, resolution=resolution, has_subject=True, has_pose=False,
    )
    meta["engine_stack"] = (
        f"LOCAL · {(resolution.get('checkpoint') or 'SDXL').replace('.safetensors', '')} "
        "· auto face mask + IPAdapterFaceID PLUS V2"
    )
    return params


@api.get("/engine/identity-face-auto-preview")
async def identity_face_auto_preview(checkpoint: str = ""):
    """Preview del modo cambio de rostro automático."""
    import identity_face_auto as ifa
    import privado_local_routing

    workflow_ok = _identity_face_auto_workflow_ready()
    comfy_ok = await _comfyui_is_reachable()
    faceid_status = await ifa.check_faceid_operational(engines.config.comfyui_url or "")
    ckpts, loras = await _fetch_comfyui_model_names()
    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=checkpoint.strip(),
        user_lora="",
        has_subject=True,
        has_pose=False,
    )
    return {
        "mode": "face_auto",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": workflow_ok,
        "workflow_template": "identity_face_auto.json" if workflow_ok else None,
        "faceid_operational": faceid_status.get("operational"),
        "faceid_enabled": faceid_status.get("faceid_enabled"),
        "node_used": faceid_status.get("node_used"),
        "faceid_status": faceid_status,
        "face_detector_available": ifa.face_detector_available(),
        "checkpoint": resolution.get("checkpoint") or resolution.get("checkpoint_hint"),
        "warning": resolution.get("warning"),
        "default_denoise": 0.52,
        "mask_required": False,
        "recommended_mode": True,
    }


@api.post("/generate/identity-face-auto", response_model=JobOut)
async def generate_identity_face_auto(req: IdentityFaceAutoRequest, background: BackgroundTasks):
    """Cambiar rostro automáticamente: base + ref facial, sin pintar. LOCAL ONLY."""
    await _reload_engine_from_db()
    print(
        "[IDENTITY_FACE_AUTO] request",
        {"image_url": (req.image_url or "")[:80], "face_ref": bool(req.face_ref_url or req.subject_ref_url)},
        flush=True,
    )
    params = await _prepare_identity_face_auto_params(req)
    job = await _create_job("identity_face_auto", params["prompt"], params)
    await _dispatch_generation(job["id"], "identity_face_auto", params, background)
    return JobOut(**job)


async def _prepare_identity_face_reactor_params(req: IdentityFaceSwapRequest) -> dict:
    """Cambio de rostro real con ReActor. Sin fallback a FaceID. LOCAL ONLY."""
    import identity_face_auto as ifa
    import identity_face_reactor as ifr

    if not _identity_face_reactor_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "identity_face_reactor_workflow_missing",
                "message": "Falta workflow identity_face_reactor.json. No se enviará a cloud.",
            },
        )

    face_ref = (req.face_ref_url or req.subject_ref_url or "").strip()
    if not face_ref:
        raise HTTPException(400, "Se requiere referencia de rostro (propia/consentida).")

    await _require_comfyui(
        "identity_face_swap_requires_comfyui",
        "Cambio de rostro ReActor requiere ComfyUI activo.",
    )

    reactor_status = await ifr.check_reactor_operational(engines.config.comfyui_url or "")
    if not reactor_status.get("operational"):
        raise HTTPException(
            422,
            detail={
                "code": "reactor_not_operational",
                "message": (
                    "ReActor no está operativo. "
                    f"{reactor_status.get('block_reason') or 'Instala ComfyUI-ReActor en custom_nodes.'}"
                ),
                "reactor_status": reactor_status,
            },
        )

    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen base no encontrada.")

    face_ref_path = _abs_path_from_url(face_ref)
    if not Path(face_ref_path).is_file():
        raise HTTPException(400, "Referencia de rostro no encontrada.")

    sel_method = (req.selection_method or "auto").strip().lower()
    hint_rect = req.target_face_box if sel_method in {"manual_box", "manual_assisted"} else None
    try:
        face_target = ifa.resolve_target_face_index(
            Path(params["image_path"]),
            target_face_box=req.target_face_box,
            selection_method=sel_method,
            input_faces_index=req.input_faces_index or "0",
        )
    except ValueError as e:
        code = "base_face_not_detected_in_region" if hint_rect else "base_face_not_detected"
        raise HTTPException(400, detail={"code": code, "message": str(e)}) from e

    ref_faces = ifa.insightface_face_count(Path(face_ref_path))
    if ref_faces is not None and ref_faces < 1:
        raise HTTPException(
            400,
            detail={
                "code": "face_ref_not_detected",
                "message": (
                    "No se detectó rostro en la referencia. "
                    "Sube una foto con la cara clara y bien iluminada."
                ),
            },
        )

    params["input_faces_index"] = face_target["input_faces_index"]
    params["target_face_box"] = face_target.get("target_face_box")
    params["selection_method"] = face_target.get("selection_method") or sel_method
    params["face_ref_url"] = face_ref
    params["subject_ref_url"] = face_ref

    refine_requested = bool(req.refine_face or req.face_restore_enhance)
    refine_status = await ifr.check_reactor_refine_available(engines.config.comfyui_url or "")
    workflow_name = "identity_face_reactor.json"
    if refine_requested:
        if not refine_status.get("refine_available"):
            raise HTTPException(
                422,
                detail={
                    "code": "reactor_refine_not_available",
                    "message": (
                        "Refinado de rostro no disponible. "
                        f"{refine_status.get('block_reason') or 'Instala modelos face restore en ComfyUI.'}"
                    ),
                    "refine_status": refine_status,
                },
            )
        workflow_name = ifr.REFINE_WORKFLOW
        restore_model = refine_status.get("face_restore_model") or ifr.preferred_refine_model()
        params["refine_face"] = True
        params["face_restore_model"] = restore_model
        params["face_restore_visibility"] = ifr.REFINE_FACE_RESTORE_VISIBILITY
        params["codeformer_weight"] = ifr.REFINE_CODEFORMER_WEIGHT
        params["_refine_model"] = restore_model
    else:
        params["refine_face"] = False
        params["face_restore_model"] = "none"

    params["prompt"] = "ReActor face swap"
    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    params["quality_mode"] = "quality"

    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "face_swap_reactor",
        "cloud_allowed": False,
        "local_only": True,
        "workflow_template": workflow_name,
        "workflow": workflow_name,
        "base_image": req.image_url,
        "face_ref": face_ref,
        "node_used": "ReActor",
        "reactor_status": reactor_status,
        "reactor_refine_enabled": refine_requested,
        "face_restore_model": params.get("face_restore_model"),
        "workflow_used": workflow_name,
        "refine_status": refine_status if refine_requested else None,
        "consent_notice": "Solo imágenes propias o consentidas. Uso local privado.",
        "face_detection": face_target.get("face_detection"),
        "target_face_box": face_target.get("target_face_box"),
        "selection_method": face_target.get("selection_method"),
        "input_faces_index": face_target.get("input_faces_index"),
    })
    meta["engine_stack"] = "LOCAL · ReActor Face Swap · inswapper_128.onnx"
    return params


@api.post("/engine/identity-face-detect")
async def identity_face_detect(req: IdentityFaceDetectRequest):
    """Detecta rostro(s) destino en imagen base para preview UI."""
    import identity_face_auto as ifa

    base_path = Path(_abs_path_from_url(req.image_url))
    if not base_path.is_file():
        raise HTTPException(400, "Imagen base no encontrada.")

    sel = (req.selection_method or "auto").strip().lower()
    hint = req.target_face_box if sel in {"manual_box", "manual_assisted"} else None
    try:
        result = ifa.detect_faces_on_image(base_path, hint_rect=hint)
    except ValueError as e:
        raise HTTPException(400, detail={"code": "face_detect_failed", "message": str(e)}) from e
    return result


@api.get("/engine/identity-face-swap-preview")
async def identity_face_swap_preview():
    """Preview del modo cambio de rostro real (ReActor)."""
    import identity_face_reactor as ifr

    workflow_ok = _identity_face_reactor_workflow_ready()
    comfy_ok = await _comfyui_is_reachable()
    reactor_status = await ifr.check_reactor_operational(engines.config.comfyui_url or "")
    refine_status = await ifr.check_reactor_refine_available(engines.config.comfyui_url or "")
    nodes = await ifr.scan_faceswap_nodes(engines.config.comfyui_url or "")
    return {
        "mode": "face_swap_reactor",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": workflow_ok,
        "workflow_template": "identity_face_reactor.json" if workflow_ok else None,
        "refine_workflow_ready": _identity_face_reactor_refine_workflow_ready(),
        "refine_workflow_template": ifr.REFINE_WORKFLOW,
        "reactor_refine_available": refine_status.get("refine_available"),
        "face_restore_models_present": refine_status.get("face_restore_models_present") or [],
        "face_restore_model_default": refine_status.get("face_restore_model"),
        "facedetailer_available": refine_status.get("facedetailer_available"),
        "reactor_operational": reactor_status.get("operational"),
        "reactor_enabled": reactor_status.get("reactor_enabled"),
        "nsfw_filter_disabled": reactor_status.get("nsfw_filter_disabled"),
        "node_used": reactor_status.get("node_used"),
        "reactor_status": reactor_status,
        "faceswap_nodes": nodes,
        "mask_required": False,
        "recommended_mode": reactor_status.get("operational"),
        "install_hint": (
            None
            if reactor_status.get("operational")
            else "ReActor no está instalado. Instálalo para cambio de rostro fuerte."
        ),
    }


@api.post("/generate/identity-face-swap", response_model=JobOut)
async def generate_identity_face_swap(req: IdentityFaceSwapRequest, background: BackgroundTasks):
    """Cambiar rostro con ReActor: base + ref facial. LOCAL ONLY. Sin fallback silencioso."""
    await _reload_engine_from_db()
    print(
        "[IDENTITY_FACE_SWAP] request",
        {"image_url": (req.image_url or "")[:80], "face_ref": bool(req.face_ref_url or req.subject_ref_url)},
        flush=True,
    )
    params = await _prepare_identity_face_reactor_params(req)
    job = await _create_job("identity_face_reactor", params["prompt"], params)
    await _dispatch_generation(job["id"], "identity_face_reactor", params, background)
    return JobOut(**job)


def _build_identity_body_edit_prompt(req: IdentityBodyEditRequest) -> str:
    if (req.prompt or "").strip():
        return req.prompt.strip()
    parts = ["same person, same body proportions, natural skin, photorealistic"]
    if req.preserve_pose:
        parts.append("same pose")
    if req.preserve_lighting:
        parts.append("same lighting")
    parts.append("torso and body only, preserve face unchanged")
    return ", ".join(parts)


async def _prepare_identity_body_edit_params(req: IdentityBodyEditRequest) -> dict:
    """Edición corporal experimental: máscara + ref corporal. Sin ref facial. LOCAL ONLY."""
    if not _identity_body_edit_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "identity_body_edit_workflow_missing",
                "message": "Falta workflow identity_body_edit.json. No se enviará a cloud.",
            },
        )
    if not (req.body_ref_url or "").strip():
        raise HTTPException(400, "Se requiere referencia corporal (propia/consentida).")

    await _require_comfyui(
        "identity_body_edit_requires_comfyui",
        "Edición corporal requiere ComfyUI activo.",
    )

    import base64

    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen base no encontrada.")

    mask_data = (req.mask_dataurl or "").strip()
    if not mask_data:
        raise HTTPException(400, "Se requiere una máscara sobre la zona corporal a modificar.")
    if "," in mask_data:
        mask_data = mask_data.split(",", 1)[1]
    try:
        raw = base64.b64decode(mask_data, validate=True)
    except Exception as e:
        raise HTTPException(400, f"Máscara inválida (base64): {e}") from e
    mask_name = f"mask_body_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    mask_path.write_bytes(raw)
    mask_stats = _analyze_identity_edit_mask_png(raw)
    if mask_stats["white_pixels"] < _IDENTITY_EDIT_MIN_MASK_WHITE_PIXELS:
        mask_path.unlink(missing_ok=True)
        raise HTTPException(
            400,
            detail={
                "code": "identity_body_edit_empty_mask",
                "message": "Máscara corporal insuficiente. Pinta la zona torso/cuerpo a modificar.",
                "mask_stats": mask_stats,
            },
        )
    params["mask_path"] = str(mask_path)
    params["mask_url"] = f"/static/uploads/{mask_name}"
    params["mask_stats"] = mask_stats

    zone = _IDENTITY_EDIT_ZONE_DEFAULTS.get(req.mask_mode, _IDENTITY_EDIT_ZONE_DEFAULTS["torso"])
    if params.get("denoise_strength") is None:
        params["denoise_strength"] = zone["denoise"]

    params["prompt"] = _build_identity_body_edit_prompt(req)
    params["subject_strength"] = float(req.composition_strength)
    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    params["quality_mode"] = "quality"

    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "body_edit",
        "cloud_allowed": False,
        "local_only": True,
        "workflow_template": "identity_body_edit.json",
        "workflow": "identity_body_edit.json",
        "mask_mode": req.mask_mode,
        "base_image": req.image_url,
        "body_ref": req.body_ref_url,
        "subject_ref": None,
        "face_ref": None,
        "node_used": "IPAdapterBody",
        "experimental": True,
        "consent_notice": "Solo imágenes propias o consentidas. Uso local privado.",
    })
    meta["engine_stack"] = "LOCAL · SDXL inpaint + IP-Adapter corporal (sin FaceID facial)"
    return params


def _build_body_zone_prompt(req: IdentityBodyZoneReplaceRequest, part_label: str) -> str:
    if (req.prompt or "").strip():
        return req.prompt.strip()
    parts = [f"same person, seamless {part_label} integration, photorealistic"]
    if req.preserve_pose:
        parts.append("same pose")
    if req.preserve_lighting:
        parts.append("same lighting")
    return ", ".join(parts)


async def _prepare_identity_body_zone_params(req: IdentityBodyZoneReplaceRequest) -> dict:
    """Reemplazar zona corporal con máscara auto + inpaint. LOCAL ONLY."""
    import identity_body_zone as ibz

    if not _identity_body_zone_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "identity_body_zone_workflow_missing",
                "message": "Falta workflow identity_body_zone_replace.json.",
            },
        )

    src = (req.source_image_url or "").strip()
    if not src:
        raise HTTPException(400, "Se requiere imagen fuente de zona.")

    status = await ibz.check_body_zone_operational(engines.config.comfyui_url or "")
    if not status.get("operational"):
        raise HTTPException(
            422,
            detail={
                "code": "body_zone_not_operational",
                "message": status.get("block_reason") or "Reemplazar zona corporal no está operativo.",
                "body_zone_status": status,
            },
        )

    await _require_comfyui(
        "identity_body_zone_requires_comfyui",
        "Reemplazar zona corporal requiere ComfyUI activo.",
    )

    params = req.model_dump()
    base_path = Path(_abs_path_from_url(req.image_url))
    if not base_path.is_file():
        raise HTTPException(400, "Imagen base no encontrada.")
    src_path = Path(_abs_path_from_url(src))
    if not src_path.is_file():
        raise HTTPException(400, "Imagen fuente no encontrada.")

    params["image_path"] = str(base_path)
    manual_rect = req.manual_rect if req.selection_method == "manual_assisted" else None
    mask_name = f"mask_zone_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    try:
        mask_stats = ibz.generate_zone_mask_png(
            base_path,
            req.body_part,
            mask_path,
            manual_rect=manual_rect,
        )
    except ValueError as e:
        raise HTTPException(400, detail={"code": "zone_mask_failed", "message": str(e)}) from e
    except RuntimeError as e:
        raise HTTPException(422, detail={"code": "zone_mask_helper_error", "message": str(e)}) from e

    part_cfg = ibz.BODY_PART_DEFAULTS.get(req.body_part, ibz.BODY_PART_DEFAULTS["torso"])
    params["mask_path"] = str(mask_path)
    params["mask_url"] = f"/static/uploads/{mask_name}"
    params["mask_stats"] = mask_stats
    if params.get("denoise_strength") is None:
        params["denoise_strength"] = part_cfg["denoise"]
    params["subject_strength"] = float(req.composition_strength or part_cfg["composition"])
    params["prompt"] = _build_body_zone_prompt(req, part_cfg["label"])
    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    params["quality_mode"] = "quality"

    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "body_zone_replace",
        "cloud_allowed": False,
        "local_only": True,
        "workflow_template": "identity_body_zone_replace.json",
        "workflow": "identity_body_zone_replace.json",
        "base_image": req.image_url,
        "source_image": src,
        "body_part": req.body_part,
        "target_region": mask_stats.get("bbox"),
        "source_region": None,
        "selection_method": req.selection_method,
        "node_used": "IPAdapterZone",
        "experimental": True,
    })
    meta["engine_stack"] = "LOCAL · zona auto + inpaint + IP-Adapter (sin FaceID global)"
    return params


@api.get("/engine/identity-body-zone-preview")
async def identity_body_zone_preview(body_part: str = "torso"):
    """Preview del modo Reemplazar zona corporal."""
    import identity_body_zone as ibz

    status = await ibz.check_body_zone_operational(engines.config.comfyui_url or "")
    comfy_ok = await _comfyui_is_reachable()
    part_cfg = ibz.BODY_PART_DEFAULTS.get(body_part, ibz.BODY_PART_DEFAULTS["torso"])
    return {
        "mode": "body_zone_replace",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": _identity_body_zone_workflow_ready(),
        "workflow_template": "identity_body_zone_replace.json",
        "body_zone_operational": status.get("operational"),
        "body_zone_status": status,
        "body_parts": list(ibz.BODY_PARTS),
        "selection_methods": list(ibz.SELECTION_METHODS),
        "body_part": body_part,
        "part_label": part_cfg["label"],
        "default_denoise": part_cfg["denoise"],
        "mask_required": False,
        "mask_auto_primary": True,
        "manual_brush_optional": True,
        "warning": "Experimental. Selección automática por defecto; manual asistido con rectángulo.",
    }


@api.post("/engine/identity-body-zone-mask-preview")
async def identity_body_zone_mask_preview(req: IdentityBodyZoneMaskPreviewRequest):
    """Devuelve máscara auto de zona para previsualización en UI."""
    import base64
    import identity_body_zone as ibz

    base_path = Path(_abs_path_from_url(req.image_url))
    if not base_path.is_file():
        raise HTTPException(400, "Imagen base no encontrada.")
    mask_name = f"mask_zone_preview_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    manual_rect = req.manual_rect if req.selection_method == "manual_assisted" else None
    try:
        stats = ibz.generate_zone_mask_png(
            base_path, req.body_part, mask_path, manual_rect=manual_rect,
        )
    except ValueError as e:
        raise HTTPException(400, detail={"code": "zone_mask_failed", "message": str(e)}) from e
    raw = mask_path.read_bytes()
    return {
        "mask_url": f"/static/uploads/{mask_name}",
        "mask_dataurl": "data:image/png;base64," + base64.b64encode(raw).decode(),
        "mask_stats": stats,
        "body_part": req.body_part,
        "selection_method": req.selection_method,
    }


@api.post("/generate/identity-body-zone-replace", response_model=JobOut)
async def generate_identity_body_zone_replace(
    req: IdentityBodyZoneReplaceRequest,
    background: BackgroundTasks,
):
    """Reemplazar zona corporal: base + fuente + parte. LOCAL ONLY."""
    await _reload_engine_from_db()
    print(
        "[IDENTITY_BODY_ZONE] request",
        {
            "image_url": (req.image_url or "")[:80],
            "source": bool(req.source_image_url),
            "body_part": req.body_part,
            "selection": req.selection_method,
        },
        flush=True,
    )
    params = await _prepare_identity_body_zone_params(req)
    job = await _create_job("identity_body_zone_replace", params["prompt"], params)
    await _dispatch_generation(job["id"], "identity_body_zone_replace", params, background)
    return JobOut(**job)


@api.get("/engine/identity-body-edit-preview")
async def identity_body_edit_preview(mask_mode: str = "torso", checkpoint: str = ""):
    """Preview del modo edición corporal experimental."""
    import privado_local_routing

    workflow_ok = _identity_body_edit_workflow_ready()
    comfy_ok = await _comfyui_is_reachable()
    ckpts, loras = await _fetch_comfyui_model_names()
    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=checkpoint.strip(),
        user_lora="",
        has_subject=False,
        has_pose=False,
    )
    zone = _IDENTITY_EDIT_ZONE_DEFAULTS.get(mask_mode, _IDENTITY_EDIT_ZONE_DEFAULTS["torso"])
    return {
        "mode": "body_edit",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": workflow_ok,
        "workflow_template": "identity_body_edit.json" if workflow_ok else None,
        "experimental": True,
        "mask_required": True,
        "face_ref_allowed": False,
        "mask_mode": mask_mode,
        "zone_label": zone["label"],
        "default_denoise": zone["denoise"],
        "checkpoint": resolution.get("checkpoint") or resolution.get("checkpoint_hint"),
        "warning": "Modo experimental. Puede requerir retoques. No usa referencia facial.",
        "recommended_mode": False,
    }


@api.post("/generate/identity-body-edit", response_model=JobOut)
async def generate_identity_body_edit(req: IdentityBodyEditRequest, background: BackgroundTasks):
    """Edición corporal experimental: máscara + ref corporal. LOCAL ONLY."""
    await _reload_engine_from_db()
    print(
        "[IDENTITY_BODY_EDIT] request",
        {"image_url": (req.image_url or "")[:80], "body_ref": bool(req.body_ref_url), "mask_mode": req.mask_mode},
        flush=True,
    )
    params = await _prepare_identity_body_edit_params(req)
    job = await _create_job("identity_body_edit", params["prompt"], params)
    await _dispatch_generation(job["id"], "identity_body_edit", params, background)
    return JobOut(**job)


@api.get("/klein-edit/status")
async def klein_edit_status():
    import klein_edit

    return {**klein_edit.status(), "comfyui_reachable": await _comfyui_is_reachable()}


async def _prepare_klein_edit_params(req: KleinEditRequest, *, require_comfy: bool = True) -> dict:
    """Valida la petición de Klein y construye params de un job."""
    import act_engine_router
    import klein_edit

    await _reload_engine_from_db()
    st = klein_edit.status()
    if req.act not in klein_edit.ACTS:
        raise HTTPException(400, "Ese acto no existe.")
    if req.partner not in klein_edit.PARTNERS:
        raise HTTPException(400, "Esa pareja no existe.")
    user_text = req.prompt.strip()
    blocked = act_engine_router.animal_sex_blocked(user_text)
    if blocked:
        raise HTTPException(400, blocked)
    act = req.act
    pairing = klein_edit.normalize_pairing(req.pairing or "", act)
    act, pairing = act_engine_router.apply_text_to_act_pairing(act, pairing, user_text)
    allowed = klein_edit.act_pairings(act)
    if pairing not in allowed:
        if user_text:
            pairing = allowed[0]
        elif req.pairing.strip():
            raise HTTPException(400, "Ese acto no va con este tipo de pareja.")
    partner = req.partner
    inferred_p = act_engine_router.infer_partner(user_text, act)
    if inferred_p and inferred_p in klein_edit.PARTNERS:
        partner = inferred_p
    remote_hf = bool(req.remote_hf)
    route = act_engine_router.resolve(
        act, klein_ready=bool(st.get("ready")), text=user_text, keep_person=True
    )
    if (not remote_hf) and route["engine"] == "klein" and not st["ready"]:
        raise HTTPException(
            422,
            detail={
                "code": "klein_edit_models_missing",
                "message": "Faltan ficheros de Klein: " + ", ".join(st["missing"])
                + ". Se están descargando con D:\\AI_MODELS\\descargar_klein.ps1.",
            },
        )
    if require_comfy and not remote_hf:
        await _require_comfyui("klein_edit_requires_comfyui", "Tu foto + texto necesita ComfyUI local abierto.")
    import identity_pack

    identity_urls = identity_pack.collect_identity_urls(req.image_url, list(req.identity_urls or []))
    identity_paths = identity_pack.resolve_identity_paths(identity_urls, _abs_path_from_url)
    if not identity_paths:
        raise HTTPException(400, "No encuentro tu foto. Súbela otra vez.")
    image_path = identity_paths[0]
    face_path = identity_pack.pick_best_identity_path(identity_paths) or image_path
    partner_urls = identity_pack.collect_identity_urls(
        req.guide_url, list(req.partner_urls or [])
    )
    partner_paths = identity_pack.resolve_identity_paths(partner_urls, _abs_path_from_url)
    if (req.guide_url.strip() or req.partner_urls) and not partner_paths:
        raise HTTPException(400, "No encuentro la foto de abajo. Súbela otra vez.")
    partner_plan = identity_pack.partner_reference_plan(partner_paths)
    guide_path = partner_plan["primary"]
    pair_info = klein_edit.pairing_row(pairing, act)
    if act == "libre" and len(user_text) < 2 and not guide_path:
        raise HTTPException(400, "Sube la foto de abajo o escribe qué quieres cambiar.")
    anatomy_path = ""
    if req.anatomy_url.strip():
        anatomy_path = _abs_path_from_url(req.anatomy_url.strip())
        if not Path(anatomy_path).is_file():
            raise HTTPException(400, "No encuentro la referencia anatómica. Súbela otra vez.")
    klein_local = (not remote_hf) and route["engine"] == "klein"
    identity_sheet_path = ""
    if klein_local and len(identity_paths) > 1:
        made_sheet = identity_pack.make_identity_sheet(identity_paths)
        if made_sheet:
            identity_sheet_path = str(made_sheet)
    extra_identity = (
        [identity_sheet_path]
        if identity_sheet_path
        else identity_pack.extra_klein_identity_paths(identity_paths, image_path)
    )
    identity_slots = 1 + len(extra_identity)
    identity_photo_count = len(identity_paths) if identity_sheet_path else identity_slots
    params = {
        "image_url": identity_urls[0],
        "identity_urls": identity_urls,
        "image_path": image_path,
        "identity_paths": identity_paths,
        "identity_extra_paths": extra_identity,
        "identity_sheet": bool(identity_sheet_path),
        "face_path": face_path,
        "guide_url": partner_urls[0] if partner_urls else "",
        "guide_path": guide_path,
        "partner_urls": partner_urls,
        "partner_sheet_path": partner_plan["sheet"],
        "partner_count": partner_plan["count"],
        "anatomy_url": req.anatomy_url.strip(),
        "anatomy_path": anatomy_path,
        "user_prompt": user_text,
        "prompt": klein_edit.build_prompt(
            user_text,
            act,
            has_guide=bool(guide_path),
            has_anatomy=bool(anatomy_path),
            partner=partner,
            pene_size=req.pene_size,
            role=req.role,
            identity_count=identity_slots,
            identity_photo_count=identity_photo_count,
            identity_sheet=bool(identity_sheet_path),
            partner_count=partner_plan["count"],
            pairing=pairing,
            nipple_size=req.nipple_size,
            nipple_points=req.nipple_points,
        ),
        "act": act,
        "pairing": pairing,
        "partner": partner,
        "pene_size": req.pene_size,
        "nipple_size": req.nipple_size,
        "nipple_points": klein_edit.clamp_nipple_points(req.nipple_points),
        "role": req.role,
        "quality": req.quality,
        "_force_comfyui": not remote_hf,
        "_local_only": not remote_hf,
        "_lock_face_after": (not remote_hf) and (
            klein_edit.should_lock_face(
                {"guide_path": guide_path, "act": act, "pairing": pairing}
            )
            or (pairing == "yo" and len(identity_paths) >= 2)
            or act == "crece_pezones"
        ),
    }
    if remote_hf:
        params["_remote_engine"] = "qwen21_hf"
        return params
    if route["engine"] != "klein":
        flux = act_engine_router.build_flux_params(
            req=req,
            choice=route,
            image_path=image_path,
            guide_path=guide_path,
            prompt=params["prompt"],
            anatomy_path=anatomy_path,
        )
        flux["face_path"] = face_path
        flux["pairing"] = pairing
        flux["partner"] = partner
        flux["identity_urls"] = identity_urls
        flux["identity_paths"] = identity_paths
        flux["identity_extra_paths"] = extra_identity
        if len(identity_paths) >= 2:
            flux["_lock_face_after"] = True
        params = flux
    elif klein_edit.pairing_row(pairing, act)["bottom_role"] == "partner":
        lock_user, lock_other = klein_edit.edit_face_locks(
            pairing, act, guide=bool(guide_path)
        )
        params["_lock_face_after"] = lock_user
        params["_lock_second_face"] = lock_other
    return params


@api.post("/generate/klein-edit", response_model=JobOut)
async def generate_klein_edit(req: KleinEditRequest, background: BackgroundTasks):
    """Tu foto + texto. Klein local por defecto; Hugging Face solo si remote_hf."""
    params = await _prepare_klein_edit_params(req)
    job = await _create_job("klein_edit", req.prompt.strip(), params)
    await _dispatch_generation(job["id"], "klein_edit", params, background)
    return JobOut(**job)


@api.post("/generate/klein-edit-series")
async def generate_klein_edit_series(req: KleinEditSeriesRequest, background: BackgroundTasks):
    """Sesión de fotos Klein: misma cara, 2–30 imágenes, una detrás de otra."""
    count = min(MAX_SERIES_COUNT, max(2, int(req.output_count)))
    frame_notes = [str(x or "") for x in (req.frames or [])]
    user_prompts = _session_frame_user_prompts(
        req.prompt, req.prompt_mode, frame_notes, count
    )
    if req.prompt_mode == "per_frame" and not any(p.strip() for p in user_prompts) and not req.prompt.strip() and not req.guide_url.strip():
        raise HTTPException(400, "Escribe un prompt por foto, o un prompt común para toda la sesión.")
    import identity_pack

    probe = next((p for p in user_prompts if (p or "").strip()), req.prompt)
    first = KleinEditRequest(
        image_url=req.image_url,
        identity_urls=list(req.identity_urls or []),
        guide_url=req.guide_url,
        partner_urls=list(req.partner_urls or []),
        anatomy_url=req.anatomy_url,
        prompt=probe,
        act=req.act if req.prompt_mode != "per_frame" else "libre",
        pairing=req.pairing,
        partner=req.partner,
        pene_size=req.pene_size,
        nipple_size=req.nipple_size,
        nipple_points=req.nipple_points,
        role=req.role,
        quality=req.quality,
        remote_hf=req.remote_hf,
    )
    await _prepare_klein_edit_params(first)

    import klein_edit as _klein_acts
    from adult_prompt_boost import spread_beats as _spread_acts

    act_ids = _klein_acts.listed_act_ids(req.prompt)
    frame_acts = _spread_acts(act_ids, count) if len(act_ids) >= 2 else []

    series_id = uuid.uuid4().hex
    series_meta = {
        "id": series_id,
        "title": (req.title or "").strip() or "Sesión",
        "mode": "session",
        "job_type": "klein_edit",
        "prompt_mode": req.prompt_mode,
        "output_count": count,
        "master_brief": req.prompt.strip(),
        "frame_user_prompts": user_prompts,
        "frame_prompts": user_prompts,
        "frame_notes": frame_notes,
        "frame_acts": frame_acts,
        "klein_base": {
            "image_url": req.image_url,
            "identity_urls": list(req.identity_urls or []),
            "guide_url": req.guide_url.strip(),
            "partner_urls": list(req.partner_urls or []),
            "anatomy_url": req.anatomy_url.strip(),
            "act": req.act,
            "pairing": req.pairing,
            "partner": req.partner,
            "pene_size": req.pene_size,
            "nipple_size": req.nipple_size,
            "nipple_points": list(req.nipple_points or []),
            "role": req.role,
            "quality": req.quality,
            "remote_hf": bool(req.remote_hf),
        },
        "subject_refs": identity_pack.collect_identity_urls(req.image_url, list(req.identity_urls or [])),
        "pose_refs": [req.guide_url.strip()] if req.guide_url.strip() else [],
        "job_ids": [],
        "frame_results": _seed_frame_results(count),
        "status": "generating",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_series(series_meta)

    async def _run_klein_series(s_meta: dict, prompts: list[str]):
        from series_batch_engine import save_series as _sv
        from series_batch_engine import series_cancel_requested

        job_ids: list[str] = []
        for i, up in enumerate(prompts):
            if series_cancel_requested(s_meta["id"]):
                _halt_series(s_meta, i)
                return
            try:
                kw = _klein_frame_request_kwargs(s_meta, i)
                if not str(kw.get("prompt") or "").strip():
                    kw["prompt"] = up
                frame_req = KleinEditRequest(**kw)
                params = await _prepare_klein_edit_params(frame_req, require_comfy=(i == 0))
                params["_series_id"] = s_meta["id"]
                params["_frame_index"] = i
                job = await _create_job("klein_edit", up, params)
                job_ids.append(job["id"])
                s_meta["job_ids"] = job_ids
                s_meta["frame_results"][str(i)] = {"job_id": job["id"], "status": "pending", "image_url": None}
                _sv(s_meta)
                await _dispatch_generation(job["id"], "klein_edit", params)
                await _wait_job_terminal(job["id"])
                if series_cancel_requested(s_meta["id"]):
                    _halt_series(s_meta, i + 1)
                    return
            except Exception as e:
                detail = getattr(e, "detail", None)
                if isinstance(detail, dict):
                    msg = str(detail.get("message") or detail)
                else:
                    msg = str(detail or e)
                s_meta["frame_results"][str(i)] = {
                    "job_id": (s_meta.get("frame_results") or {}).get(str(i), {}).get("job_id") or "",
                    "status": "error",
                    "image_url": None,
                    "error": msg[:400],
                }
                _sv(s_meta)

    background.add_task(_run_klein_series, series_meta, user_prompts)
    return {
        "series_id": series_id,
        "title": series_meta["title"],
        "mode": "session",
        "output_count": count,
        "frame_count": count,
        "frame_prompts": user_prompts,
        "status": "generating",
    }


async def _prepare_character_evolution_params(req: CharacterEvolutionRequest) -> dict:
    """Evolución de personaje adulto — img2img local. LOCAL ONLY."""
    import character_evolution as cev

    if not _character_evolution_workflow_ready():
        raise HTTPException(
            422,
            detail={
                "code": "character_evolution_workflow_missing",
                "message": "Falta workflow character_evolution.json. No se enviará a cloud.",
            },
        )

    await _require_comfyui(
        "character_evolution_requires_comfyui",
        "Evolución de personaje requiere ComfyUI activo.",
    )

    status = await cev.check_operational(engines.config.comfyui_url or "")
    if not status.get("operational"):
        raise HTTPException(
            422,
            detail={
                "code": "character_evolution_not_operational",
                "message": status.get("block_reason") or "Motor de evolución no operativo.",
                "evolution_status": status,
            },
        )

    age_mirror = cev.is_age_mirror_mode(req.current_age, req.target_age)
    if not age_mirror:
        stage_err = cev.validate_evolution_stage(req.evolution_stage)
        if stage_err:
            code = (
                "blocked_age_stage"
                if (req.evolution_stage or "").strip().lower() in cev.BLOCKED_UNDERAGE_STAGES
                else "invalid_evolution_stage"
            )
            raise HTTPException(422, detail={"code": code, "message": stage_err})

    safety_err = cev.validate_adult_only(
        req.prompt,
        req.negative_prompt,
        req.user_intent,
        age_mirror=age_mirror,
    )
    if safety_err:
        raise HTTPException(
            422,
            detail={"code": "prompt_blocked", "message": safety_err},
        )

    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    if not Path(params["image_path"]).is_file():
        raise HTTPException(400, "Imagen base no encontrada.")

    if age_mirror:
        _apply_age_mirror_subject_mask(req, params)
        _downscale_age_mirror_assets(params)

    ref_url = (req.reference_image_url or "").strip()
    if ref_url:
        ref_path = _abs_path_from_url(ref_url)
        if not Path(ref_path).is_file():
            raise HTTPException(400, "Referencia opcional no encontrada.")
        params["reference_image_url"] = ref_url

    ckpts, loras_installed = await _fetch_comfyui_model_names()
    params["_comfy_lora_names"] = loras_installed

    if age_mirror:
        cur_age = cev.clamp_age(req.current_age)
        tgt_age = cev.clamp_age(req.target_age)
        lora_strength = (
            float(req.lora_strength)
            if req.lora_strength is not None
            else cev.ages_to_lora_strength(cur_age, tgt_age)
        )
        age_lora = cev.pick_age_lora(
            loras_installed,
            preferred=(req.age_lora_name or req.lora_name or "").strip(),
        )
        clothing_lock = cev.effective_preserve_clothing(
            cur_age,
            tgt_age,
            preserve_clothing=req.preserve_clothing,
        )
        merged_extra = cev.combine_age_mirror_user_text(req.user_intent, req.prompt)
        framing = cev.infer_age_mirror_framing(merged_extra, image_path=params["image_path"])
        nipple_enlarge = cev.wants_nipple_enlargement(merged_extra)
        nipple_reference_lock = cev.wants_nipple_reference_match(merged_extra) and not nipple_enlarge
        anatomy_lock = (
            cev.wants_anatomy_preservation(merged_extra)
            or cev.wants_nipple_size_emphasis(merged_extra)
            or nipple_reference_lock
        ) and not nipple_enlarge
        params["age_mirror_framing"] = framing
        params["denoise_strength"] = cev.age_delta_to_denoise(
            cur_age,
            tgt_age,
            framing=framing,
            anatomy_lock=anatomy_lock,
            nipple_enlarge=nipple_enlarge,
            nipple_reference_lock=nipple_reference_lock,
        )
        params["nipple_reference_lock"] = nipple_reference_lock
        params["prompt"] = cev.build_age_mirror_prompt(
            cur_age,
            tgt_age,
            preserve_pose=req.preserve_pose,
            preserve_clothing=clothing_lock,
            adapt_clothing_era=req.adapt_clothing_era or (tgt_age < cur_age and tgt_age <= 17),
            extra_prompt=merged_extra,
            framing=framing,
            image_path=params["image_path"],
        )
        params["negative_prompt"] = (
            (req.negative_prompt or "").strip()
            or f"{cev.DEFAULT_NEGATIVE}, {cev.age_mirror_negative_extra(merged_extra)}"
        )
        params["subject_strength"] = cev.age_mirror_subject_strength(
            cur_age,
            tgt_age,
            preserve_identity=req.preserve_identity,
        )
        params["age_mirror_ip_bypass"] = cev.age_mirror_bypass_ipadapter()
        params["ipadapter_end_at"] = cev.age_mirror_ipadapter_end_at(cur_age, tgt_age)
        qmode = cev.normalize_age_mirror_quality(getattr(req, "quality_mode", None))
        params.update(cev.age_mirror_engine_params(cur_age, tgt_age, quality_mode=qmode))
        if age_lora and lora_strength != 0.0:
            params["loras"] = [{
                "name": cev.match_comfy_lora_name(age_lora, loras_installed),
                "strength": lora_strength,
                "role": "age",
            }]
        cev.attach_nipple_preservation_lora(params, loras_installed, merged_extra)
        params["age_mirror"] = True
        params["current_age"] = cur_age
        params["target_age"] = tgt_age
        params["age_lora_resolved"] = age_lora
        params["age_lora_strength"] = lora_strength
        params["preserve_clothing_effective"] = clothing_lock
    else:
        denoise = cev.intensity_to_denoise(req.intensity, req.evolution_stage)
        params["denoise_strength"] = denoise
        params["prompt"] = cev.build_prompt(
            req.evolution_stage,
            preserve_pose=req.preserve_pose,
            preserve_clothing=req.preserve_clothing,
            extra_prompt=req.prompt,
        )
        params["negative_prompt"] = (req.negative_prompt or "").strip() or cev.DEFAULT_NEGATIVE
        params["subject_strength"] = (
            max(0.45, min(0.95, 0.45 + (req.intensity / 200.0)))
            if req.preserve_identity
            else 0.18
        )
        if req.lora_name and req.lora_strength is not None and req.lora_strength != 0.0:
            params["loras"] = [{"name": req.lora_name.strip(), "strength": float(req.lora_strength)}]

    char_id = (req.character_id or "").strip()
    if char_id:
        doc = await _get_character_or_404(char_id)
        lora_fn = (doc.get("lora_library_filename") or "").strip()
        trigger = (doc.get("trigger_word") or doc.get("character_slug") or "").strip()
        prompt_txt = params.get("prompt") or ""
        if trigger and trigger.lower() not in prompt_txt.lower():
            params["prompt"] = f"{trigger}, {prompt_txt}".strip(", ")
        if lora_fn:
            raw_identity = (
                f"characters\\{lora_fn}"
                if "\\" not in lora_fn and "/" not in lora_fn
                else lora_fn
            )
            identity_lora = cev.match_comfy_lora_name(raw_identity, loras_installed)
            if loras_installed and identity_lora not in loras_installed:
                bare = identity_lora.replace("\\", "/").rsplit("/", 1)[-1].lower()
                if not any(
                    (n or "").replace("\\", "/").rsplit("/", 1)[-1].lower() == bare
                    for n in loras_installed
                ):
                    raise HTTPException(
                        422,
                        detail={
                            "code": "character_lora_not_in_comfyui",
                            "message": (
                                f"LoRA del personaje «{identity_lora}» no está en ComfyUI. "
                                "Copia el .safetensors a models/loras/characters/ y reinicia ComfyUI, "
                                "o desactiva «Usar LoRA de personaje»."
                            ),
                        },
                    )
            identity_entry = {
                "name": identity_lora,
                "strength": float(req.identity_lora_strength),
                "role": "identity",
            }
            loras = list(params.get("loras") or [])
            params["loras"] = [identity_entry] + loras
            params["identity_lora"] = identity_lora
        if not ref_url and req.preserve_identity:
            thumb = ((doc.get("image_urls") or []) + [""])[0].strip()
            if thumb:
                params["reference_image_url"] = thumb
        params["character_id"] = char_id
        params["character_name"] = doc.get("name") or char_id

    params["visual_profile"] = "privado_local"
    params["_force_comfyui"] = True
    params["_local_only"] = True
    if age_mirror:
        params["quality_mode"] = cev.normalize_age_mirror_quality(getattr(req, "quality_mode", None))
        params["_profile_checkpoint_hint"] = "juggernaut"
        ckpt = cev.pick_age_mirror_checkpoint(
            ckpts,
            preferred=(req.checkpoint or "").strip(),
        )
        if ckpt:
            params["checkpoint"] = ckpt
    else:
        params["quality_mode"] = "quality"
        import privado_local_routing

        resolution = privado_local_routing.resolve_privado_local_models(
            installed_checkpoints=ckpts,
            installed_loras=loras_installed,
            user_checkpoint=(req.checkpoint or "").strip(),
            user_lora=(params.get("age_lora_resolved") or req.lora_name or "").strip(),
            has_subject=bool(ref_url or req.preserve_identity),
            has_pose=False,
        )
        if resolution.get("checkpoint"):
            params["checkpoint"] = resolution["checkpoint"]

    stage_meta = cev.EVOLUTION_STAGES.get(req.evolution_stage, {})
    age_lora_used = bool(params.get("age_lora_resolved")) and bool(params.get("loras"))
    meta = params.setdefault("_photo_meta", {})
    meta.update({
        "edit_mode": "age_mirror" if age_mirror else "character_evolution",
        "base_image": req.image_url,
        "reference_image": ref_url or None,
        "current_age": params.get("current_age"),
        "target_age": params.get("target_age"),
        "age_lora": params.get("age_lora_resolved"),
        "age_lora_strength": params.get("age_lora_strength"),
        "character_id": params.get("character_id"),
        "character_name": params.get("character_name"),
        "identity_lora": params.get("identity_lora"),
        "identity_lora_strength": float(req.identity_lora_strength) if char_id else None,
        "adapt_clothing_era": req.adapt_clothing_era,
        "evolution_stage": req.evolution_stage if not age_mirror else None,
        "evolution_label": stage_meta.get("label") if not age_mirror else "Espejo de edad",
        "intensity": req.intensity,
        "preserve_identity": req.preserve_identity,
        "preserve_pose": req.preserve_pose,
        "preserve_clothing": req.preserve_clothing,
        "workflow": "character_evolution.json",
        "workflow_template": "character_evolution.json",
        "checkpoint": params.get("checkpoint"),
        "lora": params.get("age_lora_resolved") or req.lora_name or None,
        "local_only": True,
        "cloud_allowed": False,
        "age_lora_used": age_lora_used,
        "experimental": True,
        "motor_note": (
            "img2img SDXL + IP-Adapter + Age Slider LoRA · edad actual → objetivo"
            if age_mirror
            else "img2img SDXL + IP-Adapter · prompt por etapa · LoRA edad opcional"
        ),
    })
    params["engine_stack"] = (
        "LOCAL · Espejo de edad (Age Slider LoRA)"
        if age_mirror
        else "LOCAL · evolución experimental"
    )
    return params


@api.get("/engine/character-evolution-preview")
async def character_evolution_preview(checkpoint: str = ""):
    """Preview del módulo Evolución de personaje."""
    import character_evolution as cev

    comfy_ok = await _comfyui_is_reachable()
    status = await cev.check_operational(engines.config.comfyui_url or "")
    ckpts, loras = await _fetch_comfyui_model_names()
    age_ckpt = cev.pick_age_mirror_checkpoint(ckpts, preferred=checkpoint.strip())
    age_loras = [
        n for n in loras
        if any(k in n.lower() for k in ("age", "slider", "young", "old", "elder"))
    ]
    default_age_lora = cev.pick_age_lora(loras)
    import identity_face_auto as ifa

    return {
        "mode": "age_mirror",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": _character_evolution_workflow_ready(),
        "subject_select_workflow_ready": _character_evolution_subject_workflow_ready(),
        "face_detector_available": ifa.face_detector_available(),
        "subject_segmentation_available": _age_mirror_segmentation_available(),
        "workflow_template": "character_evolution.json",
        "operational": status.get("operational"),
        "evolution_status": status,
        "stages": [
            {"id": sid, "label": cfg["label"]}
            for sid, cfg in cev.EVOLUTION_STAGES.items()
        ],
        "checkpoint": age_ckpt or "",
        "age_lora_available": bool(default_age_lora),
        "default_age_lora": default_age_lora,
        "age_loras": age_loras[:12],
        "age_lora_strength_range": {"min": -4, "max": 4},
        "recommended_age_lora": cev.DEFAULT_AGE_LORA,
        "age_mirror_quality_modes": cev.age_mirror_quality_labels(),
        "default_quality_mode": cev.normalize_age_mirror_quality(None),
        "warning": (
            "Espejo de edad: sube tu foto, indica edad actual y edad objetivo (0–99). "
            "Motor: img2img + Age Slider LoRA (−4 más joven … +4 más viejo). "
            "Con varias personas en cuadro usa «Seleccionar persona» (detección automática). "
            "Instala age_slider_sdxl.safetensors en ComfyUI/models/loras si falta. "
        ),
    }


@api.post("/generate/character-evolution", response_model=JobOut)
async def generate_character_evolution(req: CharacterEvolutionRequest, background: BackgroundTasks):
    """Evolución de personaje adulto. LOCAL ONLY."""
    await _reload_engine_from_db()
    print(
        "[AGE_MIRROR] request",
        {
            "image_url": (req.image_url or "")[:80],
            "current_age": req.current_age,
            "target_age": req.target_age,
            "preserve_identity": req.preserve_identity,
        },
        flush=True,
    )
    params = await _prepare_character_evolution_params(req)
    job = await _create_job("character_evolution", params["prompt"], params)
    await _dispatch_generation(job["id"], "character_evolution", params, background)
    return JobOut(**job)


@api.get("/engine/identity-edit-preview")
async def identity_edit_preview(
    mask_mode: str = "face",
    lora_name: str = "",
    checkpoint: str = "",
):
    """Auditoría/preview del modo edición controlada (sin generar)."""
    import privado_local_routing

    workflow_ok = _identity_edit_workflow_ready()
    comfy_ok = await _comfyui_is_reachable()
    ckpts, loras = await _fetch_comfyui_model_names()
    resolution = privado_local_routing.resolve_privado_local_models(
        installed_checkpoints=ckpts,
        installed_loras=loras,
        user_checkpoint=checkpoint.strip(),
        user_lora=lora_name.strip(),
        has_subject=True,
        has_pose=False,
    )
    zone = _IDENTITY_EDIT_ZONE_DEFAULTS.get(mask_mode, _IDENTITY_EDIT_ZONE_DEFAULTS["face"])
    faceid_loras = [n for n in loras if "faceid" in n.lower()]
    import identity_face_auto as ifa

    faceid_status = await ifa.check_faceid_operational(engines.config.comfyui_url or "")
    return {
        "mode": "manual_advanced",
        "local_only": True,
        "cloud_allowed": False,
        "comfyui_reachable": comfy_ok,
        "workflow_ready": workflow_ok,
        "workflow_template": "identity_edit.json" if workflow_ok else None,
        "recommended_mode": False,
        "face_ref_only": True,
        "body_zones_allowed": False,
        "allowed_mask_modes": ["face", "face_hair"],
        "face_auto_available": _identity_face_auto_workflow_ready() and faceid_status.get("operational"),
        "mask_mode": mask_mode,
        "zone_label": zone["label"],
        "default_denoise": zone["denoise"],
        "checkpoint": resolution.get("checkpoint") or resolution.get("checkpoint_hint"),
        "lora": resolution.get("lora"),
        "lora_note": resolution.get("lora_note"),
        "warning": resolution.get("warning"),
        "faceid_lora_available": bool(faceid_loras),
        "faceid_loras": faceid_loras[:5],
        "inpaint_workflow": "sculptor.json (sin identidad)" if workflow_ok else None,
        "identity_workflow": "identity_edit.json (inpaint + IP-Adapter)" if workflow_ok else None,
        "missing": [] if workflow_ok else ["identity_edit.json"],
        "consent_notice": "Solo imágenes propias o consentidas. No usar con personas reales sin permiso.",
    }


@api.post("/generate/identity-edit", response_model=JobOut)
async def generate_identity_edit(req: IdentityEditRequest, background: BackgroundTasks):
    """Modo manual avanzado: imagen base + máscara pintada + referencia. LOCAL ONLY."""
    await _reload_engine_from_db()
    print(
        "[IDENTITY_EDIT] request",
        {
            "image_url": (req.image_url or "")[:80],
            "mask_mode": req.mask_mode,
            "subject_ref": bool(req.subject_ref_url),
            "body_ref": bool(req.body_ref_url),
            "engine_mode": engines.config.mode,
        },
        flush=True,
    )
    params = await _prepare_identity_edit_params(req)
    job = await _create_job("identity_edit", params["prompt"], params)
    print("[IDENTITY_EDIT] job created", job["id"], flush=True)
    await _dispatch_generation(job["id"], "identity_edit", params, background)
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
    # Guardar máscara dataURL como PNG temporal (mismo umbral que Comfy upload en engines.py)
    mask_data = (req.mask_dataurl or "").strip()
    if not mask_data:
        raise HTTPException(400, "Se requiere una máscara pintada antes de generar.")
    if "," in mask_data:
        mask_data = mask_data.split(",", 1)[1]
    try:
        raw = base64.b64decode(mask_data, validate=True)
    except Exception as e:
        raise HTTPException(400, f"Máscara inválida (base64): {e}") from e
    if len(raw) < 256:
        raise HTTPException(
            400,
            f"Máscara demasiado pequeña ({len(raw)} bytes). Pinta la zona a modificar en el lienzo (mín. 256 bytes).",
        )
    mask_name = f"mask_{uuid.uuid4().hex}.png"
    mask_path = UPLOAD_DIR / mask_name
    mask_path.write_bytes(raw)
    params["mask_path"] = str(mask_path)
    params["mask_url"] = f"/static/uploads/{mask_name}"
    if params.get("loras"):
        params["loras"] = [l for l in params["loras"] if l.get("name")]
    plan_dir = await _orden_del_director("Escultor", params.get("prompt") or "", 1, has_photo=True)
    if plan_dir.get("ordenes"):
        params["prompt"] = plan_dir["ordenes"][0]
        params["director_resumen"] = plan_dir.get("resumen") or ""
    params["prompt"] = lora_inspector.augment_prompt_with_lora_triggers(
        params.get("prompt") or "",
        params.get("loras") or [],
    )
    job = await _create_job("sculptor", params["prompt"], params)
    print("[SCULPTOR] job created", job["id"], "engine=", engines.config.mode, flush=True)
    await _dispatch_generation(job["id"], "sculptor", params, background)
    return JobOut(**job)


# ---------------------------------------------------------------------------

register_age_mirror_routes(
    api,
    AgeMirrorDeps(
        db=db,
        upload_dir=UPLOAD_DIR,
        video_dir=VIDEO_DIR,
        job_out_model=JobOut,
        reconcile_stale_job=_reconcile_stale_job,
        prepare_character_evolution_params=_prepare_character_evolution_params,
        create_job=_create_job,
        run_generation=_run_generation,
        update_job=_update_job,
        fail_job=_fail_job,
        require_comfyui=_require_comfyui,
        reload_engine_from_db=_reload_engine_from_db,
        abs_path_from_url=_abs_path_from_url,
        resolve_batch_item_settings=_resolve_batch_item_settings,
        downscale_age_mirror_assets=_downscale_age_mirror_assets,
        age_mirror_segmentation_available=_age_mirror_segmentation_available,
    ),
)


# Routes — jobs / gallery (router en routes/jobs.py)
# ---------------------------------------------------------------------------

async def _find_job_doc(job_id: str) -> dict | None:
    return await db.jobs.find_one({"id": job_id}, {"_id": 0})


register_visual_profile_routes(api)

register_queue_routes(
    api,
    db=db,
    job_out_model=JobOut,
    reconcile_stale_job=_reconcile_stale_job,
    comfy_base_url=_comfyui_base_url,
)


register_jobs_routes(
    api,
    db=db,
    job_out_model=JobOut,
    fail_job=_fail_job,
    find_job=_find_job_doc,
    update_job=_update_job,
    comfy_base_url=_comfyui_base_url,
)


def _origenes_cors() -> list[str]:
    crudo = os.environ.get("CORS_ORIGINS", "").strip()
    base = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ]
    if not crudo or crudo == "*":
        return base
    extra = [o.strip() for o in crudo.split(",") if o.strip() and o.strip() != "*"]
    return list(dict.fromkeys(base + extra))


class _RedLocalMiddleware(BaseHTTPMiddleware):
    """El navegador de Lovable puede llamar a este ordenador si el usuario lo permite."""

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["Access-Control-Allow-Private-Network"] = "true"
        return response


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_origenes_cors(),
    allow_origin_regex=r"https://([a-z0-9-]+\.)*lovable\.(app|dev)|https://([a-z0-9-]+\.)*lovableproject\.com",
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(_RedLocalMiddleware)


@app.on_event("startup")
async def _startup_comfyui_worker():
    import comfyui_worker as cw

    cw.start(_run_generation)


@app.on_event("startup")
async def _startup_comfyui_autostart():
    """Si ComfyUI no responde al arrancar el backend, lanzar Start-ComfyUI.ps1 en segundo plano."""
    if os.environ.get("GENESIS_COMFYUI_AUTOSTART", "1").strip().lower() in {"0", "false", "no", "off"}:
        return

    async def _boot() -> None:
        await asyncio.sleep(1.5)
        try:
            doc = await db.engine_config.find_one({"_id": "singleton"}, {"_id": 0})
            if doc:
                engines.config.load_from(doc)
            if await _comfyui_is_reachable():
                logger.info("ComfyUI ya activo en %s", _comfyui_base_url())
                return
            if os.name != "nt":
                return
            logger.info("ComfyUI no responde — auto-arranque en %s", _comfyui_base_url())
            result = await cum.start_or_restart(
                engines.config.comfyui_url,
                restart=False,
                max_wait_sec=120,
            )
            if result.get("ok"):
                logger.info("ComfyUI auto-arranque OK: %s", result.get("comfyui_url"))
            else:
                logger.warning("ComfyUI auto-arranque falló: %s", result.get("message"))
        except Exception as exc:
            logger.warning("ComfyUI auto-arranque: %s", exc)

    asyncio.create_task(_boot())


@app.on_event("startup")
async def _startup_flux_anatomy_lora():
    """Los LoRA de arranque no pueden bloquear la subida de fotos."""

    async def _boot() -> None:
        try:
            flux_anatomy_lora_bootstrap.LORA_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
            r = await asyncio.to_thread(
                flux_anatomy_lora_bootstrap.ensure_flux_anatomy_lora_downloaded, False
            )
            if r.get("ok"):
                lora_inspector.clear_lora_basename_index()
        except Exception as e:
            logger.warning("Startup LoRA anatomía FLUX: %s", e)
        try:
            r_age = await asyncio.to_thread(age_mirror_lora_bootstrap.ensure_age_mirror_lora_installed, False)
            if r_age.get("ok"):
                lora_inspector.clear_lora_basename_index()
                logger.info("Age Slider LoRA: %s", r_age.get("comfy_path") or r_age.get("library_path"))
        except Exception as e:
            logger.warning("Startup Age Slider LoRA: %s", e)
        try:
            await resume_interrupted_age_mirror_batches()
        except Exception as e:
            logger.warning("Startup reanudar series espejo de edad: %s", e)

    asyncio.create_task(_boot())


@app.on_event("shutdown")
async def _shutdown():
    try:
        import comfyui_worker as cw

        await cw.shutdown()
    except Exception as exc:
        logger.warning("ComfyUI worker shutdown: %s", exc)
    if mongo_client is not None:
        mongo_client.close()
