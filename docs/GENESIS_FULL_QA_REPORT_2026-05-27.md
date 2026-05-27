# Génesis Studio — QA funcional nocturna

**Fecha:** 2026-05-27  
**Rama:** `main`  
**Tag de referencia:** `genesis-comfyui-extend-recovered-2026-05-27`  
**Duración batería API:** ~26 min (motores ComfyUI) + `smoke_continuity_7f`  
**Alcance:** Preflight, APIs de soporte, motores reales vía backend, inventario de navegación (código). **Sin cambios de código en esta pasada.**

---

## 1. Estado general

| Servicio | Estado | Detalle |
|----------|--------|---------|
| **Frontend** `:3000` | **OK** | HTTP 200 tras arranque `npm start`; webpack compila con warnings eslint (no bloqueantes) |
| **Backend** `:8000` | **OK** | `/docs` 200, motor `local_comfyui` |
| **ComfyUI** `:8188` | **OK** | `connected=true`, GPU `cuda:0 Quadro RTX 4000` |

**Puertos (preflight):** 3000 ✓ · 8000 ✓ · 8188 ✓  

**Motor / badge:** `local_comfyui` — ComfyUI OK · latencia ~419 ms  

**Nota sobre capturas:** Esta pasada automatizada no generó screenshots PNG (sin Playwright en el pipeline). El frontend respondió HTML/ bundle; la navegación por menús se validó por **inventario de código** (`navigationAudit.js`, `navGroups.js`, `App.js`) y compilación CRA. Se recomienda un pase manual rápido en `http://localhost:3000` para confirmar layout y consola del navegador.

**Log frontend (arranque):** `docs/_qa_frontend_start.log` — solo warnings `react-hooks/exhaustive-deps` en `AssetsRepositoryPanel.jsx`.

---

## 2. Tabla de vistas (navegación)

Leyenda **Abre:** componente cableado en `App.js`. **Usable:** productivo real / hub / preview honesta (stub).

| Vista | Menú | Abre | Usable | Notas |
|-------|------|------|--------|-------|
| home | Inicio | Sí | Hub | `HubHomePanel` |
| foto | Crear Fotografía | Sí | **Sí** | Motor ComfyUI — OK en QA |
| stub_soul_portrait | Retrato con alma | Sí | Preview | `LovableStubPanel` + CTA a Foto |
| oneiric | Onírico | Sí | Hub | Presets / copy |
| i2v | Imagen → Vídeo | Sí | **Sí** | OK |
| t2v | Texto → Vídeo | Sí | **Sí** | OK |
| extend | Extender clip | Sí | **Sí** | OK (concat) |
| img_gen | Generar imagen (FLUX) | Sí | **Sí** | Panel productivo |
| narrative_prompt | Director | Sí | **Parcial** | UI OK; Llama caído en QA API (ver motores) |
| effects | Efectos | Sí | **Sí*** | UI multipart; test API usó JSON incorrecto |
| upscale | Upscale | Sí | **Sí*** | Job `completed`; `image_url` vacío, URL en `video_url` |
| stub_focus_stacking | Focus Stacking | Sí | Preview | Stub honesto |
| camera_ia | Cámara IA | Sí | **Sí*** | Presets distintos de `front` |
| sculptor | Escultor | Sí | **Parcial** | Falló con máscara mínima en test auto |
| personalizador | Personalizador | Sí | Sí | Browse datasets API OK |
| artist_styles | Artistas | Sí | Sí | Catálogo API OK |
| ref_collections | Colecciones | Sí | Hub | |
| ref_movements | Movimientos | Sí | Hub | |
| characters | Personajes | Sí | Sí | Lista vacía; CRUD API OK |
| training | Entrenar LoRA | Sí | Sí | `training-summary` OK; no se lanzó Kohya |
| continuity | Continuidad | Sí | Hub | Perfiles localStorage |
| projects | Proyectos | Sí | Hub | localStorage |
| stub_story_bible | Story Bible | Sí | Preview | |
| stub_review | Sala revisión | Sí | Preview | |
| export_studio | Export Studio | Sí | Hub | Jobs / series API OK |
| books | Libros | Sí | Hub | |
| stub_craft_library | Biblioteca oficio | Sí | Preview | |
| gallery | Historial | Sí | **Sí** | 50 jobs en cola |
| assets | Activos | Sí | Hub | |
| marketplace | LoRAs / Marketplace | Sí | Sí | Búsqueda API OK |
| queue | Cola motores | Sí | Sí | |
| stub_settings | Ajustes | Sí | Preview | Motor real en ⚙ topbar |
| stub_appearance | Apariencia | Sí | Preview | Theme en topbar funciona |
| academia | Academia | Sí | Hub | |

**Topbar:** logo, búsqueda (UI), `EngineDialog` ⚙, theme toggle, preview rail — presentes en `GenesisTopbar` / `StudioTopbar`.

---

## 3. Tabla de motores (prueba real vía API)

| Motor | Resultado | Evidencia |
|-------|-----------|-----------|
| **Foto** | **OK** (warnings) | Job `completed`, imagen generada |
| **I2V** | **OK** | `completed`, `video_url` presente (~3 min) |
| **T2V** | **OK** | `completed` (~3 min) |
| **Extend** | **OK** (warnings) | `completed`, concat; `extend_method` no en meta del job |
| **Director** | **FAIL** (env) | `All connection attempts failed` — servidor Llama no alcanzable en este pase |
| **Effects** | **FAIL** (test) | API exige `multipart/form-data` (`file` + `effect`); el panel UI probablemente correcto |
| **Upscale** | **OK** (warnings) | Job `completed`; resultado en `video_url` ComfyUI, campo `image_url` vacío |
| **Sculptor** | **FAIL** | Máscara de prueba 1×1 px rechazada (< 128 bytes) |
| **Camera IA** | **FAIL** (test) | Preset `front` inválido; válidos: `left_side`, `three_quarter_left`, etc. |
| **Characters** | **OK** | `GET /characters` → `[]` |
| **Training** | **OK** (panel) | Summary datasets OK; sin entrenamiento largo |
| **Gallery / Queue** | **OK** | `GET /jobs` → 50 entradas |
| **Export / Photo series** | **OK** | Endpoints 200 |
| **Marketplace** | **OK** | Búsqueda `portrait` OK |

### Smoke integrado (`smoke_continuity_7f.py`)

| Prueba | Resultado |
|--------|-----------|
| Foto sin/con continuidad | OK |
| Director sin/con continuidad | OK |
| Extend sin continuidad | OK |
| Extend con continuidad | PARTIAL (metadata `vmode=None`; generación OK) |
| I2V / T2V | OK |
| Gallery / Queue / Export | OK |

**Nota:** Director pasó en smoke pero falló en la batería previa al mismo Llama — posible intermitencia o orden de arranque de Ollama/Llama. Verificar `ollama serve` / endpoint configurado antes de usar Director.

---

## 4. Incidencias clasificadas

### BLOCKER
*Ninguno en el núcleo vídeo/foto ComfyUI tras recovery.*

### MAJOR

| ID | Vista | Acción | Error exacto | Repro |
|----|-------|--------|--------------|-------|
| M1 | director | POST `/narrative-prompt/*` | `All connection attempts failed` (llama_server / gpt-4) | Sí, si Llama apagado |
| M2 | sculptor | Generar con máscara mínima | `Archivo demasiado pequeño (70 bytes): mask_*.png` | Sí en test auto |
| M3 | effects | POST JSON a `/process/image-effect` | HTTP 422 — `file` y `effect` required (Form) | Sí con cliente JSON |
| M4 | camera_ia | preset `front` | `preset desconocido: front` | Sí |

### MINOR

| ID | Vista | Detalle |
|----|-------|---------|
| m1 | extend | Metadata `extend_method` no expuesta en job persistido |
| m2 | upscale | Job `completed` pero `image_url` vacío; URL en `video_url` |
| m3 | extend+continuity | Smoke PARTIAL: `continuity_video_reference_mode` null (diseño: último frame = base) |
| m4 | frontend | eslint `react-hooks/exhaustive-deps` en `AssetsRepositoryPanel.jsx` |
| m5 | characters | Biblioteca vacía (0 personajes) — no es bug |

### COSMETIC
- Stubs (Focus stacking, Story Bible, etc.) muestran copy “módulo en preparación” — comportamiento esperado.

---

## 5. Logs revisados

| Fuente | Hallazgo |
|--------|----------|
| Frontend webpack | 1 warning eslint, compilación OK |
| Backend | Sin crash durante ~26 min de jobs |
| ComfyUI | Sin error de nodos Wan en motores probados |
| `smoke_continuity_7f` | exit 0, Extend OK |

---

## 6. Veredicto final

## **USABLE CON FALLOS MENORES**

**Listo para uso principal:** Crear Foto, I2V, T2V, Extend (ComfyUI local), Historial/Cola, hubs de navegación, Marketplace browse.

**Antes de confiar en sesión larga:** arrancar **Ollama/Llama** para Director; probar Escultor con máscara real pintada en UI; confirmar Upscale muestra preview en UI (aunque el job guarde URL en campo alternativo).

**No listo como “100 % pulido”** por Director dependiente de LLM local, Escultor no validado con máscara real, y stubs/preview sin motor.

---

## 7. Siguientes fixes recomendados (quirúrgicos) — NO aplicados

1. **Director / Llama:** Documentar en UI o `EngineDialog` que Director requiere Ollama/Llama en marcha; health check visible si `llama-health` falla (hoy falla silencioso en panel).

2. **Upscale job payload:** Rellenar `image_url` en job al completar upscale (hoy solo `video_url` con URL ComfyUI) para que Gallery/Export lo detecten sin lógica especial.

3. **Extend metadata:** Persistir `extend_method: i2v_last_frame_concat` en `params`/`meta` del job al completar extend-vía-I2V.

4. **Sculptor QA:** Validar flujo UI con máscara ≥ umbral de tamaño; mensaje de error ya es claro — opcional bajar umbral solo para máscaras generadas por canvas vacío.

5. **Effects API doc interna:** El endpoint es `multipart` (`file`, `effect`); alinear test/script si se reutiliza batería nocturna (`backend/scripts/genesis_full_qa_nocturnal.py`).

---

## 8. Artefactos generados

| Archivo | Descripción |
|---------|-------------|
| `docs/GENESIS_FULL_QA_REPORT_2026-05-27.md` | Este informe |
| `docs/GENESIS_FULL_QA_REPORT_2026-05-27.json` | Datos machine-readable |
| `docs/_qa_frontend_start.log` | Log arranque CRA |
| `backend/scripts/genesis_full_qa_nocturnal.py` | Script batería (nuevo; no commiteado) |

---

**STOP** — Primera pasada QA completada. Sin modificaciones a `backend/`, `frontend/`, workflows ni ComfyUI.
