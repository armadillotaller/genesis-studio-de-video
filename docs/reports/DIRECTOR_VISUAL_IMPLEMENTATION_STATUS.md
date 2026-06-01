# Director Visual IA · Estado de implementación en el repo

**Fecha:** 2026-06-01  
**Tipo:** diagnóstico técnico (solo lectura). **Sin implementación.**  
**Fuente doc 08:** `D:\ARMADILLO VIDEO STUDIO\08_director_visual_ia.md`  
**Referencias congeladas (no abrir frentes):** doc 09 Character Consistency, doc 09b, SeaArt, SeaBell, GIMP, Photopea, PuLID, InstantID, ConsisID, dataset, entrenamiento.

---

## 1. Resumen ejecutivo

| Capa | Estado real en `genesis-studio-de-video` |
|------|----------------------------------------|
| **Director textual** (prompts / narrativa) | **Integrado y cerrado** — `NarrativePromptDirectorPanel` + `narrative_prompt_engine` + Ollama/llama-server (`docs/GENESIS_CIERRE_DIRECTOR_2026-05-28.md`) |
| **Director Visual IA** (doc 08: plan JSON → pipeline de edición) | **Pendiente** — no existe `DirectorPlan`, ni `Visual Pipeline Engine`, ni ejecución de acciones desde el asistente |
| **Foto-IA-1** (motor edición ligero) | **Integrado** — 6 acciones Pillow/numpy + API |
| **Foto-IA-2** (UI Mejora IA) | **Integrado** — tab en Efectos, flujo upload → apply → preview |
| **Asistente-IA-1** | **Integrado y commiteado** (`a6c59c5`) — chat real vía Ollama |
| **Asistente-IA-2** (contexto por pantalla) | **Implementado en working tree, sin commit** — `assistant_context.py` + cambios en `server.py` / `assistantBridge.js` |

**Lectura clave del doc 08:** la arquitectura objetivo es `AssistantTripleMenu` → **Director Visual (LLM que devuelve JSON `DirectorPlan`)** → **Visual Pipeline Engine** → motores (preset / SAM2 / Real-ESRGAN / …). Hoy el asistente devuelve **texto conversacional** y recomienda acciones con `enabled: false`; la edición se dispara **solo desde la UI** de Mejora IA, no desde el plan del Director.

**Confusión de nombres en la app:** el menú **«Director»** (`narrative_prompt`) es el **director de prompts textuales**, no el Director Visual de edición de píxeles del doc 08.

---

## 2. Foto-IA-1 · Backend

| Elemento | Estado | Detalle |
|----------|--------|---------|
| `backend/image_edit_engine.py` | **Integrado** | Motor Pillow + numpy |
| `GET /api/image-edit/capabilities` | **Integrado** | Lista acciones, descripciones, `params_reference` |
| `POST /api/image-edit/apply` | **Integrado** | Valida `/static/uploads/`, escribe `edit_{action}_{uuid}.png`, no sobrescribe original |
| Dependencias nuevas | **No** | Solo Pillow/numpy ya usados en el proyecto |

### Acciones reales disponibles (6)

| ID | Implementación | Equivalente doc 08 (tabla C) |
|----|----------------|------------------------------|
| `auto_color` | Histogram stretch por canal | #62 Auto color / D.12 |
| `smart_contrast` | CLAHE sobre luminancia | #2 Smart Contrast |
| `structure` | Microcontraste (unsharp ancho) | #8 Structure / D.13 |
| `sharpen` | Unsharp mask clásico | #7 Sharpness |
| `cinematic_grade` | Curva S + split tone + grano + viñeta (preset) | Combinación #21–#26, D.11 |
| `bw_dramatic` | Mixer canales + curva | #15 B&W / D.18 |

**Prueba local:** `backend/scripts/test_image_edit_engine.py` (6 acciones → `backend/data/test_edit_outputs/`).

---

## 3. Foto-IA-2 · Frontend

| Elemento | Estado | Detalle |
|----------|--------|---------|
| `frontend/src/components/ImageLabPanel.jsx` | **Integrado** | Tab **«Mejora IA»** en `variant="effects"` y `variant="studio"` |
| Ruta en app | **Integrado** | `App.js` → vista `effects` → `<ImageLabPanel variant="effects" />` |
| Botones visibles | **Integrado** | 6 pills: Auto color, Contraste, Estructura, Nitidez, Cinemático, B/N |
| Flujo upload → apply → preview | **Integrado** | `POST /upload` si hace falta → `POST /api/image-edit/apply` → preview original/resultado, estados uploading/applying/done/error |
| Enlace desde galería | **Parcial** | Galería existe; no hay botón automático «Abrir en Mejora IA» documentado en este audit |
| Commit | **Integrado** | `9e194f3 feat(photo): add basic image edit UI` |

**No tocado (correcto según alcance):** GIMP, Photopea, ejecución de acciones desde chips del asistente.

---

## 4. Asistente-IA-1 / IA-2

### 4.1 Asistente-IA-1 (commiteado)

| Elemento | Estado | Archivo |
|----------|--------|---------|
| `POST /api/assistant/chat` | **Integrado** | `backend/server.py` |
| Motor Ollama local | **Integrado** | `ollama_bridge.chat_completion`, fallback mock |
| Modelos probados | **Operativo** | `llama3.2:latest` (primario estable); `gemma4:e4b` falló por blob corrupto en un entorno |
| `createRealEngine` | **Integrado** | `assistantBridge.js` |
| UI | **Integrado** | `AssistantTripleMenu.jsx` montado en `App.js` (todas las vistas) |
| Commit | **Sí** | `a6c59c5` |

### 4.2 Asistente-IA-2 (working tree, no commit)

| Elemento | Estado | Archivo |
|----------|--------|---------|
| System prompt por pantalla | **Integrado (sin commit)** | `backend/assistant_context.py` |
| Contexto screenMap al backend | **Integrado (sin commit)** | `assistantBridge.js` → `screen_label`, `chips`, etc. |
| `suggestions` + `actions` placeholder | **Integrado (sin commit)** | `enabled: false`, no ejecutan motores |
| Pantallas validadas en prueba API | **foto, effects, characters, gallery** | Respuestas contextuales + acciones sugeridas en effects |

**Gap vs doc 08:** el asistente **no** emite `DirectorPlan` JSON ni llama al pipeline visual; sigue siendo chat + recomendaciones.

---

## 5. Tabla doc 08 · Feature → estado en repo

Leyenda: **Integrado** = usable en producción local; **Parcial** = existe pieza pero no el flujo completo del 08; **Pendiente** = no en repo o solo especificación.

| Feature (doc 08) | Estado | Archivo / ruta relacionada | Próximo bloque mínimo | Riesgo técnico | Modelo pesado |
|------------------|--------|----------------------------|------------------------|----------------|---------------|
| **Fase 1 Crear Fotografía + personaje** | **Integrado** | `CrearFotografiaPanel.jsx`, `CharacterPicker.jsx`, `GET .../generation-profile` | Mantener; no reabrir | Bajo | No |
| **Director textual** (narrativa, scene, image/video prompt) | **Integrado** | `NarrativePromptDirectorPanel.jsx`, `narrative_prompt_engine.py`, `/api/narrative-prompt/*` | Ninguno (cerrado) | Medio (latencia llama-server) | Sí (LLM local) |
| **Director Visual · contrato DirectorPlan JSON** | **Pendiente** | Especificado en §E doc 08; no hay `src/director/` ni equivalente Python | Fase 2 doc 08: módulo plan + mock plan | Medio (parseo JSON) | Sí (LLM) |
| **Director Visual · Visual Pipeline Engine** | **Pendiente** | No existe orquestador acción→motor | Tras Fase 2; cola + progreso | Alto (arquitectura) | Depende acción |
| **Asistente → ejecutar acciones de edición** | **Pendiente** | `assistantBridge.js` actions `enabled: false` | Fase 2b: wire a `/image-edit/apply` | Bajo | No |
| Auto color | **Integrado** | `image_edit_engine._auto_color`, `/api/image-edit/apply` | — | Bajo | No |
| Smart contrast | **Integrado** | `_smart_contrast` | — | Bajo | No |
| Structure / microcontraste | **Integrado** | `_structure` | — | Bajo | No |
| Sharpen | **Integrado** | `_sharpen` | — | Bajo | No |
| Cinematic grade (LUT/curves/grain/vignette combo) | **Parcial** | `_cinematic_grade` (preset fijo, no curvas UI) | Exponer params en API + sliders opcionales | Bajo | No |
| B&W dramático | **Integrado** | `_bw_dramatic` | — | Bajo | No |
| Exposure / Whites / Blacks / Shadows / Highlights | **Pendiente** | — | Foto-IA-3: `exposure` en `image_edit_engine` | Bajo | No |
| Curves RGB independientes | **Pendiente** | — | Foto-IA-3 | Bajo | No |
| Temperature / Tint (WB) | **Pendiente** | — | Foto-IA-3 | Bajo | No |
| Saturation / Vibrance / HSL por color | **Pendiente** | — | Foto-IA-3 | Medio | No |
| Denoise (Noiseless) | **Pendiente** | — | Foto-IA-3: OpenCV bilateral o SCUNet **solo si se aprueba modelo** | Medio | Opcional (SCUNet sí) |
| Dehaze | **Pendiente** | — | Foto-IA-3: DCP `cv2.ximgproc` | Bajo–Medio | No (DCP) |
| Vignette / Grain / Matte / Glow (sueltos) | **Parcial** | Dentro de `cinematic_grade` | Foto-IA-3: acciones atómicas | Bajo | No |
| Skin refine (frequency separation) | **Pendiente** | — | Foto-IA-3: bilateral + máscara MediaPipe | Medio | No (MediaPipe ligero) |
| Face restore / Eye enhance | **Pendiente** | Dataset audit usa MediaPipe para crops, no retoque UI | Foto-IA-4 o grupo B | Medio | Sí (CodeFormer/GFPGAN) |
| Upscale AI | **Parcial** | `ImageLabPanel` tab Upscale, `/process/image-upscale`, `/api/upscale` (ComfyUI Real-ESRGAN) | Unificar UX Mejora IA vs Upscale | Medio | Sí (Real-ESRGAN) |
| Background removal | **Pendiente** | — | Grupo B | Medio | Sí (rembg/BRIA) |
| SAM2 / Magic Mask | **Pendiente** | — | Grupo B | Alto | Sí |
| Object erase / LaMa | **Pendiente** | — | Grupo B | Alto | Sí |
| Sky replacement + relight | **Pendiente** | — | Grupo B | Alto | Sí (SAM2+Depth+LaMa) |
| Depth map / Relight FX | **Pendiente** | — | Grupo B | Alto | Sí (Depth Anything) |
| Color wheels / Qualifier / Power Windows | **Pendiente** | — | Grupo B/C | Alto (UI) | No |
| GIMP bridge | **Pendiente** | Doc 08 Fase 4 | Grupo C | Medio (proceso externo) | No |
| Photopea bridge | **Pendiente** | Doc 08 Fase 4+ | Grupo C | Medio | No |
| GenSwap / GenExpand / Tracker | **Pendiente** | Doc 08 Fase 5 | Grupo C | Muy alto | Sí (SDXL) |
| Character consistency reference (doc 09) | **Parcial** | Modo Con personaje + LoRA; **no** IP-Adapter/InstantID | Ver `docs/handoff/09b_...` — **congelado** | Alto | Sí |
| Continuity locks (seed/ref) | **Parcial** | `continuity_metadata.py`, FASE 7B; Comfy seed pendiente 7C | FASE 7C | Medio | No |

---

## 6. Pendientes agrupados (decisión de producto)

### A) Cerrar ahora con GPU actual (Pillow / OpenCV / MediaPipe ligero)

Sin SAM2, LaMa, Real-ESRGAN nuevo ni SD en este bloque:

- Denoise básico (bilateral / NL-means OpenCV)
- Dehaze básico (dark channel prior)
- Curves / exposure / HSL / WB como acciones atómicas en `image_edit_engine`
- Vignette / grain / matte / glow como acciones separadas (extraer de `cinematic_grade`)
- Skin refine básico (frequency separation + MediaPipe máscara facial, sin CodeFormer)

**Encaje doc 08:** subconjunto Fase 3 “recetario” filas #1–#17, #24–#26, #31 light, #62.

### B) Dejar para después (modelos o UX de máscara)

- Background removal (rembg / BRIA)
- Object erase (LaMa)
- Máscaras interactivas (SAM2 click/box)
- Depth map / relight neural
- Sky replacement

**Encaje doc 08:** filas #18, #38, #41–#43, #60, D.4–D.10.

### C) No tocar todavía (explícito en orden de congelación)

- GIMP / Photopea
- SAM2 completo como producto
- LaMa / inpaint generativo
- PuLID / InstantID / ConsisID (doc 09)
- Vídeo avanzado (tracker temporal, Speed Warp)
- Dataset / entrenamiento LoRA
- SeaArt / SeaBell / BookFactory
- Rediseño navegación / Shell / Sidebar

---

## 7. Recomendación · siguiente bloque único

**Bloque recomendado: `Foto-IA-3 · Motores Develop ligeros (grupo A)`**

| Por qué | Detalle |
|---------|---------|
| Encaja doc 08 Fase 3 | Misma capa que ya existe (`image_edit_engine`), sin nuevo concepto Director |
| Reutiliza patrón probado | Mismos endpoints `/api/image-edit/*` + mismos chips en `ImageLabPanel` |
| GPU 8 GB friendly | Solo OpenCV/Pillow/MediaPipe; denoise neural (SCUNet) **opcional** y aparte |
| No viola freeze | No toca 09/09b, GIMP, SAM2, personajes entrenamiento |
| Desbloquea valor usuario | “Foto plana”, “dehaze”, “curvas”, “piel” sin esperar al plan JSON del Director |

**Secuencia sugerida dentro del bloque:**

1. `dehaze`, `exposure`, `vignette`, `grain` (acciones + capabilities + 4 pills UI).
2. `curves` / `hsl` simplificado (params JSON en POST).
3. `denoise_basic` (OpenCV).
4. `skin_refine_basic` (MediaPipe + frequency separation).
5. Commit quirúrgico: `image_edit_engine.py`, `server.py`, `ImageLabPanel.jsx`, `test_image_edit_engine.py` únicamente.

**Después de Foto-IA-3 (no ahora):** commit pendiente **Asistente-IA-2**; luego **Director Visual Fase 2** (solo `DirectorPlan` mock + parser, sin ejecutar motores pesados).

---

## 8. Git status (snapshot auditoría)

```
Rama: main (+6 commits respecto origin/main)

Últimos commits relevantes Director Visual / foto / asistente:
  a6c59c5 feat(assistant): connect canonical assistant to local chat engine
  9e194f3 feat(photo): add basic image edit UI
  14828c2 feat(photo): add basic image edit engine
  7373ea9 feat(photo): add character mode to photo generation

Cambios sin commit (no forman parte de este diagnóstico):
  - ASISTENTE-IA-2: backend/assistant_context.py, server.py, assistantBridge.js
  - docs: HANDOFF_CURSOR.md, docs/handoff/09b_..., este reporte
  - Otros: dataset, trainer, character_pipeline, etc.
```

---

## 9. STOP HUMANO

- **No se modificó código** de producto para este informe (solo este Markdown).
- **No hay commit** de este reporte hasta aprobación.
- **Frentes congelados:** 09, 09b implementación, SeaArt, SeaBell, GIMP, Photopea, identidad adapters, entrenamiento, UI global.

**Documentos de referencia externos al repo:**

- `D:\ARMADILLO VIDEO STUDIO\08_director_visual_ia.md` — especificación Director Visual (69 features + arquitectura).
- `D:\ARMADILLO VIDEO STUDIO\09_character_consistency_reference_mode.md` — especificación; **no implementar**.
- `D:\ARMADILLO VIDEO STUDIO\09b_character_consistency_implementation.md` — manual; copia en repo: `docs/handoff/09b_character_consistency_implementation.md`.
