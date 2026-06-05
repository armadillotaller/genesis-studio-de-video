# Política de almacenamiento de modelos — Génesis

**Estado:** Documento de referencia. **NO mover archivos existentes** hasta migración planificada.

## Principio

Cada familia y rol va en su carpeta. No mezclar SDXL con SD1.5, Pony con SDXL estándar, ni modelos Wan con imagen fija.

## Estructura actual (ComfyUI real)

ComfyUI Portable usa carpetas planas por tipo:

```
D:/ComfyUI_Portable/ComfyUI/models/
  checkpoints/          ← todos los checkpoints (SDXL + SD1.5 mezclados hoy)
  loras/                ← LoRAs + subcarpeta characters/
  ipadapter/
  controlnet/           ← vacío hoy
  vae/
  diffusion_models/     ← Wan, SVD, Hunyuan vídeo
  clip_vision/
```

## Estructura recomendada para **nuevas descargas** (futuro)

Cuando se organice una migración, usar subcarpetas por familia **sin romper ComfyUI**:

| Tipo | Ruta recomendada | Notas |
|------|------------------|-------|
| Checkpoint SDXL | `checkpoints/SDXL/` | Juggernaut, DreamShaper XL, RealVis XL, Animagine XL |
| Checkpoint SD1.5 | `checkpoints/SD15/` | EpicRealism, Realistic Vision, Dark Souls |
| Checkpoint Pony | `checkpoints/Pony/` | Pony Diffusion, Illustrious |
| Checkpoint FLUX | `checkpoints/FLUX/` | flux1-dev, flux-schnell (cuando se descarguen) |
| LoRA SDXL | `loras/SDXL/` | Estilos y detalle SDXL |
| LoRA SD1.5 | `loras/SD15/` | Estilos SD1.5 |
| LoRA Pony | `loras/Pony/` | Estilos Pony/Illustrious |
| LoRA personaje | `loras/characters/` | **Ya existe** — identidad/personaje |
| LoRA adulto local | `loras/adult_local/` | NSFW — LOCAL ONLY |
| IP-Adapter | `ipadapter/` | Solo SDXL hoy |
| ControlNet | `controlnet/SDXL/` o `controlnet/SD15/` | Por familia |
| VAE | `vae/` | wan_2.1_vae, wan2.2_vae |
| Wan vídeo T2V/I2V | `diffusion_models/Wan/` | Modelos 14B/5B |
| SVD legacy | `diffusion_models/SVD/` | svd_xt |
| Encoders TAE | `vae/` o `diffusion_models/encoders/` | taesd, taef1 |

## Biblioteca Génesis (backend/data/loras/library)

Convención de nombres ya clasifica por prefijo:

| Prefijo carpeta/nombre | Destino futuro equivalente |
|------------------------|----------------------------|
| `Explicito_*` | `loras/adult_local/` o checkpoints NSFW dedicados |
| `Estilo_Foto_*` | `loras/SDXL/` o `checkpoints/SDXL/` si pesa >3GB |
| `Estilo_Arte_*`, `Estilo_Acuarela_*`, `Estilo_Pincel_*` | `loras/SDXL/` o `loras/SD15/` según family |
| `Artista_*` | `loras/SDXL/` (ControlNet/IP-Adapter mal ubicados → mover a ipadapter/) |
| `no_civitai_*` | `diffusion_models/Wan/` o `loras/Wan/` según tamaño |
| `_POR_CLASIFICAR/` | Revisar manualmente antes de mover |

## Reglas de compatibilidad

1. **SDXL checkpoint** → workflows `flux_image*.json` existentes.
2. **SD1.5 checkpoint/LoRA** → requiere `flux_image_sd15.json` (no existe).
3. **Pony** → workflow dedicado; no inyectar en SDXL genérico.
4. **Wan / diffusion_models** → pipeline vídeo; no imagen fija.
5. **IP-Adapter** → solo con `flux_image_ref*.json`; todos SDXL.
6. **Adulto/local** → `local_only=true`; nunca subir a HF cloud.

## Checkpoints mal etiquetados como LoRA

Archivos >3GB en `library/` con prefijo `Estilo_Foto_*` o `Explicito_*` son **checkpoints completos**, no LoRAs.
En migración futura: mover a `checkpoints/{familia}/` y actualizar catálogo.

## Acción inmediata

**Ninguna.** Este documento guía descargas y migración futura. El catálogo detallado (`genesis_model_catalog_detailed.json`) es la fuente operativa hasta entonces.
