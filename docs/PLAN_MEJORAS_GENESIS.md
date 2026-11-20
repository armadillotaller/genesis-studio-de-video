# Plan de mejoras — Génesis Studio de Vídeo

Documento de trabajo (junio 2026). Revisión de la aplicación para priorizar el siguiente sprint.

---

## Estado actual — lo que ya funciona bien

- **Arquitectura híbrida**: React → FastAPI → ComfyUI / Hugging Face / Ollama.
- **Modo `privado_local`**: enrutado explícito a ComfyUI; sin fugas a cloud para contenido adulto.
- **Mantenimiento GPU**: liberación de VRAM entre trabajos pesados (`comfyui_maintenance.py`).
- **Espejo de edad**: lógica de anatomía (pezones, encuadre, negativos adaptados) en `character_evolution.py`.
- **Copiloto Ollama**: proxy limitado a localhost (anti-SSRF) en `ollama_bridge.py`.
- **Gemma Uncensored**: modelo por defecto `hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M` (los alias `:local` fallan en chat aunque aparezcan en `ollama list`).
- **Scripts útiles**: `Install-AgeMirrorLoras.ps1`, `Patch-ReActor-DisableNSFW.ps1`, tests en `backend/scripts/test_age_mirror_*.py`.

---

## Problemas principales

### 1. Archivos demasiado grandes (deuda técnica)

| Archivo | ~Líneas | Problema |
|---------|---------|----------|
| `backend/server.py` | ~6.900 | Jobs, personajes, upload, age mirror, identity… todo junto |
| `frontend/src/App.js` | ~5.100 | Router, polling, estado global, 30+ imports sin lazy load |
| `frontend/src/components/CharacterEvolutionPanel.jsx` | ~2.300 | UI + batch + vídeo + upscale + prompts + máscaras |

### 2. Polling duplicado y jobs colgados

- Timers independientes en `App.js`, `CharacterEvolutionPanel`, `ImageLabPanel`, `ArtistStylePanel`.
- `_reconcile_stale_job` en `server.py` **solo** se usa en lotes age mirror (`~5999`), **no** en `GET /api/jobs/{id}` (`~6851`).
- Si ComfyUI cae a mitad de I2V/foto, el job puede quedar en `running` eternamente.

### 3. Launcher roto

- `Abrir-Génesis.bat` línea 99 llama a `scripts\Show-GenesisServicesStatus.ps1` — **eliminado** del repo.
- El arranque puede fallar al final sin mensaje claro.

### 4. Tres motores de texto (confusión UX)

| UI | Motor |
|----|-------|
| Asistente / espejo de edad | Ollama + Gemma Uncensored |
| Director de prompts | ollama **o** llama-server (según `narrative_engine_config.json`) |
| Gemini / Qwen | Preview en chat; age mirror desde navegador con clave en Ajustes |

### 5. README vacío

- `README.md` raíz = placeholder.
- Doc útil repartida en `docs/` y `backend/env.example`.

### 6. Sin CI ni tests automáticos

- `backend/tests/backend_test.py` solo mock, requiere API viva.
- Sin tests frontend ni GitHub Actions.

### 7. Otros riesgos operativos

- CORS `*` por defecto con `allow_credentials=True` (`server.py` ~6872).
- `/api/upload` sin límite de tamaño global (upscale sí tiene).
- `local_store.py` reescribe JSON completo en cada tick de progreso.
- Varios jobs ComfyUI en paralelo pueden saturar GPU (sin cola global).

---

## Prioridades

### Quick wins (1–3 días)

- [x] **1. Arreglar `Abrir-Génesis.bat`** — restaurar `Show-GenesisServicesStatus.ps1` (incluye Ollama).
- [x] **2. Reconciliar jobs huérfanos** — `_reconcile_stale_job` en `GET /api/jobs/{id}` y listado.
- [x] **3. README en español** — `README.md` con arranque, puertos, `.env`, ComfyUI, Ollama.
- [x] **4. Límite de tamaño en `/api/upload`** (25 MB imagen / 100 MB vídeo).
- [x] **5. UI: modelos Ollama** — `/api/ollama/status` + modelo visible en espejo de edad.
- [x] **6. CORS explícito** en `.env`: `CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000`.

### Esfuerzo medio (1–3 semanas)

- [x] **7. Partir `server.py`** — jobs, upload, ollama, assistant, age-mirror (`routes/*.py`, `job_reconcile.py`).
- [x] **8. Hook `useJobPoll` / `useResourcePoll`** — App, espejo de edad, identidad, escultor, series foto, cámara IA, entrenamiento LoRA.
- [x] **9. Cola ComfyUI** — `comfyui_queue.py` + `GENESIS_COMFYUI_MAX_CONCURRENT=1`.
- [x] **10. `React.lazy` + Suspense** — espejo de edad, director, training.
- [x] **11. Errores tipados en UI** — `apiErrors.js` + mensajes para ReActor, ComfyUI, checkpoint local, prompt_blocked.
- [x] **12. Tests pytest** — `tests/test_jobs_api.py` + `job_reconcile` (sin Docker).
- [x] **13. Partir `CharacterEvolutionPanel`** — sección prompts → `ageMirror/AgeMirrorPromptSection.jsx`; polling batch/vídeo → `useResourcePoll`.
- [x] **14. Unificar docs motor texto** — `docs/OLLAMA_GEMMA.md` (Ollama recomendado vs llama-server).

### Estratégico (producto / escala)

- [x] **15. Worker ComfyUI separado** de la API (cola, reintentos, métricas en dashboard).
- [ ] **16. Proveedores cloud reales** en `backend/providers/` (hoy placeholders).
- [x] **17. Dashboard de cola** — `GET /api/queue/dashboard`, VRAM, ComfyUI, series age mirror, acciones liberar VRAM / interrumpir.
- [x] **18. Perfil visual explícito** en UI — routing Explícito/Automático, `allow_auto_privado_routing`, sin promoción silenciosa por defecto.
- [ ] **19. Almacenamiento jobs** — SQLite o append-only log en vez de JSON completo.
- [ ] **20. Mongo** para producción multi-usuario.

---

## Paquete sesión 1 (17–18 jun 2026)

Completado:

1. **Launcher** — `scripts/Show-GenesisServicesStatus.ps1` restaurado (+ Ollama).
2. **Jobs colgados** — reconciliación en GET/list jobs con límites por tipo.
3. **Cola ComfyUI** — `backend/comfyui_queue.py`, visible en `GET /api/engine/status`.
4. **README** + límites upload + CORS en `.env`.

## Paquete sesión 3 (18 jun 2026)

Completado:

1. **`AgeMirrorPromptSection`** — prompts extraídos del panel espejo de edad.
2. **`useResourcePoll`** — polling unificado batch/vídeo age mirror + series foto + cámara + entrenamiento.
3. **`routes/age_mirror.py`** — batch, vídeo, subject-preview (~720 líneas fuera de `server.py`).
4. **`schemas/evolution.py`** — modelos Pydantic compartidos.
5. **`routes/assistant.py`** — refinado de prompts age mirror.
6. **`docs/OLLAMA_GEMMA.md`** — guía motor texto local.
7. **Tests** — `test_age_mirror_route.py`, `test_assistant_route.py`.
8. **Dashboard cola (#17)** — `routes/queue.py`, `QueuePanel` con VRAM, ComfyUI, acciones motor.

Siguiente estratégico: proveedores cloud (#16), almacenamiento jobs (#19).

## Paquete sesión 4 (17 jun 2026)

Completado:

1. **Worker ComfyUI (#15)** — `comfyui_worker.py`, `_dispatch_generation`, métricas en dashboard.
2. **Perfil visual explícito (#18)** — `visualProfiles.js`, toggle Routing privado, `allow_auto_privado_routing`.
3. **Tests** — `test_comfyui_worker.py`, `test_visual_profile_routing.py`.

---

## Paquete sesión 2 (18 jun 2026)

Completado:

1. **`useJobPoll`** — polling unificado en App + espejo de edad.
2. **Ollama UI** — modelo Gemma instalado visible en selector.
3. **Modularización jobs** — `routes/jobs.py`, `job_reconcile.py`.
4. **React.lazy** — CharacterEvolution, Director, Training.
5. **Tests** — `test_jobs_api.py`.
6. **Errores tipados** — `frontend/src/lib/apiErrors.js` (cola, alertas, espejo de edad).
7. **Director** — banner Ollama con modelo Gemma instalado.
8. **Upload modular** — `routes/upload.py`.
9. **`useImageJobPoll`** — identidad + escultor + upscale con errores tipados.

Siguiente: partir CharacterEvolutionPanel, router Ollama, docs motor texto.

---

## Arquitectura objetivo (referencia)

```
Hoy:
  React monolito → server.py gigante → ComfyUI / Ollama / JSON local

Objetivo razonable:
  React (vistas lazy) → API modular → cola ComfyUI → SQLite/Mongo
```

---

## Archivos clave para el sprint

| Tarea | Archivos |
|-------|----------|
| Launcher | `Abrir-Génesis.bat`, `scripts/Show-GenesisServicesStatus.ps1` |
| Jobs stale | `backend/server.py` (`_reconcile_stale_job`, `get_job`) |
| Cola GPU | `backend/engines.py`, `backend/comfyui_maintenance.py` |
| Polling UI | `frontend/src/App.js`, `CharacterEvolutionPanel.jsx` |
| README | `README.md`, `backend/env.example` |
| Upload límite | `backend/server.py` (ruta `/api/upload`) |

---

## Notas de sesión anterior (prompts / Gemma)

- Proveedor espejo de edad: **Ollama / Gemma Uncensored** (no Gemini/Qwen).
- Modelo HF que funciona: `hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M`.
- `.env` actualizado: `NARRATIVE_PROMPT_ENGINE_MODE=ollama`, `OLLAMA_DEFAULT_MODEL=...Q4_K_M`.
- Endpoint verificado: `POST /api/assistant/age-mirror-prompt` → 200 con prompts en inglés sin censura.

---

## Apunte 28 oct 2026 — Qwen-Image 2.1 (Space real) vs Klein local

Referencia: `docs/QWEN_IMAGE_21_FUTURO.md`.

- Space real: `wank3r/qwen-image-2.1-uncensored-aio-loras-2` (Gradio + ZeroGPU **A10G 24 GB**, fotos, no vídeo).
- No copiar el binario a la RTX 4000 8 GB: ellos descuantizan el GGUF a BF16.
- Copiar ideas ya hechas: reescritor de prompt (Gemma), turbo 4 pasos, una LoRA compatible, enganche Gradio opt-in (`api_name=generate`, aviso de que las fotos salen del PC).
- Cuando haya GPU ≥24 GB: Qwen-Image-2.1 Uncensored GGUF + LoRAs Viggle/BFS/Natural Exposure, local.

---

*Última actualización: 28 oct 2026*
