# Génesis Studio — Producto Pro (2026-05-28)

## Resumen ejecutivo

Bloque autónomo para pasar de «motores cerrados» a **producto más profesional**: cinco stubs de proyecto/sistema sustituidos por **hubs útiles** con localStorage, CTAs honestos a motores reales y badges **Preview** donde no hay export real.

**Veredicto:** **PRODUCTO PRO** · motores **sin tocar** · build **OK**

## Commits (bloques)

- `d4feac1` — feat(projects): active project, edit and tool links
- `4c15a7a` — feat(story-bible): local story bible and review room workspaces
- `75e1e53` — feat(settings): craft library, settings and appearance hubs
- `ecf47b2` — feat(export): improve export presets, queue, academia and marketplace UX
- `773ac65` — feat(nav): wire product pro hubs in app shell and nav
- `6171c7f` — docs(product): add Genesis product pro audit and work report

## Menús mejorados

| Módulo | Qué hace ahora |
|--------|----------------|
| Projects | Crear, editar, proyecto activo, enlaces Foto/I2V/Director/Gallery/Export |
| Story Bible | Personajes, lugares, props, paleta/LUT/estilo, refs locales |
| Review Room | Estados draft→delivered, notas, comparador A/B sobre jobs |
| Export Studio | JSON/rutas reales; Lightroom/DaVinci/etc. marcados Preview |
| Queue | Duración estimada, error en fallidos, Gallery/Export |
| Craft Library | Inventario por categoría (LoRA, LUT, lente, película…) |
| Settings | Estado ComfyUI + selector Director Ollama/llama-server |
| Appearance | Tema claro/oscuro funcional |
| Academia | Casos resueltos con pasos y botones a motores |
| Marketplace | Chips explorar LoRA/LUT/estilo/personaje |

## Stubs restantes

- Retrato con alma (`stub_soul_portrait`)
- Focus Stacking (`stub_focus_stacking`)

## Validación

- `npm run build` — OK (+6 kB bundle por nuevos hubs)
- `python -m py_compile backend/server.py backend/engines.py` — OK
- `visual_qa_full_nav.mjs` — **33/33 OK** (2026-05-28)
- `recheck_runtime_post_qa.py` — **13/13 OK** (2026-05-28)
- `validate_director_both_engines.py` — **6/6 OK** (2026-05-28)
- Paquete Claude: `docs/GENESIS_CLAUDE_REVIEW_PACKAGE_2026-05-28.md`

## Para Claude mañana

- Sync cloud / equipos en Projects
- Exportadores reales (ZIP, PSD, LUT pack)
- API cola: cancel/retry
- Review Room: share cliente
- Focus stacking pipeline
