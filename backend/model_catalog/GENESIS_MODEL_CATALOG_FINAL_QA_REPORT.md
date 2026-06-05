# QA Report — Catálogo local FINAL
**Fecha:** 2026-06-05 14:53 UTC

## Cifras globales

| # | Pregunta | Respuesta |
|---|----------|-----------|
| 1 | Archivos catalogados | **354** |
| 2 | Checkpoints | **39** |
| 3 | LoRAs | **291** |
| 4 | IP-Adapters | **5** |
| 5 | Modelos vídeo | **13** |
| 6 | VAE | **2** |
| 7 | ControlNet | **3** |
| 8 | Unknown role | **0** |
| 9 | LOCAL ONLY | **185** |
| 10 | review_required | **86** |

## Perfiles implementables YA

**Auto**, **Realista editorial**, **Retrato belleza**, **Rápido**, **Referencias visuales**, **Personaje/LoRA**, **Privado local**

## Perfiles que requieren workflow nuevo

**Anime**, **Cómic**, **Ilustración**, **Acuarela**, **Carboncillo**, **Oscuro/lúgubre**, **Terror/vampiro**, **Fantasía**, **Vídeo/Wan**

## Familias que NO deben mezclarse

- SDXL ↔ SD1.5 (workflows incompatibles)
- SDXL ↔ Pony (Pony requiere workflow propio)
- Imagen fija ↔ Wan (pipelines separados)
- SDXL ↔ FLUX (FLUX no integrado)
- Cloud ↔ adulto_local (LOCAL ONLY)

## Archivos mal ubicados

- Checkpoints en genesis_library: **24**
- Checkpoints >3GB camuflados como LoRA: **1**
- IP-Adapters en library: **1** — ['Artista_ip-adapter-faceid-plusv2.safetensors']
- ControlNet en library: **3**

## Descargas incompletas

wan2.2_i2v_high_noise_14B_fp16.safetensors.crdownload, wan2.2_i2v_low_noise_14B_fp16.safetensors.crdownload

## Top 10 assets uso inmediato

1. `Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors` — base realista general (usable_now)
2. `realvisxlV50_v50LightningBakedvae.safetensors` — base retrato belleza (usable_now)
3. `dreamshaperXL_lightningDPMSDE.safetensors` — base realista general (usable_now)
4. `ip-adapter_sdxl.safetensors` — referencia visual IP-Adapter (usable_now)
5. `ip-adapter-plus-face_sdxl_vit-h.safetensors` — identidad/referencia facial (usable_now)
6. `ip-adapter-faceid-plusv2_sdxl_lora.safetensors` — identidad/referencia facial (usable_now)
7. `isa_identity_v1_sdxl.safetensors` — LoRA de personaje (usable_now)
8. `juggernautXL_version6Rundiffusion.safetensors` — base realista general (usable_now)
9. `sd_xl_base_1.0.safetensors` — base realista general (usable_now)
10. `sd_xl_refiner_1.0.safetensors` — base realista general (usable_now)

## Top 10 conflictos peligrosos

1. SD1.5 + workflows SDXL: 180 entradas SD1.5 no compatibles con flux_image*.json actuales
2. Pony + SDXL genérico: 33 entradas Pony requieren workflow dedicado
3. Wan + imagen fija: 53 entradas Wan son pipeline vídeo separado
4. Checkpoints mal ubicados: 24 en library/loras + 1 >3GB etiquetados como LoRA
5. IP-Adapters en genesis_library: ['Artista_ip-adapter-faceid-plusv2.safetensors']
6. Descargas incompletas: ['wan2.2_i2v_high_noise_14B_fp16.safetensors.crdownload', 'wan2.2_i2v_low_noise_14B_fp16.safetensors.crdownload']
7. LoRAs SD1.5 en ComfyUI activo: Arlequin.safetensors, casting20style%20v3.safetensors, detail-enhancer-lora.safetensors, MonochromeDark-17.safetensors, Reika_LoRA.safetensors — no inyectar en SDXL
8. FLUX LoRAs/checkpoints: no mezclar con workflows SDXL sin adaptador FLUX
9. Adulto local: 185 entradas LOCAL ONLY — nunca cloud

## Conclusión

El catálogo FINAL v3.0 es **suficiente y consistente** para:
- Implementar visual_profile Fase 1 (7 perfiles listos)
- Guiar descargas futuras (política de carpetas cerrada)
- Evitar mezclas peligrosas (do_not_use_for en cada entrada)

Pendiente manual: clasificar `_POR_CLASIFICAR/` (32 archivos Wan/encoders) y validar subcarpetas ComfyUI antes de migración física.