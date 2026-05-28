# Génesis Studio — Auditoría Producto Pro (2026-05-28)

**HEAD:** post `6d1a025` + bloque Producto Pro  
**Alcance:** Menús / módulos frontend (sin motores backend ni ComfyUI)

## Leyenda

| Clasificación | Significado |
|---------------|-------------|
| **REAL FUNCIONAL** | Motor o API productivo |
| **HUB ÚTIL** | Pantalla útil con persistencia local y CTAs a motores |
| **STUB HONESTO** | Preview con badge y redirect claro |
| **STUB POBRE** | Solo placeholder sin valor |
| **ROTO** | Error o enlace muerto |
| **FALTA CONEXIÓN** | UI sin wiring |

## Tabla por menú

| Menú | viewId | Antes | Después (2026-05-28) |
|------|--------|-------|----------------------|
| Inicio | home | HUB ÚTIL | HUB ÚTIL |
| Crear Fotografía | foto | REAL FUNCIONAL | REAL FUNCIONAL (sin tocar) |
| Retrato con alma | stub_soul_portrait | STUB HONESTO | STUB HONESTO |
| Onírico | oneiric | HUB ÚTIL | HUB ÚTIL |
| I2V / T2V / Extend | i2v,t2v,extend | REAL FUNCIONAL | REAL FUNCIONAL |
| FLUX / Effects / Upscale | img_gen,effects,upscale | REAL FUNCIONAL | REAL FUNCIONAL |
| Director | narrative_prompt | REAL FUNCIONAL | REAL FUNCIONAL + selector Ollama/llama |
| Cámara IA / Escultor / Personalizador | … | REAL FUNCIONAL | REAL FUNCIONAL |
| Artistas | artist_styles | REAL FUNCIONAL | REAL FUNCIONAL |
| Colecciones / Movimientos | ref_* | HUB ÚTIL | HUB ÚTIL |
| Personajes / Training | characters,training | REAL FUNCIONAL | REAL FUNCIONAL |
| Continuidad | continuity | HUB ÚTIL | HUB ÚTIL |
| **Proyectos** | projects | HUB (solo crear) | **HUB ÚTIL** — editar, activo, enlaces |
| **Story Bible** | stub_story_bible | STUB POBRE | **HUB ÚTIL** — localStorage |
| **Sala revisión** | stub_review | STUB POBRE | **HUB ÚTIL** — estados + A/B |
| Export Studio | export_studio | HUB ÚTIL | **HUB ÚTIL** — presets Preview etiquetados |
| Libros | books | HUB ÚTIL | HUB ÚTIL |
| **Biblioteca oficio** | stub_craft_library | STUB POBRE | **HUB ÚTIL** — inventario local |
| Historial | gallery | REAL FUNCIONAL | REAL FUNCIONAL |
| Activos | assets | HUB ÚTIL | HUB ÚTIL |
| Marketplace LoRAs | marketplace | REAL FUNCIONAL | REAL + hints categoría |
| Cola | queue | HUB ÚTIL | **HUB ÚTIL** — duración + error |
| **Ajustes** | stub_settings | STUB POBRE | **HUB ÚTIL** — motor + Director |
| **Apariencia** | stub_appearance | STUB POBRE | **HUB ÚTIL** — tema real |
| Academia | academia | HUB ÚTIL | **HUB ÚTIL** — casos paso a paso |
| Focus Stacking | stub_focus_stacking | STUB HONESTO | STUB HONESTO |

## Stubs que permanecen (honestos)

- Retrato con alma, Focus Stacking — sin motor dedicado
- Vistas `stub_*` legacy en registry (redirect posible vía nav antigua)

## No tocado (motores cerrados)

- backend/server.py, engines.py, workflows ComfyUI
- api.js
- Motores: Foto, FLUX, I2V, T2V, Extend, Upscale, Effects, Sculptor, Camera IA, Director runtime
