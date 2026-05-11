"""Génesis backend — Omni-Video-Factory inspired video generation API."""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from starlette.middleware.cors import CORSMiddleware

import engines

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

STATIC_DIR = ROOT_DIR / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
VIDEO_DIR = STATIC_DIR / "videos"
for d in (UPLOAD_DIR, VIDEO_DIR):
    d.mkdir(parents=True, exist_ok=True)

mongo_url = os.environ["MONGO_URL"]
mongo_client = AsyncIOMotorClient(mongo_url)
db = mongo_client[os.environ["DB_NAME"]]

app = FastAPI(title="Génesis API")
api = APIRouter(prefix="/api")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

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


class GenerateI2VRequest(BaseModel):
    image_url: str  # path/URL from /api/upload
    prompt: str = ""
    auto_prompt: bool = False
    resolution: int = 512
    seconds_per_scene: int = 3
    scene_count: int = 1
    aspect_ratio: str = "auto"
    model: str = "OmniVideo"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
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
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


class GenerateExtendRequest(BaseModel):
    video_url: str
    prompt: str = ""
    seconds_per_scene: int = 3
    model: str = "OmniVideo"
    lora_name: Optional[str] = None
    lora_strength: float = 1.0
    unet_high: Optional[str] = None
    unet_low: Optional[str] = None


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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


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


async def _run_generation(job_id: str, job_type: str, params: dict) -> None:
    async def progress_cb(stage: str, message: str, progress: int):
        await _update_job(job_id, status="running", stage=stage, message=message, progress=progress)

    try:
        await _update_job(job_id, status="running", stage="starting", message="Iniciando", progress=2)
        result = await engines.generate(job_type, params, progress_cb)
        await _update_job(
            job_id,
            status="completed",
            stage="complete",
            message="Listo",
            progress=100,
            video_url=result.get("video_url", ""),
            engine=result.get("meta", {}).get("engine", engines.config.mode),
        )
    except Exception as e:
        logger.exception("Job %s failed", job_id)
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
    )
    # Persist so it survives backend reloads
    doc = {
        "mode": engines.config.mode,
        "hf_space_id": engines.config.hf_space_id,
        "hf_token": engines.config.hf_token,
        "comfyui_url": engines.config.comfyui_url,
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
# Routes — upload
# ---------------------------------------------------------------------------

@api.post("/upload")
async def upload(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix or ".bin"
    if suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".webm"}:
        raise HTTPException(400, "Tipo de archivo no soportado")
    fname = f"{uuid.uuid4().hex}{suffix.lower()}"
    dest = UPLOAD_DIR / fname
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    public_url = f"/static/uploads/{fname}"
    return {"url": public_url, "filename": fname, "path": str(dest)}


# ---------------------------------------------------------------------------
# Routes — generation
# ---------------------------------------------------------------------------

def _abs_path_from_url(url: str) -> str:
    if url.startswith("/static/"):
        return str(STATIC_DIR / url.replace("/static/", "", 1))
    return url


@api.post("/generate/i2v", response_model=JobOut)
async def generate_i2v(req: GenerateI2VRequest, background: BackgroundTasks):
    params = req.model_dump()
    params["image_path"] = _abs_path_from_url(req.image_url)
    job = await _create_job("i2v", req.prompt, params)
    background.add_task(_run_generation, job["id"], "i2v", params)
    return JobOut(**job)


@api.post("/generate/t2v", response_model=JobOut)
async def generate_t2v(req: GenerateT2VRequest, background: BackgroundTasks):
    params = req.model_dump()
    params["prompt"] = "\n".join(req.prompts) if req.prompts else ""
    job = await _create_job("t2v", params["prompt"], params)
    background.add_task(_run_generation, job["id"], "t2v", params)
    return JobOut(**job)


@api.post("/generate/extend", response_model=JobOut)
async def generate_extend(req: GenerateExtendRequest, background: BackgroundTasks):
    params = req.model_dump()
    params["video_path"] = _abs_path_from_url(req.video_url)
    job = await _create_job("extend", req.prompt, params)
    background.add_task(_run_generation, job["id"], "extend", params)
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


@app.on_event("shutdown")
async def _shutdown():
    mongo_client.close()
