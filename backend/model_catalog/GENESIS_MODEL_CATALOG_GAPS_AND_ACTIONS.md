# Gaps y acciones futuras — Catálogo modelos

## Alta prioridad

1. **Crear `flux_image_sd15.json`** — desbloquea 180 entradas SD1.5 (checkpoints + LoRAs).
2. **Crear `flux_image_anime.json`** — desbloquea perfil Anime con animagineXLV31 SDXL.
3. **Validar subcarpetas ComfyUI** — probar si `checkpoints/SDXL/` es visible antes de migrar archivos.
4. **Completar descargas Wan I2V** — `wan2.2_i2v_*_fp16.safetensors.crdownload` (2 archivos parciales).
5. **Reubicar IP-Adapters de library** — `Artista_ip-adapter-faceid-plusv2.safetensors` → `ipadapter/`.

## Media prioridad

6. **Migrar checkpoints >3GB de library/** a `checkpoints/{familia}/` (~1 archivos).
7. **Clasificar `_POR_CLASIFICAR/`** — archivos `no_civitai_*` pendientes (32 en catálogo).
8. **Workflow Pony dedicado** — 33 entradas Pony sin pipeline.
9. **Integrar builder.py con library/** — escanear genesis_library en catálogo canónico automático.
10. **Descargar FLUX nativo** — flux1-dev/schnell para pipeline FLUX real (13 LoRAs FLUX esperando base).

## Baja prioridad

11. Reorganizar `Explicito_*` (185) en `loras/adult_local/` en migración.
12. Eliminar duplicados por nombre si se confirman paths distintos.
13. Añadir ControlNet SDXL cuando se descarguen modelos.
14. Documentar triggers LoRA personaje (Reika, Riley, isa_identity).
15. Automatizar refresh de catálogo en arranque Génesis (sin tocar generación).

## No hacer hasta validación

- NO mover archivos físicos sin prueba ComfyUI
- NO mezclar perfiles en visual_profile hasta cerrar este catálogo ✓
- NO enviar adulto_local a cloud bajo ningún concepto
