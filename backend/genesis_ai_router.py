"""Génesis AI Router — Fase A.

Módulo aislado de DECISIÓN de proveedor por tarea/policy/estado.

DISEÑO:
- Adaptado del router de Armadillo IA (ver docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md)
  pero específico para el dominio Génesis: foto, vídeo, chat conversacional.
- Solo decide. NO ejecuta. NO llama a HF, ComfyUI ni Ollama directamente.
  El caller (en una Fase B/C futura: server.py) recibe la decisión y actúa.
- No tiene estado global. No requiere DB. No requiere nuevas dependencias.

INVARIANTES OBLIGATORIAS (del documento de invariantes):
  I-1: hf_inference_api es SOLO foto       (router.huggingface.co REST, flux_image_service.py)
  I-2: hf_space         es SOLO vídeo       (Gradio/ZeroGPU, engines.py, Wan2.2)
  I-3: HF_TOKEN se comparte entre ambos pero son servicios distintos
  I-4: el fallback de modelo de foto pertenece a flux_image_service.py (NO duplicar)
  I-5: local_comfyui sirve ambos pero distingue por job_type (engines.py lo hace)
  I-6: el modo global (engines.config.mode) es la fuente de verdad
  I-7: no_cloud/local_private no están enforced en backend todavía — etiquetas orientativas
  I-8: el router devuelve decisión, no la ejecuta

USO (Fase A — solo demostración):
    from genesis_ai_router import route, TaskType, Policy, EngineStateSnapshot

    snap = EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=False,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=False,
    )
    decision = route(TaskType.IMAGE_GENERATE, Policy.AUTO, snap)
    # → decision.selected_provider == "hf_inference_api"
    # → decision.selected_model    == "FLUX.1-schnell"
    # → decision.endpoint_hint     == "/api/generate/photo"

NO conectar a server.py todavía. Fase B/C lo hará tras aprobación explícita.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────────
# TaskType — tareas reales de Génesis (no Armadillo IA)
# ─────────────────────────────────────────────────────────────────────────────

class TaskType(str, Enum):
    CHAT = "chat"                          # /api/assistant/chat
    TEXT_PROMPT = "text_prompt"            # /api/narrative-prompt/generate
    STORY_BIBLE = "story_bible"            # narrativa larga
    DIRECTOR_VISUAL = "director_visual"    # Director Visual mezcla texto + refs
    IMAGE_GENERATE = "image_generate"      # /api/generate/photo
    IMAGE_EDIT = "image_edit"              # /api/image-edit/apply
    UPSCALE = "upscale"                    # /api/process/image-upscale
    INPAINT = "inpaint"                    # Escultor (job_type=sculptor)
    VIDEO_I2V = "video_i2v"                # /api/generate/i2v
    VIDEO_T2V = "video_t2v"                # /api/generate/t2v
    VIDEO_EXTEND = "video_extend"          # /api/generate/extend
    PRIVATE_SENSITIVE = "private_sensitive"  # marca semántica → fuerza local


# ─────────────────────────────────────────────────────────────────────────────
# Policy — preferencia del usuario para esta decisión
# ─────────────────────────────────────────────────────────────────────────────

class Policy(str, Enum):
    AUTO = "auto"                          # Mejor disponible — default
    FASTEST = "fastest"                    # Menor latencia
    BEST_QUALITY = "best_quality"          # Mayor calidad
    CHEAPEST = "cheapest"                  # Mínimo coste
    LOCAL_PRIVATE = "local_private"        # Solo local — sin cloud
    NO_CLOUD = "no_cloud"                  # Bloquea cloud (alias)
    CLOUD_ALLOWED = "cloud_allowed"        # Permite cloud
    FALLBACK_ALLOWED = "fallback_allowed"  # Permite degradar a demo_mock


# ─────────────────────────────────────────────────────────────────────────────
# PrivacyLevel — etiquetas semánticas
# ─────────────────────────────────────────────────────────────────────────────

class PrivacyLevel(str, Enum):
    LOCAL = "local"
    CLOUD = "cloud"
    DEMO = "demo"


# ─────────────────────────────────────────────────────────────────────────────
# CostLevel — sin USD/M tokens; nivel cualitativo seguro
# ─────────────────────────────────────────────────────────────────────────────

class CostLevel(str, Enum):
    FREE = "free"           # local o ZeroGPU compartido
    LOW = "low"             # ~ pago modesto (HF Inference API)
    MEDIUM = "medium"
    HIGH = "high"           # APIs comerciales premium
    UNKNOWN = "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# ImplementationStatus
# ─────────────────────────────────────────────────────────────────────────────

class ImplementationStatus(str, Enum):
    ACTIVE = "active"       # Funciona hoy en producción
    PREVIEW = "preview"     # UI lista, sin llamada API real (Gemini/Qwen)
    PLANNED = "planned"     # No implementado (BFL, OpenAI image)


# ─────────────────────────────────────────────────────────────────────────────
# EngineStateSnapshot — estado real, no inventado
# Se construye en el caller leyendo engines.config + /api/engine/status
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class EngineStateSnapshot:
    # Engine global de Génesis (engines.config.mode)
    engine_mode: str                     # "mock" | "hf_space" | "local_comfyui"
    connected: bool                      # /api/engine/status → connected

    # Tokens / claves disponibles (booleanos, no las claves en sí)
    hf_token_available: bool
    gemini_key_available: bool = False
    qwen_key_available: bool = False

    # Servicios locales (chequeo previo opcional)
    comfyui_connected: bool = False
    ollama_available: bool = False

    # Permisos / política operativa
    allow_cloud: bool = True             # Si False → bloquea hf_*, gemini, qwen, BFL
    allow_paid_cloud: bool = False       # Si False → bloquea BFL/OpenAI image (planned/paid)
    private_mode: bool = False           # Si True → equivalente a Policy.LOCAL_PRIVATE

    def is_cloud_blocked(self, policy: "Policy") -> bool:
        """Cloud bloqueado si private_mode, policy local_private/no_cloud, o allow_cloud=False."""
        if not self.allow_cloud:
            return True
        if self.private_mode:
            return True
        if policy in (Policy.LOCAL_PRIVATE, Policy.NO_CLOUD):
            return True
        return False


# ─────────────────────────────────────────────────────────────────────────────
# ProviderCandidate — un candidato del catálogo
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ProviderCandidate:
    # Identidad
    id: str                              # único en el catálogo (ej. "hf_flux_api")
    label: str                           # texto para UI
    provider: str                        # identificador del SISTEMA (no confundir con service/model)
                                         # I-1 / I-2: foto = "hf_inference_api", vídeo = "hf_space"
    service: str                         # servicio externo concreto (ej. "router.huggingface.co (REST)")
    model: str                           # modelo o workflow concreto (ej. "FLUX.1-schnell")

    # Capacidades
    capabilities: tuple[TaskType, ...]   # qué tareas puede ejecutar
    job_type_hint: Optional[str] = None  # I-5: distinguir flux_image / i2v / sculptor / etc.

    # Conectividad
    is_local: bool = False
    privacy: PrivacyLevel = PrivacyLevel.CLOUD
    requires_token_env: Optional[str] = None   # "HF_TOKEN", "GEMINI_API_KEY", etc.

    # Calidad / coste / latencia (cualitativos, sin precios falsos)
    cost_level: CostLevel = CostLevel.UNKNOWN
    quality: float = 0.7                 # 0..1 referencial
    latency_ms: int = 1000               # referencial

    # Estado de implementación
    implementation_status: ImplementationStatus = ImplementationStatus.ACTIVE

    # Endpoint hint (informativo — el caller decide cómo invocar)
    endpoint_hint: Optional[str] = None

    # Notas operativas (I-4: fallback foto lo maneja flux_image_service)
    notes: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# GENESIS_CATALOG — invariantes I-1, I-2, I-5 aplicadas
# ─────────────────────────────────────────────────────────────────────────────

GENESIS_CATALOG: tuple[ProviderCandidate, ...] = (
    # ── TEXT / CHAT ──────────────────────────────────────────────────────────
    ProviderCandidate(
        id="ollama_local",
        label="Ollama / Gemma (local)",
        provider="ollama",
        service="Ollama daemon :11434",
        model="gemma3:4b",  # fallback handled by ollama_bridge
        capabilities=(
            TaskType.CHAT,
            TaskType.TEXT_PROMPT,
            TaskType.STORY_BIBLE,
            TaskType.DIRECTOR_VISUAL,
        ),
        is_local=True,
        privacy=PrivacyLevel.LOCAL,
        requires_token_env=None,
        cost_level=CostLevel.FREE,
        quality=0.72,
        latency_ms=1200,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint="/api/assistant/chat",
        notes="Director textual real; sin coste; privado.",
    ),
    ProviderCandidate(
        id="gemini_preview",
        label="Google Gemini (Preview — sin API real)",
        provider="gemini",
        service="Google Generative Language API",
        model="gemini-2.0-flash",
        capabilities=(TaskType.CHAT, TaskType.TEXT_PROMPT),
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="GEMINI_API_KEY",
        cost_level=CostLevel.LOW,
        quality=0.84,
        latency_ms=900,
        implementation_status=ImplementationStatus.PREVIEW,
        endpoint_hint="/api/assistant/chat",
        notes="UI lista. server.py devuelve aviso Preview hardcoded — no llama API real.",
    ),
    ProviderCandidate(
        id="qwen_preview",
        label="Qwen / DashScope (Preview — sin API real)",
        provider="qwen_dashscope",
        service="DashScope OpenAI-compatible",
        model="qwen-plus",
        capabilities=(TaskType.CHAT, TaskType.TEXT_PROMPT, TaskType.STORY_BIBLE),
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="DASHSCOPE_API_KEY",
        cost_level=CostLevel.LOW,
        quality=0.79,
        latency_ms=1600,
        implementation_status=ImplementationStatus.PREVIEW,
        endpoint_hint="/api/assistant/chat",
        notes="UI lista. server.py devuelve aviso Preview hardcoded — no llama API real.",
    ),

    # ── IMAGEN ───────────────────────────────────────────────────────────────
    # I-1: provider="hf_inference_api" — NUNCA "hf_space"
    # I-4: el fallback de modelo lo gestiona flux_image_service.py internamente
    ProviderCandidate(
        id="hf_flux_api",
        label="HF Inference API · FLUX",
        provider="hf_inference_api",
        service="router.huggingface.co (REST POST)",
        model="FLUX.1-schnell",  # I-4: fallback final manejado por flux_image_service
        capabilities=(TaskType.IMAGE_GENERATE,),
        job_type_hint="flux_image",
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="HF_TOKEN",
        cost_level=CostLevel.LOW,
        quality=0.82,
        latency_ms=5000,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint="/api/generate/photo",
        notes="I-1: distinto de hf_space (vídeo). I-4: fallback de modelo en flux_image_service.py.",
    ),
    # I-5: comfyui local — imagen
    ProviderCandidate(
        id="comfyui_local_image",
        label="ComfyUI local · imagen (SDXL/FLUX)",
        provider="local_comfyui",
        service="ComfyUI :8188",
        model="SDXL / FLUX workflows",
        capabilities=(TaskType.IMAGE_GENERATE, TaskType.IMAGE_EDIT, TaskType.UPSCALE, TaskType.INPAINT),
        job_type_hint="flux_image",  # o "sculptor" para inpaint
        is_local=True,
        privacy=PrivacyLevel.LOCAL,
        requires_token_env=None,
        cost_level=CostLevel.FREE,
        quality=0.88,
        latency_ms=8000,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint="/api/generate/photo",
        notes="I-5: distingue de vídeo por job_type (flux_image/sculptor). Requiere ComfyUI conectado.",
    ),
    ProviderCandidate(
        id="bfl_flux_api_future",
        label="FLUX API / BFL (Futuro producción)",
        provider="bfl_api",
        service="api.bfl.ml (futuro)",
        model="FLUX 1.1 Pro (futuro)",
        capabilities=(TaskType.IMAGE_GENERATE,),
        job_type_hint="flux_image",
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="BFL_API_KEY",
        cost_level=CostLevel.HIGH,
        quality=0.95,
        latency_ms=3000,
        implementation_status=ImplementationStatus.PLANNED,
        endpoint_hint="/api/generate/photo",
        notes="Producción — no implementado.",
    ),
    ProviderCandidate(
        id="openai_image_future",
        label="OpenAI Images (Futuro)",
        provider="openai_image",
        service="api.openai.com/v1/images (futuro)",
        model="dall-e-3 (futuro)",
        capabilities=(TaskType.IMAGE_GENERATE,),
        job_type_hint="flux_image",
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="OPENAI_API_KEY",
        cost_level=CostLevel.MEDIUM,
        quality=0.90,
        latency_ms=8000,
        implementation_status=ImplementationStatus.PLANNED,
        endpoint_hint="/api/generate/photo",
        notes="Alternativa producción — no implementado.",
    ),

    # ── VÍDEO ────────────────────────────────────────────────────────────────
    # I-2: provider="hf_space" — SOLO vídeo
    ProviderCandidate(
        id="hf_space_video",
        label="HF Space · Omni-Video-Factory (Wan2.2)",
        provider="hf_space",
        service="FrameAI4687/Omni-Video-Factory (Gradio/ZeroGPU)",
        model="Wan2.2",
        capabilities=(TaskType.VIDEO_I2V, TaskType.VIDEO_T2V, TaskType.VIDEO_EXTEND),
        job_type_hint="i2v",  # genérico; caller pone "t2v" / "extend" según task
        is_local=False,
        privacy=PrivacyLevel.CLOUD,
        requires_token_env="HF_TOKEN",
        cost_level=CostLevel.FREE,  # ZeroGPU compartido
        quality=0.80,
        latency_ms=90000,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint="/api/generate/i2v",  # o t2v / extend según task
        notes="I-2: distinto de hf_inference_api (foto). Comparte HF_TOKEN pero servicio distinto.",
    ),
    # I-5: comfyui local — vídeo
    ProviderCandidate(
        id="comfyui_local_video",
        label="ComfyUI local · vídeo (WAN)",
        provider="local_comfyui",
        service="ComfyUI :8188",
        model="WAN workflows",
        capabilities=(TaskType.VIDEO_I2V, TaskType.VIDEO_T2V, TaskType.VIDEO_EXTEND),
        job_type_hint="i2v",
        is_local=True,
        privacy=PrivacyLevel.LOCAL,
        requires_token_env=None,
        cost_level=CostLevel.FREE,
        quality=0.85,
        latency_ms=120000,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint="/api/generate/i2v",
        notes="I-5: distingue de imagen por job_type (i2v/t2v/extend). Requiere ComfyUI conectado.",
    ),

    # ── DEMO / MOCK ──────────────────────────────────────────────────────────
    ProviderCandidate(
        id="demo_mock",
        label="Demo (mock — sin generación real)",
        provider="mock",
        service="Génesis mock (sample videos / fallback text)",
        model="—",
        capabilities=(
            TaskType.CHAT,
            TaskType.TEXT_PROMPT,
            TaskType.IMAGE_GENERATE,
            TaskType.VIDEO_I2V,
            TaskType.VIDEO_T2V,
            TaskType.VIDEO_EXTEND,
            TaskType.UPSCALE,
            TaskType.IMAGE_EDIT,
            TaskType.INPAINT,
            TaskType.STORY_BIBLE,
            TaskType.DIRECTOR_VISUAL,
        ),
        job_type_hint=None,
        is_local=True,
        privacy=PrivacyLevel.DEMO,
        requires_token_env=None,
        cost_level=CostLevel.FREE,
        quality=0.10,
        latency_ms=200,
        implementation_status=ImplementationStatus.ACTIVE,
        endpoint_hint=None,
        notes="Fallback final. Genera videos de muestra (engines.py SAMPLE_VIDEOS) y texto contextual.",
    ),
)


# ─────────────────────────────────────────────────────────────────────────────
# GenesisRoutingDecision — qué devuelve route()
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class GenesisRoutingDecision:
    task_type: TaskType
    policy: Policy

    selected_provider: str               # identificador del candidato (ej. "hf_flux_api")
    selected_provider_kind: str          # "hf_inference_api" | "hf_space" | "local_comfyui" | "ollama" | ...
    selected_model: str                  # ej. "FLUX.1-schnell"
    service: str                         # texto descriptivo del servicio externo
    job_type: Optional[str]              # I-5: para que engines.py / flux_image_service sepan qué hacer
    endpoint_hint: Optional[str]

    reason: str                          # explicación legible para logs/UI
    privacy_level: PrivacyLevel
    estimated_cost_level: CostLevel

    # I-4: fallback chain es de PROVEEDORES, no de modelos.
    # Para imagen: el fallback de modelo es interno de flux_image_service.
    fallback_chain: tuple[str, ...]      # IDs de candidatos en orden

    implementation_status: ImplementationStatus
    requires_confirmation: bool          # True si cloud con coste o implementation_status != active

    mocked: bool                         # True si selected es demo_mock
    engine_state_used: dict              # snapshot inmutable (para auditoría)


# ─────────────────────────────────────────────────────────────────────────────
# Errores controlados
# ─────────────────────────────────────────────────────────────────────────────

class RouterError(Exception):
    """Error semántico del router — sin proveedor disponible para la combinación dada."""


# ─────────────────────────────────────────────────────────────────────────────
# Helpers internos
# ─────────────────────────────────────────────────────────────────────────────

def _filter_by_capability(task: TaskType) -> list[ProviderCandidate]:
    return [c for c in GENESIS_CATALOG if task in c.capabilities]


def _filter_by_state(
    candidates: list[ProviderCandidate],
    state: EngineStateSnapshot,
    policy: Policy,
) -> list[ProviderCandidate]:
    """Filtra candidatos no disponibles dado el estado real."""
    out: list[ProviderCandidate] = []
    cloud_blocked = state.is_cloud_blocked(policy)

    for c in candidates:
        # 1) Implementation status:
        # - PREVIEW = nunca se elige como real (server.py devuelve aviso hardcoded).
        # - PLANNED = nunca (no implementado).
        if c.implementation_status != ImplementationStatus.ACTIVE:
            continue

        # 2) Token obligatorio si el candidato lo requiere.
        if c.requires_token_env == "HF_TOKEN" and not state.hf_token_available:
            continue
        if c.requires_token_env == "GEMINI_API_KEY" and not state.gemini_key_available:
            continue
        if c.requires_token_env == "DASHSCOPE_API_KEY" and not state.qwen_key_available:
            continue

        # 3) Cloud bloqueado.
        if cloud_blocked and not c.is_local:
            continue

        # 4) Disponibilidad de servicios locales.
        if c.provider == "local_comfyui" and not state.comfyui_connected:
            continue
        if c.provider == "ollama" and not state.ollama_available:
            continue

        # 5) Coherencia con el engine_mode global para vídeo y foto:
        # - Vídeo HF Space solo si engine_mode = "hf_space" Y connected
        # - ComfyUI cualquier task solo si engine_mode = "local_comfyui" Y comfyui_connected
        # - Foto HF Inference NO depende de engine_mode (es servicio independiente)
        if c.provider == "hf_space":
            if state.engine_mode != "hf_space" or not state.connected:
                continue
        if c.provider == "local_comfyui":
            if state.engine_mode != "local_comfyui":
                # ComfyUI local solo se elige si está activo como engine global.
                continue

        out.append(c)

    return out


def _score(candidate: ProviderCandidate, policy: Policy) -> float:
    """Scoring referencial — pesos según policy."""
    # Pesos base
    w_quality = 0.5
    w_latency = 0.2
    w_cost = 0.2
    w_local = 0.1

    if policy == Policy.FASTEST:
        w_quality, w_latency, w_cost, w_local = 0.2, 0.6, 0.1, 0.1
    elif policy == Policy.BEST_QUALITY:
        w_quality, w_latency, w_cost, w_local = 0.75, 0.05, 0.05, 0.15
    elif policy == Policy.CHEAPEST:
        w_quality, w_latency, w_cost, w_local = 0.15, 0.1, 0.6, 0.15
    elif policy in (Policy.LOCAL_PRIVATE, Policy.NO_CLOUD):
        w_quality, w_latency, w_cost, w_local = 0.3, 0.1, 0.1, 0.5
    # AUTO usa pesos por defecto.

    quality_score = candidate.quality

    # latency_fit: 0..1, 1 = ≤1500 ms, decae a 0 en 180000 ms
    lat = max(0, candidate.latency_ms - 1500)
    latency_score = max(0.0, 1.0 - (lat / 178500.0))

    cost_score_map = {
        CostLevel.FREE: 1.0,
        CostLevel.LOW: 0.7,
        CostLevel.MEDIUM: 0.4,
        CostLevel.HIGH: 0.15,
        CostLevel.UNKNOWN: 0.3,
    }
    cost_score = cost_score_map.get(candidate.cost_level, 0.3)

    local_score = 1.0 if candidate.is_local else 0.3

    return (
        quality_score * w_quality
        + latency_score * w_latency
        + cost_score * w_cost
        + local_score * w_local
    )


def _build_fallback_chain(
    task: TaskType,
    selected: ProviderCandidate,
    state: EngineStateSnapshot,
    policy: Policy,
) -> tuple[str, ...]:
    """Cadena de fallback a nivel de PROVEEDOR (no de modelo).

    Para imagen, el fallback de modelo (shauray → FLUX.1-schnell) es interno
    de flux_image_service.py — invariante I-4.
    """
    pool = _filter_by_state(_filter_by_capability(task), state, policy)
    ids = [c.id for c in pool if c.id != selected.id]
    # demo_mock siempre al final (si está en el pool).
    if "demo_mock" not in ids:
        ids.append("demo_mock")
    return (selected.id, *ids)


def _job_type_for_task(task: TaskType, candidate: ProviderCandidate) -> Optional[str]:
    """Resuelve el job_type concreto según la TaskType (I-5)."""
    # Mapeo task → job_type real del backend Génesis
    task_to_jt = {
        TaskType.VIDEO_I2V: "i2v",
        TaskType.VIDEO_T2V: "t2v",
        TaskType.VIDEO_EXTEND: "extend",
        TaskType.IMAGE_GENERATE: "flux_image",
        TaskType.INPAINT: "sculptor",
        TaskType.IMAGE_EDIT: "image_edit",
        TaskType.UPSCALE: "upscale",
        TaskType.CHAT: "chat",
        TaskType.TEXT_PROMPT: "text_prompt",
        TaskType.STORY_BIBLE: "story_bible",
        TaskType.DIRECTOR_VISUAL: "director_visual",
        TaskType.PRIVATE_SENSITIVE: candidate.job_type_hint,
    }
    return task_to_jt.get(task, candidate.job_type_hint)


def _endpoint_for_task(task: TaskType, candidate: ProviderCandidate) -> Optional[str]:
    """Endpoint real del backend Génesis según task."""
    task_to_ep = {
        TaskType.VIDEO_I2V: "/api/generate/i2v",
        TaskType.VIDEO_T2V: "/api/generate/t2v",
        TaskType.VIDEO_EXTEND: "/api/generate/extend",
        TaskType.IMAGE_GENERATE: "/api/generate/photo",
        TaskType.INPAINT: "/api/generate/sculptor",
        TaskType.IMAGE_EDIT: "/api/image-edit/apply",
        TaskType.UPSCALE: "/api/process/image-upscale",
        TaskType.CHAT: "/api/assistant/chat",
        TaskType.TEXT_PROMPT: "/api/narrative-prompt/generate",
        TaskType.STORY_BIBLE: "/api/narrative-prompt/series",
        TaskType.DIRECTOR_VISUAL: "/api/assistant/visual-plan",
    }
    return task_to_ep.get(task, candidate.endpoint_hint)


# ─────────────────────────────────────────────────────────────────────────────
# route() — API pública (decisión, no ejecución)
# ─────────────────────────────────────────────────────────────────────────────

def route(
    task_type: TaskType,
    policy: Policy,
    engine_state: EngineStateSnapshot,
    user_intent: Optional[str] = None,  # texto libre opcional — futuro (no usado en Fase A)
) -> GenesisRoutingDecision:
    """Devuelve la decisión de proveedor para (task, policy, estado).

    No ejecuta nada. No llama HTTP. No persiste.

    Para PRIVATE_SENSITIVE, fuerza modo local equivalente a Policy.LOCAL_PRIVATE
    pero NO cambia el `task_type` devuelto (eso lo decide el caller).
    """
    # PRIVATE_SENSITIVE: marcar private_mode y degradar policy a LOCAL_PRIVATE.
    if task_type == TaskType.PRIVATE_SENSITIVE:
        # No tiene endpoint propio; el caller debe haber elegido otra tarea.
        # Aquí devolvemos una decisión genérica de bloqueo cloud.
        effective_policy = Policy.LOCAL_PRIVATE
    else:
        effective_policy = policy

    # 1) Candidatos por capability
    by_cap = _filter_by_capability(task_type if task_type != TaskType.PRIVATE_SENSITIVE else TaskType.CHAT)
    if not by_cap:
        raise RouterError(f"No hay candidatos en el catálogo para task={task_type.value}")

    # 2) Filtrar por estado
    available = _filter_by_state(by_cap, engine_state, effective_policy)

    # 3) Si no hay disponibles → demo_mock si fallback_allowed/auto, si no error.
    if not available:
        if effective_policy in (Policy.LOCAL_PRIVATE, Policy.NO_CLOUD):
            # En modo privado no podemos caer a cloud, pero demo_mock es local.
            demo = next((c for c in by_cap if c.id == "demo_mock"), None)
            if demo is not None:
                return _decision_for(task_type, effective_policy, demo, engine_state,
                                     reason="No hay candidatos locales disponibles — fallback a demo (local).")
            raise RouterError(
                f"No hay candidatos locales disponibles para task={task_type.value} "
                "y la policy bloquea cloud."
            )
        # AUTO / FALLBACK_ALLOWED → demo_mock.
        demo = next((c for c in by_cap if c.id == "demo_mock"), None)
        if demo is None:
            raise RouterError(f"No hay candidatos disponibles para task={task_type.value}")
        return _decision_for(task_type, effective_policy, demo, engine_state,
                             reason="No hay candidatos activos — fallback a demo.")

    # 4) Si solo queda demo_mock y hay policy AUTO → válido pero marcar mocked.
    if len(available) == 1 and available[0].id == "demo_mock":
        return _decision_for(task_type, effective_policy, available[0], engine_state,
                             reason="Solo demo disponible para esta combinación de estado.")

    # 5) Excluir demo_mock del scoring si hay alternativas reales (degradar solo si necesario).
    real_candidates = [c for c in available if c.id != "demo_mock"]
    pool = real_candidates if real_candidates else available

    # 6) Scoring
    scored = sorted(pool, key=lambda c: _score(c, effective_policy), reverse=True)
    best = scored[0]

    reason_bits = [f"policy={effective_policy.value}", f"score-top={_score(best, effective_policy):.2f}"]
    if best.is_local:
        reason_bits.append("local")
    else:
        reason_bits.append("cloud")
    if best.cost_level != CostLevel.UNKNOWN:
        reason_bits.append(f"cost={best.cost_level.value}")
    reason = " · ".join(reason_bits)

    return _decision_for(task_type, effective_policy, best, engine_state, reason=reason)


def _decision_for(
    task_type: TaskType,
    policy: Policy,
    candidate: ProviderCandidate,
    state: EngineStateSnapshot,
    reason: str,
) -> GenesisRoutingDecision:
    job_type = _job_type_for_task(task_type, candidate)
    endpoint = _endpoint_for_task(task_type, candidate)

    # requires_confirmation:
    # - True si cloud Y coste > FREE
    # - True si PLANNED (defensa extra, aunque _filter_by_state ya lo bloquea)
    requires_confirmation = (
        (not candidate.is_local and candidate.cost_level not in (CostLevel.FREE, CostLevel.UNKNOWN))
        or candidate.implementation_status != ImplementationStatus.ACTIVE
    )

    return GenesisRoutingDecision(
        task_type=task_type,
        policy=policy,
        selected_provider=candidate.id,
        selected_provider_kind=candidate.provider,
        selected_model=candidate.model,
        service=candidate.service,
        job_type=job_type,
        endpoint_hint=endpoint,
        reason=reason,
        privacy_level=candidate.privacy,
        estimated_cost_level=candidate.cost_level,
        fallback_chain=_build_fallback_chain(task_type, candidate, state, policy),
        implementation_status=candidate.implementation_status,
        requires_confirmation=requires_confirmation,
        mocked=(candidate.id == "demo_mock"),
        engine_state_used={
            "engine_mode": state.engine_mode,
            "connected": state.connected,
            "hf_token_available": state.hf_token_available,
            "comfyui_connected": state.comfyui_connected,
            "ollama_available": state.ollama_available,
            "gemini_key_available": state.gemini_key_available,
            "qwen_key_available": state.qwen_key_available,
            "allow_cloud": state.allow_cloud,
            "allow_paid_cloud": state.allow_paid_cloud,
            "private_mode": state.private_mode,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Helpers públicos auxiliares
# ─────────────────────────────────────────────────────────────────────────────

def list_candidates_for(task_type: TaskType) -> list[ProviderCandidate]:
    """Devuelve todos los candidatos del catálogo que soportan esta tarea."""
    return _filter_by_capability(task_type)


def get_candidate(candidate_id: str) -> Optional[ProviderCandidate]:
    """Localiza un candidato por id."""
    for c in GENESIS_CATALOG:
        if c.id == candidate_id:
            return c
    return None


def demo_route() -> None:
    """Demo sin red — imprime decisiones de ejemplo. Útil para verificación manual.

    No requiere backend ni Mongo. Solo importa el módulo.
    """
    snap_hf = EngineStateSnapshot(
        engine_mode="hf_space",
        connected=True,
        hf_token_available=True,
        comfyui_connected=False,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=True,
        allow_paid_cloud=False,
        private_mode=False,
    )
    d = route(TaskType.IMAGE_GENERATE, Policy.AUTO, snap_hf)
    print(f"[demo] image_generate + auto + HF token → {d.selected_provider} "
          f"(kind={d.selected_provider_kind}, model={d.selected_model})")

    snap_priv = EngineStateSnapshot(
        engine_mode="local_comfyui",
        connected=True,
        hf_token_available=True,
        comfyui_connected=True,
        ollama_available=True,
        gemini_key_available=False,
        qwen_key_available=False,
        allow_cloud=False,
        allow_paid_cloud=False,
        private_mode=True,
    )
    d = route(TaskType.IMAGE_GENERATE, Policy.LOCAL_PRIVATE, snap_priv)
    print(f"[demo] image_generate + local_private + ComfyUI → {d.selected_provider} "
          f"(kind={d.selected_provider_kind})")


if __name__ == "__main__":
    demo_route()
