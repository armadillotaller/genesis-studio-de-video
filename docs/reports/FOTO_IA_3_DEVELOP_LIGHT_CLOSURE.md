# Foto-IA · Cierre sprint Develop ligero + Asistente + Presets

**Fecha:** 2026-06-01  
**Alcance:** motor local Pillow+numpy, Mejora IA en Efectos, asistente contextual (recomendaciones), presets encadenados no destructivos.  
**Fuente estratégica:** `D:\ARMADILLO VIDEO STUDIO\08_director_visual_ia.md` (solo cobertura parcial; ver §8).

---

## 1. Resumen ejecutivo

El sprint **Foto-IA Develop ligero** entrega edición fotográfica local sin modelos pesados: **16 acciones** individuales, **5 presets** que encadenan pasos en un único PNG de salida, UI en **Efectos → Mejora IA**, y el asistente contextual actualizado para **recomendar** acciones/presets sin ejecutarlos (`enabled: false`).

Los originales en `/static/uploads/` **no se sobrescriben**; cada apply genera `edit_{action|director}_{uuid}.png`.

**Validación automatizada:** `backend/scripts/test_image_edit_engine.py` → **21/21** OK (16 acciones + 5 presets). `npm run build` OK.

---

## 2. Commits del sprint

| Commit | Mensaje | Contenido |
|--------|---------|-----------|
| `6ce3104` | `feat(photo): add lightweight develop edit actions` | 10 acciones Develop + UI sección Develop |
| `3e87dfc` | `feat(assistant): recommend develop edit actions` | `assistant_context.py`: 16 acciones, mapeo por frase, placeholders |
| `d771940` | `feat(photo): add non-destructive edit presets` | `preset` en engine, capabilities, chips presets, tests |

**Commits previos del hilo Foto-IA (referencia):**

| Commit | Mensaje |
|--------|---------|
| `14828c2` | `feat(photo): add basic image edit engine` |
| `9e194f3` | `feat(photo): add basic image edit UI` |
| `a6c59c5` / `51fd117` | Asistente IA canónico + contexto por pantalla |

---

## 3. Acciones disponibles (16)

| ID | Uso típico |
|----|------------|
| `auto_color` | Balance de color / exposición por canal |
| `smart_contrast` | Contraste local (foto plana, producto) |
| `structure` | Microcontraste / detalle medio |
| `sharpen` | Nitidez final moderada |
| `cinematic_grade` | Look editorial cine |
| `bw_dramatic` | Blanco y negro dramático |
| `exposure` | EV, sombras, highlights |
| `curves` | Curva S soft / medium / strong |
| `hsl_basic` | Saturación, vibrance, WB |
| `dehaze_basic` | Bruma / neblina |
| `denoise_basic` | Ruido digital (suave) |
| `vignette` | Viñeta bordes |
| `grain` | Grano fílmico |
| `matte` | Negros levantados / look matte |
| `glow` | Orton suave |
| `skin_refine_basic` | Suavizado piel básico (global si no hay máscara facial) |

**API:** `GET /api/image-edit/capabilities`, `POST /api/image-edit/apply`.

---

## 4. Presets disponibles (5)

| Preset | Cadena resumida |
|--------|-----------------|
| `cinematic_editorial` | smart_contrast → cinematic_grade → matte → grain → vignette |
| `portrait_clean` | auto_color → skin_refine_basic → sharpen → hsl_basic |
| `flat_photo_rescue` | exposure (sombras+) → smart_contrast → curves medium → structure |
| `vintage_archive` | matte → grain → vignette → curves soft → hsl saturación− |
| `product_crisp` | auto_color → sharpen → smart_contrast → hsl vibrance |

**Uso API:** `action: "preset"`, `params: { "preset": "<id>" }`.

---

## 5. Validación backend

- Script: `python backend/scripts/test_image_edit_engine.py` → 21/21.
- Endpoints probados con imagen en `backend/static/uploads/` (copia de prueba).
- OpenCV: solo si ya instalado (`denoise_basic` opcional).
- MediaPipe: solo si ya instalado (máscara opcional en `skin_refine_basic`).
- Presets: un solo archivo de salida; pasos intermedios en memoria; error claro si paso inválido.

---

## 6. Validación UI

- Vista **Efectos** → tab **Mejora IA** (`ImageLabPanel.jsx`, `variant="effects"`).
- Secciones: **Básico** (6), **Develop** (10), **Presets** (5 chips).
- Flujo: subir/seleccionar imagen → pill → `POST /api/image-edit/apply` → preview resultado vs original.
- `npm run build`: compilación OK.

---

## 7. Validación asistente

- `POST /api/assistant/chat`: Ollama si disponible (`llama3.2:latest` u `ASSISTANT_MODEL`); fallback `assistant_context.fallback_response`.
- `enrich_response`: sugerencias + `actions` con **`enabled: false`** (no ejecuta motores).
- Frases probadas (effects): foto plana, cinematográfica, ruido, bruma, piel suave → acciones alineadas con mapeo §3–4.
- **No** se modificó `AssistantTripleMenu` UI.

---

## 8. Qué parte del documento 08 queda cubierta

| Bloque doc 08 | Estado en repo |
|---------------|----------------|
| Edición global color/contraste/estructura (tabla C, acciones ligeras) | **Parcial** — 16 acciones + 5 presets locales |
| Pipeline no destructivo (salida nueva) | **Sí** |
| Asistente que orienta sobre herramientas | **Parcial** — chat + recomendaciones; sin `DirectorPlan` JSON ejecutable en chat (siguiente: Director Visual 1) |
| SAM2 / LaMa / inpainting / pose / body | **No** (congelado) |
| ComfyUI / motores pesados / vídeo | **No** |
| Plan JSON → Visual Pipeline Engine completo | **Pendiente** (Director Visual 1 limitado en curso) |

---

## 9. Qué queda pendiente

- **Director Visual 1 ejecutable:** `POST /api/assistant/visual-plan` (planes seguros, confirmación, bloqueo body/inpaint).
- Ejecución de plan desde chips del asistente (UI opcional, sin rediseño).
- Inpainting, máscaras SAM2, GFPGAN/CodeFormer, edición corporal, pose, face swap.
- Integración ComfyUI para acciones avanzadas del doc 08.
- Galería → atajo «Abrir en Mejora IA» (mejora UX, no bloqueante).
- Actualizar `DIRECTOR_VISUAL_IMPLEMENTATION_STATUS.md` tras cerrar Director Visual 1.

---

## 10. Siguiente bloque recomendado

**Director Visual ejecutable limitado (fase 6):**

- Endpoint `POST /api/assistant/visual-plan` con `execute=false` (preview) y `execute=true` (cadena sobre `image_edit_engine`).
- Solo acciones/presets de este informe; rechazo explícito de peticiones de cuerpo/inpaint/pose.
- Un PNG final `edit_director_{uuid}.png`; original intacto.
- UI mínima opcional («Aplicar plan» en Mejora IA); si no, solo API + pruebas backend.

---

*Informe generado al cierre del sprint Foto-IA Develop ligero. No incluye uploads ni `edit_*.png` en control de versiones.*
