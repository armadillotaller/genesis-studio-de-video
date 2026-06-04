# HANDOFF · Génesis/Halia → Cursor

Documento maestro de traspaso. La capa UI está cerrada en Lovable. Cursor enchufa motores, persistencia y voz real, sin tocar UI ni canon visual.

---

## 1. Estado actual

- **UI**: cerrada y validada en Lovable.
- **Motores**: pendientes. Todo lo que renderiza la app son mocks o stubs marcados `Mock visual · motor pendiente`.
- **Backend**: no conectado. No hay Supabase, Stripe ni endpoints reales.
- **Asistente IA**: integrado como capa visual global con contrato mock (`assistantBridge.ts`). Cursor sustituye `createMockEngine` por el motor real.

## 2. Stack

- Vite + React 18 + TypeScript 5
- Tailwind CSS v3 con tokens semánticos (`src/styles/tokens.css`)
- React Router
- Sin framework backend en el repo Lovable

## 3. Canon visual (no negociable)

- Tema oscuro + acento cobre/sepia
- Tipografías: `h-display`, `font-mono` para metadatos, `eyebrow` para etiquetas
- Componentes canon: `page`, `CanonHero`, `paper-panel`, `surface`, `card card-hover`, `chip`, `btn-primary`
- Nada de fondos claros genéricos, ni UI infantil, ni gradientes morados

## 4. Piezas cerradas en Lovable

- Navegación de 7 bloques (`src/app/nav.tsx`, `Sidebar.tsx`)
- Asistente IA canónico (botón triple flotante global)
- Pantallas stub: Continuity, StoryBible, ReviewRoom, ExportStudio, CraftLibrary, Marketplace
- Queue con chips de motor (FLUX · WAN · Veo · Kling · Topaz)
- Curaduría de Referentes/Artistas (Fotógrafos, Pintores, Diseñadores, Cine)
- Tokens, theme provider, layout (Shell, Topbar, PreviewRail)

## 5. Piezas pendientes para Cursor

1. Motor real del Asistente IA (sustituir `createMockEngine`)
2. Integración de `02_VOICE_ENGINE` (Whisper / ElevenLabs u otro)
3. Backend de persistencia (proyectos, jobs, assets, story bible, reviews)
4. Conexión a motores: FLUX, WAN, Veo, Kling, Topaz
5. Pagos para Marketplace (Stripe)
6. Export real (PSD, TIFF, LUT, ICC, Frame.io)
7. Continuity engine (character/seed/reference/style lock)

## 6. Mapa archivo Lovable → responsabilidad Cursor

| Archivo Lovable                          | Responsabilidad Cursor                                  |
|------------------------------------------|---------------------------------------------------------|
| `src/assistant/assistantBridge.ts`       | Reemplazar `createMockEngine` por motor real            |
| `src/assistant/AssistantTripleMenu.tsx`  | **No tocar**. Solo lee del bridge                       |
| `src/screens/Queue.tsx`                  | Conectar a jobs reales de motores                       |
| `src/screens/ExportStudio.tsx`           | Implementar export real (PSD/TIFF/LUT/ICC)              |
| `src/screens/Marketplace.tsx`            | Pagos + publicación de LoRAs                            |
| `src/screens/Continuity.tsx`             | Engine de locks                                         |
| `src/screens/StoryBible.tsx`             | Persistencia + timeline editable                        |
| `src/screens/ReviewRoom.tsx`             | Comparador A/B/C + anotaciones + share link             |
| `src/screens/CraftLibrary.tsx`           | Índice real de LoRAs/LUTs/recetas                       |
| `src/mocks/data.ts`                      | Migrar a BD manteniendo contrato de tipos               |
| `src/app/Shell.tsx`, `Sidebar.tsx`, etc. | **No tocar** (layout y navegación cerrados)             |

## 7. Índice (10 entradas activas · slot 07 reservado)

- [01 · Assistant Bridge](docs/handoff/01_assistant_bridge.md)
- [02 · Voice Engine](docs/handoff/02_voice_engine.md)
- [03 · Pantallas pendientes](docs/handoff/03_screens_pending.md)
- [04 · Contrato de motores](docs/handoff/04_engines_contract.md)
- [05 · Modelo de datos](docs/handoff/05_data_model.md)
- [06 · No tocar](docs/handoff/06_no_touch.md)
- 07 · *(vacante — reservado)*
- [08 · Director Visual IA](docs/handoff/08_director_visual_ia.md)
- [09 · Character Consistency · Reference Mode](docs/handoff/09_character_consistency_reference_mode.md)
- [09b · Character Consistency · Manual de implementación](docs/handoff/09b_character_consistency_implementation.md)
- [10 · Benchmark motores imagen/3D](docs/handoff/10_engines_image_3d_benchmark.md)

## 8. Reglas de oro

1. No duplicar el Asistente IA. Hay **uno solo**: `AssistantTripleMenu`.
2. No tocar canon visual ni tokens.
3. No tocar `Shell`, `Sidebar`, `Topbar`, `PreviewRail`, `nav.tsx`, `icons.tsx`.
4. No tocar pantallas cerradas salvo para enchufar su motor pendiente.
5. Toda integración de motor pasa por contratos tipados ya definidos.
6. Si algo requiere cambio de UI, se devuelve a Lovable.
7. **NO Lovable Gateway. NO `LOVABLE_API_KEY`** en ningún sitio (frontend, backend, edge functions, `.env`).
8. **NO Stability. NO Replicate.** Descartados.
9. **Armadillo Image Gateway propio permitido en estado PLANNED** (fase G-IMG-5). Proveedores: OpenAI + Gemini. Claves `OPENAI_API_KEY` / `GOOGLE_API_KEY` **solo en backend propio**. Cero claves en frontend. Sin activar sin GO explícito. Sin gasto sin permiso.

---

## 9. Roadmap imagen · G-IMG-0 … G-IMG-5

| Fase | Responsable | Contenido | Estado |
|---|---|---|---|
| G-IMG-0 | Cursor backend | Router aislado (`genesis_ai_router.py`) | base existente |
| G-IMG-1 | Cursor backend | Extender catálogo con `usageContext` + `consumerProduct` | TODO |
| G-IMG-2 | Cursor backend | Ejecutores actuales intactos (`flux_image_service.py`, `engines.py`) | intacto |
| G-IMG-3 | Cursor backend | `routing_decision` en metadata del job | TODO |
| G-IMG-4 | Lovable frontend | Chip de policy Auto/Taller/Cloud en `Foto.tsx` y Queue (sin conectar) | TODO |
| G-IMG-5 | Cursor backend | **Armadillo Image Gateway / Proxy OpenAI-Gemini** · Proxy backend propio. `OPENAI_API_KEY` + `GOOGLE_API_KEY` solo server. **NO Lovable Gateway. NO Stability. NO Replicate.** Requiere GO. Sin gasto sin permiso. | **PLANNED** |

---

## 10. Arquitectura motores imagen — resumen

| Capa | Motores | Estado |
|---|---|---|
| LOCAL / TALLER | ComfyUI · Ollama · LoRA | doc 09b (backend Cursor) |
| CLOUD ACTUAL | HF FLUX (`flux_image_service.py`) · HF Space vídeo (`engines.py`) | activo |
| CLOUD FUTURO | Armadillo Image Gateway propio · OpenAI `gpt-image-2` + Gemini `nano-banana-2` vía proxy backend | **PLANNED · G-IMG-5 · GO requerido** |

Ver detalle en [10 · Benchmark motores imagen/3D](docs/handoff/10_engines_image_3d_benchmark.md).

