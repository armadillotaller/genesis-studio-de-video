# HANDOFF · Génesis Studio de Video → Cursor

Documento maestro de traspaso. La UI canónica está en el repo React (`frontend/`). Cursor enchufa motores, persistencia y asistente real sin rediseñar Shell/Sidebar/Topbar.

> **Proyecto activo:** `D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video`  
> **NO mezclar con:** `D:\Armadillo ai - copia` (Armadillo IA — solo referencia histórica/arquitectónica)

---

## 1. Estado actual (2026-06-04)

- **UI**: navegación y pantallas principales operativas.
- **Crear Fotografía**: modos Desde texto / Desde referencias / Con personaje; panel motor HF FLUX API vs ComfyUI documentado.
- **Mejora IA**: motor Pillow + pestaña en Efectos (Foto-IA-1/2).
- **Asistente IA**: `AssistantTripleMenu` + `POST /api/assistant/chat` — Ollama REAL; Gemini/Qwen PREVIEW (sin API real).
- **Personajes / LoRA**: pipeline local, Kohya, generation-profile.
- **Router AI (Fase A)**: `backend/genesis_ai_router.py` — módulo aislado, tests OK, **no conectado** a `server.py` / `engines.py` / `flux_image_service.py`.
- **Foto producción**: `POST /api/generate/photo` → `flux_image_service` → HF Inference API (`hf_inference_api`), fallback modelo interno.
- **Vídeo producción**: `engines.py` → `hf_space` (Omni-Video-Factory) o `local_comfyui` o mock.
- **Benchmark motores imagen/3D**: ver doc **10** (junio 2026) — tarea documental cerrada; sin implementación adapter Armadillo.

## 2. Reglas de oro

1. Un solo Asistente: `frontend/src/components/assistant/AssistantTripleMenu.jsx`.
2. No tocar `Shell`, `Sidebar`, `Topbar`, `PreviewRail`, `nav`, `icons`.
3. No rediseño global ni estética nueva.
4. Commits quirúrgicos por bloque (foto, assistant, router, etc.) — **solo cuando el usuario lo pida**.
5. Documentación 09b / 10: Markdown hasta orden de implementación.
6. **Génesis ≠ Armadillo IA:** no portar `AIImageProviderManager`, `ImageResolver`, BuilderV2, RecipeBridge, VFS ni providers TS del otro repo.
7. **provider ≠ service ≠ model ≠ task** — ver invariantes en `docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md`.
8. **hf_inference_api** = solo foto · **hf_space** = solo vídeo (comparten `HF_TOKEN`, servicios distintos).

## 3. Índice handoff

| # | Documento | Contenido |
|---|-----------|-----------|
| 01 | [Assistant Bridge](_lovable_ref/docs/handoff/01_assistant_bridge.md) | Contrato bridge (referencia Lovable) |
| 02 | [Voice Engine](_lovable_ref/docs/handoff/02_voice_engine.md) | Voz / dictado (pendiente) |
| 03 | [Pantallas pendientes](_lovable_ref/docs/handoff/03_screens_pending.md) | Stubs y motores |
| 04 | [Contrato motores](_lovable_ref/docs/handoff/04_engines_contract.md) | FLUX, WAN, chips cola |
| 05 | [Modelo de datos](_lovable_ref/docs/handoff/05_data_model.md) | Entidades |
| 06 | [No tocar](_lovable_ref/docs/handoff/06_no_touch.md) | Layout cerrado |
| **07** | *(reservado)* | — |
| **08** | Director Visual IA | `docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md` |
| **09** | Character Consistency Reference Mode | Especificación *(doc 09 dedicado pendiente)* |
| **09b** | [Character Consistency Implementation](docs/handoff/09b_character_consistency_implementation.md) | Manual ejecutable — **sin implementar aún** |
| **10** | [**Engines Image / 3D Benchmark**](docs/handoff/10_engines_image_3d_benchmark.md) | **Canónico** — comparativa motores, patrón Armadillo vs Génesis, LOCAL/CLOUD, qué no tocar |
| — | [Material fuente Lovable · motores imagen](docs/handoff/_source_material/motores_imagen_lovable_integracion/README.md) | Archivo histórico sesión 2026-06-04 (tablas coste, decisión Gateway); **no sustituye doc 10** |

### Documentos de soporte (fuera del índice numerado)

| Documento | Contenido |
|-----------|-----------|
| [GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md](docs/GENESIS_AI_ROUTER_FROM_ARMADILLO_IA.md) | Port diseño router, invariantes I-1–I-8, fases A–F |
| [GENESIS_ENGINE_PRODUCTION_READINESS.md](docs/GENESIS_ENGINE_PRODUCTION_READINESS.md) | MVP foto/vídeo, política cloud/local/producción |
| [ENGINE_REGISTRY_AND_PROVIDER_STRATEGY.md](docs/reports/ENGINE_REGISTRY_AND_PROVIDER_STRATEGY.md) | Registry largo plazo (fal, BFL, Stability, etc.) |

## 4. Bloques cerrados recientes (git)

- `feat(router): add isolated Genesis AI routing module` — `genesis_ai_router.py` + tests
- `docs(router): add provider service model task invariants`
- `feat(photo): clarify image engine modes and document ai router plan`
- `feat(photo): clarify image engine modes and production readiness`
- Bloques anteriores: character mode foto, Mejora IA, assistant Ollama

## 5. Próximos bloques sugeridos (orden — requieren GO)

1. **G-IMG-0** (opcional): `docs/GENESIS_IMAGE_ROUTING_FROM_LOVABLE.md` — puente bundle Lovable ↔ Génesis (solo docs).
2. **G-IMG-1**: Extender `genesis_ai_router.py` con `ImageUsageContext` + tests (aislado).
3. **G-IMG-2**: Hook mínimo en `server.py` — `route()` + metadata en job; **no cambiar lógica de generación**.
4. **G-IMG-3**: Enforcement real `no_cloud` / `local_private` en foto y vídeo.
5. **G-IMG-4**: UI policy Auto / Taller / Cloud en `CrearFotografiaPanel`.
6. **G-IMG-5** (futuro): **Armadillo Image Gateway propio** (proxy backend OpenAI/Gemini imagen) — **PLANNED**; **no Lovable Gateway**, **no Stability**, **no Replicate**; claves solo server; sin gasto sin permiso. Detalle sesión: [material fuente](docs/handoff/_source_material/motores_imagen_lovable_integracion/README.md).
7. ASISTENTE-IA-2 commit (contexto por pantalla) — si el usuario aprueba commit.
8. Character Consistency Fase A–B según [09b](docs/handoff/09b_character_consistency_implementation.md).

## 6. Decisión arquitectónica (doc 10 — resumen)

| Pregunta | Respuesta |
|----------|-----------|
| ¿Portar Armadillo Image Adapter? | **No** |
| ¿Patrón fachada/router? | **Sí** → `genesis_ai_router.py` + ejecutores actuales |
| ¿Cerebro routing? | **`genesis_ai_router.route()`** (decisión); `flux_image_service` / `engines.py` (ejecución) |
| LOCAL / taller | ComfyUI, Ollama, LoRA/Kohya, Escultor |
| CLOUD / MVP público | HF FLUX API foto, HF Space vídeo; BFL = PLANNED; OpenAI/Gemini imagen = G-IMG-5 gateway propio PLANNED |
| 3D | Sin implementación; benchmark en doc 10 — ComfyUI primero si algún día |
| No tocar ahora | server/engines/flux/frontend, claves, Gateway, Stability, adapter TS, commit/push salvo orden |

---

*Actualizado: 2026-06-04*
