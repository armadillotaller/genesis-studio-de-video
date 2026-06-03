# Génesis Studio — Arquitectura de Motores y Hoja de Ruta a Producción

> Última revisión: junio 2026  
> Estado: MVP / desarrollo activo

---

## Arquitectura actual de motores

### Motor de imagen (foto)

Dos rutas separadas según el modo activo del backend:

| Condición | Motor real | Tecnología | Privacidad |
|---|---|---|---|
| `mode = hf_space` o `mock` | **HF Inference API** | `router.huggingface.co` + `FLUX.1-schnell` | Cloud — prompt a HuggingFace |
| `mode = local_comfyui` | **ComfyUI local** | workflows `flux_image*.json` (SDXL) | Local — 100% privado |
| `flux_mode = local` (futuro) | **diffusers local** | `FluxPipeline` + torch/GPU | Local — 100% privado |

Modelo principal: `shauray/FLUX-UNCENSORED-merged`  
Fallback automático: `black-forest-labs/FLUX.1-schnell`  
Endpoint: `POST /api/generate/photo` → job tipo `flux_image`

### Motor de vídeo

| Modo | Motor real | Tecnología |
|---|---|---|
| `hf_space` | HF Space Omni-Video-Factory | Gradio + Wan2.2 (ZeroGPU) |
| `local_comfyui` | ComfyUI local + WAN | workflows i2v.json, t2v.json |
| `mock` | URLs de muestra | Sin generación real |

> **HF Space de vídeo ≠ HF Inference API de foto.** Son servicios distintos aunque compartan el mismo `HF_TOKEN`.

### Motor de texto / asistente

| Proveedor | Estado | Tipo |
|---|---|---|
| Ollama / Gemma local | REAL | Local — 100% privado |
| Gemini | PREVIEW — sin API real integrada | Cloud — requiere clave propia |
| Qwen / DashScope | PREVIEW — sin API real integrada | Cloud — requiere clave propia |

---

## Qué funciona hoy (MVP)

- **Crear Fotografía**: HF Inference API → FLUX.1-schnell — ~5s por imagen ✅
- **Imagen → Vídeo**: HF Space Omni-Video-Factory (si ZeroGPU disponible) ✅
- **Texto → Vídeo**: HF Space ✅
- **Asistente conversacional**: Ollama / Gemma local ✅
- **Gemini / Qwen**: Preview — UI preparada, sin llamadas API reales ⚠️
- **ComfyUI local**: Conectado solo si ComfyUI está corriendo en `:8188` ⚠️
- **Upscale / Escultor**: Solo con ComfyUI local conectado ⚠️

---

## Política de uso por entorno

### Desarrollo / MVP

- **HF Inference API** para foto: válido, gratuito con token HF, modelo schnell como fallback.
- **HF Space** para vídeo: válido, ZeroGPU compartido, puede haber cola.
- Prompts enviados a HuggingFace. No usar para material sensible, privado o confidencial.

### Privado / sensible

- Usar **ComfyUI local** como motor activo.
- Ningún prompt ni imagen sale del equipo.
- Para proyectos donde la privacidad importa (clientes, personas reales, material confidencial).

### Producción comercial

Antes de lanzar a usuarios finales, se requiere:

1. **Proveedor propio**: cuenta BFL (Black Forest Labs) o proveedor FLUX con contrato.
2. **Límites por usuario**: cuota diaria, control de coste, circuit breaker.
3. **Logs de jobs sin claves**: nunca registrar HF_TOKEN ni claves API en logs visibles.
4. **Cola de generación**: sistema de jobs con prioridad, reintentos y visibilidad al usuario.
5. **Fallback visible**: si el modelo principal falla, el usuario sabe qué motor se usó.
6. **Consentimiento**: aviso claro cuando se envían prompts o imágenes a proveedores cloud.
7. **Separación cloud/local**: selector explícito por proyecto o por usuario.
8. **No depender de un único proveedor**: al menos un fallback alternativo documentado.

---

## Hoja de ruta del selector de motor

### Estado actual (MVP)

El modo se selecciona globalmente en `Configuración → Motor de generación` (EngineDialog).  
No hay selector por tipo de tarea ni por usuario.

### Próximo paso (v2)

Selector visible en `Crear Fotografía`:
- **Auto** (recomendado): HF FLUX si token, ComfyUI si activo
- **Cloud — HF FLUX API**: modo actual, ~5s, prompts a HuggingFace
- **Local — ComfyUI**: privado, workflows SDXL, requiere ComfyUI activo
- **Local — FLUX diffusers**: requiere `torch + diffusers`, primera vez ~12GB descarga
- **Producción — FLUX API / BFL**: cuenta propia, límites, métricas
- **Modo privado**: bloquea cloud, solo local

### Futuro (v3 — producto comercial)

- Selector por proyecto (cloud para borrador, local para entrega final)
- Dashboard de coste por usuario/proyecto
- Circuit breaker automático ante fallos del proveedor
- Modelos fine-tuned propios sin restricciones de proveedor externo

---

## Variables de entorno clave

```bash
# Motor principal (vídeo + foto si ComfyUI)
ENGINE_MODE=hf_space           # mock | hf_space | local_comfyui

# HF Space (vídeo)
HF_SPACE_ID=FrameAI4687/Omni-Video-Factory
HF_TOKEN=hf_...                # compartido entre Space y Inference API
GENESIS_HF_API_NAME=/_submit_i2v

# HF Inference API (foto — FLUX)
GENESIS_FLUX_HF_MODEL=shauray/FLUX-UNCENSORED-merged
GENESIS_FLUX_HF_FALLBACK_MODEL=black-forest-labs/FLUX.1-schnell
GENESIS_FLUX_HF_MAX_ATTEMPTS=5

# ComfyUI local
COMFYUI_URL=http://127.0.0.1:8188
GENESIS_LORA_SCAN_DIRS=D:\modelos\loras

# Asistente
OLLAMA_MODEL=gemma3:4b
```

---

## Riesgos conocidos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| ZeroGPU saturado en HF Space | Vídeo tarda o falla | Fallback a mock + aviso al usuario |
| Modelo FLUX principal bloqueado por HF | Foto falla | Fallback automático a FLUX.1-schnell |
| HF_TOKEN expirado o inválido | Foto y vídeo fallan | Aviso en EngineDialog + doc de renovación |
| ComfyUI no arranca | Funciones locales caen | Modo HF Space como alternativa cloud |
| Dependencia de un único proveedor | Riesgo de disponibilidad | BFL API propia para producción |

---

*Este documento es de referencia interna para el equipo Armadillo Video / Génesis Studio.*  
*No contiene claves reales. No publicar en repositorio público sin revisar.*
