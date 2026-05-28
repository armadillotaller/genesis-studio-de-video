# Génesis Studio — Paquete de revisión Claude (2026-05-28)

**Proyecto:** `D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video`  
**HEAD al preparar:** `a0aa101` (+ commits de cleanup de esta sesión)  
**Rama:** `main` · alineada con `origin/main` tras push  
**Alcance de esta revisión:** producto + coherencia UI. **No** reabrir motores, ComfyUI ni workflows.

---

## 1. Estado técnico (cerrado)

| Área | Estado | Evidencia |
|------|--------|-----------|
| Recheck runtime | **13/13 OK** | `python backend/scripts/recheck_runtime_post_qa.py` → `docs/GENESIS_RECHECK_RUNTIME_2026-05-28.json` |
| ComfyUI | **OK** | `:8188`, CUDA Quadro RTX 4000 |
| Director Ollama | **OK** | scene / image / video (~19–33 s) |
| Director llama-server | **OK** | mismos 3 endpoints (~100–204 s) |
| Validación dual Director | **6/6 OK** | `python backend/scripts/validate_director_both_engines.py` |
| Cierre Director+Camera+Sculptor | **9/9 OK** | `recheck_closure_director_camera_sculptor.py` (sesión previa) |
| QA visual navegación | **33/33 OK** | `node scripts/visual_qa_full_nav.mjs` → `docs/GENESIS_VISUAL_QA_FULL_2026-05-27.json` |
| Build frontend | **OK** | `npm run build` (warnings eslint no bloqueantes) |
| Backend compile | **OK** | `python -m py_compile backend/server.py backend/engines.py` |

### Motores productivos (sin tocar en Producto Pro)

Foto · FLUX (`img_gen`) · I2V · T2V · Extend · Upscale · Effects · Sculptor · Cámara IA · Director (Ollama + llama-server) · Artistas · Personajes / Training · Marketplace LoRAs · Galería.

### Servicios (último pase cleanup)

| Puerto | Servicio | Estado |
|--------|----------|--------|
| 3000 | Frontend CRA | OK |
| 8000 | Backend FastAPI | OK (`/docs` 200; raíz puede devolver 404) |
| 8188 | ComfyUI | OK |
| 11434 | Ollama | OK |
| 8080 | llama-server (Gemma GGUF) | OK |

**Arranque si falta algo (no reinstalar):**

- Frontend: `cd frontend && npm start`
- Backend: `cd backend && uvicorn server:app --host 0.0.0.0 --port 8000`
- ComfyUI: launcher habitual del portable (no modificar en revisión)
- Ollama: servicio Ollama en Windows
- llama-server: `docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md` o `Iniciar-llama-server-Gemma-HauhauCS.cmd`

---

## 2. Estado producto (Producto Pro base)

Bloque commits `d4feac1` … `a0aa101` — hubs locales (`localStorage`), CTAs honestos, badges **Preview** donde no hay export real.

| Módulo | viewId | Tipo | Qué hace |
|--------|--------|------|----------|
| **Proyectos** | `projects` | HUB ÚTIL | Crear, editar, proyecto activo, enlaces a motores |
| **Story Bible** | `story_bible` | HUB ÚTIL | Personajes, lugares, props, paleta, refs locales |
| **Sala de revisión** | `review_room` | HUB ÚTIL | Estados draft→delivered, notas, comparador A/B sobre jobs |
| **Export Studio** | `export_studio` | HUB ÚTIL | JSON/rutas reales; Lightroom/DaVinci/PSD/TIFF = Preview |
| **Cola de motores** | `queue` | HUB ÚTIL | Duración estimada, error en fallidos, enlaces Gallery/Export |
| **Biblioteca de oficio** | `craft_library` | HUB ÚTIL | Inventario por categoría (LoRA, LUT, lente, película…) |
| **Ajustes** | `settings_hub` | HUB ÚTIL | Estado ComfyUI + selector Director Ollama/llama-server |
| **Apariencia** | `appearance_hub` | HUB ÚTIL | Tema claro/oscuro |
| **Academia** | `academia` | HUB ÚTIL | Casos workflow paso a paso con botones a motores |
| **Marketplace LoRAs** | `marketplace` | REAL + UX | Chips explorar categorías |

**Inventario navegación:** `frontend/src/lib/navigationAudit.js`  
**Menú rail:** `frontend/src/components/shell/navGroups.js`

---

## 3. Stubs restantes (honestos)

| Menú | viewId | Panel | Notas |
|------|--------|-------|-------|
| Retrato con alma | `stub_soul_portrait` | `LovableStubPanel` | Preview; CTA a Foto |
| Focus Stacking | `stub_focus_stacking` | `LovableStubPanel` | Preview; sin pipeline |

Registry legacy `stub_*` en `lovableStubRegistry.js` y aliases en `navigation.js` — solo para redirects antiguos; nav principal usa los hubs nuevos.

---

## 4. Lo que NO está hecho (explícito)

- Sync cloud / equipos en Projects
- Export ZIP / Lightroom / PSD reales (solo JSON + rutas + presets Preview)
- Cola: cancel / retry vía API real
- Review Room: share cliente / enlace externo
- Focus Stacking: pipeline real
- Marketplace: compra/venta real
- Retrato con alma: motor dedicado

**Regla para Cursor después de Claude:** no inventar integraciones “reales” falsas; marcar Preview o dejar stub honesto.

---

## 5. Preguntas exactas para Claude

1. **¿Esto parece producto profesional o demo avanzada?** — Valorar hubs Pro vs motores reales vs stubs.
2. **¿Qué módulos son relleno?** — Clasificar REAL / HUB ÚTIL / STUB / ROTO usando `navigationAudit.js`.
3. **¿Qué 5 cosas habría que cerrar primero?** — Priorizar impacto usuario vs esfuerzo (sin tocar ComfyUI).
4. **¿Qué NO tocar?** — Motores cerrados, workflows, `api.js`, portable ComfyUI, ARMADILLO IA/recipes/Qwen.
5. **¿Qué debe ejecutar Cursor después?** — Lista concreta de tareas pequeñas post-revisión (commits quirúrgicos).

---

## 6. Rutas de documentos de referencia

| Documento | Contenido |
|-----------|-----------|
| [GENESIS_FULL_QA_REPORT_2026-05-27.md](./GENESIS_FULL_QA_REPORT_2026-05-27.md) | QA nocturna total, inventario 33 vistas, motores core |
| [GENESIS_PRODUCT_PRO_AUDIT_2026-05-28.md](./GENESIS_PRODUCT_PRO_AUDIT_2026-05-28.md) | Auditoría menú antes/después Producto Pro |
| [GENESIS_PRODUCT_PRO_WORK_2026-05-28.md](./GENESIS_PRODUCT_PRO_WORK_2026-05-28.md) | Commits del bloque, menús mejorados |
| [GENESIS_RECHECK_RUNTIME_2026-05-28.json](./GENESIS_RECHECK_RUNTIME_2026-05-28.json) | Recheck 13 checks con detalle |
| [GENESIS_DIRECTOR_LLAMA_LAUNCH.md](./GENESIS_DIRECTOR_LLAMA_LAUNCH.md) | Arranque llama-server, selector, API |
| [GENESIS_CIERRE_DIRECTOR_2026-05-28.md](./GENESIS_CIERRE_DIRECTOR_2026-05-28.md) | Cierre estricto Director |
| [GENESIS_VISUAL_QA_FULL_2026-05-27.json](./GENESIS_VISUAL_QA_FULL_2026-05-27.json) | Playwright 33/33 (actualizado 2026-05-28) |

---

## 7. Cleanup de esta sesión (auto)

| Cambio | Motivo |
|--------|--------|
| Topbar «Apariencia» → `appearance_hub` | Evitaba `stub_appearance` roto |
| `navigationAudit` craft_library | Alineado con `CraftLibraryPanel` real |

**No commiteado a propósito:** `.cursor/`, `docs/_qa_*.log`, `docs/qa_visual_screenshots/` (artefactos locales).

---

## 8. Veredicto preparación

| Criterio | Resultado |
|----------|-----------|
| Validaciones Fase 0–1 | PASS |
| Build + py_compile Fase 4 | PASS |
| Repo sin basura en staging | PASS (solo código + docs QA) |
| Paquete Claude | Este archivo |

### **LISTO PARA CLAUDE**

Núcleo técnico y Producto Pro base documentados. Claude puede auditar producto/UX mañana sin re-ejecutar motores salvo duda puntual.
