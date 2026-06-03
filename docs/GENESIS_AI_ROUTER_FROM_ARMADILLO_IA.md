# Génesis AI Router — Port desde Armadillo IA

> Estado: DISEÑO — pendiente aprobación Fase A. No hay código implementado.  
> Fecha: junio 2026

---

## ⚠️ INVARIANTES DEL REPO — EL ROUTER NO PUEDE VIOLAR ESTAS REGLAS

> Estas reglas describen cómo funciona Génesis hoy. Cualquier router que se implemente
> debe respetarlas sin excepción. Si el router contradice una invariante, el sistema se rompe.

### Regla fundamental: provider ≠ service ≠ model ≠ task

Estos cuatro conceptos son distintos. Confundirlos es el error más grave que puede cometer el router.

| Concepto | Qué es | Ejemplo foto | Ejemplo vídeo |
|---|---|---|---|
| **task** | Qué quiere hacer el usuario | `image_generate` | `video_i2v` |
| **provider** | Identificador del sistema que ejecuta | `hf_inference_api` | `hf_space` |
| **service** | El servicio externo real al que se llama | Hugging Face Inference API (REST) | HF Space `FrameAI4687/Omni-Video-Factory` (Gradio/ZeroGPU) |
| **model** | El modelo de IA dentro del servicio | `FLUX.1-schnell` (fallback) | Wan2.2 (dentro del Space) |

### Tabla de invariantes

| # | Invariante | Descripción | Consecuencia si se viola |
|---|---|---|---|
| I-1 | `hf_inference_api` es **solo para foto** | POST REST a `router.huggingface.co`. Gestionado por `flux_image_service.py`. Endpoint: `/api/generate/photo` | Router envía tarea de vídeo a la API de imagen → error de tipo o generación incorrecta |
| I-2 | `hf_space` es **solo para vídeo** | Gradio client a `FrameAI4687/Omni-Video-Factory` (ZeroGPU, Wan2.2). Gestionado por `engines.py`. Endpoints: `/api/generate/i2v`, `/api/generate/t2v`, `/api/generate/extend` | Router envía foto al Space de vídeo → el Space no acepta ese tipo de job |
| I-3 | `hf_inference_api` y `hf_space` **comparten `HF_TOKEN`** pero son servicios distintos | El mismo token se usa en ambos, pero las URLs, protocolos y modelos son completamente diferentes | No confundir "mismo token" con "mismo proveedor" |
| I-4 | El **fallback de modelo de foto** pertenece a `flux_image_service.py` | `shauray/FLUX-UNCENSORED-merged` → `FLUX.1-schnell`. El router no gestiona modelos alternativos de imagen | Router define su propia lista de modelos de foto → doble fallback contradictorio, reintentos duplicados |
| I-5 | `local_comfyui` sirve **tanto imagen como vídeo** pero con `job_type` distinto | Imagen: `job_type=flux_image` o `sculptor`. Vídeo: `job_type=i2v`, `t2v`, `extend`. La distinción la hace `engines.py` | Router pasa `provider=local_comfyui` sin `job_type` → `engines.py` no sabe qué workflow ejecutar |
| I-6 | El **modo global del engine** (`ENGINE_MODE`) es la fuente de verdad de qué motor está activo | `config.mode` en `engines.py`. El router debe leerlo como `EngineStateSnapshot`, no asumir nada | Router asume ComfyUI disponible sin verificar → genera errores 503 en producción |
| I-7 | **`no_cloud` y `local_private`** no están enforced en el backend actual | El router puede elegir candidatos locales, pero `server.py` y `flux_image_service.py` no tienen guard que bloquee cloud si el código los llama directamente | Enforcement falso: el usuario cree que está en modo privado pero los prompts salen a cloud |
| I-8 | El router es un **módulo de decisión**, no un ejecutor | No llama a HF, ComfyUI ni Ollama directamente. Solo devuelve una `GenesisRoutingDecision`. El caller (server.py) decide si la usa | Router intenta llamar servicios externos → viola el principio de separación, duplica lógica |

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

> Sin router central. Cada endpoint decide directamente según `ENGINE_MODE`. No hay scoring, policy ni fallback chain declarativa.

### FOTO — flujo real (invariante I-1, I-3, I-4)

```
Frontend → POST /api/generate/photo
              ↓
         server.py: generate_photo()
              ↓ params["flux_mode"] = req.flux_mode or "hf_api"
         flux_image_service.run_flux_job()
              ↓
         provider: hf_inference_api
         service:  router.huggingface.co (REST)
         modelo:   shauray/FLUX-UNCENSORED-merged
                     → falla → FLUX.1-schnell  (gestionado por flux_image_service)
```

- **Archivo responsable:** `flux_image_service.py`
- **Provider identificador en el router:** `hf_inference_api`
- **NO es HF Space.** No usa Gradio. No usa ZeroGPU.

### VÍDEO — flujo real (invariante I-2, I-3, I-5)

```
Frontend → POST /api/generate/i2v  (o t2v / extend)
              ↓
         server.py: _run_generation()
              ↓ job_type="i2v"
         engines.generate(job_type, params)
              ↓ según config.mode
         if mode == "hf_space":
             _generate_hf()  → gradio_client → FrameAI4687/Omni-Video-Factory
                                service: HF Space (Gradio/ZeroGPU)
                                modelo/workflow: Wan2.2
         if mode == "local_comfyui":
             _generate_comfyui()  → ComfyUI :8188
         if mode == "mock":
             _generate_mock()
```

- **Archivo responsable:** `engines.py`
- **Provider identificador en el router:** `hf_space` (vídeo) o `local_comfyui` (local)
- **NO es HF Inference API.** No usa REST de imagen.

### Tabla completa de routing actual

| Tarea | Provider (router) | Service real | Archivo backend | Endpoint |
|---|---|---|---|---|
| Chat conversacional | `ollama` | Ollama `:11434` | `server.py` | `POST /api/assistant/chat` |
| Prompts / Director | `ollama` / `llama_server` | Ollama o llama-server | `server.py` | `POST /api/narrative-prompt/generate` |
| **Generar foto** | **`hf_inference_api`** | **HF Inference API (REST)** | **`flux_image_service.py`** | **`POST /api/generate/photo`** |
| Editar foto | `local_comfyui` | ComfyUI `:8188` | `server.py` | `POST /api/image/edit` |
| Upscale | `local_comfyui` | ComfyUI `:8188` | `server.py` | `POST /api/image/process/upscale` |
| **Imagen → Vídeo** | **`hf_space`** | **HF Space Omni-Video-Factory (Gradio)** | **`engines.py`** | **`POST /api/generate/i2v`** |
| **Texto → Vídeo** | **`hf_space`** | **HF Space Omni-Video-Factory (Gradio)** | **`engines.py`** | **`POST /api/generate/t2v`** |
| **Extender vídeo** | **`hf_space`** | **HF Space Omni-Video-Factory (Gradio)** | **`engines.py`** | **`POST /api/generate/extend`** |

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
    # ── IMAGEN ─────────────────────────────────────────────────────────────────
    # IMPORTANTE: hf_inference_api ≠ hf_space.
    # hf_inference_api = POST REST a router.huggingface.co (foto).
    # hf_space         = Gradio ZeroGPU Space (vídeo). Son servicios distintos.
    {
        "id": "hf_flux_api",
        "label": "HF Inference API · FLUX.1-schnell",
        "provider": "hf_inference_api",          # ← CORRECTO (no hf_space)
        "capabilities": ["image_generate"],
        "is_local": False,
        "cost_usd_per_req": 0.003,               # referencial; depende del token
        "latency_ms": 5000,
        "quality": 0.82,
        "privacy": "cloud",
        "requires_token": "HF_TOKEN",
        "implementation_status": "active",
        "endpoint": "/api/generate/photo",
        # El fallback de modelo (shauray/FLUX-UNCENSORED-merged → FLUX.1-schnell)
        # lo gestiona flux_image_service.py internamente con reintentos y circuit breaker.
        # El router NO debe definir su propia fallback_chain de modelos para imagen:
        # solo elige el proveedor. El servicio ya maneja la degradación de modelo.
        "fallback_note": "handled_by_flux_image_service — no duplicar aquí",
    },
    {
        "id": "comfyui_local_image",
        "label": "ComfyUI local · SDXL/FLUX workflows",
        "provider": "local_comfyui",
        "capabilities": ["image_generate", "image_edit", "upscale"],
        "is_local": True,
        "cost_usd_per_req": 0.0,
        "latency_ms": 8000,
        "quality": 0.88,
        "privacy": "local",
        "requires_token": None,
        "implementation_status": "active",
        "endpoint": "/api/generate/photo",        # mismo endpoint, job_type diferente
        # engines.py distingue imagen de vídeo por job_type ("flux_image", "sculptor")
        # El router debe pasar job_type junto con provider_id al llamar a server.py.
        "comfyui_job_type_note": "image usa job_type=flux_image o sculptor; vídeo usa i2v/t2v/extend",
    },
    {
        "id": "bfl_flux_api_future",
        "label": "FLUX API / BFL (Futuro producción)",
        "provider": "bfl_api",
        "capabilities": ["image_generate"],
        "is_local": False,
        "cost_usd_per_req": 0.04,
        "latency_ms": 3000,
        "quality": 0.95,
        "privacy": "cloud",
        "requires_token": "BFL_API_KEY",
        "implementation_status": "planned",
    },
    # ── VÍDEO ──────────────────────────────────────────────────────────────────
    # hf_space = HF Space Omni-Video-Factory (Gradio/ZeroGPU, Wan2.2).
    # DISTINTO de hf_inference_api usada para foto.
    {
        "id": "hf_space_video",
        "label": "HF Space · Omni-Video-Factory (Wan2.2)",
        "provider": "hf_space",                  # ← CORRECTO para vídeo
        "capabilities": ["video_i2v", "video_t2v", "video_extend"],
        "is_local": False,
        "cost_usd_per_req": 0.0,                 # ZeroGPU compartido — puede haber cola
        "latency_ms": 90000,
        "quality": 0.80,
        "privacy": "cloud",
        "requires_token": "HF_TOKEN",
        "implementation_status": "active",
        "space_id": "FrameAI4687/Omni-Video-Factory",
        "endpoints": ["/api/generate/i2v", "/api/generate/t2v", "/api/generate/extend"],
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
    selected_provider: str          # "hf_inference_api" | "hf_space" | "local_comfyui" | "ollama" | "demo"
    selected_model: str             # modelo concreto (p.ej. "FLUX.1-schnell", "gemma3:4b")
    job_type: str                   # "flux_image" | "i2v" | "t2v" | "extend" | "sculptor" | "chat"
                                    # necesario para que engines.py sepa el workflow ComfyUI a usar
    reason: str
    endpoint: str                   # endpoint backend que debe llamar el frontend
    privacy_level: str              # "local" | "cloud" | "demo"
    estimated_cost_usd: float | None
    # fallback_chain es de PROVEEDORES (no modelos).
    # Para imagen: ["hf_inference_api", "demo_mock"] — el modelo fallback lo maneja flux_image_service internamente.
    # Para vídeo: ["hf_space", "local_comfyui", "demo_mock"].
    fallback_chain: list[str]
    implementation_status: str      # "active" | "preview" | "planned"
    requires_confirmation: bool     # True si coste > 0 o provider cloud con datos sensibles
    mocked: bool
    engine_state_used: dict         # snapshot del /api/engine/status consultado antes del scoring
                                    # {mode, connected, hf_token_present, comfyui_url_set}
```

> **Nota crítica sobre fallback de imagen:** el router solo gestiona fallback a nivel de *proveedor*
> (ej. si HF Inference API no responde, pasar a ComfyUI o demo). El fallback de *modelo*
> (shauray/FLUX-UNCENSORED-merged → FLUX.1-schnell) lo gestiona `flux_image_service.py`
> de forma autónoma. No interferir con esa lógica.

---

## 5b. Requisitos de diseño corregidos post-diagnóstico

### Estado en tiempo real — obligatorio antes de calcular el scoring

El catálogo tiene `implementation_status` estático, pero los motores cambian de estado en tiempo real.
**El router debe recibir el estado actual antes de evaluar candidatos**, no fiarse del catálogo.

```python
# Input requerido al router (además de task_type y policy):
@dataclass
class EngineStateSnapshot:
    engine_mode: str            # "mock" | "hf_space" | "local_comfyui"
    connected: bool             # /api/engine/status → connected
    hf_token_present: bool      # bool(os.environ.get("HF_TOKEN"))
    comfyui_url_set: bool       # bool(config.comfyui_url)
    comfyui_reachable: bool     # True si /system_stats responde en <2s

# Reglas de filtrado previo al scoring:
# - Si not hf_token_present → filtrar todos los candidatos con requires_token="HF_TOKEN"
# - Si not comfyui_reachable → filtrar candidatos con provider="local_comfyui"
# - Si not connected → solo demo_mock disponible
```

Fuente del snapshot: el servidor puede llamar a `engine_status()` (ya existe en `engines.py`)
antes de invocar `genesis_router.route()`. No requiere nueva API.

---

### Policy `no_cloud` / `local_private` — diseño preparado, enforcement pendiente

El router puede filtrar candidatos cloud del catálogo para estas policies.
Sin embargo, **el backend actual no tiene ningún guard que impida el envío a cloud**
si el código ignora la decisión del router.

Estado actual:

| Mecanismo | Estado |
|---|---|
| Filtrado en catálogo (router elige solo candidatos locales) | ✅ Diseñado |
| `requires_confirmation=True` en candidatos cloud | ✅ Diseñado |
| Guard en `server.py` que rechaza requests cloud si policy=no_cloud | ❌ Pendiente implementar (Fase B/C) |
| UI que muestra advertencia antes de enviar datos sensibles a cloud | ❌ Pendiente (Fase E) |
| Bloqueo real en `flux_image_service.py` si política local | ❌ Pendiente (Fase C) |

> **Hasta que se implementen los guards reales, `no_cloud` y `local_private` son solo
> etiquetas orientativas. No impiden que el código subyacente llame a HF si el modo
> del engine es `hf_space`.**

---

### Coordinación con el fallback interno de `flux_image_service.py`

El servicio de foto tiene su propio sistema de fallback de modelos (ya funciona en producción):

```
Modelo principal (shauray/FLUX-UNCENSORED-merged)
    → falla / 429 / 5xx
    → reintento con backoff (GENESIS_FLUX_HF_MAX_ATTEMPTS)
    → circuit breaker (flux_hf_circuit.py)
    → fallback a FLUX.1-schnell (GENESIS_FLUX_HF_FALLBACK_MODEL)
```

El router de Génesis opera **un nivel más arriba**: decide qué *proveedor* usar.
Si decide `hf_inference_api`, el servicio gestiona autónomamente los modelos.
El router **no debe** definir su propia lista de modelos alternativos para imagen.

```
Router Génesis:
  hf_inference_api → comfyui_local_image → demo_mock   (fallback de PROVEEDOR)
                          ↓
              flux_image_service.py:
                modelo_A → modelo_B → schnell           (fallback de MODELO — interno)
```

---

## 6. Matriz de adaptación — tarea Génesis vs router Armadillo

| Tarea Génesis | Motor actual | Router Armadillo equivalente | Adaptación necesaria |
|---|---|---|---|
| `chat` | `ollama` vía `/api/assistant/chat` | `armadillo_review` con `preferLocal=True` | Añadir Gemini/Qwen como alternativas cloud |
| `text_prompt` / Director | `ollama/llama_server` | `armadillo_build` con `preferLocal` | Añadir Qwen batch para Story Bible |
| `story_bible` | No existe routing | `sectionforge_narrative` con `batch_support` | Nuevo — Qwen Plus batch recomendado |
| `image_generate` | `hf_inference_api` (foto REST) o `comfyui` | No existe — nuevo dominio | Nuevo — scoring por localidad y privacidad. Provider = `hf_inference_api`, no `hf_space` |
| `image_edit` / `upscale` / `inpaint` | `comfyui` solo | No existe | Nuevo — solo si ComfyUI activo |
| `video_i2v/t2v/extend` | `hf_space` o `comfyui` | No existe | Nuevo — scoring por engine_mode |
| `private_sensitive` | No existe como policy | `preferLocal=true` boost | Nuevo — bloquear candidatos cloud |

---

## 7. Archivos a crear/modificar (plan por commits pequeños)

### Fase A — Tipos y catálogo (sin tocar producción) — pendiente aprobación

| Archivo | Acción | Riesgo |
|---|---|---|
| `backend/genesis_ai_router.py` | Crear — tipos, catálogo corregido, `EngineStateSnapshot`, scoring, `route()` | Bajo — no modifica server.py |
| `docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md` | Correcciones de diseño (este paso) | Sin riesgo |

**Restricciones de Fase A:**
- Archivo nuevo: `backend/genesis_ai_router.py` — módulo aislado, importable, testeable solo.
- `server.py` **no se toca** — el router no está conectado a ningún endpoint todavía.
- `engines.py` **no se toca**.
- `flux_image_service.py` **no se toca**.
- Frontend **no se toca**.
- El módulo incluye una función `demo_route()` que imprime decisiones sin llamar a red.

**Correcciones obligatorias en el catálogo de Fase A:**
- `hf_flux_api.provider = "hf_inference_api"` — NO `"hf_space"`.
- `hf_space_video.provider = "hf_space"` — correcto, mantener.
- `RoutingDecision` incluye `job_type` y `engine_state_used`.
- Función `route()` recibe `EngineStateSnapshot` y filtra candidatos no disponibles antes del scoring.
- `fallback_chain` para imagen = `["hf_inference_api", "demo_mock"]` — sin lista de modelos.
- No definir modelos alternativos para imagen (lo gestiona `flux_image_service` internamente).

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
| Confundir `hf_space` (vídeo) con `hf_inference_api` (foto) | Alto | Catálogo corregido: `hf_flux_api.provider = "hf_inference_api"`. Añadir validación en `route()` que rechaza `hf_space` para `task_type=image_generate` |
| Doble fallback contradictorio en foto | Medio | Router solo define fallback de proveedor. Fallback de modelo delegado 100% en `flux_image_service.py` |
| Scoring incorrecto envía a proveedor cloud sin querer | Medio | `requires_confirmation=True` para candidatos cloud + filtrado por `EngineStateSnapshot.hf_token_present` |
| `no_cloud` policy sin enforcement real | Alto | Documentado como pendiente. Guards reales en `server.py` y `flux_image_service.py` — Fase B/C |
| `preview` providers seleccionados sin API key | Medio | Router filtra `implementation_status="preview"` si key no detectada en snapshot |
| Catálogo estático no refleja estado real | Medio | `EngineStateSnapshot` requerido como input — filtra candidatos no disponibles antes del scoring |
| Dependencia de Armadillo IA como fuente | Sin riesgo | Armadillo IA es solo lectura — código portado vive en Génesis |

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
| **A** | Crear módulo `genesis_ai_router.py` independiente con catálogo corregido, `EngineStateSnapshot`, scoring y `demo_route()` | Solo `backend/genesis_ai_router.py` | ✅ Diseño listo — aprobación para implementar pendiente |
| **B** | Integrar en `assistant_chat` — pasar policy al router, usar decisión | `server.py` | ⏳ Pendiente aprobación — toca server.py |
| **C** | Integrar en generación de foto — router decide `hf_inference_api` vs `comfyui` vs `demo`; no interferir con fallback de modelo interno | `server.py` + coordinar con `flux_image_service.py` | ⏳ Pendiente aprobación |
| **D** | Integrar en vídeo — router decide `hf_space` vs `comfyui_local_video` vs `demo`; pasar `job_type` | `engines.py` | ⏳ Pendiente aprobación |
| **E** | UI selector de policy (Auto/Local/Cloud) + guardrail `no_cloud` | Componentes frontend + guards en server.py | ⏳ Pendiente B+C |
| **F** | Feedback adaptativo (SQLite) — aprender de resultados reales | `backend/genesis_feedback.py` | 🔮 Futuro — no urgente |

---

*Este documento es de referencia interna. No contiene claves ni código ejecutable.*  
*El motor fuente en `D:\Armadillo ai - copia` NO fue modificado.*
