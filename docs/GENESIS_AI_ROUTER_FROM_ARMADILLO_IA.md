# Génesis AI Router — Port desde Armadillo IA

> Estado: DIAGNÓSTICO / DISEÑO — sin código portado todavía  
> Fecha: junio 2026

---

## 1. Repos identificados

| Rol | Ruta |
|---|---|
| **SOURCE** (solo lectura) | `D:\Armadillo ai - copia` |
| **TARGET** (producción) | `D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video` |

El repo fuente `D:\Armadillo ai - copia` contiene el motor real. No tiene remote configurado (es copia local de seguridad). **No se toca.**

---

## 2. Motor encontrado en Armadillo IA

Arquitectura de 3 capas:

```
Usuario / UI
    ↓
ArmadilloOrchestrator.ts      ← orquestador de turno
    ├─ RealModelRouterAdapter.ts  ← decide qué modelo usar
    ├─ GatewayClient.ts           ← capa de transporte (mock/ollama/openai-compat)
    └─ Tools (view_file)          ← herramientas seguras
```

### Archivos fuente encontrados

| Archivo | Existe | Qué hace | Reusable para Génesis | Riesgo |
|---|---|---|---|---|
| `src/engine-adapters/armadillo-model-router/RealModelRouterAdapter.ts` | ✅ | Scoring y selección de modelo por tarea, presupuesto, latencia, localidad | ✅ Núcleo reusable — solo cambiar modos y catálogo | Bajo |
| `src/engine-adapters/armadillo-model-router/armadilloRouterTypes.ts` | ✅ | Tipos: `ArmadilloMode`, `Capability`, `ModelCandidate`, `RoutingDecision` | ✅ Como base de tipos Python | Bajo |
| `src/engine-adapters/armadillo-orchestrator/ArmadilloOrchestrator.ts` | ✅ | Orquesta turno: router → gateway → validación | ⚠️ Parcialmente reusable — la validación JSON es específica de Armadillo | Bajo |
| `src/engine-adapters/armadillo-orchestrator/orchestratorTypes.ts` | ✅ | Interfaces de deps, entrada/salida del orquestador | ✅ Base de tipos | Bajo |
| `src/engine-adapters/armadillo-orchestrator/createArmadilloOrchestrator.ts` | ✅ | Factory del orquestador con deps | ✅ Patrón reusable | Bajo |
| `src/engine-adapters/armadillo-ai-gateway/GatewayClient.ts` | ✅ | Transport unificado: mock / ollama-local / openai-compat | ✅ Patrón reusable — Génesis ya tiene backend Python equivalente | Bajo |
| `src/engine-adapters/armadillo-ai-gateway/gatewayTypes.ts` | ✅ | Tipos de gateway: provider, mensaje, input/output | ✅ Como referencia de contratos | Bajo |
| `src/engine-adapters/armadillo-ai-gateway/providers/OllamaProvider.ts` | ✅ | Llama Ollama `/api/generate`, health check, timeout, mock fallback | ✅ Génesis ya tiene equivalente en Python — confirma el patrón | Bajo |
| `src/engine-adapters/armadillo-tools/review.tools.ts` | ✅ | Tool `view_file` segura (mock) | ❌ Específico de armadillo_review — no aplica a Génesis | Sin riesgo |
| `src/lib/classifyPrompt.ts` | ✅ | Clasificador de industria desde texto libre (SectionForge) | ❌ Dominio completamente distinto | Sin riesgo |
| `backend/main.py` | ✅ | FastAPI router adaptativo con SQLite feedback, RouteRequest/RouteResponse | ✅ Patrón RouteRequest/Response y FALLBACK_ROUTES muy reusable | Bajo |
| `scripts/armadillo-orchestrator-demo.ts` | ✅ | Demo E2E del orquestador | ❌ Solo referencia — no portar | Sin riesgo |
| `src/prompts/armadillo/*.md` | ✅ | Prompts de sistema por modo (review, fix, build, design) | ⚠️ Referencia para prompts de Génesis — adaptar, no copiar | Bajo |

---

## 3. Qué hace el motor original — respuestas concretas

| Pregunta | Respuesta |
|---|---|
| ¿Qué tareas clasifica? | `armadillo_review`, `fix`, `build`, `design`, `refactor` + `sectionforge_*` — son tareas de **code review y generación web**, no vídeo/foto |
| ¿Qué proveedores conoce? | Qwen Plus (batch + realtime), GPT-5.5, Claude Sonnet, Gemini Flash, Ollama local (Qwen3.5, Llama3.1) |
| ¿Cómo decide modelo? | Scoring ponderado: capability_match (50%) + budget_fit (20%) + latency_fit (15%) + local_pref (10%) + agent_pref (5%) |
| ¿Tiene fallback? | Sí — `GatewayClient` cae a `mock` si el proveedor real no está disponible. `OllamaProvider` cae a mock-fallback si Ollama no responde |
| ¿Tiene modo Auto? | Sí — `preferLocal=false` + `budget='standard'` = elige el mejor disponible |
| ¿Tiene modo privado/local? | Sí — `preferLocal=true` prioriza Ollama local con bonus +0.25 en scoring |
| ¿Distingue texto, código, imagen, vídeo? | ❌ Solo texto y código — imagen y vídeo NO están en el catálogo |
| ¿Dónde guarda config? | Sin persistencia — stateless. El backend de Armadillo IA tiene SQLite para feedback adaptativo |
| ¿Cómo evita mocks? | `strict=true` en `CallModelInput` lanza excepción si el proveedor real no está disponible |
| Núcleo reusable | ✅ Sí — el algoritmo de scoring es genérico y agnóstico de dominio |
| Requiere adaptación | ✅ Sí — cambiar modos (tareas), catálogo de candidatos y tipos de capabilities |
| Piezas que NO se portan | `classifyPrompt.ts`, `review.tools.ts`, prompts de armadillo_review/fix, `sectionforge_*` modes |
| Piezas que SÍ se portan | Algoritmo de scoring, patrón OrchestratorDeps, GatewayClient patrón, RouteRequest/Response |

---

## 4. Génesis — estado actual de routing

| Tarea Génesis | Motor actual | Endpoint | Archivo backend |
|---|---|---|---|
| Chat conversacional | Ollama (Gemma local) — Preview Gemini/Qwen | `POST /api/assistant/chat` | `server.py: assistant_chat()` |
| Prompts / Director visual | Ollama o llama-server | `POST /api/narrative-prompt/generate` | `server.py: narrative_prompt_generate()` |
| Generar fotografía | HF Inference API / FLUX.1-schnell — ComfyUI si local | `POST /api/generate/photo` → `flux_image_service.py` | `flux_image_service.py` |
| Editar fotografía | ComfyUI (inpaint/sculptor) | `POST /api/image/edit` | `server.py: image_edit_apply()` |
| Upscale | ComfyUI + Real-ESRGAN | `POST /api/image/process/upscale` | `server.py: process_image_upscale()` |
| Imagen → Vídeo | HF Space Omni-Video-Factory o ComfyUI | `POST /api/generate/i2v` | `engines.py` |
| Texto → Vídeo | HF Space o ComfyUI | `POST /api/generate/t2v` | `engines.py` |
| Extender vídeo | HF Space o ComfyUI | `POST /api/generate/extend` | `engines.py` |

**No existe ningún router central en Génesis.** Cada endpoint decide directamente qué motor usar según `engineStatus.mode`. No hay scoring, no hay fallback chain declarativa, no hay policy.

---

## 5. Diseño del port — `backend/genesis_ai_router.py`

### TaskType (Génesis)

```python
TaskType = Literal[
    "chat",               # asistente conversacional
    "text_prompt",        # Director visual, prompts creativos
    "story_bible",        # Story Bible, narrativa larga
    "image_generate",     # Crear Fotografía
    "image_edit",         # Escultor / Inpaint
    "upscale",            # Mejora IA
    "video_i2v",          # Imagen → Vídeo
    "video_t2v",          # Texto → Vídeo
    "video_extend",       # Extender clip
    "director_visual",    # Director Visual — mezcla texto + referentes
    "private_sensitive",  # Modo privado — sin cloud
]
```

### Policy (Génesis)

```python
Policy = Literal[
    "auto",           # Mejor motor disponible
    "fastest",        # Menor latencia
    "best_quality",   # Mayor calidad
    "cheapest",       # Menor coste
    "local_private",  # Solo local — sin cloud
    "cloud_allowed",  # Permite cloud
    "no_cloud",       # Bloquea cloud
    "fallback_allowed", # Permite degradación a mock/demo
]
```

### Catálogo de candidatos para Génesis

```python
GENESIS_CATALOG = [
    # TEXT
    {
        "id": "ollama_gemma_local",
        "label": "Ollama · Gemma local",
        "provider": "ollama",
        "capabilities": ["chat", "text_prompt", "story_bible", "director_visual"],
        "is_local": True,
        "cost_usd_per_req": 0.0,
        "latency_ms": 1200,
        "quality": 0.72,
        "privacy": "local",
    },
    {
        "id": "gemini_flash_preview",
        "label": "Gemini Flash (Preview)",
        "provider": "gemini",
        "capabilities": ["chat", "text_prompt"],
        "is_local": False,
        "cost_usd_per_req": 0.001,  # referencial
        "latency_ms": 900,
        "quality": 0.84,
        "privacy": "cloud",
        "implementation_status": "preview",
    },
    {
        "id": "qwen_plus_preview",
        "label": "Qwen Plus (Preview)",
        "provider": "qwen_dashscope",
        "capabilities": ["chat", "text_prompt", "story_bible"],
        "is_local": False,
        "cost_usd_per_req": 0.002,
        "latency_ms": 1600,
        "quality": 0.79,
        "privacy": "cloud",
        "implementation_status": "preview",
    },
    # IMAGE
    {
        "id": "hf_flux_api",
        "label": "HF Inference API · FLUX.1-schnell",
        "provider": "hf_space",
        "capabilities": ["image_generate"],
        "is_local": False,
        "cost_usd_per_req": 0.003,
        "latency_ms": 5000,
        "quality": 0.82,
        "privacy": "cloud",
        "implementation_status": "active",
    },
    {
        "id": "comfyui_local_image",
        "label": "ComfyUI local · SDXL/FLUX",
        "provider": "local_comfyui",
        "capabilities": ["image_generate", "image_edit", "upscale"],
        "is_local": True,
        "cost_usd_per_req": 0.0,
        "latency_ms": 8000,
        "quality": 0.88,
        "privacy": "local",
        "implementation_status": "active",
    },
    {
        "id": "bfl_flux_api_future",
        "label": "FLUX API / BFL (Futuro)",
        "provider": "bfl",
        "capabilities": ["image_generate"],
        "is_local": False,
        "cost_usd_per_req": 0.04,
        "latency_ms": 3000,
        "quality": 0.95,
        "privacy": "cloud",
        "implementation_status": "planned",
    },
    # VIDEO
    {
        "id": "hf_space_video",
        "label": "HF Space Omni-Video-Factory",
        "provider": "hf_space",
        "capabilities": ["video_i2v", "video_t2v", "video_extend"],
        "is_local": False,
        "cost_usd_per_req": 0.0,  # ZeroGPU compartido
        "latency_ms": 90000,
        "quality": 0.80,
        "privacy": "cloud",
        "implementation_status": "active",
    },
    {
        "id": "comfyui_local_video",
        "label": "ComfyUI local · WAN",
        "provider": "local_comfyui",
        "capabilities": ["video_i2v", "video_t2v", "video_extend"],
        "is_local": True,
        "cost_usd_per_req": 0.0,
        "latency_ms": 120000,
        "quality": 0.85,
        "privacy": "local",
        "implementation_status": "active",
    },
    # MOCK / DEMO
    {
        "id": "demo_mock",
        "label": "Demo (mock)",
        "provider": "mock",
        "capabilities": [
            "chat", "text_prompt", "image_generate", "video_i2v",
            "video_t2v", "video_extend", "upscale", "image_edit",
        ],
        "is_local": True,
        "cost_usd_per_req": 0.0,
        "latency_ms": 100,
        "quality": 0.1,
        "privacy": "local",
        "implementation_status": "active",
    },
]
```

### RoutingDecision (Génesis)

```python
@dataclass
class GenesisRoutingDecision:
    task_type: str
    policy: str
    selected_provider: str
    selected_model: str
    reason: str
    endpoint: str
    privacy_level: str              # "local" | "cloud" | "demo"
    estimated_cost_usd: float | None
    fallback_chain: list[str]
    implementation_status: str      # "active" | "preview" | "planned"
    requires_confirmation: bool     # True si coste significativo o cloud
    mocked: bool
```

---

## 6. Matriz de adaptación — tarea Génesis vs router Armadillo

| Tarea Génesis | Motor actual | Router Armadillo equivalente | Adaptación necesaria |
|---|---|---|---|
| `chat` | `ollama` vía `/api/assistant/chat` | `armadillo_review` con `preferLocal=True` | Añadir Gemini/Qwen como alternativas cloud |
| `text_prompt` / Director | `ollama/llama_server` | `armadillo_build` con `preferLocal` | Añadir Qwen batch para Story Bible |
| `story_bible` | No existe routing | `sectionforge_narrative` con `batch_support` | Nuevo — Qwen Plus batch recomendado |
| `image_generate` | `hf_flux_api` o `comfyui` | No existe — nuevo dominio | Nuevo — scoring por localidad y privacidad |
| `image_edit` / `upscale` / `inpaint` | `comfyui` solo | No existe | Nuevo — solo si ComfyUI activo |
| `video_i2v/t2v/extend` | `hf_space` o `comfyui` | No existe | Nuevo — scoring por engine_mode |
| `private_sensitive` | No existe como policy | `preferLocal=true` boost | Nuevo — bloquear candidatos cloud |

---

## 7. Archivos a crear/modificar (plan por commits pequeños)

### Fase A — Tipos y catálogo (sin tocar producción)

| Archivo | Acción | Riesgo |
|---|---|---|
| `backend/genesis_ai_router.py` | Crear — tipos, catálogo, scoring, `route()` | Bajo — no modifica server.py |
| `docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md` | Este documento | Sin riesgo |

### Fase B — Integrar con `assistant_chat` (solo texto)

| Archivo | Acción | Riesgo |
|---|---|---|
| `backend/server.py` | Llamar `genesis_router.route(task="chat", policy=policy)` desde `assistant_chat()` | **Requiere aprobación** — toca server.py |
| `frontend/src/lib/assistantProviderStore.js` | Pasar `policy` como parámetro adicional | Bajo |
| `frontend/src/components/assistant/AssistantTripleMenu.jsx` | UI para seleccionar `policy` (auto/local/cloud) | Bajo |

### Fase C — Integrar con generación de foto

| Archivo | Acción | Riesgo |
|---|---|---|
| `backend/server.py` | Llamar `genesis_router.route(task="image_generate", policy=policy)` desde `/api/generate/photo` | **Requiere aprobación** |
| `backend/flux_image_service.py` | Adaptar para recibir `provider_id` del router | Medio |

### Fase D — Integrar con vídeo

| Archivo | Acción | Riesgo |
|---|---|---|
| `backend/engines.py` | Recibir `provider_id` del router | **Requiere aprobación** |

### Fase E — UI selector de policy

| Archivo | Acción | Riesgo |
|---|---|---|
| `frontend/src/components/CrearFotografiaPanel.jsx` | Botón policy: Auto / Local / Cloud | Bajo |
| `frontend/src/components/EngineDialog.jsx` | Mostrar routing decision actual | Bajo |

---

## 8. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Tocar `server.py` introduce bugs en producción | Alto | Añadir `genesis_ai_router.py` como módulo independiente primero; integrar en un commit separado y aprobado |
| Scoring incorrecto envía a proveedor cloud sin querer | Medio | `requires_confirmation=True` para cualquier candidato cloud con coste > 0 |
| `preview` providers (Gemini/Qwen) pueden ser seleccionados sin API key | Medio | Router debe filtrar `implementation_status="preview"` si no hay key configurada |
| Catálogo de modelos desactualizado | Bajo | El catálogo es configurable y no está hardcodeado en prod |
| Dependencia de Armadillo IA como fuente | Sin riesgo | Armadillo IA es solo lectura — el código portado vive en Génesis |

---

## 9. Política cloud / local / producción (según definición del usuario)

> **HF FLUX** = motor cloud práctico para desarrollo/MVP  
> **ComfyUI/local** = modo privado y controlado  
> **Producción** = proveedor propio, límites, coste y consentimiento

El router implementa exactamente esta política como policies:

| Policy | Candidatos permitidos | Uso |
|---|---|---|
| `auto` | Todos activos | Default — elige el mejor disponible |
| `local_private` / `no_cloud` | Solo `is_local=True` | Proyectos privados, material sensible |
| `cloud_allowed` | Todos | Previews, desarrollo, MVP |
| `cheapest` | Filtra por `cost_usd_per_req` | Máximo volumen |
| `best_quality` | Filtra por `quality` | Entrega final |
| `fastest` | Filtra por `latency_ms` | Iteración rápida |

---

## 10. Plan de implementación por fases

| Fase | Tarea | Archivos | Estado |
|---|---|---|---|
| **A** | Crear módulo `genesis_ai_router.py` independiente | Solo `backend/genesis_ai_router.py` | Listo para implementar |
| **B** | Integrar en `assistant_chat` | `server.py` (requiere aprobación) | Pendiente aprobación |
| **C** | Integrar en generación de foto | `server.py` + `flux_image_service.py` | Pendiente aprobación |
| **D** | Integrar en vídeo | `engines.py` (requiere aprobación) | Pendiente aprobación |
| **E** | UI selector de policy | Componentes frontend | Pendiente B+C |
| **F** | Feedback adaptativo (SQLite) | `backend/genesis_feedback.py` | Futuro — no urgente |

---

*Este documento es de referencia interna. No contiene claves ni código ejecutable.*  
*El motor fuente en `D:\Armadillo ai - copia` NO fue modificado.*
