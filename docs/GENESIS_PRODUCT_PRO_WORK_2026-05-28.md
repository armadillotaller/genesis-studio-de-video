# Génesis Studio — Producto Pro (2026-05-28)

## Resumen ejecutivo

Bloque autónomo para pasar de «motores cerrados» a **producto más profesional**: cinco stubs de proyecto/sistema sustituidos por **hubs útiles** con localStorage, CTAs honestos a motores reales y badges **Preview** donde no hay export real.

**Veredicto:** **PRODUCTO PRO** · motores **sin tocar** · build **OK**

## Commits (bloques)

Ver `git log` tras push — mensajes previstos:

- `feat(projects): active project, edit and tool links`
- `feat(story-bible): local story bible workspace`
- `feat(review): basic review room with A/B compare`
- `feat(settings): settings and appearance hubs with director selector`
- `feat(craft): craft library local inventory`
- `feat(export): label pro export presets as preview`
- `feat(queue): show job duration and errors in queue`
- `feat(academia): add workflow case studies`
- `feat(marketplace): category browse hints on page mode`
- `docs(product): Genesis product pro audit and work report`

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

- `npm run build` — OK
- `python -m py_compile backend/server.py backend/engines.py` — OK
- Motores recheck 13/13 — no re-ejecutado en este bloque (sin cambios backend)

## Para Claude mañana

- Sync cloud / equipos en Projects
- Exportadores reales (ZIP, PSD, LUT pack)
- API cola: cancel/retry
- Review Room: share cliente
- Focus stacking pipeline
