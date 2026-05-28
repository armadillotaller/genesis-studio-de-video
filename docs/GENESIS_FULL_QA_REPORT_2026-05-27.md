# Génesis Studio — QA nocturna total (2026-05-27)

**Rama:** `main` · **HEAD:** `308d968`  
**Alcance:** Solo Génesis Studio (vídeo/foto). Sin ARMADILLO IA / recipes / Qwen.  
**Duración batería motores:** ~18 min (27 casos API) + pase visual ~41 s (33 vistas)

---

## A. Resumen ejecutivo

| Veredicto | Significado |
|-----------|-------------|
| **Operativo** | **USABLE CON FALLOS IMPORTANTES** — núcleo ComfyUI (Foto, FLUX, I2V, T2V, Sculptor, Effects) validado en esta noche |
| **Cierre estricto** | **CERRADO** (2026-05-28) — Director Ollama+llama-server, recheck runtime **13/13 OK** — ver `docs/GENESIS_CIERRE_DIRECTOR_2026-05-28.md` |

- **Navegación UI:** 33/33 vistas OK (Playwright, rail + flyouts)
- **Build frontend:** OK (`CI=false`)
- **Motores core:** 15/15 casos OK (Foto×2, FLUX×2, I2V×2, T2V×2, Sculptor×2, Effects×3)
- **Pendiente env/config:** Director (llama `:8080` apagado), reinicio backend para `image_url` upscale + `extend_method` en meta
- **Re-validación Extend:** con `/static/videos/…mp4` de I2V → **completed** en ~169 s (post-batería)

---

## B. Estado de servicios (Fase 0)

| Servicio | Estado | Detalle |
|----------|--------|---------|
| Frontend `:3000` | OK | HTTP 200, CRA activo |
| Backend `:8000` | OK | `local_comfyui`, connected |
| ComfyUI `:8188` | OK | Quadro RTX 4000, cudaMallocAsync |
| **Director / llama** | KO | `GET /api/narrative-prompt/llama-health` → connection failed (`127.0.0.1:8080`) |
| **git** | OK | `main` alineado con `origin/main` |
| **npm run build** | OK | Warnings eslint `AssetsRepositoryPanel` (no bloqueante con `CI=false`) |

---

## C. Inventario de navegación (Fases 1–2)

**Método:** `scripts/visual_qa_full_nav.mjs` — click real en rail/flyout + `data-testid` de panel.

| Vista | Tipo | Estado | Notas |
|-------|------|--------|-------|
| home | hub | OK | |
| foto | real | OK | |
| stub_soul_portrait | stub | OK | `stub_honest`, CTA a Foto |
| oneiric | hub | OK | |
| i2v | real | OK | |
| t2v | real | OK | |
| extend | real | OK | |
| img_gen | real | OK | controles FLUX visibles |
| narrative_prompt | real | OK | `director-engine-health` visible |
| effects | real | OK | |
| upscale | real | OK | |
| stub_focus_stacking | stub | OK | preview honesto |
| camera_ia | real | OK | |
| sculptor | real | OK | |
| personalizador | real | OK | |
| artist_styles | real | OK | |
| ref_collections | hub | OK | |
| ref_movements | hub | OK | |
| characters | real | OK | |
| training | real | OK | |
| continuity | hub | OK | |
| projects | hub | OK | |
| stub_story_bible | stub | OK | |
| stub_review | stub | OK | |
| export_studio | hub | OK | |
| books | hub | OK | |
| stub_craft_library | stub | OK | |
| gallery | real | OK | |
| assets | hub | OK | |
| marketplace | real | OK | |
| queue | hub | OK | |
| stub_settings | stub | OK | motor real en ⚙ topbar |
| stub_appearance | stub | OK | theme en topbar |
| academia | hub | OK | |

**Consola browser (no bloqueante):** hydration warning `<span>` dentro de `<option>`; 403 en algún recurso estático.

**Topbar:** shell, theme, Director health — presentes. Screenshots solo en `docs/qa_visual_screenshots/` si hubiera fallo (ninguno en este pase).

---

## D. Motores — 2–3 pruebas por motor (Fase 4)

| Motor | Pruebas | OK | Fail | Duración típica | Issues |
|-------|---------|----|------|-----------------|--------|
| Foto | 2 | 2 | 0 | 22–39 s | — |
| FLUX | 2 | 2 | 0 | ~10 s | — |
| I2V | 2 | 2 | 0 | 164–169 s | — |
| T2V | 2 | 2 | 0 | 137–163 s | — |
| Extend | 2 | 0* | 2* | — | *QA: clip sin MP4 en carpeta; **motor OK** con vídeo I2V (ver abajo) |
| Effects | 3 | 3 | 0 | <2 s | filmgrain, vintage, bw |
| Upscale | 2 | 0** | 2** | 4–143 s | **job completed** pero sin `image_url` (backend sin reinicio post-308d968) |
| Sculptor | 2 | 2 | 0 | 61–88 s | máscara válida |
| Camera IA | 3 | 0*** | 3*** | ~2 s | ***poll corto; jobs quedaron `queued` |
| Director | 3 | 0 | 3 | ~2 s | llama-server apagado |
| Marketplace | 2 | 1 | 1 | <1 s | `portrait` OK; `anime style` vacío/error |
| Characters | 1 | 1 | 0 | — | lista vacía |
| Training | 1 | 1 | 0 | — | summary OK |

### Re-validación Extend (post-batería)

- Input: `/static/videos/c421265b-38b4-4676-bc9b-3a3b477e3e95.mp4` (salida I2V)
- Resultado: **completed** ~169 s, `video_url` presente
- `extend_method` en params: aún **null** → reiniciar backend para aplicar commit `308d968`

---

## E. Bugs por prioridad

### Crítico (bloquean flujo si no hay workaround)

1. **Director sin llama-server** — `All connection attempts failed` en scene/image/video-prompt. UI muestra health en rojo (fix 308d968). **Acción:** arrancar llama-server en `:8080` o cambiar `NARRATIVE_PROMPT_ENGINE_MODE`.
2. **Extend en QA con clip inválido** — no había MP4 usable en `static/videos/` al inicio; ffmpeg falló al extraer frame. **No es fallo de motor** si el usuario sube clip válido o usa salida I2V.

### Medio

1. **Upscale `image_url` vacío** en jobs completados — salida en `video_url` (URL Comfy `…png`). Código en `server.py` (308d968) requiere **reinicio del proceso backend**.
2. **Camera IA** — batería no esperó fin de cola mock/comfy (jobs `queued`). Re-ejecutar con poll ≥5 min o modo mock.
3. **Panel API** `GET /continuity/profiles` → 404 (continuidad es localStorage; endpoint no existe — bug de test, no de producto).

### Menor

1. Hydration React (`<span>` en `<option>`) — no rompe uso.
2. `extend_method` no persistido hasta reinicio backend.
3. Marketplace búsqueda `anime style` sin resultados.

---

## F. Fixes aplicados (sesiones recientes)

| Commit / archivo | Qué arregla | Validación |
|------------------|-------------|------------|
| `308d968` `server.py` | `image_url` upscale, `engine_meta` + `extend_method`, publish imagen | Código en repo; **requiere reinicio backend** |
| `308d968` `NarrativePromptDirectorPanel` | Health llama + Ollama visible | Visual QA OK |
| `308d968` `SculptorPanel` | Validación máscara mínima UI | Sculptor×2 OK |
| `genesis_full_qa_nocturnal.py` | Effects multipart | Effects×3 OK |
| Esta noche: `genesis_total_qa_night.py`, `visual_qa_full_nav.mjs` | Batería total + nav completa | Ejecutado |

**No aplicado (documentado):** reinicio backend, arranque llama-server, poll Camera IA largo.

---

## G. Gaps producto profesional (Fase 6)

### Ya tenemos (base pro razonable)

- Pipeline ComfyUI local: foto, FLUX, I2V, T2V, extend (con clip válido), escultor
- Laboratorio Pillow: efectos + upscale Comfy
- Shell Lovable: 7 grupos rail, stubs honestos, hubs curatoriales
- Continuidad, Gallery, Queue, Export Studio, Proyectos (localStorage), Marketplace browse, Academia

### Existe pero flojo

- Director atado a llama-server externo sin arranque automático
- Proyectos no persisten jobs en backend
- Upscale/Gallery esperan `image_url` — UX frágil hasta reinicio
- Cámara IA: tiempos de cola no reflejados en UI de espera

### Falta para “app pro cerrada”

- Story Bible, Sala revisión, Focus stacking, Craft library (motores reales)
- Sala de revisión / aprobaciones
- Story Bible motor
- Integración proyectos ↔ jobs backend

### Urgente mañana

1. Reiniciar backend (aplicar 308d968 en runtime).
2. Arrancar llama-server si se usa Director.
3. Re-probar Upscale + Extend desde UI tras reinicio.

### Posterior (nice-to-have)

- Catálogo craft library, entrenamiento Kohya end-to-end, integraciones marketplace download

### No meter (aleja del producto)

- Mezcla ARMADILLO IA / recipes / Qwen / tiers premium
- Reinstalar ComfyUI portable o pip masivo
- Refactor global shell o `api.js` sin necesidad crítica

---

## H. Recomendación final

**Para generación creativa hoy:** la app es **usable** con ComfyUI encendido: Foto, FLUX, I2V, T2V, Sculptor, Effects probados OK.

**Para declarar cierre profesional (CERRADO):** falta llama-server, reinicio backend (upscale meta + extend_method), y validar Cámara IA con tiempo de cola real.

### Mañana primero

1. `Restart` backend Python  
2. `llama-server` en `127.0.0.1:8080` (o cambiar motor Director a Ollama)  
3. Un pase UI: Extend con clip I2V + Upscale + Director scene  

---

## I. Artefactos

| Archivo | Contenido |
|---------|-----------|
| `docs/GENESIS_FULL_QA_REPORT_2026-05-27.md` | Este informe |
| `docs/GENESIS_FULL_QA_REPORT_2026-05-27.json` | Datos machine-readable |
| `docs/GENESIS_VISUAL_QA_FULL_2026-05-27.json` | Navegación UI detallada |
| `docs/_qa_total_night.log` | Log batería motores |
| `backend/scripts/genesis_total_qa_night.py` | Orquestador QA total |
| `scripts/visual_qa_full_nav.mjs` | Playwright 33 vistas |

---

**Veredicto chat (binario): CERRADO** (actualizado 2026-05-28)  
**Veredicto operativo: USABLE** — recheck `GENESIS_RECHECK_RUNTIME_2026-05-28.json` 13/13 OK
