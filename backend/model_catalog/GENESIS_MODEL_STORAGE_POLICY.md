# Política de almacenamiento de modelos — Génesis (FINAL)

**Estado:** CERRADA como referencia. **NO mover archivos** hasta migración planificada y validada.

## Principio rector

Cada asset va con lo suyo. Sin mezclar SDXL/SD1.5/Pony/Wan/FLUX. Sin cloud para adulto local.

## Estructura ACTUAL (real en disco)

```
D:/ComfyUI_Portable/ComfyUI/models/
  checkpoints/     ← SDXL + SD1.5 mezclados (plano)
  loras/           ← LoRAs + characters/
  ipadapter/       ← 4 IP-Adapters SDXL
  controlnet/      ← vacío
  vae/             ← wan_2.1_vae, wan2.2_vae
  diffusion_models/← Wan 2.2, SVD, Hunyuan
  clip_vision/     ← CLIP ViT-H

backend/data/loras/library/  ← 300 assets Génesis (convención por prefijo)
  Explicito_*      ← adulto local
  Estilo_Foto_*    ← estilos (mix LoRA + checkpoints 6GB)
  Estilo_Arte_*    ← arte
  no_civitai_*     ← Wan LoRAs + encoders TAE
  _POR_CLASIFICAR/ ← pendiente revisión manual
```

## Estructura OBJETIVO (nuevas descargas / migración futura)

| Asset | Carpeta objetivo |
|-------|------------------|
| Checkpoint SDXL | `checkpoints/SDXL/` |
| Checkpoint SD1.5 | `checkpoints/SD15/` |
| Checkpoint Pony | `checkpoints/Pony/` |
| Checkpoint FLUX | `checkpoints/FLUX/` |
| LoRA SDXL (<3GB) | `loras/SDXL/` |
| LoRA SD1.5 | `loras/SD15/` |
| LoRA Pony | `loras/Pony/` |
| LoRA personaje | `loras/characters/` ✓ ya existe |
| LoRA adulto | `loras/adult_local/` |
| IP-Adapter | `ipadapter/` |
| ControlNet | `controlnet/{familia}/` |
| VAE | `vae/` |
| Wan vídeo | `diffusion_models/Wan/` |
| Encoders TAE | `vae/` o `diffusion_models/encoders/` |
| clip_vision | `clip_vision/` |

## Reglas de NO mezclar (cerradas)

| Familia A | Familia B | Regla |
|-----------|-----------|-------|
| SDXL | SD1.5 | Workflows distintos — no inyectar cruzado |
| SDXL | Pony | Pony requiere workflow propio |
| SDXL/SD1.5 | Wan | Wan solo vídeo — no imagen fija |
| SDXL | FLUX | FLUX requiere pipeline nativo (no existe) |
| Cualquiera | adulto_local | LOCAL ONLY — nunca cloud |
| LoRA ligero | checkpoint 6GB | No tratar checkpoint como LoRA |

## Checkpoints camuflados (>3GB en library/)

Mover en migración futura a `checkpoints/{familia}/`. El catálogo los marca `role=checkpoint` aunque estén en carpeta LoRA.

## IP-Adapters / ControlNet mal ubicados en library/

`Artista_ip-adapter-*` y `Artista_ControlNetXL_*` → objetivo `ipadapter/` y `controlnet/`.

## Decisiones cerradas

- ✅ Subcarpetas por familia en migración futura
- ✅ adulto_local siempre en `loras/adult_local/` o checkpoints NSFW dedicados
- ✅ Wan separado de imagen fija
- ⏳ Pendiente: validar que ComfyUI lee subcarpetas de checkpoints (probar antes de migrar)

## Acción inmediata

**Ninguna.** Usar `genesis_model_catalog_detailed.json` v3.0 como fuente operativa.
