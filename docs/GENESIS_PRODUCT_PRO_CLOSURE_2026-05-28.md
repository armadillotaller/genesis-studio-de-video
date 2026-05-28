# Génesis Studio — Cierre flujo profesional mínimo (2026-05-28)

**HEAD:** post-cierre · Rama: `main`  
**Veredicto producto:** **PRODUCTO PRO NO CERRADO** (avanza de DEMO PRO AVANZADA)

---

## Resumen ejecutivo

Se cierra el hilo **Proyecto → Job → Revisión → Export** con cambios quirúrgicos sin tocar motores, ComfyUI, api.js ni workflows.

---

## Qué se implementó

### Fase 1 — Projects ↔ Jobs (`feat(projects): bind active project to jobs`)
- Nuevo `frontend/src/lib/jobProjectStore.js` — mapa `jobId → projectId` en localStorage.
- **QueuePanel:** banner proyecto activo, filtro "Solo este proyecto", botón "Asignar visibles al proyecto", label por job con botón inline para asignar.
- **ExportStudioPanel:** banner proyecto activo, filtro por proyecto, botón **Paquete JSON del proyecto** (descarga real `.json`).
- **ReviewRoomPanel:** banner proyecto activo, filtro por proyecto.

### Fase 2 — Export ZIP → Paquete JSON real (`feat(export): add active project zip export`)
- Botón "Paquete JSON del proyecto": genera `genesis-proyecto-<nombre>-<fecha>.json` con metadata de todos los jobs del proyecto + warnings si no hay jobs asignados.
- Sin ZIP binario (requeriría JSZip no instalado) — preset "ZIP binario" sigue como Preview, ahora etiquetado sin ambigüedad.

### Fase 3 — Review Room pack HTML (`feat(review): export static review pack`)
- Botón "Exportar informe HTML" en ReviewRoomPanel: genera página HTML estática con tabla de entregables, estados, notas y thumbnails en base64/URL.
- Sin backend, sin login, sin cloud.

### Fase 4 — Story Bible → Director (`feat(story-bible): copy context for director`)
- Botón "Copiar contexto para Director" en StoryBiblePanel: genera texto Markdown con personajes, lugares, props, paleta, grading, estilo y referencias → copia al portapapeles.
- Botón "Copiar y abrir Director": copia + navega a `narrative_prompt`.

### Fase 5 — Director UX (`fix(director-ui): clarify ollama and llama-server modes`)
- DirectorEngineSelector: aviso amarillo contextual cuando llama-server está seleccionado pero apagado, con comando de arranque inline.
- Aviso si llama-server no está instalado, con CTA a Ollama.
- Guía avanzada solo visible cuando Ollama está activo.

### Fase 6 — Craft + Marketplace (`feat(craft): connect library assets and marketplace favorites`)
- CraftLibraryPanel: campo "Ruta en disco o trigger" para LoRAs y LUTs; botón copiar ruta.
- LoraMarketplace: botón favoritos (★) por modelo; filtro "Mis favoritos"; botón "Copiar trigger para Foto/FLUX".

### Fase 7 — Honestidad Preview (`fix(product): enforce honest preview states`)
- Queue: label "Control remoto · no disponible (sin API de cancelación)" en lugar de "próximamente".
- Export: "ZIP binario" en lugar de "ZIP selección"; descripción honesta en hero.

---

## Validación

| Check | Resultado |
|-------|-----------|
| `npm run build` | **OK** (+4 kB bundle) |
| `py_compile server/engines` | **OK** |
| `visual_qa_full_nav.mjs` | **33/33 OK** |
| Backend compile | **OK** |

---

## Commits (este bloque)

```
feat(projects): bind active project to jobs and gallery queue
feat(export): add active project zip export
feat(review): export static review pack
feat(story-bible): copy context for director
fix(director-ui): clarify ollama and llama-server modes
feat(craft): connect library assets and marketplace favorites
fix(product): enforce honest preview states
docs(closure): add product pro closure report
```

---

## Qué sigue bloqueado por falta de API

| Feature | Bloqueo |
|---------|---------|
| Cancel / retry jobs | Sin endpoint `DELETE /jobs/:id` ni `POST /jobs/:id/retry` |
| ZIP binario de assets | Sin JSZip instalado; assets en backend no accesibles como blobs directamente |
| Share cliente Review Room | Sin auth, sin tokens, sin backend |
| Auto-tag jobs a proyecto al crear | Motors no tocables (regla); tagging manual en Queue |

---

## Qué NO se tocó

- backend/server.py, engines.py, api.js
- ComfyUI, workflows
- Motores reales (Foto, FLUX, I2V, T2V, Extend, Upscale, Effects, Sculptor, Camera IA, Director)
- ARMADILLO IA / Qwen / recipes

---

## Veredicto final

| Criterio | Antes | Ahora |
|----------|-------|-------|
| Proyecto → jobs | Sin conexión | **Asignación manual + filtros** |
| Export real | Solo JSON por job | **Paquete JSON proyecto + individual** |
| Review entregable | Solo pantalla | **HTML exportable con estados** |
| Story Bible → prompts | Aislada | **Copia directa al Director** |
| Director UX | Info técnica | **Advertencia contextual clara** |
| Craft Library | Solo nombre+nota | **Ruta en disco + copiar path** |
| Marketplace | Browse + download | **Favoritos + trigger para Foto** |
| Honestidad | Algunos botones fantasma | **Labels correctos "sin API"** |

### **PRODUCTO PRO NO CERRADO** → sprint 2026-05-28 tarde

**Añadido post-revisión Claude:**
- ZIP binario real (`jszip`) — manifest + assets en `assets/`
- Gallery filtra por proyecto activo
- Story Bible por proyecto (`genesis_story_bible_<projectId>`)

Veredicto revisión: acerca **BASE PRO CERRADA** para operador local; faltan onboarding, menú reducido, share cliente.

El hilo proyecto → job → revisión → export existe y funciona. Cancel API y share cliente siguen bloqueados.

---

## Base Pro Final Pass (2026-05-28)

| Entrega | Estado |
|---------|--------|
| Onboarding 3 pasos en Home (sin proyecto activo) | OK — `HomeProjectOnboarding` |
| Home con proyecto activo + accesos rápidos | OK |
| Menú flyout: sección **Más** para hubs secundarios | OK — Books, Onírico, ref_*, Academia, stubs preview |
| Banner «Generando para: [proyecto]» en motores | OK — Foto, I2V, T2V, Extend, FLUX, Director |

**Veredicto post-pass:** **BASE PRO CERRADA** (operador local). Pendiente cloud/share/cancel API para producto multi-usuario.

---

## Capa 1 — Polish profesional local (2026-05-28)

| Entrega | Estado |
|---------|--------|
| Home cero-fricción (sin jobs o sin proyecto activo) | OK — bloque «Empieza tu primer trabajo», CTA Foto + Proyectos, foco en prompt Foto |
| Progreso I2V / T2V / Extend | OK — `GeneratorJobProgress` usa `progress`, `stage`, `message` del poll |
| Títulos Gallery editables | OK — `jobTitleStore` + fallback `Foto — fecha` |
| Progreso export ZIP | OK — callback en `downloadProjectZip` + UI Export Studio |

**Commits:** `feat(home): add zero-friction first job onboarding` · `feat(generators): show progress for long video jobs` · `feat(gallery): add editable job titles` · `feat(export): show zip generation progress` · `docs(closure): capa 1 polish local`
