# Foto-IA / Director Visual 2 · Flujo usable en app

**Fecha:** 2026-06-01  
**Alcance:** historial de ediciones, comparación antes/después, aplicar plan del Director Visual desde Mejora IA.

---

## 1. Qué se implementó

| Fase | Entrega |
|------|---------|
| Metadata + historial | Sidecar `backend/data/edit_history.json` (gitignored), `edit_history.py`, `GET /api/image-edit/history`, `edit_id` en apply y visual-plan |
| Comparación UI | Toggle **Original** / **Resultado** en Mejora IA (`ImageLabPanel`, tab `edit`) |
| Director Visual UI | Campo de texto, **Proponer plan**, **Aplicar plan** → `POST /api/assistant/visual-plan` |

Sin DB, sin dependencias nuevas, sin tocar `AssistantTripleMenu`, navegación global ni motores pesados.

---

## 2. Commits creados

| Hash | Mensaje |
|------|---------|
| `a1ce57a` | `feat(photo): add edit metadata history` |
| `3b5e7fc` | `feat(photo): add before after comparison in image lab` |
| `8115a03` | `feat(photo): add visual director apply plan flow` |
| *(este doc)* | `docs(photo): document usable visual director flow` |

---

## 3. Cómo usar

### Aplicar acción (Mejora IA)

1. Efectos → pestaña **Mejora IA** (o Studio → Mejora IA).
2. Subir imagen PNG/JPEG/WebP.
3. Pulsar chip en **Básico**, **Develop** o **Presets**.
4. La respuesta incluye `edit_id`; el original en uploads no se modifica.

### Aplicar preset

1. Misma pantalla → sección **Presets** (Cine editorial, Retrato limpio, etc.).
2. Un solo archivo de salida por preset.

### Comparar antes / después

1. Tras cualquier edición con resultado, en el panel **Vista previa**:
2. Usar pills **Original** | **Resultado**.
3. **Descargar** / **Abrir** siguen apuntando al PNG editado.

### Pedir plan al Director Visual

1. Bloque **Director Visual** → escribir p. ej. «hazla más cinematográfica».
2. **Proponer plan** → `execute: false` → texto + lista de pasos.
3. Si `blocked: true` (cuerpo/inpaint/pose), solo mensaje; sin **Aplicar plan**.

### Aplicar plan

1. Con imagen subida y plan válido (`can_execute: true`).
2. **Aplicar plan** → `execute: true` → `edit_director_{uuid}.png`.
3. Vista previa pasa a **Resultado**; historial registra `source: visual_director`.

### API historial (opcional)

```http
GET /api/image-edit/history?image_url=/static/uploads/original.png
```

---

## 4. Validaciones

| Prueba | Resultado |
|--------|-----------|
| `test_image_edit_engine.py` | 21/21 |
| `test_visual_director.py` | OK (+ smoke historial) |
| TestClient `apply` + `history` | OK |
| `npm run build` | OK |
| Original en uploads | Intacto |

---

## 5. Qué sigue pendiente

**Grupo A (sin modelos pesados):** stack de versiones en UI, slider before/after animado, batch carpeta, export pack.

**Grupo B (deps aprobadas):** rembg, MediaPipe ampliado, upscale si Real-ESRGAN ya instalado.

**Grupo C (congelado):** SAM2, LaMa, inpainting, body/pose, GIMP/Photopea, ComfyUI edición avanzada.

**UI asistente global:** ejecutar plan desde `AssistantTripleMenu` (no hecho a propósito).

---

## 6. STOP HUMANO

Sprint **usable flow** cerrado en código y documentación. Siguiente paso solo tras aprobación explícita (p. ej. historial visible en UI o batch).

---

*No incluye `edit_history.json` ni `edit_*.png` en git.*
