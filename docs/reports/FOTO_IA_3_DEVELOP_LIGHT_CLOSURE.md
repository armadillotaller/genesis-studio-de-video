# Foto-IA / Director Visual básico · Informe final de cierre

**Fecha:** 2026-06-01  
**Repo:** `genesis-studio-de-video`  
**Fuente estratégica:** `D:\ARMADILLO VIDEO STUDIO\08_director_visual_ia.md` (cobertura parcial; ver §8).  
**Alcance cerrado:** motor local Pillow+numpy, Mejora IA, asistente contextual, presets encadenados, Director Visual 1 seguro.

---

## 1. Resumen ejecutivo

El sprint entrega un **pipeline fotográfico local ligero** sin modelos pesados ni ComfyUI en el camino de edición:

- **16 acciones** de Mejora IA (6 básicas + 10 Develop).
- **5 presets** no destructivos (cadena en memoria → un PNG).
- **Asistente IA** con recomendaciones contextuales; acciones como placeholders (`enabled: false`).
- **Director Visual 1** (`POST /api/assistant/visual-plan`): órdenes naturales → plan ejecutable solo con acciones/presets existentes; bloqueo explícito de cuerpo/inpaint/pose/escena.

Los originales en `/static/uploads/` **no se sobrescriben**. Salidas típicas: `edit_{action}_{uuid}.png`, `edit_director_{uuid}.png`.

**Validación:** `test_image_edit_engine.py` **21/21**; `test_visual_director.py` OK; `npm run build` OK; original intacto en pruebas.

---

## 2. Commits del sprint y qué aportó cada uno

| Commit | Mensaje | Aporte |
|--------|---------|--------|
| `14828c2` | `feat(photo): add basic image edit engine` | Motor Foto-IA-1: 6 acciones + API capabilities/apply |
| `9e194f3` | `feat(photo): add basic image edit UI` | Tab Mejora IA en Efectos (6 pills) |
| `a6c59c5` | `feat(assistant): connect canonical assistant to local chat engine` | `POST /api/assistant/chat` + Ollama |
| `51fd117` | `feat(assistant): add contextual visual assistant` | `assistant_context.py` por pantalla |
| `6ce3104` | `feat(photo): add lightweight develop edit actions` | 10 acciones Develop + UI sección Develop |
| `3e87dfc` | `feat(assistant): recommend develop edit actions` | Mapeo frase→acción; 16 acciones en prompt; `enabled: false` |
| `d771940` | `feat(photo): add non-destructive edit presets` | Acción `preset`, 5 cadenas, chips UI, tests |
| `4457a94` | `feat(assistant): add safe visual director executable plans` | `visual_director.py`, `apply_plan`, `/api/assistant/visual-plan` |
| `b3236a3` | `docs(photo): close lightweight develop sprint` | Borrador inicial de este informe |

---

## 3. Acciones Foto-IA disponibles

### 3.1 Seis básicas originales (Foto-IA-1)

| ID | Descripción breve |
|----|-------------------|
| `auto_color` | Balance automático por canal |
| `smart_contrast` | Contraste local (luminancia) |
| `structure` | Microcontraste / detalle medio |
| `sharpen` | Nitidez (unsharp mask) |
| `cinematic_grade` | Curva S + split tone + grano + viñeta |
| `bw_dramatic` | Blanco y negro dramático |

### 3.2 Diez Develop ligeras (Foto-IA-3)

| ID | Descripción breve |
|----|-------------------|
| `exposure` | EV, sombras, highlights, whites/blacks |
| `curves` | Curva S: soft / medium / strong |
| `hsl_basic` | Saturación, vibrance, temperatura, tint |
| `dehaze_basic` | Dehaze por canal oscuro (sin red neuronal) |
| `denoise_basic` | Ruido suave (Pillow; OpenCV opcional si instalado) |
| `vignette` | Viñeta en bordes |
| `grain` | Grano fílmico |
| `matte` | Look matte (levantar negros) |
| `glow` | Glow tipo Orton |
| `skin_refine_basic` | Suavizado piel básico (MediaPipe opcional para máscara) |

**API:** `GET /api/image-edit/capabilities`, `POST /api/image-edit/apply`.

---

## 4. Presets no destructivos (Foto-IA-4)

Cada preset ejecuta varios pasos **en memoria** y guarda **un único** PNG. Uso: `action: "preset"`, `params: { "preset": "<id>" }`.

| Preset | Cadena resumida |
|--------|-----------------|
| `cinematic_editorial` | smart_contrast → cinematic_grade → matte → grain → vignette |
| `portrait_clean` | auto_color → skin_refine_basic → sharpen → hsl_basic |
| `flat_photo_rescue` | exposure (sombras+) → smart_contrast → curves medium → structure |
| `vintage_archive` | matte → grain → vignette → curves soft → hsl saturación− |
| `product_crisp` | auto_color → sharpen → smart_contrast → hsl vibrance |

---

## 5. Asistente IA

| Capacidad | Estado |
|-----------|--------|
| `POST /api/assistant/chat` | Ollama local si disponible; fallback `assistant_context.fallback_response` |
| Contexto por pantalla | `foto`, `effects`, `characters`, `gallery` |
| Recomendaciones | `enrich_response`: sugerencias + lista de acciones/presets sugeridos |
| Ejecución desde chat | **No** — todas las `actions` llevan **`enabled: false`** |
| UI | `AssistantTripleMenu` sin cambios de ejecución en este sprint |

Ejemplos de mapeo (effects): foto plana → smart_contrast/curves/structure; cine → cinematic_grade/matte/grain/vignette; bruma → dehaze_basic; ruido → denoise_basic; piel → skin_refine_basic (aviso básico).

---

## 6. Director Visual 1

| Elemento | Detalle |
|----------|---------|
| Endpoint | `POST /api/assistant/visual-plan` |
| Módulo | `backend/visual_director.py` |
| Motor | `image_edit_engine.apply_plan()` — cadena secuencial, un output |
| `execute: false` | Devuelve `intent`, `text`, `plan[]`, `can_execute`, `requires_confirmation` |
| `execute: true` | Requiere `image_url` (`/static/uploads/...`); aplica plan; devuelve `url`, `steps_applied`, `original_url` |
| Salida | `edit_director_{uuid}.png` |
| Bloqueos | Cuerpo, pose, ropa/escena, inpainting/borrado de objetos → `blocked: true`, mensaje explícito, sin plan |

Intenciones soportadas (ejemplos): cinematográfica, tétrica/gótica, vintage, foto plana, retrato limpio, B/N, bruma, ruido, piel suave, más contraste, producto.

**No incluido en DV1:** ejecución desde UI del asistente («Aplicar plan»); solo API + tests locales.

---

## 7. Validaciones

| Prueba | Resultado |
|--------|-----------|
| `python backend/scripts/test_image_edit_engine.py` | **21/21** (16 acciones + 5 presets) |
| `python backend/scripts/test_visual_director.py` | OK (planes, bloqueo cuerpo, 2 ejecuciones) |
| `POST /api/assistant/visual-plan` (TestClient) | OK — execute false/true, bloqueo |
| `npm run build` (frontend) | OK |
| Original en uploads | No sobrescrito en apply ni apply_plan |

---

## 8. Qué parte del documento 08 queda cubierta

| Bloque doc 08 | Cobertura en repo |
|---------------|-------------------|
| Edición global color / contraste / estructura / look (acciones ligeras, tabla C parcial) | **Sí** — 16 acciones + 5 presets |
| Pipeline no destructivo | **Sí** |
| Asistente orienta sobre herramientas | **Sí** — chat + recomendaciones |
| Plan estructurado → ejecución limitada | **Parcial** — `visual-plan` con acciones Foto-IA solo |
| Director Visual completo (JSON `DirectorPlan`, motores SAM2/LaMa/…) | **No** |
| Inpainting, máscaras, body, pose, face swap | **No** (bloqueado en DV1) |
| ComfyUI / vídeo / motores pesados en edición | **No** |

---

## 9. Qué queda pendiente del Director Visual avanzado

- Plan JSON rico (`DirectorPlan`) con pasos condicionales y máscaras.
- Ejecución desde UI del asistente (confirmación «Aplicar plan») sin rediseñar TripleMenu.
- Integración ComfyUI / nodos avanzados del doc 08.
- Inpainting, segmentación SAM2, LaMa, relight, sky replacement.
- GFPGAN / CodeFormer / edición corporal / pose / face swap.
- Vídeo y continuidad temporal.
- Galería → atajo «Abrir en Mejora IA».

### Clasificación de pendientes

#### A) Siguiente viable sin modelos pesados

- Historial de versiones / stack de ediciones no destructivas.
- Before/after compare slider en Mejora IA.
- Metadata de edición (acción, params, timestamp) en respuesta API o sidecar JSON.
- Batch apply a carpeta (misma acción/preset sobre N archivos).
- Export pack (original + derivados + manifest).

#### B) Viable después con dependencias ligeras aprobadas

- Background removal con **rembg** (si se aprueba dependencia).
- Face/eyes con **MediaPipe** (máscaras ya opcionales en `skin_refine_basic`).
- Upscale si **Real-ESRGAN** ya está instalado en el entorno (sin descargar en sprint).

#### C) No tocar todavía

- SAM2, LaMa, Depth Anything, Relight, Sky replacement.
- GIMP, Photopea.
- PuLID, InstantID, ConsisID.
- Vídeo avanzado.
- Body editing, inpainting complejo, sustitución de ropa/escena.

---

## 10. Siguiente bloque recomendado (sin arrancar)

Prioridad sugerida dentro del grupo **A**:

1. **Metadata + historial de versiones** por imagen (facilita undo/compare sin tocar motores).
2. **Slider before/after** en Mejora IA (solo UI en `ImageLabPanel`, sin nuevos motores).
3. **Botón «Aplicar plan»** en Mejora IA consumiendo `visual-plan` con `execute=true` (sin tocar `AssistantTripleMenu`).

No abrir grupo **C** ni instalar dependencias nuevas hasta aprobación explícita del bloque **B**.

---

*Informe final de cierre. No incluye uploads, `edit_*.png` ni código de aplicación en este commit de documentación.*
