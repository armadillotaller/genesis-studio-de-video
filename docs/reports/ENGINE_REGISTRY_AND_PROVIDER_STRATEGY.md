# Engine Registry & Provider Strategy — Génesis Studio
**Fecha:** 2 de junio de 2026  
**Estado:** Diseño documental — sin implementación de código

---

## 1. Resumen ejecutivo

Génesis Studio no es una app que usa un único motor. Es una **capa de integración de motores** que conecta al usuario con lo mejor disponible en cada momento: local, cloud y BYOM.

La estrategia se basa en tres principios:

1. **Independencia de proveedor** — Nunca una dependencia única. Si fal.ai cierra o FLUX cambia de licencia, el usuario no pierde funcionalidad.
2. **Elección informada** — El usuario sabe qué motor usa, qué cuesta, cuánta privacidad tiene y qué calidad esperar. La app no cambia motor sin permiso.
3. **Extensibilidad** — Cualquier motor nuevo (local, cloud, BYOM) puede añadirse sin reescribir la app.

### La capa de motores

```
Génesis Studio
│
├── LOCAL
│   ├── ComfyUI (SDXL, FLUX local, WAN, HunyuanVideo, CogVideoX, LTX-Video)
│   ├── AnimateDiff / ControlNet
│   └── Workflows propios
│
├── CLOUD / EXTERNAL
│   ├── Hugging Face Inference API (FLUX, Stable Diffusion)
│   ├── fal.ai (vídeo, imagen, multimodal)
│   ├── Replicate (modelos open-source)
│   ├── Runware (generación imagen rápida)
│   ├── Kling API (vídeo premium)
│   ├── BytePlus ModelArk / Seedance (vídeo ByteDance — pendiente API)
│   ├── Black Forest Labs API (FLUX Pro/Ultra directo)
│   ├── Runway (vídeo premium)
│   └── Otros proveedores futuros
│
└── BYOM (Bring Your Own Model)
    ├── Endpoint HTTP personalizado del usuario
    ├── Workflow ComfyUI privado
    ├── Modelo instalado manualmente
    └── Proveedor propio del usuario
```

---

## 2. Principio: Local + Cloud + BYOM

### Por qué no solo local

- Los modelos locales requieren GPU potente. Usuarios sin GPU quedan sin funcionalidad.
- FLUX local (~24 GB) y WAN local (~40 GB) son inaccesibles para la mayoría sin setup específico.
- Los modelos cloud premium (Seedance, Kling, Runway) producen calidad superior para casos de uso específicos.

### Por qué no solo cloud

- Dependencia de API keys, créditos y términos que cambian.
- Privacidad: los prompts y las imágenes salen del equipo del usuario.
- Coste: las APIs cloud acumulan coste por uso.
- Disponibilidad: si el proveedor cae o cambia, la app falla.

### Por qué BYOM

- Hay usuarios avanzados con workflows propios, endpoints locales o proveedores corporativos.
- La app no puede anticipar todos los modelos que existirán.
- El BYOM permite que cualquier workflow compatible pueda conectarse sin esperar a que lo integremos oficialmente.

### Decisión de motor

**La app NO cambia el motor activo sola.**  
El usuario elige. La app recomienda. El usuario confirma.

```
Selector de motor visible en cada módulo:
  ┌─────────────────────────────────────┐
  │ Motor: SDXL Juggernaut local        │
  │ Privacidad: local · Coste: 0 €     │
  │ Calidad: pro photo · Velocidad: ↔  │
  │ [Cambiar motor ▾]                   │
  └─────────────────────────────────────┘
```

---

## 3. EngineDefinition — Contrato universal

Cada motor del catálogo debe tener una definición que permita a la app tratarlo de forma genérica, independientemente de si es local, cloud o BYOM.

```typescript
interface EngineDefinition {
  // Identificación
  id: string;                         // ej. "sdxl_juggernaut_local"
  display_name: string;               // ej. "SDXL Juggernaut XL · Local"
  provider: string;                   // ej. "comfyui_local"
  provider_type: "local" | "cloud" | "byom";

  // Familia y capacidades
  engine_family:
    | "image"
    | "video"
    | "audio"
    | "multimodal"
    | "assistant";

  capabilities: {
    text_to_image?: boolean;
    image_to_image?: boolean;
    image_edit?: boolean;
    inpaint?: boolean;
    upscale?: boolean;
    text_to_video?: boolean;
    image_to_video?: boolean;
    video_to_video?: boolean;
    reference_to_video?: boolean;
    motion_transfer?: boolean;
    character_consistency?: boolean;
    face_animation?: boolean;
    style_transfer?: boolean;
    prompt_enhance?: boolean;
  };

  // Estado operacional
  status:
    | "installed"       // modelo detectado y listo
    | "connected"       // API key válida y endpoint respondiendo
    | "available"       // puede activarse (requiere acción del usuario)
    | "missing_key"     // requiere API key no configurada
    | "missing_model"   // requiere descarga de modelo
    | "disabled"        // desactivado manualmente
    | "experimental"    // en pruebas, no producción
    | "deprecated";     // obsoleto, no recomendado

  // Economía
  cost_model:
    | "free_local"       // sin coste, corre en GPU local
    | "gpu_cost"         // consume electricidad/GPU del usuario
    | "credits"          // sistema de créditos del proveedor
    | "per_image"        // coste por imagen generada
    | "per_second_video" // coste por segundo de vídeo
    | "subscription"     // plan mensual
    | "unknown";

  cost_estimate?: {
    currency: string;
    amount_per_unit: number;
    unit: "image" | "second" | "month" | "credit";
    notes: string;
  };

  // Privacidad
  privacy_level:
    | "local_private"       // nada sale del equipo
    | "cloud_provider"      // datos van al proveedor con contrato
    | "cloud_public_risk"   // datos pueden usarse para entrenamiento
    | "unknown";

  // Calidad y velocidad
  quality_target:
    | "draft"          // boceto rápido, baja calidad
    | "standard"       // uso general
    | "pro"            // calidad profesional
    | "cinematic"      // calidad premium de vídeo/imagen
    | "experimental";  // calidad desconocida, en pruebas

  speed: "fast" | "normal" | "slow";

  // Requisitos técnicos
  vram_min_gb?: number;
  ram_min_gb?: number;
  disk_gb?: number;

  // Conexión
  api_endpoint?: string;
  model_paths?: string[];     // rutas locales de checkpoints
  workflow_paths?: string[];  // rutas de workflows ComfyUI

  // Permisos y licencia
  auth_required: boolean;
  commercial_allowed: boolean;
  license_notes?: string;
  safety_notes?: string;

  // Metadatos
  last_checked_at?: string;   // ISO 8601
  added_at?: string;
  tags?: string[];
}
```

### Ejemplos de motores definidos

| id | display_name | provider_type | status | cost_model | privacy | quality |
|---|---|---|---|---|---|---|
| `sdxl_juggernaut_local` | SDXL Juggernaut XL · Local | local | installed | free_local | local_private | pro |
| `sdxl_dreamshaper_local` | DreamShaper XL Lightning · Local | local | installed | free_local | local_private | standard |
| `flux_real_local` | FLUX.1-dev · Local | local | missing_model | gpu_cost | local_private | cinematic |
| `flux_hf_api` | FLUX · Hugging Face API | cloud | missing_key | per_image | cloud_provider | pro |
| `flux_bfl_api` | FLUX Pro · Black Forest Labs | cloud | missing_key | per_image | cloud_provider | cinematic |
| `wan_i2v_local` | Wan 2.2 I2V · Local | local | installed | free_local | local_private | standard |
| `kling_cloud` | Kling Video · Cloud | cloud | missing_key | per_second_video | cloud_provider | cinematic |
| `seedance_byteplus` | Seedance 2.0 · BytePlus | cloud | available | unknown | cloud_provider | cinematic |
| `runway_gen4` | Runway Gen-4 · Cloud | cloud | missing_key | per_second_video | cloud_provider | cinematic |
| `user_byom` | Motor personalizado (BYOM) | byom | disabled | unknown | unknown | unknown |

---

## 4. ProviderDefinition — Registro de proveedores

```typescript
interface ProviderDefinition {
  id: string;
  name: string;
  type: "local" | "cloud" | "byom";
  website?: string;
  docs_url?: string;
  auth_type: "none" | "api_key" | "oauth" | "custom";
  requires_api_key: boolean;
  pricing_url?: string;
  terms_url?: string;
  regions?: string[];           // "EU", "US", "global", etc.
  risk_level: "low" | "medium" | "high" | "unknown";
  risk_notes?: string;
  supported_engines: string[];  // lista de engine IDs
  notes?: string;
}
```

### Catálogo de proveedores candidatos

#### LOCAL

| id | name | type | auth | risk | notas |
|---|---|---|---|---|---|
| `comfyui_local` | ComfyUI | local | none | low | Estándar para SDXL, FLUX, WAN |
| `ollama_local` | Ollama | local | none | low | Modelos de texto/multimodal |
| `llamacpp_local` | llama.cpp | local | none | low | LLM local avanzado |
| `user_http_local` | Endpoint local usuario | local | custom | low | BYOM local |

#### CLOUD

| id | name | type | auth | risk | notas |
|---|---|---|---|---|---|
| `huggingface` | Hugging Face | cloud | api_key | medium | Inference API, HF Router |
| `fal_ai` | fal.ai | cloud | api_key | medium | Vídeo, imagen, multimodal |
| `replicate` | Replicate | cloud | api_key | medium | Open-source models cloud |
| `runware` | Runware | cloud | api_key | medium | Imagen rápida, bajo coste |
| `black_forest_labs` | Black Forest Labs | cloud | api_key | low | FLUX Pro/Ultra directo |
| `byteplus_modelark` | BytePlus ModelArk | cloud | api_key | high | Seedance, ByteDance |
| `kling_provider` | Kling AI | cloud | api_key | medium | Vídeo premium, tier gratuito |
| `runway_ml` | Runway | cloud | api_key | medium | Vídeo cinematic premium |
| `stability_ai` | Stability AI | cloud | api_key | medium | SD, SDXL cloud |
| `openai` | OpenAI | cloud | api_key | medium | DALL-E, GPT-vision |

> **Risk alto en BytePlus/ModelArk:** restricciones geopolíticas potenciales, datos procesados en servidores ByteDance.

#### BYOM

| id | name | type | auth | risk |
|---|---|---|---|---|
| `user_custom_http` | HTTP personalizado | byom | custom | unknown |
| `user_comfy_workflow` | Workflow ComfyUI usuario | byom | none | low |
| `user_local_video` | Motor vídeo local usuario | byom | none | low |

---

## 5. UX de selección de motor

### Principio

Cada módulo de generación (Crear Fotografía, Vídeo IA, Control de Movimiento, etc.) muestra un **motor activo** con un selector opcional. La app no cambia el motor sola.

### Diseño del selector

```
┌─── Motor activo ─────────────────────────────────────────────┐
│  [icono] SDXL Juggernaut XL · ComfyUI local                  │
│  ● local  ● gratuito  ● pro photo  ● ~25s  ● VRAM: 8 GB     │
│                                              [Cambiar motor ▾]│
└──────────────────────────────────────────────────────────────┘

[Al expandir:]
┌─── Seleccionar motor ────────────────────────────────────────┐
│  LOCALES DISPONIBLES                                          │
│  ● SDXL Juggernaut XL          pro · gratis · 8GB VRAM  [✓] │
│  ○ DreamShaper XL Lightning    std · gratis · 6GB VRAM       │
│  ○ FLUX.1-schnell local        cinematic · gpu · ⚠ no inst.  │
│                                                               │
│  CLOUD DISPONIBLES                                            │
│  ○ FLUX · Hugging Face API     pro · créditos · ⚠ API key   │
│  ○ FLUX Pro · BFL              cinematic · $0.04/img ·🔑key  │
│                                                               │
│  CLOUD PREMIUM (requiere activación)                          │
│  ○ Kling Video                 cinematic · $0.03/s · 🔑      │
│  ○ Seedance 2.0                cinematic · pendiente API      │
│                                                               │
│  BYOM                                                         │
│  ○ Motor personalizado         ? · ? · configurar            │
└──────────────────────────────────────────────────────────────┘
```

### Por módulo

#### Crear Fotografía
| Opción | Motor | Cost | Privacy | Quality |
|---|---|---|---|---|
| Recomendado | SDXL Juggernaut (si ComfyUI) | gratis | local | pro |
| Rápido | DreamShaper Lightning | gratis | local | std |
| FLUX real local | FLUX.1-schnell/dev | gratis | local | cinematic |
| Cloud económico | FLUX HF API | créditos | cloud | pro |
| Cloud premium | FLUX Pro BFL | $0.04/img | cloud | cinematic |

#### Vídeo IA (I2V / T2V)
| Opción | Motor | Cost | Privacy | Quality |
|---|---|---|---|---|
| Local | Wan 2.2 (ComfyUI) | gratis | local | std |
| Local avanzado | HunyuanVideo / CogVideoX | gratis | local | pro |
| Cloud | fal.ai (modelo seleccionado) | créditos | cloud | pro |
| Cloud premium | Kling Video | $0.03/s | cloud | cinematic |
| Cloud premium | Runway Gen-4 | $$$ | cloud | cinematic |

#### Control de Movimiento
| Opción | Motor | Cost | Privacy | Quality |
|---|---|---|---|---|
| Local | Wan 2.2 + ControlNet | gratis | local | std |
| Cloud | Kling motion | $0.05/s | cloud | cinematic |
| Pendiente | Seedance 2.0 | desconocido | cloud | cinematic |

#### Mejora IA
| Opción | Motor | Cost | Privacy |
|---|---|---|---|
| Upscale local | Real-ESRGAN (ComfyUI) | gratis | local |
| Edición IA | Sculptor / inpaint (ComfyUI) | gratis | local |
| Cloud solo si aprobado | proveedor futuro | variable | cloud |

---

## 6. Engine Scanner Local

### Objetivo

Detectar automáticamente qué motores, modelos y workflows tiene el usuario instalados, y aclarar la diferencia entre lo que el job_type dice y lo que realmente está disponible.

### Lo que debe detectar

```
COMFYUI CHECKPOINTS:
  - *.safetensors en rutas configuradas
  - Clasificar por familia: SDXL, SD1.5, FLUX, WAN, Hunyuan, CogVideo, LTX, otro
  - Detectar nombre en catálogo conocido (Juggernaut, DreamShaper, etc.)

COMFYUI LORAS:
  - *.safetensors en LORA_SCAN_DIRS
  - Clasificar: SDXL, FLUX, SD1.5, tipo (personaje, estilo, concepto)

COMFYUI WORKFLOWS:
  - *.json en backend/workflows/
  - Detectar nodos: CheckpointLoaderSimple (SDXL) vs UNETLoader (FLUX nativo)
  - Detectar capacidades: txt2img, img2img, LoRA, ControlNet, IPAdapter

MODELOS ESPECIALES:
  - WAN: wan2.2_ti2v_5B_fp16.safetensors
  - FLUX real: flux1-dev.safetensors, flux1-schnell.safetensors
  - HunyuanVideo: hunyuan_video_*.safetensors
  - CogVideoX: cogvideox_*.safetensors

CONTROLNET:
  - ControlNet SDXL
  - ControlNet FLUX
  - ControlNet para vídeo (si existe)
```

### Casos que debe aclarar explícitamente

| job_type | workflow | checkpoint detectado | Veredicto |
|---|---|---|---|
| `flux_image` | `flux_image.json` | Juggernaut-XL (SDXL) | SDXL, NO FLUX |
| `flux_image` | `flux_image.json` | flux1-dev.safetensors | FLUX real local |
| `flux_image` | sin ComfyUI | HF API token presente | FLUX vía HF API |
| `i2v` | `i2v.json` | wan2.2_ti2v_5B | WAN local real |
| `i2v` | sin ComfyUI | HF Space | HF Space (calidad variable) |
| cualquier job | ENGINE_MODE=mock | — | Demo — sin generación real |

### Salida del scanner

```json
{
  "scanned_at": "2026-06-02T11:00:00Z",
  "comfyui_connected": true,
  "checkpoints": [
    {
      "filename": "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors",
      "family": "sdxl",
      "quality_target": "pro",
      "use_case": "foto_realista"
    },
    {
      "filename": "dreamshaperXL_lightningDPMSDE.safetensors",
      "family": "sdxl",
      "quality_target": "standard",
      "use_case": "foto_rapida"
    }
  ],
  "flux_real_available": false,
  "wan_available": true,
  "hunyuan_available": false,
  "loras_count": 12,
  "clarifications": [
    "job_type flux_image usa SDXL en ComfyUI, no FLUX real",
    "Para FLUX real necesitas flux1-dev.safetensors (~24 GB)"
  ]
}
```

---

## 7. Cloud Provider Checker

### Objetivo

Verificar si los proveedores cloud configurados están operativos y qué modelos tienen disponibles. Sin gastar créditos ni lanzar generaciones.

### Diseño del checker

```python
# Pseudocódigo — sin implementar

async def check_provider(provider_id: str) -> ProviderStatus:
    config = load_provider_config(provider_id)
    
    if not config.api_key:
        return ProviderStatus(
            provider=provider_id,
            configured=False,
            reason="missing_api_key"
        )
    
    # Solo hace GET de metadatos/modelos, nunca POST de generación
    response = await provider.list_models(config.api_key)
    
    return ProviderStatus(
        provider=provider_id,
        configured=True,
        models=response.models,
        requires_payment=response.requires_payment,
        credits_remaining=response.credits if response.exposes_credits else None,
        test_generation_allowed=False,  # NUNCA sin confirmación
        checked_at=now()
    )
```

### Ejemplo de respuesta por proveedor

```json
{
  "provider": "fal_ai",
  "configured": true,
  "models_available": ["flux-dev", "flux-schnell", "kling-video-v1"],
  "requires_payment": true,
  "credits_remaining": null,
  "test_generation_allowed": false,
  "last_checked": "2026-06-02T11:00:00Z"
}

{
  "provider": "byteplus_modelark",
  "configured": false,
  "reason": "missing_api_key",
  "setup_url": "https://modelark.byteplus.com",
  "risk_warning": "Proveedor de alto riesgo geopolítico. Revisa términos antes de activar."
}
```

### Lo que el checker NUNCA debe hacer

- Lanzar una generación de prueba sin confirmación explícita del usuario
- Gastar créditos para verificar
- Activar un proveedor automáticamente al detectar una API key
- Cambiar el motor activo
- Almacenar API keys en logs o reports

---

## 8. Engine Watcher — Búsqueda de nuevos motores

### Objetivo

Que Génesis pueda detectar periódicamente nuevos modelos y proponer integraciones al usuario, sin descargar ni activar nada automáticamente.

### Fuentes a monitorear

| Fuente | Tipo | Frecuencia sugerida |
|---|---|---|
| Hugging Face trending | cloud + local | semanal |
| ComfyUI Registry | local | semanal |
| fal.ai modelos disponibles | cloud | semanal |
| Replicate trending | cloud | semanal |
| Runware catálogo | cloud | mensual |
| BytePlus ModelArk | cloud | mensual |
| GitHub releases (BFL, WAN, Hunyuan) | local | semanal |
| Lightricks / LTX Video | local + cloud | mensual |
| Tencent / Hunyuan oficial | local | mensual |
| Alibaba / WAN oficial | local | mensual |

### Reglas

- **No instala** modelos automáticamente
- **No descarga** checkpoints sin permiso
- **No activa** proveedores cloud
- **No gasta** créditos
- **No cambia** motor activo
- Solo crea un informe y notifica al usuario

### Formato del informe generado

Archivo: `docs/reports/ENGINE_CANDIDATES_YYYY-MM-DD.md`

```markdown
# Motores candidatos detectados — 2026-06-10

## Candidatos para integración

| Motor | Proveedor | Tipo | Capacidades | Local/Cloud | Coste | VRAM | Calidad | Recomendación |
|---|---|---|---|---|---|---|---|---|
| FLUX.1-Kontext | BFL | cloud+local | edit, inpaint | ambos | $0.04/img | 16GB | cinematic | integrar ahora |
| LTX-Video 0.9.7 | Lightricks | local | t2v, i2v | local | gratis | 12GB | pro | investigar |
| CogVideoX-2B | Tsinghua | local | t2v, i2v | local | gratis | 6GB | standard | integrar ahora |
| Seedance 2.0 | ByteDance | cloud | t2v, i2v, motion | cloud | desconocido | n/a | cinematic | esperar API |

## Motores a descartar

| Motor | Razón |
|---|---|
| Adobe Firefly API | Sin API pública para terceros |
| Midjourney API | Sin API pública |

---
Generado por Engine Watcher · Manual
```

### Activación

- **Manual**: botón "Buscar motores nuevos" en la pantalla Motores
- **Automático semanal**: solo si el usuario lo activa explícitamente en ajustes
- **Nunca en background** sin consentimiento

---

## 9. FLUX real — Clarificación definitiva

### El problema de naming actual

```
job_type: "flux_image"
  ├── EN ComfyUI → SDXL (Juggernaut, DreamShaper) — NO es FLUX
  └── SIN ComfyUI → FLUX real (HF API o diffusers) — SÍ es FLUX
```

### Tabla de modos FLUX

| Modo activo | job_type | workflow | Checkpoint/Modelo | Proveedor | ¿FLUX real? | Evidencia |
|---|---|---|---|---|---|---|
| `local_comfyui` quality | `flux_image` | `flux_image.json` | Juggernaut-XL v9 (SDXL) | ComfyUI local | **NO** | `engines.py` L1739; workflow JSON nodo `CheckpointLoaderSimple` |
| `local_comfyui` fast | `flux_image` | `flux_image.json` | DreamShaper XL Lightning (SDXL) | ComfyUI local | **NO** | `engines.py` L1780 |
| `local_comfyui` + flux1-dev | `flux_image` | necesita `flux_real_image.json` | `flux1-dev.safetensors` | ComfyUI local | **SÍ** | No existe aún el workflow |
| `hf_api` (default) | `flux_image` | sin ComfyUI | `shauray/FLUX-UNCENSORED-merged` | HF Router | **SÍ** | `flux_image_service.py` L39 |
| `hf_api` fallback | `flux_image` | sin ComfyUI | `black-forest-labs/FLUX.1-schnell` | HF Router | **SÍ** | `flux_image_service.py` L41 |
| API directa BFL | pendiente | sin ComfyUI | FLUX Pro/Ultra | BFL API | **SÍ** | no implementado |

### Lo que NO tenemos hoy

- `flux1-dev.safetensors` / `flux1-schnell.safetensors` en disco
- Workflow ComfyUI con nodos FLUX nativos (`UNETLoader`, `DualCLIPLoader`)
- API directa de Black Forest Labs (solo HF Router como proxy)

### Plan para FLUX real (Fase 2)

1. **Detector en scanner**: detectar si `flux1-dev.safetensors` o `flux1-schnell.safetensors` existe en checkpoints de ComfyUI
2. **Nuevo workflow**: `flux_real_image.json` con nodos FLUX nativos (no `CheckpointLoaderSimple`)
3. **Selector de motor**: mostrar "SDXL" vs "FLUX real" según lo que hay instalado
4. **Label honesto en UI**: cuando `local_comfyui`, mostrar "SDXL · Juggernaut XL" no "FLUX"

---

## 10. Seedance 2.0 y vídeo cloud

### Estado junio 2026

Seedance 2.0 (ByteDance/Dreamina) produce vídeos de la más alta calidad del mercado para motion control e I2V, pero **no tiene API pública para terceros**.

### Disponibilidad real investigada

| Canal | Estado | Acción |
|---|---|---|
| **Dreamina / CapCut** | Producto cerrado (web/app) | No integrable |
| **BytePlus ModelArk** | Beta enterprise | Solicitar acceso si se aprueba |
| **fal.ai** | No disponible | Monitorear |
| **Replicate** | No disponible | Monitorear |
| **Hugging Face** | Weights cerrados | No esperar |

### Requisitos mínimos para activar la integración

Antes de integrar cualquier proveedor cloud de vídeo (Seedance, Kling, Runway):

1. API key válida de proveedor verificado
2. Coste por segundo de vídeo documentado y aprobado
3. Términos de uso comercial revisados por el equipo
4. Límites de contenido revisados (especialmente NSFW, copyright, deepfake)
5. Prueba controlada en rama aislada (feature flag `PROVIDER_X_ENABLED=false` por defecto)
6. No presentar en UI como botón funcional sin API validada end-to-end

### Riesgos

| Riesgo | Nivel | Mitigación |
|---|---|---|
| Restricción geopolítica ByteDance | Alto | Alternativa local (WAN) siempre disponible |
| Cierre de API sin previo aviso | Medio | Feature flag; motor local como fallback |
| Coste descontrolado por uso | Medio | Límite de gasto configurable por usuario |
| Términos NSFW / copyright | Medio | Revisión legal antes de activar |
| Datos de usuario en servidores ByteDance | Alto | Consentimiento explícito requerido |

### Posición en Génesis

Seedance 2.0 aparece en el catálogo de motores como **candidato de Fase 2** con estado `available` (puede activarse cuando haya API). En la UI del selector de vídeo aparece como opción deshabilitada con etiqueta "Pendiente de API".

### Alternativas de vídeo cloud disponibles hoy

| Motor | Provider | API disponible | Coste | Calidad |
|---|---|---|---|---|
| **Kling Video** | Kling AI | SÍ (tier gratuito) | $0.03/s | cinematic |
| **fal.ai vídeo** | fal.ai | SÍ | créditos | standard-pro |
| **Replicate vídeo** | Replicate | SÍ | por uso | variable |
| **Runway Gen-4** | Runway | SÍ (suscripción) | $$$ | cinematic |

---

## 11. Control de Movimiento — Módulo futuro

### Descripción

Módulo que genera un vídeo donde un personaje/sujeto adopta el movimiento de un vídeo de referencia. Inspirado en el patrón de Framia, adaptado al stack de Génesis.

### Posición en el menú

```
Crear > Vídeo IA > Control de movimiento  [PRÓXIMAMENTE]
```

### Diseño funcional completo

```
┌─────────────────────────────────────────┬───────────────────────┐
│ CONTROL DE MOVIMIENTO                   │ PREVIEW / RESULTADO   │
│ [badge: PRÓXIMAMENTE]                   │                       │
├─────────────────────────────────────────┤  ┌─────────────────┐  │
│ 1. Imagen del sujeto / personaje        │  │                 │  │
│   ┌───────────────────────────────────┐ │  │   (placeholder  │  │
│   │  [+] Subir imagen                 │ │  │    o último     │  │
│   │  JPG · PNG · WEBP                 │ │  │    resultado)   │  │
│   └───────────────────────────────────┘ │  └─────────────────┘  │
│   Si hay personaje activo: usar LoRA ☐  │                       │
├─────────────────────────────────────────┤                       │
│ 2. Vídeo de referencia de movimiento    │                       │
│   ┌───────────────────────────────────┐ │                       │
│   │  [+] Subir vídeo                  │ │                       │
│   │  MP4 · MOV · WEBM · máx. 30s      │ │                       │
│   │  [preview inline si hay vídeo]    │ │                       │
│   └───────────────────────────────────┘ │                       │
├─────────────────────────────────────────┤                       │
│ 3. Descripción del resultado (opcional) │                       │
│   [textarea 2 líneas]                   │                       │
├─────────────────────────────────────────┤                       │
│ 4. Motor                                │                       │
│   ● Local — Wan 2.2 + ControlNet        │                       │
│   ○ Kling API     [🔑 API key]          │                       │
│   ○ Seedance 2.0  [pendiente API]       │                       │
│   ○ BYOM          [configurar]          │                       │
│                                         │                       │
│   Motor activo: Wan local               │                       │
│   Privacidad: local · Coste: 0 €        │                       │
│   VRAM requerida: 16 GB                 │                       │
├─────────────────────────────────────────┤                       │
│ [Generar vídeo ▶]  ← activo si motor OK │                       │
│ [deshabilitado si falta workflow/modelo]│                       │
└─────────────────────────────────────────┴───────────────────────┘
```

### Endpoints requeridos (Fase 2)

```http
POST /api/generate/motion-control
Content-Type: application/json

{
  "subject_image_url": "string",     // URL del sujeto subido
  "motion_video_url":  "string",     // URL del vídeo de referencia
  "prompt":            "string",     // descripción opcional
  "motor":             "local_comfyui" | "kling" | "seedance" | "byom",
  "byom_endpoint":     "string",     // solo si motor=byom
  "quality_mode":      "fast" | "quality",
  "duration_seconds":  4 | 6 | 8,
  "output_resolution": "480p" | "720p" | "1080p"
}
```

```http
GET /api/engine/motion-control/status
→ { available: bool, motor: string, workflow_path: string | null, missing: string[] }
```

### Motores candidatos y estado

| Motor | Disponible hoy | Calidad | Coste | Lo que falta |
|---|---|---|---|---|
| **Wan 2.2 + ControlNet vídeo** | Parcial (WAN sí, ControlNet no) | standard | gratis | Workflow `motion_control.json` + ControlNet checkpoint |
| **AnimateDiff + ControlNet** | No en producción | medium | gratis | Workflow + modelos |
| **Kling Motion** | API disponible | cinematic | $0.05/s | API key + integración backend |
| **Seedance 2.0** | No disponible | cinematic | desconocido | API pública |
| **BYOM** | Configurable | desconocido | desconocido | Configuración del usuario |

### Tabla tenemos hoy / falta para Fase 2

| Componente | Estado | Prioridad |
|---|---|---|
| Upload de imagen sujeto | ✅ disponible | — |
| Upload de vídeo referencia | Parcial (endpoint `/upload`) | Alta |
| Preview inline de vídeo | ✅ disponible | — |
| WAN 2.2 en ComfyUI | ✅ disponible | — |
| ControlNet para vídeo ComfyUI | ❌ no instalado | Alta |
| Workflow `motion_control.json` | ❌ no existe | Alta |
| Endpoint `POST /generate/motion-control` | ❌ no existe | Alta |
| Panel frontend `MotionControlPanel.jsx` | ❌ no existe | Media |
| Integración Kling API | ❌ no existe | Media |
| Galería filtrada por tipo motion | Parcial | Baja |

---

## 12. Menú Motores — Diseño de pantalla

### Estructura propuesta

```
MOTORES
├── Estado general
│   ├── Motor foto activo
│   ├── Motor vídeo activo
│   ├── ComfyUI: conectado / desconectado
│   └── Resumen de disponibilidad
│
├── Motores locales
│   ├── Checkpoints detectados
│   ├── FLUX disponible / no disponible
│   ├── WAN disponible / no disponible
│   ├── LoRAs instaladas
│   └── [Escanear de nuevo]
│
├── Proveedores cloud
│   ├── HF API — estado + créditos
│   ├── fal.ai — estado
│   ├── Replicate — estado
│   ├── BFL — estado
│   └── [+ Añadir proveedor]
│
├── BYOM
│   ├── Endpoint personalizado
│   ├── Workflow ComfyUI privado
│   └── [Configurar]
│
├── Compatibilidad hardware
│   ├── VRAM detectada
│   ├── Qué modelos funcionan
│   └── Qué modelos requieren más GPU
│
├── Buscar motores nuevos
│   ├── [Buscar ahora]
│   └── [Activar búsqueda semanal] ☐
│
└── Coste y privacidad
    ├── Gasto estimado del mes
    ├── Proveedores activos
    └── Nivel de privacidad por módulo
```

### Diseño de tarjeta de motor

```
┌─────────────────────────────────────────────────────┐
│  SDXL Juggernaut XL                    [● activo]   │
│  ComfyUI local · Fotografía / Ilustración            │
│  ─────────────────────────────────────────────────  │
│  Privacidad: local     Coste: 0 €                   │
│  Calidad: pro          Velocidad: ~25s               │
│  VRAM: 8 GB            Commercial: ✓                │
│                              [Usar en foto ▸] [···] │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│  FLUX.1-dev                         [○ no instalado]│
│  ComfyUI local · Imagen cinematic                   │
│  ─────────────────────────────────────────────────  │
│  Privacidad: local     Coste: 0 €                   │
│  Calidad: cinematic    Velocidad: ~60s               │
│  VRAM: 16 GB           Tamaño: ~24 GB                │
│  ⚠ Requiere descarga manual del modelo              │
│                    [Cómo instalar ▸] [···]          │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│  Seedance 2.0                       [○ pendiente]   │
│  BytePlus ModelArk · Vídeo cinematic                │
│  ─────────────────────────────────────────────────  │
│  Privacidad: cloud · riesgo alto                    │
│  Coste: desconocido    API: no pública aún          │
│  ⚠ Sin API pública · Revisión legal requerida      │
│                        [Monitorear ▸] [···]         │
└─────────────────────────────────────────────────────┘
```

---

## 13. Riesgos

| Riesgo | Categoría | Nivel | Mitigación |
|---|---|---|---|
| Dependencia de un único proveedor cloud | Arquitectura | Alto | Siempre mantener motor local funcional como fallback |
| ByteDance/Seedance restricciones geopolíticas | Legal/político | Alto | Feature flag off por defecto; alternativas locales |
| API key expuesta en logs | Seguridad | Alto | Nunca loguear keys; variables de entorno cifradas |
| Gasto cloud no controlado | Económico | Medio | Límite de gasto configurable; confirmación por generación |
| Modelo local inestable o desactualizado | Técnico | Medio | Scanner detecta versión; notificación de update disponible |
| BYOM endpoint malicioso | Seguridad | Medio | Advertencia explícita; solo HTTPS; timeout estricto |
| Incompatibilidad de licencias comerciales | Legal | Medio | Verificar `commercial_allowed` en EngineDefinition |
| Motor activo cambia sin notificación | UX | Bajo | La app nunca cambia motor sin acción del usuario |
| Datos de usuario a proveedores cloud | Privacidad | Alto | Consentimiento explícito; aviso visible antes de generar con cloud |

---

## 14. Próximo sprint recomendado

### Sprint B — UX Navegación (bajo riesgo, solo frontend)
1. Reorganizar menú lateral: Crear / Editar / Personajes / Galería / Motor / Demo
2. Añadir badges REAL / DEMO / PRÓX a todos los módulos
3. Mostrar motor activo real (SDXL vs FLUX) en header de Crear Fotografía

### Sprint C — Engine Scanner básico (backend + frontend ligero)
1. Endpoint `GET /engine/scan` que devuelva checkpoints detectados y clarificaciones
2. UI en pantalla Motor: "SDXL detectado · FLUX: no instalado"
3. Sin descargas, sin cambios de motor

### Sprint D — Control de Movimiento v0 (si WAN + ControlNet disponibles)
1. Investigar workflow AnimateDiff/WAN ControlNet
2. Prototipo local
3. Panel frontend como opción deshabilitada hasta workflow validado

### Sprint E — Proveedor cloud v1 (requiere aprobación)
1. Elegir proveedor con mejor relación calidad/coste/riesgo (candidato: Kling AI, tier gratuito)
2. Integrar en selector de motor como opción opt-in
3. Feature flag `KLING_ENABLED=false` por defecto

---

*Documento estratégico. Sin implementación de código. Todas las decisiones de implementación requieren aprobación humana.*
