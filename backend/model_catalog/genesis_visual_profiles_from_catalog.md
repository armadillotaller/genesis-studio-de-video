# Perfiles visuales — tabla FINAL

| Perfil | Uso | Checkpoints | LoRAs | Workflow | Local/Cloud | Estado |
|--------|-----|-------------|-------|----------|-------------|--------|
| **Auto** | SDXL default | Juggernaut-XL_v9_RunDiffusionP, juggernautXL_version6Rundiffus | — | flux_image.json, flux_image_ref.json | Local+Cloud | LISTO |
| **Realista editorial** | SDXL foto | dreamshaperXL_lightningDPMSDE., Juggernaut-XL_v9_RunDiffusionP | Estilo_Foto_DreamShaper.safe | flux_image.json, flux_image_ref.json | Local+Cloud | LISTO |
| **Retrato belleza** | RealVis XL | realvisxlV50_v50LightningBaked | Estilo_Foto_Animagine_XL_V3_, Estilo_Foto_Detail_Enhancer_ | flux_image.json, flux_image_ref.json | Local | LISTO |
| **Rápido** | DreamShaper Lightning | dreamshaperXL_lightningDPMSDE., Estilo_Foto_DreamShaper.safete | — | flux_image.json, flux_image_ref.json | Local+Cloud | LISTO |
| **Referencias visuales** | IP-Adapter SDXL | ip-adapter-faceid-plusv2_sdxl_, ip-adapter-plus-face_sdxl_vit- | — | flux_image_ref.json | Local | LISTO |
| **Personaje/LoRA** | LoRA SDXL | isa_identity_v1_sdxl.safetenso | isa_identity_v1_sdxl.safeten | flux_image_lora.json | Local | LISTO |
| **Privado local** | NSFW local | Explicito_ChronoEdit.safetenso, Explicito_CocksXL_Tgirls_and_M | WanNudeArt.safetensors, xxlustifySDXLNSFW_oltINPAINT | flux_image.json, flux_image_ref.json | LOCAL ONLY | LISTO |
| **Anime** | Animagine XL | animagineXLV31_v31.safetensors, Estilo_Foto_Animagine_XL_V3.1. | animagineXLV31_v31.safetenso, Estilo_Foto_Animagine_XL_V3. | flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Cómic** | Comic diffusion | d3c225cb_comicDiffusion_v2.ckp, Estilo_Arte_Autor_Western_Comi | d3c225cb_comicDiffusion_v2.c, Estilo_Arte_Autor_Western_Co | flux_image_sd15.json FUTURO, flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Ilustración** | SD15/SDXL illust | no_civitai_c43a7a3d_boleromixI, Estilo_Foto_CyberRealistic_Cyb | — | flux_image_sd15.json FUTURO | Local | WORKFLOW SD15 |
| **Acuarela** | Watercolor LoRA | Estilo_Acuarela_Autor_Better_W | — | flux_image_sd15.json FUTURO | Local | WORKFLOW SD15 |
| **Carboncillo** | Monochrome | MonochromeDark-17.safetensors, Estilo_Foto_MONOCHROME_DARK_AR | MonochromeDark-17.safetensor, Estilo_Foto_MONOCHROME_DARK_ | flux_image_sd15.json FUTURO, flux_image_lora.json | Local | PARCIAL |
| **Oscuro/lúgubre** | Deep Dark XL | Deep_Dark_Studio_XL-000003.saf, Estilo_Foto_Deep_Dark_Studio_X | Deep_Dark_Studio_XL-000003.s, Estilo_Foto_Deep_Dark_Studio | flux_image_lora.json | Local | PARCIAL |
| **Terror/vampiro** | Vampire/dark | vampire_ntc.safetensors, Estilo_Foto_vampire_-_sliders. | — | flux_image_sd15.json FUTURO | Local | REVISAR |
| **Fantasía** | Fantasy styles | — | — | flux_image_sd15.json FUTURO, flux_image_anime.json FUTURO | Local | WORKFLOW NUEVO |
| **Vídeo/Wan** | Wan 2.2 | svd_xt.safetensors, wan2.2_animate_14B_bf16.safete | wan2.2_vae.safetensors, wan_2.1_vae.safetensors | wan_video FUTURO | Local | PIPELINE VÍDEO |

## LISTO sin workflow nuevo
Auto, Realista editorial, Retrato belleza, Rápido, Referencias visuales, Personaje/LoRA, Privado local

## Requiere workflow nuevo
Anime, Cómic, Ilustración, Acuarela, Carboncillo, Oscuro/lúgubre, Terror/vampiro, Fantasía, Vídeo/Wan