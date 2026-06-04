# 10 · Benchmark de motores — Imagen, 3D y patrón Armadillo IA

> **Proyecto activo:** Génesis Studio de Video (`genesis-studio-de-video`)  
> **Fecha:** 2026-06-04  
> **Tipo:** Documentación de handoff — **sin implementación**  
> **Referencia histórica (solo lectura):** `D:\Armadillo ai - copia` — **NO tocar ese repo**

---

## Resumen ejecutivo

Génesis **no debe copiar** Armadillo IA tal cual (TypeScript, `AIImageProviderManager`, `ImageResolver`, VFS, BuilderV2, RecipeBridge). Debe **adaptar el patrón** de fachada + router de decisión a su stack Python actual: `genesis_ai_router.py` como cerebro de routing (ya existe en Fase A, aislado), y los ejecutores existentes (`flux_image_service.py`, `engines.py`, `ollama_bridge`) sin reescribir.

| Pregunta | Respuesta corta |
|---|---|
| ¿Portar Armadillo Image Adapter tal cual? | **No** |
| ¿Adaptar solo fachada/router? | **Sí** — vía `genesis_ai_router.route()` + metadata en callers futuros |
| ¿Cerebro principal? | **`genesis_ai_router.py`** (decisión); ejecutores actuales (acción) |
| ¿Qué tocar ahora? | **Solo este doc + `HANDOFF_CURSOR.md`** |

---

## 1. Qué del plan Armadillo IA es reutilizable como patrón

| Patrón Armadillo IA | Qué aporta | Cómo mapea en Génesis |
|---|---|---|
| **Router con scoring** (`RealModelRouterAdapter`) | Elige candidato por tarea, policy, disponibilidad, coste/latencia/calidad | `genesis_ai_router.route()` + `GENESIS_CATALOG` |
| **Separación decisión / ejecución** | El router no llama APIs; devuelve decisión | I-8: router aislado; `server.py` / `engines.py` ejecutan |
| **Snapshot de estado** | No asumir ComfyUI/HF activos | `EngineStateSnapshot` (token, `engine_mode`, ComfyUI URL) |
| **Policies** (`auto`, `local_private`, `no_cloud`, etc.) | Intención de producto cloud vs taller | `Policy` enum — enforcement real **pendiente** |
| **Gateway como transporte** (concepto) | Un solo punto para llamadas cloud con timeouts | Equivalente futuro: thin proxies en Python, no `GatewayClient.ts` |
| **ImageAdapter como fachada pública** (bundle Lovable) | Contrato estable para UI/lab sin exponer manager interno | Equivalente futuro: respuesta de `route()` + campos en job metadata |
| **usageContext / image policy** (bundle) | Auto vs taller vs cloud por pantalla | Fase G-IMG-1+ — extender router, no copiar `imageRouter.ts` |
| **Catálogo declarativo** | Motores documentados con capabilities | `GENESIS_CATALOG` — ampliar solo con GO explícito |
| **Invariantes provider ≠ service ≠ model ≠ task** | Evita mezclar HF foto con HF vídeo | Ver `docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md` |

---

## 2. Qué parte NO aplica a Génesis

| Componente Armadillo IA | Por qué no aplica |
|---|---|
| `AIImageProviderManager` | Runtime TS multi-proveedor; Génesis ya tiene ejecutores Python por dominio |
| `ImageResolver` | Resolución de modelo TS acoplada al manager; duplicaría `flux_image_service` (I-4) |
| `BuilderV2` / `RecipeBridge` | Dominio generación web / recetas — no vídeo-foto Génesis |
| VFS de Armadillo | Sistema de archivos del otro producto |
| Providers TS (`OpenAIImageAdapter`, Runware, Replicate en bundle) | Stack distinto; referencia de contrato, no runtime paralelo |
| Orquestador de turno (`ArmadilloOrchestrator`) | Tareas `armadillo_review`, `sectionforge_*` — no son tareas Génesis |
| `classifyPrompt.ts`, `review.tools.ts` | Dominio SectionForge / code review |
| Activar Lovable Gateway / Stability / Replicate | Sin GO, sin claves, sin gasto API |
| **Armadillo Image Gateway propio** (G-IMG-5) | PLANNED — proxy backend OpenAI/Gemini; **no** Lovable Gateway |

**Regla:** leer Armadillo para **diseño y nomenclatura**, implementar en **Python + módulos ya existentes**.

---

## 3. ¿Conviene portar Armadillo Image Adapter tal cual?

**No.**

Razones:

1. **Lenguaje y runtime distintos** — el adapter es TypeScript; Génesis es FastAPI + jobs Mongo.
2. **Ejecutores ya existen** — foto = `flux_image_service.run_flux_job()`; vídeo = `engines.generate()`; asistente = `ollama_bridge`.
3. **Doble fallback** — un `ImageResolver` paralelo contradice I-4 (fallback de modelo solo en `flux_image_service.py`).
4. **Coste de mantenimiento** — dos cerebros (manager TS + router Python) sin beneficio en MVP.
5. **IMG-G3 (referencia bundle)** — la decisión documentada en Armadillo es **fusionar** adapters en el manager, no mantener runtime duplicado; en Génesis el equivalente es **un router + ejecutores**, no un segundo manager.

**Alternativa correcta:** ampliar `GENESIS_CATALOG` y conectar `route()` en hooks mínimos de `server.py` (fases B–E, con GO aparte).

---

## 4. ¿Conviene adaptar solo la idea de fachada/router?

**Sí.**

Modelo objetivo para Génesis:

```
UI / API handler
    ↓
genesis_ai_router.route(task, policy, EngineStateSnapshot)
    ↓ GenesisRoutingDecision (provider, job_type_hint, endpoint_hint, fallback_chain)
    ↓
Ejecutor existente (sin cambiar lógica de generación en primer hook):
    · flux_image_service  → hf_inference_api
    · engines.py          → hf_space | local_comfyui | mock
    · ollama_bridge       → chat / director
```

La “fachada” en Génesis no es una clase `ImageAdapter`; es:

- **Contrato HTTP** estable (`POST /api/generate/photo`, etc.)
- **Metadata de job** con `routing_decision` (futuro G-IMG-2)
- **UI** que muestra motor real y policy (futuro G-IMG-4)

Patrón del bundle Armadillo útil: **`usageContext`** (auto / workshop / cloud_public) como dimensión **además** de `Policy`, no como reemplazo del router.

---

## 5. ¿Génesis debe seguir con `genesis_ai_router.py` como cerebro principal?

**Sí**, con matices:

| Rol | Módulo | Estado hoy |
|---|---|---|
| **Decisión** (qué proveedor, qué endpoint, qué policy) | `backend/genesis_ai_router.py` | Implementado Fase A — **no conectado** a producción |
| **Ejecución foto** | `backend/flux_image_service.py` | Producción — HF Inference API + fallback modelo interno |
| **Ejecución vídeo / ComfyUI jobs** | `backend/engines.py` | Producción — `ENGINE_MODE` + `job_type` |
| **Fuente de verdad modo global** | `ENGINE_MODE` + Mongo config | El router debe leer snapshot, no sustituir config sin GO |

El router **no reemplaza** `ENGINE_MODE` de inmediato; lo **interpreta** junto con disponibilidad (token HF, ComfyUI ping). Integración en `server.py` = fase posterior con aprobación explícita.

Tests de referencia: `backend/scripts/test_genesis_ai_router.py` (catálogo e invariantes I-1/I-2).

---

## 6. Motores para LOCAL / TALLER

Entorno: material sensible, LoRA propio, personajes, Escultor, continuidad, sin enviar prompts a cloud.

| Motor | Tarea | Tecnología Génesis hoy | Notas |
|---|---|---|---|
| **ComfyUI local** | Foto, inpaint (Escultor), upscale, vídeo WAN | `local_comfyui` + workflows JSON | Requiere `:8188` activo |
| **Ollama / Gemma** | Asistente, Director Visual, Story Bible (texto) | `POST /api/assistant/chat` | REAL, privado |
| **Pillow / Mejora IA** | Edición ligera sin GPU | Efectos panel | No es generativo FLUX |
| **Kohya / dataset local** | Entrenamiento LoRA | Scripts + `generation-profile` | Bloque aparte de UI |
| **diffusers FLUX local** | Foto (futuro) | `flux_mode=local` planificado | ~12 GB, no MVP |
| **Mock / demo** | QA sin GPU | `ENGINE_MODE=mock` | Sin generación real |

**Policy router:** `Policy.LOCAL_PRIVATE` / `NO_CLOUD` — diseñadas; **enforcement en backend pendiente** (I-7).

---

## 7. Motores para CLOUD / PRODUCTO PÚBLICO

Entorno: MVP, usuarios sin GPU, iteración rápida, previews — con consentimiento y límites en producción.

| Motor | Tarea | Servicio real | Estado Génesis |
|---|---|---|---|
| **HF Inference API + FLUX** | Foto T2I | `router.huggingface.co` | **ACTIVO** (default `flux_mode=hf_api`) |
| **HF Space Omni-Video-Factory** | I2V / T2V / Extend | Gradio ZeroGPU Wan2.2 | **ACTIVO** si `ENGINE_MODE=hf_space` |
| **Gemini / Qwen (texto)** | Chat asistente | APIs cloud | **PREVIEW** — UI sin API real |
| **BFL / FLUX API propia** | Foto producción | `api.bfl.ml` | **PLANNED** en catálogo |
| **OpenAI Images (DALL·E 3)** | Foto alternativa | OpenAI | **PLANNED** — no implementar sin GO |
| **Gemini Imagen / “Nano Banana”** | Foto multimodal | Google | **PLANNED** — referencia Armadillo; sin proxy |
| **Lovable Gateway** | Proxy unificado dev | Gateway Lovable | **NO ACTIVAR** — referencia arquitectónica |
| **Stability AI** | SD / SDXL cloud | Stability API | **NO ACTIVAR** — explícito en roadmap G-IMG-5 |
| **fal.ai / Replicate / Runway / Kling** | Vídeo premium | Varios | Documentados en `ENGINE_REGISTRY` — sin código |

**Invariante crítica:** `HF_TOKEN` compartido pero **`hf_inference_api` (foto) ≠ `hf_space` (vídeo)**.

---

## 8. Tabla comparativa — motores de IMAGEN

| Motor | Tipo | Privacidad | Calidad / control | Latencia típica | Coste MVP | En Génesis hoy | Recomendación |
|---|---|---|---|---|---|---|---|
| **FLUX vía HF Inference API** | Cloud | Baja (prompt sale) | Buena; fallback schnell | ~5–30 s | Bajo con token HF | **Producción MVP foto** | Mantener default cloud dev |
| **ComfyUI + SDXL/FLUX workflows** | Local | Alta | Máxima (LoRA, workflows) | ~8–120 s | GPU usuario | **Taller / privado** | Motor principal taller |
| **FLUX diffusers local** | Local | Alta | Alta | Primera carga lenta | GPU + disco | Planificado | Post-MVP taller potente |
| **BFL API directa** | Cloud | Media | Muy alta | ~3 s | Alto | PLANNED | **Producción comercial** objetivo |
| **HF Inference (otros checkpoints)** | Cloud | Baja | Variable | Similar FLUX | Bajo | Posible vía mismo servicio | Solo si unifica en `flux_image_service` |
| **OpenAI GPT Image / DALL·E** | Cloud | Baja | Alta semántica | ~8 s | Medio | PLANNED | Producto público alternativo (GO aparte) |
| **Gemini Imagen** | Cloud | Baja | Multimodal fuerte | Variable | Medio | PREVIEW texto; imagen PLANNED | No mezclar con preview chat actual |
| **Stability (SDXL etc.)** | Cloud | Baja | Estable, estilos clásicos | Media | Medio | No en código | **No tocar** hasta estrategia proveedor |
| **Lovable Gateway** | Cloud proxy | Depende | Dev convenience | — | — | No existe en repo | **No activar** — patrón proxy futuro opcional |
| **Runware / Replicate (Armadillo)** | Cloud | Baja | Rápido / catálogo | Baja | Por uso | No en Génesis | Referencia; evaluar en registry v3 |

**Decisión imagen por fase:**

- **Ahora (MVP):** HF FLUX API + ComfyUI si conectado.
- **Taller:** ComfyUI obligatorio para Escultor/upscale/LoRA.
- **Producto público:** BFL o proveedor con contrato + límites; HF solo como puente dev.

---

## 9. Tabla comparativa — motores de 3D

Génesis **no tiene pipeline 3D implementado** hoy (ni endpoints ni jobs `mesh`). Esta sección es **benchmark para planificación**, no compromiso de implementación.

| Enfoque | Tipo | Caso de uso en estudio vídeo | Encaje Génesis | Prioridad |
|---|---|---|---|---|
| **ComfyUI + nodos 3D** (TripoSR, etc.) | Local | Asset previo a vídeo / referencia | Alineado con taller existente | P2 — si ya hay ComfyUI |
| **Meshy / Tripo API** | Cloud | Generación rápida mesh desde imagen | Nuevo proxy Python + router entry | P3 — requiere GO y coste |
| **Rodin / Hunyuan3D** | Cloud/local | Objetos de alta calidad | Pesado; GPU o API | P3 |
| **NeRF / Gaussian Splatting** | Local | Capturas reales | Fuera de MVP foto/vídeo | P4 |
| **Export a vídeo (render mesh)** | Híbrido | Plano 3D → clip | Encadena con WAN/I2V | P2 conceptual |

**Recomendación 3D:** no abrir frente 3D hasta cerrar routing imagen/vídeo (fases B–E). Si se explora, **primero taller ComfyUI** (misma infra que Escultor), **después** APIs cloud con entrada en `GENESIS_CATALOG` como `ImplementationStatus.PLANNED`.

---

## 10. Qué NO tocar todavía

### Código y runtime

| Área | Acción |
|---|---|
| `backend/server.py` | No integrar router sin GO (G-IMG-2) |
| `backend/engines.py` | No cambiar lógica `generate()` |
| `backend/flux_image_service.py` | No duplicar fallback de modelo |
| `frontend/src/**` | No selector policy ni Gateway UI |
| Repo `D:\Armadillo ai - copia` | No abrir, no copiar TS |
| Claves `.env` | No añadir ni commitear |
| Lovable Gateway | No activar |
| Stability API | No activar |
| Adapter Image TS | No portar |
| Instalaciones (`pip`, nuevos deps) | No ejecutar |

### Git / despliegue (esta tarea)

- **No commit**
- **No push**

### Documentación permitida en esta tarea

- `docs/handoff/10_engines_image_3d_benchmark.md` (este archivo)
- `HANDOFF_CURSOR.md` (índice + estado)

---

## Matriz LOCAL vs CLOUD (decisión rápida)

```mermaid
flowchart TB
  subgraph Taller["LOCAL / TALLER"]
    C[ComfyUI imagen y vídeo]
    O[Ollama asistente]
    L[LoRA / Kohya]
    S[Escultor / upscale]
  end
  subgraph Cloud["CLOUD / PÚBLICO MVP"]
    F[HF Inference FLUX foto]
    V[HF Space vídeo]
    G[Gemini/Qwen preview texto]
  end
  subgraph Futuro["PLANNED — GO explícito"]
    B[BFL FLUX API]
    I[OpenAI / Gemini imagen]
    X[Stability / Gateway / 3D APIs]
  end
  R[genesis_ai_router.route]
  R --> Taller
  R --> Cloud
  R -.-> Futuro
```

---

## Relación con otros documentos

| Documento | Contenido |
|---|---|
| [GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md](../GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md) | Invariantes I-1–I-8, fases A–F |
| [GENESIS_ENGINE_PRODUCTION_READINESS.md](../GENESIS_ENGINE_PRODUCTION_READINESS.md) | MVP foto/vídeo, variables entorno |
| [ENGINE_REGISTRY_AND_PROVIDER_STRATEGY.md](../reports/ENGINE_REGISTRY_AND_PROVIDER_STRATEGY.md) | Catálogo largo plazo cloud/BYOM |
| [09b Character Consistency](09b_character_consistency_implementation.md) | Personaje — manual sin implementar |
| `_lovable_ref/docs/handoff/04_engines_contract.md` | Contrato chips FLUX/WAN (referencia UI) |

---

## Fases sugeridas post-documentación (requieren GO humano)

| ID | Qué | Toca código |
|---|---|---|
| G-IMG-0 | Puente Armadillo ↔ Génesis (`GENESIS_IMAGE_ROUTING_FROM_LOVABLE.md`) | Solo docs |
| G-IMG-1 | `ImageUsageContext` + tests en router | `genesis_ai_router.py` |
| G-IMG-2 | Hook metadata en `server.py` | server.py |
| G-IMG-3 | Enforcement `no_cloud` | server + flux_image_service |
| G-IMG-4 | UI policy Auto/Taller/Cloud | frontend |
| G-IMG-5 | **Armadillo Image Gateway propio** — proxy backend OpenAI/Gemini imagen | backend nuevo — **sin Lovable Gateway, sin Stability, sin Replicate** |

### Decisiones de la sesión fuente (no duplicadas aquí en detalle)

- **Gateway cloud futuro:** Armadillo Image Gateway **propio** (proxy Python), no Lovable Gateway. Claves `OPENAI_API_KEY` / `GOOGLE_API_KEY` solo en server.
- **Opción C (híbrida) adoptada:** contrato adapter (`ImageUsageContext`, `ImageConsumerProduct`, `ImageAssetMetadata`) en `genesis_ai_router.py`; FLUX HF actual intacto; cloud premium = G-IMG-5 con GO.
- **Stability:** descartada para imagen 2D; **solo lab 3D** futuro (Stable Fast 3D, Point Aware 3D, Zero123C) si hay pantalla 3D.
- **Tablas $/imagen y fuentes 2026-06-04:** ver material fuente (enlace abajo).

---

## Apéndice · Material fuente Lovable / Integración motores imagen

El análisis detallado de la sesión del **2026-06-04** (tablas comparativas con costes, §1 Decisión Gateway, diagrama de fusión router, fuentes consultadas) se conserva **sin borrar** en:

**[docs/handoff/_source_material/motores_imagen_lovable_integracion/](_source_material/motores_imagen_lovable_integracion/README.md)**

| Rol | Ruta |
|-----|------|
| **Canónico (decisiones vigentes)** | Este archivo — `docs/handoff/10_engines_image_3d_benchmark.md` |
| **Fuente (histórico/técnico)** | `_source_material/motores_imagen_lovable_integracion/` |

**Importante:**

- El material fuente es **referencia documental** del trabajo de la mañana. **No activa** Lovable Gateway, Stability, Replicate, claves, ni ningún runtime.
- Para implementación futura, seguir doc **10** + `HANDOFF_CURSOR.md`; consultar la fuente solo para detalle de pricing, mockups/hero por motor, o redacción original de la sesión Lovable.
- La carpeta original con espacios (`docs/motores imagen lovable integracion/`) fue **normalizada** a la ruta anterior; el contenido se preserva en los archivos `*_lovable_session.md`.

---

## STOP HUMANO

Este documento cierra la tarea **solo documental** de benchmark imagen/3D y clarificación Armadillo vs Génesis.

**Siguiente paso requiere orden explícita del usuario:**

1. ¿Aprobar G-IMG-1 (extender router aislado)?
2. ¿Aprobar G-IMG-2 (hook mínimo en `server.py`)?
3. ¿Crear commit de solo docs (si el usuario lo pide)?

Sin esa orden: **no modificar backend, frontend, ni repos externos.**

---

*Actualizado: 2026-06-04 · Génesis Studio de Video · Armadillo Video*
