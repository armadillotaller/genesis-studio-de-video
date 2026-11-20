"""Modelos Pydantic — espejo de edad / evolución de personaje."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AgeMirrorSubjectPreviewRequest(BaseModel):
    """Contorno de personas detectadas para espejo de edad (clic para elegir)."""
    image_url: str
    target_face_index: int = Field(0, ge=0, le=23)
    target_face_box: dict[str, float] | None = None


class CharacterEvolutionRequest(BaseModel):
    """Espejo de edad: img2img local SDXL + Age Slider LoRA. LOCAL ONLY."""
    image_url: str
    reference_image_url: str = ""
    character_id: str = ""
    identity_lora_strength: float = Field(0.8, ge=0.1, le=1.5)
    current_age: int | None = Field(None, ge=0, le=99)
    target_age: int | None = Field(None, ge=0, le=99)
    adapt_clothing_era: bool = False
    evolution_stage: str = "mature"
    intensity: int = Field(50, ge=0, le=100)
    preserve_identity: bool = True
    preserve_pose: bool = True
    preserve_clothing: bool = True
    prompt: str = ""
    user_intent: str = Field(
        default="",
        description="Intención en español del usuario; se fusiona con prompt para conservar anatomía.",
    )
    negative_prompt: str = ""
    age_lora_name: str = ""
    lora_name: str = ""
    lora_strength: float | None = Field(None, ge=-4.0, le=4.0)
    checkpoint: str = ""
    age_mirror_scope: str = Field("full_image", pattern="^(full_image|subject_select)$")
    target_face_index: int = Field(0, ge=0, le=23)
    target_face_box: dict[str, float] | None = None
    quality_mode: Literal["fast", "quality", "ultra"] = "quality"


class CharacterEvolutionBatchRequest(BaseModel):
    """Serie espejo de edad: mismas edades/opciones para N fotos (cola secuencial)."""
    image_urls: list[str] = Field(..., min_length=1, max_length=50)
    title: str = "Serie espejo de edad"
    reference_image_url: str = ""
    character_id: str = ""
    identity_lora_strength: float = Field(0.8, ge=0.1, le=1.5)
    current_age: int | None = Field(None, ge=0, le=99)
    target_age: int | None = Field(None, ge=0, le=99)
    adapt_clothing_era: bool = False
    preserve_identity: bool = True
    preserve_pose: bool = True
    preserve_clothing: bool = True
    prompt: str = ""
    user_intent: str = ""
    negative_prompt: str = ""
    age_lora_name: str = ""
    lora_name: str = ""
    lora_strength: float | None = Field(None, ge=-4.0, le=4.0)
    checkpoint: str = ""
    age_mirror_scope: str = Field("full_image", pattern="^(full_image|subject_select)$")
    target_face_index: int = Field(0, ge=0, le=23)
    target_face_box: dict[str, float] | None = None
    quality_mode: Literal["fast", "quality", "ultra"] = "quality"


class CharacterEvolutionVideoRequest(BaseModel):
    """Espejo de edad en vídeo: extrae frames, mismo motor que fotos, remonta MP4."""
    video_url: str
    title: str = "Vídeo espejo de edad"
    frame_stride: int = Field(1, ge=1, le=8)
    max_frames: int = Field(90, ge=1, le=300)
    preserve_audio: bool = True
    reference_image_url: str = ""
    character_id: str = ""
    identity_lora_strength: float = Field(0.8, ge=0.1, le=1.5)
    current_age: int | None = Field(None, ge=0, le=99)
    target_age: int | None = Field(None, ge=0, le=99)
    adapt_clothing_era: bool = False
    preserve_identity: bool = True
    preserve_pose: bool = True
    preserve_clothing: bool = True
    prompt: str = ""
    negative_prompt: str = ""
    age_lora_name: str = ""
    lora_name: str = ""
    lora_strength: float | None = Field(None, ge=-4.0, le=4.0)
    checkpoint: str = ""
    age_mirror_scope: str = Field("full_image", pattern="^(full_image|subject_select)$")
    target_face_index: int = Field(0, ge=0, le=23)
    target_face_box: dict[str, float] | None = None
    quality_mode: Literal["fast", "quality", "ultra"] = "quality"
