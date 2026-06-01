# HANDOFF · Génesis Studio de Video → Cursor

Documento maestro de traspaso. La UI canónica está en el repo React (`frontend/`). Cursor enchufa motores, persistencia y asistente real sin rediseñar Shell/Sidebar/Topbar.

---

## 1. Estado actual (2026-06)

- **UI**: navegación y pantallas principales operativas.
- **Crear Fotografía**: modos Desde texto / Desde referencias / Con personaje (Fase 1).
- **Mejora IA**: motor Pillow + pestaña en Efectos (Foto-IA-1/2).
- **Asistente IA**: `AssistantTripleMenu` + `POST /api/assistant/chat` (ASISTENTE-IA-1/2).
- **Personajes / LoRA**: pipeline local, Kohya, generation-profile.
- **Dataset / entrenamiento**: scripts locales; no mezclar en commits de UI.

## 2. Reglas de oro

1. Un solo Asistente: `frontend/src/components/assistant/AssistantTripleMenu.jsx`.
2. No tocar `Shell`, `Sidebar`, `Topbar`, `PreviewRail`, `nav`, `icons`.
3. No rediseño global ni estética nueva.
4. Commits quirúrgicos por bloque (foto, assistant, etc.).
5. Documentación 09b: solo Markdown hasta orden de implementación.

## 3. Índice handoff

| # | Documento | Contenido |
|---|-----------|-----------|
| 01 | [Assistant Bridge](_lovable_ref/docs/handoff/01_assistant_bridge.md) | Contrato bridge (referencia Lovable) |
| 02 | [Voice Engine](_lovable_ref/docs/handoff/02_voice_engine.md) | Voz / dictado (pendiente) |
| 03 | [Pantallas pendientes](_lovable_ref/docs/handoff/03_screens_pending.md) | Stubs y motores |
| 04 | [Contrato motores](_lovable_ref/docs/handoff/04_engines_contract.md) | FLUX, ComfyUI, colas |
| 05 | [Modelo de datos](_lovable_ref/docs/handoff/05_data_model.md) | Entidades |
| 06 | [No tocar](_lovable_ref/docs/handoff/06_no_touch.md) | Layout cerrado |
| **07** | *(reservado / vacante)* | — |
| **08** | Director Visual IA | Narrative / `narrative_prompt_engine` — ver `docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md` |
| **09** | Character Consistency Reference Mode | Especificación de producto *(pendiente doc 09 dedicado)* |
| **09b** | [Character Consistency Implementation Manual](docs/handoff/09b_character_consistency_implementation.md) | Manual ejecutable para Cursor — **sin implementar aún** |

## 4. Bloques cerrados recientes (git)

- `feat(photo): add character mode to photo generation`
- `feat(photo): add basic image edit engine` / UI
- `feat(assistant): connect canonical assistant to local chat engine`
- ASISTENTE-IA-2: contexto por pantalla *(pendiente commit hasta aprobación)*

## 5. Próximos bloques sugeridos (orden)

1. ASISTENTE-IA-2 commit (contexto foto / effects / characters / gallery).
2. Character Consistency Fase A–B (API) según [09b](docs/handoff/09b_character_consistency_implementation.md).
3. Isa LoRA v2 (dataset cara limpio) — bloque entrenamiento aparte.
4. FASE 7C seed/refs en ComfyUI.

---

*Actualizado: 2026-06-01*
