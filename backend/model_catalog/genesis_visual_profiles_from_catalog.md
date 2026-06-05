# Perfiles visuales derivados del catálogo

Generado desde `genesis_model_catalog_detailed.json`. Sin mezclar compatibilidades.

| Perfil | Qué usa | Checkpoints candidatos | LoRAs candidatos | Workflow | Local/Cloud | Estado |
|--------|---------|------------------------|------------------|----------|-------------|--------|
| **Auto** | Routing actual | Juggernaut-XL_v9_RunDiffusionPhoto_v2.sa, juggernautXL_version6Rundiffusion.safete, Estilo_Foto_Juggernaut_XL.safetensors | — | flux_image.json | Local+Cloud | LISTO |
| **Realista editorial** | Foto editorial SDXL | dreamshaperXL_lightningDPMSDE.safetensor, Juggernaut-XL_v9_RunDiffusionPhoto_v2.sa, juggernautXL_version6Rundiffusion.safete | — | flux_image.json, flux_image_ref.json | Local+Cloud | LISTO |
| **Retrato belleza** | Retrato SDXL Lightning | realvisxlV50_v50LightningBakedvae.safete | Estilo_Foto_Animagine_XL_V3_Detail_, Estilo_Foto_Detail_Enhancer_SDXL.sa | flux_image.json, flux_image_ref.json | Local | LISTO |
| **Rápido** | Lightning SDXL | dreamshaperXL_lightningDPMSDE.safetensor, Estilo_Foto_DreamShaper_XL.safetensors | — | flux_image.json, flux_image_ref.json | Local+Cloud | LISTO |
| **Anime** | Anime SDXL/SD15 | animagineXLV31_v31.safetensors, Estilo_Foto_Animagine_XL_V3.1.safetensor | animagineXLV31_v31.safetensors, Estilo_Foto_Animagine_XL_V3.1.safet | flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Cómic** | Cómic occidental | d3c225cb_comicDiffusion_v2.ckpt | d3c225cb_comicDiffusion_v2.ckpt | flux_image_sd15.json FUTURO, flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Ilustración** | Ilustración digital | Estilo_Foto_Illustrij.safetensors | Estilo_Foto_Illustrij.safetensors | flux_image_sd15.json FUTURO | Local | WORKFLOW SD15 |
| **Acuarela** | Acuarela | Estilo_Acuarela_Autor_Better_Watercolor_ | Estilo_Acuarela_Autor_Better_Waterc | flux_image_sd15.json FUTURO | Local | WORKFLOW SD15 |
| **Carboncillo** | Monocromo oscuro | MonochromeDark-17.safetensors, Estilo_Foto_MONOCHROME_DARK_ART_XL.safet | MonochromeDark-17.safetensors, Estilo_Foto_MONOCHROME_DARK_ART_XL. | flux_image_sd15.json FUTURO, flux_image_lora.json | Local | PARCIAL SD15 |
| **Oscuro / lúgubre** | Dark/gothic | Deep_Dark_Studio_XL-000003.safetensors, Estilo_Foto_Deep_Dark_Studio_XL.safetens, Estilo_Foto_Dick_sucking_lips_hyper_lips | Deep_Dark_Studio_XL-000003.safetens, Estilo_Foto_Deep_Dark_Studio_XL.saf | flux_image_lora.json | Local | PARCIAL |
| **Terror / vampiro** | Horror vampiro | vampire_ntc.safetensors, Estilo_Foto_vampire_-_sliders.ntcai.xyz., darkSoulsDiffusion_v13.ckpt | vampire_ntc.safetensors, Estilo_Foto_vampire_-_sliders.ntcai | flux_image_sd15.json FUTURO, flux_image_lora.json | Local | REVISAR |
| **Fantasía** | Fantasía mitológica | — | — | flux_image_sd15.json FUTURO, flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Personaje / LoRA** | Identidad LoRA | isa_identity_v1_sdxl.safetensors, RandoseruXLv10.safetensors, xxSDXL_Sevenof9_5th_NSFW_32.safetensors | Arlequin.safetensors, isa_identity_v1_sdxl.safetensors, RandoseruXLv10.safetensors | flux_image_lora.json | Local | LISTO SDXL |
| **Referencias visuales** | IP-Adapter | ip-adapter-plus_sdxl_vit-h.safetensors, ip-adapter_sdxl.safetensors, Artista_ip-adapter-faceid-plusv2.safeten | — | flux_image_ref.json, flux_image_ref_full.json | Local | LISTO |
| **Adulto local / privado** | NSFW local only | Explicito_ChronoEdit.safetensors, Explicito_CocksXL_Tgirls_and_Males.safet, Explicito_CyberRealistic_CyberIllustriou | WanNudeArt.safetensors, xxSDXL_Sevenof9_5th_NSFW_32.safeten, XXXNsfwPovAllInOneLoraSdxl-000009-f | flux_image.json, flux_image_ref.json | LOCAL ONLY | LISTO routing |
| **Vídeo / Wan** | Wan 2.2 T2V/I2V | svd_xt.safetensors, wan2.2_animate_14B_bf16.safetensors, wan2.2_fun_camera_high_noise_14B_bf16.sa | wan2.2_vae.safetensors, wan_2.1_vae.safetensors | wan_video FUTURO | Local | PIPELINE VÍDEO |

## Implementables YA (sin workflow nuevo)

- Auto, Realista, Retrato, Rápido → checkpoints SDXL en `flux_image.json`
- Personaje/LoRA SDXL → `flux_image_lora.json`
- Referencias visuales → `flux_image_ref*.json` + IP-Adapters SDXL
- Adulto local → LOCAL ONLY (routing); LoRAs/checkpoints disponibles

## Requieren workflow nuevo

- Anime SDXL → `flux_image_anime.json`
- Todo SD1.5 (checkpoints + LoRAs) → `flux_image_sd15.json`
- Cómic/Pony → workflow Pony o SD15
- Vídeo/Wan → pipeline t2v/i2v (no imagen fija)

## Validación manual recomendada

- LoRAs SD1.5 en ComfyUI (`Reika`, `Riley`, `vampire_ntc`) — no inyectar en SDXL
- Checkpoints >3GB en Genesis library etiquetados como LoRA
- Entradas `unknown` y `review_required` en catálogo detallado
