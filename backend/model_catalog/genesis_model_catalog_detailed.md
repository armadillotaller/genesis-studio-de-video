# Génesis — Catálogo detallado FINAL de modelos
**Generado:** 2026-06-05 14:53 UTC
**Schema:** 3.0 · Solo lectura · Sin mover archivos

## Resumen

| Métrica | Valor |
|---------|-------|
| Total | 354 |
| usable_now | 33 |
| local_only | 185 |
| review_required | 86 |
| high confidence | 33 |

### Por role (tipo de asset)
| role | n |
| --- | --- |
| checkpoint | 39 |
| clip_vision | 1 |
| controlnet | 3 |
| ipadapter | 5 |
| lora | 291 |
| vae | 2 |
| video | 13 |


### Por familia
| family | n |
| --- | --- |
| FLUX | 13 |
| Pony | 33 |
| SD1.5 | 180 |
| SDXL | 69 |
| Wan | 53 |
| unknown | 6 |


### Por categoría
| category | n |
| --- | --- |
| adulto_local | 185 |
| unknown | 60 |
| video | 35 |
| realista | 23 |
| detalle | 9 |
| anime | 6 |
| referencia | 6 |
| pintura | 6 |
| personaje | 5 |
| ilustracion | 5 |
| terror | 2 |
| oscuro | 2 |
| carboncillo | 2 |
| vampiro | 2 |
| comic | 2 |
| ciencia_ficcion | 2 |
| retrato | 1 |
| acuarela | 1 |


### Por usable_status
| status | n |
| --- | --- |
| not_recommended_now | 2 |
| review_required | 86 |
| usable_now | 33 |
| usable_only_local | 196 |
| usable_with_new_workflow | 37 |


## Auditoría de consistencia

- Archivos en disco escaneados: **354**
- Entradas en catálogo final: **354**
- Faltantes en catálogo: **0**
- Obsoletos en base canónica: **0**
- Descargas incompletas: **2**
- Checkpoints camuflados en LoRA: **24**

## Secciones

### Checkpoints SDXL (19)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| animagineXLV31_v31.safetensors | SDXL | anime | base anime | usable_with_new_workflow | medium |
| dreamshaperXL_lightningDPMSDE.safetensors | SDXL | realista | base realista general | usable_now | high |
| Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors | SDXL | realista | base realista general | usable_now | high |
| juggernautXL_version6Rundiffusion.safetensors | SDXL | realista | base realista general | usable_now | high |
| realvisxlV50_v50LightningBakedvae.safetensors | SDXL | retrato | base retrato belleza | usable_now | high |
| sd_xl_base_1.0.safetensors | SDXL | realista | base realista general | usable_now | high |
| sd_xl_refiner_1.0.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_Animagine_XL_V3.1.safetensors | SDXL | anime | base anime | usable_with_new_workflow | medium |
| Estilo_Foto_AutismMix_SDXL.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_CyberRealistic_XL.safetensors | SDXL | ciencia_ficcion | checkpoint base SDXL | usable_now | high |
| Estilo_Foto_Dixar.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_DreamShaper_XL.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_FeMix_HassakuXL.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_Illustrij.safetensors | SDXL | ilustracion | checkpoint base SDXL | usable_now | high |
| Estilo_Foto_Juggernaut_XL.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_Juggernaut_XL_2.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_Nova_Reality_XL.safetensors | SDXL | realista | base realista general | usable_now | high |
| Estilo_Foto_PerfectDeliberate.safetensors | SDXL | realista | base realista general | usable_now | high |
| Explicito_CocksXL_Tgirls_and_Males.safetensors | SDXL | adulto_local | base adulto local | usable_only_local | medium |


### Checkpoints SD1.5 (8)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| animenaiv3stylemixNAIV3_cuteversion10.safetensors | SD1.5 | anime | base anime | usable_with_new_workflow | medium |
| darkSoulsDiffusion_v13.ckpt | SD1.5 | terror | checkpoint base SD1.5 | usable_with_new_workflow | medium |
| epicrealism_naturalSinRC1VAE.safetensors | SD1.5 | realista | base realista general | usable_with_new_workflow | medium |
| realistic-vision-v60-b1.safetensors | SD1.5 | realista | base realista general | usable_with_new_workflow | medium |
| realisticVisionV60B1_v51HyperVAE.safetensors | SD1.5 | realista | base realista general | usable_with_new_workflow | medium |
| realisticVisionV60B1_v60B1VAE.safetensors | SD1.5 | realista | base realista general | usable_with_new_workflow | medium |
| v1-5-pruned-emaonly.safetensors | SD1.5 | unknown | checkpoint base SD1.5 | review_required | low |
| wooden_horse_v0.2.safetensors | SD1.5 | unknown | checkpoint base SD1.5 | review_required | low |


### Checkpoints Pony (7)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| no_civitai_c43a7a3d_boleromixIllustrious_v815.safetenso | Pony | ilustracion | checkpoint base Pony | review_required | low |
| Estilo_Foto_ReaPony.safetensors | Pony | unknown | checkpoint base Pony | review_required | low |
| Explicito_CyberRealistic_CyberIllustrious.safetensors | Pony | adulto_local | base adulto local | usable_only_local | medium |
| Explicito_CyberRealistic_Pony_Catalyst.safetensors | Pony | adulto_local | base adulto local | usable_only_local | medium |
| Explicito_Perfection_2.5D_ILXL_Illustrious_XL_-_NSFW_SF | Pony | adulto_local | base adulto local | usable_only_local | medium |
| Explicito_Perfection_Realistic_ILXL_Illustrious_XL_NSFW | Pony | adulto_local | base adulto local | usable_only_local | medium |
| Explicito_PornMaster-Pro_色情大师_-_Pony.safetensors | Pony | adulto_local | base adulto local | usable_only_local | medium |


### Checkpoints FLUX (0)
_Vacío_


### Vídeo Wan (18)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| svd_xt.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_animate_14B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_camera_high_noise_14B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_camera_high_noise_14B_fp8_scaled.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_camera_low_noise_14B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_control_5B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_control_high_noise_14B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_fun_inpaint_low_noise_14B_bf16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_i2v_high_noise_14B_fp16.safetensors.crdownload | Wan | video | generación vídeo Wan/SVD | not_recommended_now | low |
| wan2.2_i2v_low_noise_14B_fp16.safetensors.crdownload | Wan | video | generación vídeo Wan/SVD | not_recommended_now | low |
| wan2.2_t2v_high_noise_14B_fp16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_t2v_low_noise_14B_fp16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_ti2v_5B_fp16.safetensors | Wan | video | generación vídeo Wan/SVD | usable_only_local | medium |
| wan2.2_vae.safetensors | Wan | video | codificador VAE vídeo | usable_only_local | medium |
| wan_2.1_vae.safetensors | Wan | video | codificador VAE vídeo | usable_only_local | medium |
| no_civitai_5f21e98a_hunyuan_3d_v2.1.safetensors | Wan | unknown | checkpoint base Wan | review_required | low |
| no_civitai_8606dad6_Wan21-WanMove_fp16.safetensors | Wan | unknown | checkpoint base Wan | review_required | low |
| Explicito_ChronoEdit.safetensors | Wan | adulto_local | base adulto local | usable_only_local | medium |


### LoRAs SDXL (21)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Deep_Dark_Studio_XL-000003.safetensors | SDXL | oscuro | LoRA estilo o efecto | usable_now | high |
| RandoseruXLv10.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_3d780132_taesdxl_encoder.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_ae5256b0_taesdxl_decoder.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Animagine_XL_V3_Detail_Enhancer.safetensors | SDXL | detalle | mejora de detalle | usable_now | high |
| Estilo_Foto_CyberRealistic.safetensors | SDXL | ciencia_ficcion | LoRA estilo o efecto | usable_now | high |
| Estilo_Foto_Deep_Dark_Studio_XL.safetensors | SDXL | oscuro | LoRA estilo o efecto | usable_now | high |
| Estilo_Foto_Detail_Enhancer_SDXL.safetensors | SDXL | detalle | mejora de detalle | usable_now | high |
| Estilo_Foto_DreamShaper.safetensors | SDXL | realista | LoRA estilo o efecto | usable_now | high |
| Estilo_Foto_Dynamic_Poses_FLUX_SDXL.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_MONOCHROME_DARK_ART_XL.safetensors | SDXL | carboncillo | estilo carboncillo | usable_now | high |
| Estilo_Foto_NOOBXL_Better_Anatomy_at_High_resolutions高分 | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Pleasured_Orgasm_pose_-_XL.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Pose_XL_90_Leg_UP_90度高抬腿.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Pose_XL_w-sitting_Wariza_鸭子坐.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Randoseru_XL.safetensors | SDXL | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Arte_Autor_Classic_Vampire_European_folklore_sty | SDXL | pintura | estilo pintura | usable_now | high |
| Estilo_Arte_Autor_Cucoloris_casting_shadow_lighting_mod | SDXL | pintura | estilo pintura | usable_now | high |
| Estilo_Arte_Autor_Realistic_Skin_Texture_style_Detailed | SDXL | detalle | mejora de detalle | usable_now | high |
| Estilo_Arte_Autor_SDXL_Artist_Style_nyalia.safetensors | SDXL | pintura | estilo pintura | usable_now | high |

_… y 1 más_


### LoRAs SD1.5 (56)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Arlequin.safetensors | SD1.5 | personaje | LoRA estilo o efecto | usable_with_new_workflow | medium |
| casting20style%20v3.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| detail-enhancer-lora.safetensors | SD1.5 | detalle | mejora de detalle | usable_with_new_workflow | medium |
| MonochromeDark-17.safetensors | SD1.5 | carboncillo | estilo carboncillo | usable_with_new_workflow | medium |
| Reika_LoRA.safetensors | SD1.5 | personaje | LoRA de personaje | usable_with_new_workflow | medium |
| Riley_Andersen.safetensors | SD1.5 | personaje | LoRA de personaje | usable_with_new_workflow | medium |
| Subspecies style.safetensors | SD1.5 | terror | LoRA estilo o efecto | usable_with_new_workflow | medium |
| vampire_ntc.safetensors | SD1.5 | vampiro | LoRA estilo o efecto | usable_with_new_workflow | medium |
| XDetail_light.safetensors | SD1.5 | detalle | mejora de detalle | usable_with_new_workflow | medium |
| xxaxix.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| xxpony_curesky.safetensors | SD1.5 | anime | estilo anime | usable_with_new_workflow | medium |
| no_civitai_19f5a854_taef1_encoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_21d50a34_illu10_HH07-000024.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_49ce2f4e_Mouthful.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_a6b8c0fd_taesd_encoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_bb41500b_taef1_decoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_d903e7cc_taesd_decoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_e5c96f34_taesd3_encoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_e645c0fe_PENISLORA_22_LOW_e93.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |
| no_civitai_e940e227_taesd3_decoder.safetensors | SD1.5 | unknown | LoRA estilo o efecto | review_required | low |

_… y 36 más_


### LoRAs Pony (26)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Artista_Pony_Diffusion_XL_Love_Live_School_Idol_Festiva | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_CyberRealistic_CyberIllustrious_Realism_LoR | Pony | ilustracion | estilo ilustracion | usable_with_new_workflow | medium |
| Estilo_Foto_Detail_Enhancer_Pony.safetensors | Pony | detalle | mejora de detalle | usable_with_new_workflow | medium |
| Estilo_Foto_Drool_-_Illustrious.safetensors | Pony | ilustracion | estilo ilustracion | usable_with_new_workflow | medium |
| Estilo_Foto_Drool_-_Pony.safetensors | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Dynamic_Poses_slider_PONYXL.safetensors | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Gothic_Detail_Enhancer_SDXL_Illustrious_Pon | Pony | detalle | mejora de detalle | usable_with_new_workflow | medium |
| Estilo_Foto_Horse_Riding_Outfit_PonyXL.safetensors | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Multi_Kiss_Marks_Concept_for_Pony_XL.safete | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Multi_visible_through_concept_for_Pony_XL.s | Pony | unknown | LoRA estilo o efecto | review_required | low |
| Estilo_Foto_Riley_Andersen_Inside_Out_PonyDiffusionXL.s | Pony | personaje | LoRA de personaje | usable_with_new_workflow | medium |
| Estilo_Arte_Autor_Western_Comic_Art_Style_PONY_ILLUSTRI | Pony | comic | estilo comic | usable_with_new_workflow | medium |
| Explicito_Breeding_mount_Noob_and_Pony_Version.safetens | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Cum_through_Cum_fountain_type_Pony_XL.safeten | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Cum_Vomit_Vomiting_Cum_Pony.safetensors | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Cumdump_After_sex_Concept_version_Illustrious | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Double_Blowjob_Fellatio_Handjob_-_Pony_SDXL.s | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_futanari_realistic_beautiful_asian_pony_flux_ | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_HENTAI_GangbangGroup_Sex_After_Sex_PONY_XL_Sp | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_HENTAI_GangbangGroup_Sex_Gemuodou_Gemuo_PONY_ | Pony | adulto_local | estilo/contenido adulto local | usable_only_local | medium |

_… y 6 más_


### LoRAs personaje (1)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| isa_identity_v1_sdxl.safetensors | SDXL | personaje | LoRA de personaje | usable_now | high |


### LoRAs artísticos (1)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Estilo_Arte_Autor_Velvet_s_Mythic_Fantasy_Styles_Flux_P | FLUX | ilustracion | estilo ilustracion | usable_with_new_workflow | medium |


### Adulto local (164)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| WanNudeArt.safetensors | Wan | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| xxlustifySDXLNSFW_oltINPAINTING.safetensors | SDXL | adulto_local | estilo/contenido adulto local | review_required | low |
| xxSDXL_Sevenof9_5th_NSFW_32.safetensors | SDXL | adulto_local | LoRA de personaje | usable_only_local | medium |
| XXXNsfwPovAllInOneLoraSdxl-000009-fooocus.safetensors | SDXL | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| XXXNsfwPovAllInOneLoraSdxl-000009.safetensors | SDXL | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| 1a357556_genitalia.pt | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Estilo_Foto_BBC_Tattoo.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Estilo_Foto_Cum_On_Cloth.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Estilo_Foto_MG_gangbangs_fellatio.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_3d_model_for_femboys.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_3D_Style_-_ILLXL.safetensors | SDXL | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_A_Queen_s_Breasts_Z-image_Turbo_Flux_Pony_ILL | FLUX | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Airtight_Interracial_BBC_Gangbang_airtightint | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Amorous_Lesbian_Kisses.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Anime_horse_penis_futanari_No_Update.safetens | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_Autofellatio_Multiple_Positions.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_BBC_Anal_肛交大黑屌_Sex_Lora_001.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_BBC_blowjob_from_above.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_bbc_facial.safetensors | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |
| Explicito_BBC_on_Fine_Females_by_Sarcastic_TOFU.safeten | SD1.5 | adulto_local | estilo/contenido adulto local | usable_only_local | medium |

_… y 144 más_


### IP-Adapters (5)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| ip-adapter-faceid-plusv2_sdxl_lora.safetensors | SDXL | referencia | identidad/referencia facial | usable_now | high |
| ip-adapter-plus-face_sdxl_vit-h.safetensors | SDXL | referencia | identidad/referencia facial | usable_now | high |
| ip-adapter-plus_sdxl_vit-h.safetensors | SDXL | referencia | referencia visual IP-Adapter | usable_now | high |
| ip-adapter_sdxl.safetensors | SDXL | referencia | referencia visual IP-Adapter | usable_now | high |
| Artista_ip-adapter-faceid-plusv2.safetensors | SDXL | referencia | identidad/referencia facial | review_required | low |


### ControlNet (3)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Artista_ControlNetXL_CNXL.safetensors | unknown | unknown | control de pose/estructura | review_required | low |
| Estilo_Foto_ControlNetXL_CNXL.safetensors | unknown | unknown | control de pose/estructura | review_required | low |
| Estilo_Foto_ControlNetXL_CNXL_2.safetensors | unknown | unknown | control de pose/estructura | review_required | low |


### VAE/encoders (1)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors | unknown | referencia | encoder visión CLIP | review_required | low |


### Unknown/revisar (20)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| no_civitai_0ace5244_Wan22_TI2V_5B_Turbo_lora_rank_64_fp | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_1b6693d3_Wan_2_1_T2V_1_3B_480p_rCM_lora_aver | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_1bfa5e7f_Wan2.1_I2V_14B_CineScale_ntk20_lora | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_344b4dee_Wan_2_1_T2V_14B_720p_rCM_lora_avera | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_5e723593_WanAnimate_relight_lora_fp16_resize | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_772fc1ab_wan22-action-doggystyle-t2v-14b-low | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_7b62cf20_Wan22-I2V-A14B-HIGH-rCM6_0_lora_ran | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_8e80e3b1_wan22-action-orgasm-t2v-14b-high.sa | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_a0f19379_Wan22_A14B_T2V_LOW_Lightning_4steps | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_a1bab8b5_Wan_2_1_T2V_14B_480p_rCM_lora_avera | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_adc84163_Wan22_TI2V_5B_Turbo_lora_rank_adapt | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_bdc68451_Wan2_2_I2V_AniSora_3_2_HIGH_rank_64 | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_c000d33f_Wan22_A14B_T2V_HIGH_Lightning_4step | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_c087089a_Wan22-I2V-A14B-LOW-rCM1_0_lora_rank | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_c873cfe2_Wan2_1_self_forcing_dmd_1_3B_lora_r | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_cb7e34ed_Wan_2_1_T2V_14B_480p_rCM_lora_avera | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_f7cd1e0d_Wan2_1_self_forcing_sid_v2_1_3B_lor | Wan | video | LoRA/encoder vídeo | review_required | low |
| no_civitai_fc646c74_WanAnimate_relight_lora_fp16.safete | Wan | video | LoRA/encoder vídeo | review_required | low |
| Estilo_Foto_Counterfeit-V3.0.safetensors | unknown | anime | base anime | review_required | low |
| flux-female-anatomy.safetensors | FLUX | unknown | LoRA estilo o efecto | review_required | low |


### Otros (4)
| filename | family | category | usage_purpose | usable_status | confidence |
| --- | --- | --- | --- | --- | --- |
| Estilo_Foto_Cameltoe_-_Wan_2.2_and_2.1.safetensors | Wan | video | LoRA/encoder vídeo | review_required | medium |
| Estilo_Foto_Eye_Extreme_Close-Up_Wan_Hunyuan_Video_LoRA | Wan | video | LoRA/encoder vídeo | review_required | medium |
| Estilo_Foto_REALISTIC_MALE_DICK_FLUX.safetensors | FLUX | realista | LoRA estilo o efecto | usable_with_new_workflow | medium |
| Estilo_Foto_RealisticAesthetic_Poses_FluxDev.safetensor | FLUX | realista | LoRA estilo o efecto | usable_with_new_workflow | medium |


## Listos YA (usable_now)
| filename | family | usage_purpose | preferred_profiles | compatible_workflows |
| --- | --- | --- | --- | --- |
| dreamshaperXL_lightningDPMSDE.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| juggernautXL_version6Rundiffusion.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| realvisxlV50_v50LightningBakedvae.safetensors | SDXL | base retrato belleza | ['Retrato belleza'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| sd_xl_base_1.0.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| sd_xl_refiner_1.0.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| isa_identity_v1_sdxl.safetensors | SDXL | LoRA de personaje | ['Personaje/LoRA'] | ['flux_image_lora.json', 'flux_image.json'] |
| Deep_Dark_Studio_XL-000003.safetensors | SDXL | LoRA estilo o efecto | ['Oscuro/lúgubre'] | ['flux_image_lora.json', 'flux_image.json'] |
| ip-adapter-faceid-plusv2_sdxl_lora.safetensors | SDXL | identidad/referencia facial | ['Referencias visuales'] | ['flux_image_ref.json', 'flux_image_ref_pose.json', 'fl |
| ip-adapter-plus-face_sdxl_vit-h.safetensors | SDXL | identidad/referencia facial | ['Referencias visuales'] | ['flux_image_ref.json', 'flux_image_ref_pose.json', 'fl |
| ip-adapter-plus_sdxl_vit-h.safetensors | SDXL | referencia visual IP-Adapter | ['Referencias visuales'] | ['flux_image_ref.json', 'flux_image_ref_pose.json', 'fl |
| ip-adapter_sdxl.safetensors | SDXL | referencia visual IP-Adapter | ['Referencias visuales'] | ['flux_image_ref.json', 'flux_image_ref_pose.json', 'fl |
| Estilo_Foto_Animagine_XL_V3_Detail_Enhancer.safetensors | SDXL | mejora de detalle | ['Retrato belleza', 'Realista editorial'] | ['flux_image_lora.json', 'flux_image.json'] |
| Estilo_Foto_AutismMix_SDXL.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_CyberRealistic.safetensors | SDXL | LoRA estilo o efecto | ['Realista editorial'] | ['flux_image_lora.json', 'flux_image.json'] |
| Estilo_Foto_CyberRealistic_XL.safetensors | SDXL | checkpoint base SDXL | ['Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_Deep_Dark_Studio_XL.safetensors | SDXL | LoRA estilo o efecto | ['Oscuro/lúgubre'] | ['flux_image_lora.json', 'flux_image.json'] |
| Estilo_Foto_Detail_Enhancer_SDXL.safetensors | SDXL | mejora de detalle | ['Retrato belleza', 'Realista editorial'] | ['flux_image_lora.json', 'flux_image.json'] |
| Estilo_Foto_Dixar.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_DreamShaper.safetensors | SDXL | LoRA estilo o efecto | ['Auto', 'Realista editorial'] | ['flux_image_lora.json', 'flux_image.json'] |
| Estilo_Foto_DreamShaper_XL.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_FeMix_HassakuXL.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_Illustrij.safetensors | SDXL | checkpoint base SDXL | ['Ilustración'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_Juggernaut_XL.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |
| Estilo_Foto_Juggernaut_XL_2.safetensors | SDXL | base realista general | ['Auto', 'Realista editorial'] | ['flux_image.json', 'flux_image_ref.json', 'flux_image_ |

_… y 8 más_


## Requieren workflow nuevo
| filename | family | category | compatible_workflows |
| --- | --- | --- | --- |
| animagineXLV31_v31.safetensors | SDXL | anime | ['flux_image_anime.json FUTURO'] |
| animenaiv3stylemixNAIV3_cuteversion10.safetensors | SD1.5 | anime | ['flux_image_sd15.json FUTURO'] |
| darkSoulsDiffusion_v13.ckpt | SD1.5 | terror | ['flux_image_sd15.json FUTURO'] |
| epicrealism_naturalSinRC1VAE.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |
| realistic-vision-v60-b1.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |
| realisticVisionV60B1_v51HyperVAE.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |
| realisticVisionV60B1_v60B1VAE.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |
| Arlequin.safetensors | SD1.5 | personaje | ['flux_image_sd15.json FUTURO'] |
| detail-enhancer-lora.safetensors | SD1.5 | detalle | ['flux_image_sd15.json FUTURO'] |
| MonochromeDark-17.safetensors | SD1.5 | carboncillo | ['flux_image_sd15.json FUTURO'] |
| Reika_LoRA.safetensors | SD1.5 | personaje | ['flux_image_sd15.json FUTURO'] |
| Riley_Andersen.safetensors | SD1.5 | personaje | ['flux_image_sd15.json FUTURO'] |
| Subspecies style.safetensors | SD1.5 | terror | ['flux_image_sd15.json FUTURO'] |
| vampire_ntc.safetensors | SD1.5 | vampiro | ['flux_image_sd15.json FUTURO'] |
| XDetail_light.safetensors | SD1.5 | detalle | ['flux_image_sd15.json FUTURO'] |
| xxpony_curesky.safetensors | SD1.5 | anime | ['flux_image_anime.json FUTURO', 'flux_image_lora.json' |
| d3c225cb_comicDiffusion_v2.ckpt | SD1.5 | comic | ['flux_image_sd15.json FUTURO'] |
| Estilo_Foto_Add_More_Details_-_Detail_Enhancer_Tweaker_ | SD1.5 | detalle | ['flux_image_sd15.json FUTURO'] |
| Estilo_Foto_Animagine_XL_V3.1.safetensors | SDXL | anime | ['flux_image_anime.json FUTURO'] |
| Estilo_Foto_CyberRealistic_CyberIllustrious_Realism_LoR | Pony | ilustracion | ['flux_image_anime.json FUTURO', 'flux_image_lora.json' |
| Estilo_Foto_Detail_Enhancer_Pony.safetensors | Pony | detalle | ['flux_image_anime.json FUTURO', 'flux_image_lora.json' |
| Estilo_Foto_Drool_-_Illustrious.safetensors | Pony | ilustracion | ['flux_image_anime.json FUTURO', 'flux_image_lora.json' |
| Estilo_Foto_epiCRealism.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |
| Estilo_Foto_Gothic_Detail_Enhancer_SDXL_Illustrious_Pon | Pony | detalle | ['flux_image_anime.json FUTURO', 'flux_image_lora.json' |
| Estilo_Foto_majicMIX_realistic_麦橘写实.safetensors | SD1.5 | realista | ['flux_image_sd15.json FUTURO'] |

_… y 12 más_


## Peligrosos de mezclar
| filename | family | do_not_use_for |
| --- | --- | --- |
| animenaiv3stylemixNAIV3_cuteversion10.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| darkSoulsDiffusion_v13.ckpt | SD1.5 | ['no usar en workflows SDXL actuales'] |
| epicrealism_naturalSinRC1VAE.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| realistic-vision-v60-b1.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| realisticVisionV60B1_v51HyperVAE.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| realisticVisionV60B1_v60B1VAE.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| v1-5-pruned-emaonly.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| wooden_horse_v0.2.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| Arlequin.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| casting20style%20v3.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| detail-enhancer-lora.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| MonochromeDark-17.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| Reika_LoRA.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| Riley_Andersen.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| Subspecies style.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| vampire_ntc.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| XDetail_light.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| xxaxix.safetensors | SD1.5 | ['no usar en workflows SDXL actuales'] |
| xxlustifySDXLNSFW_oltINPAINTING.safetensors | SDXL | ['no enviar a cloud', 'solo ComfyUI local', 'probable c |
| xxpony_curesky.safetensors | SD1.5 | ['no mezclar con SDXL genérico sin workflow Pony'] |

_… y 194 más_


## Adulto LOCAL ONLY
Total: 185
| filename | family | nsfw | file_size_mb |
| --- | --- | --- | --- |
| WanNudeArt.safetensors | Wan | true | 292.63 |
| xxlustifySDXLNSFW_oltINPAINTING.safetensors | SDXL | true | 6616.66 |
| xxSDXL_Sevenof9_5th_NSFW_32.safetensors | SDXL | true | 217.9 |
| XXXNsfwPovAllInOneLoraSdxl-000009-fooocus.safetensors | SDXL | true | 1740.34 |
| XXXNsfwPovAllInOneLoraSdxl-000009.safetensors | SDXL | true | 1740.34 |
| 1a357556_genitalia.pt | SD1.5 | true | 5.95 |
| Estilo_Foto_BBC_Tattoo.safetensors | SD1.5 | true | 435.35 |
| Estilo_Foto_Cum_On_Cloth.safetensors | SD1.5 | true | 144.12 |
| Estilo_Foto_MG_gangbangs_fellatio.safetensors | SD1.5 | true | 144.11 |
| Explicito_3d_model_for_femboys.safetensors | SD1.5 | true | 217.87 |
| Explicito_3D_Style_-_ILLXL.safetensors | SDXL | true | 217.89 |
| Explicito_A_Queen_s_Breasts_Z-image_Turbo_Flux_Pony_ILL | FLUX | true | 162.25 |
| Explicito_Airtight_Interracial_BBC_Gangbang_airtightint | SD1.5 | true | 297.19 |
| Explicito_Amorous_Lesbian_Kisses.safetensors | SD1.5 | true | 146.35 |
| Explicito_Anime_horse_penis_futanari_No_Update.safetens | SD1.5 | true | 45.36 |

_… y 170 más_


## Review required
Total: 86
| filename | family | category | notes |
| --- | --- | --- | --- |
| v1-5-pruned-emaonly.safetensors | SD1.5 | unknown | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| wooden_horse_v0.2.safetensors | SD1.5 | unknown | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| casting20style%20v3.safetensors | SD1.5 | unknown | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| RandoseruXLv10.safetensors | SDXL | unknown | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| xxaxix.safetensors | SD1.5 | unknown | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| xxlustifySDXLNSFW_oltINPAINTING.safetensors | SDXL | adulto_local | origen=comfyui_catalog; CHECKPOINT camuflado como LoRA; |
| wan2.2_i2v_high_noise_14B_fp16.safetensors.crdownload | Wan | video | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| wan2.2_i2v_low_noise_14B_fp16.safetensors.crdownload | Wan | video | origen=comfyui_catalog; mal ubicado → objetivo comfyui/ |
| CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors | unknown | referencia | origen=comfyui_clip_vision; mal ubicado → objetivo comf |
| no_civitai_0ace5244_Wan22_TI2V_5B_Turbo_lora_rank_64_fp | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_19f5a854_taef1_encoder.safetensors | SD1.5 | unknown | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_1b6693d3_Wan_2_1_T2V_1_3B_480p_rCM_lora_aver | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_1bfa5e7f_Wan2.1_I2V_14B_CineScale_ntk20_lora | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_21d50a34_illu10_HH07-000024.safetensors | SD1.5 | unknown | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_344b4dee_Wan_2_1_T2V_14B_720p_rCM_lora_avera | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_3d780132_taesdxl_encoder.safetensors | SDXL | unknown | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_49ce2f4e_Mouthful.safetensors | SD1.5 | unknown | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_5e723593_WanAnimate_relight_lora_fp16_resize | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_5f21e98a_hunyuan_3d_v2.1.safetensors | Wan | unknown | origen=genesis_library; mal ubicado → objetivo comfyui/ |
| no_civitai_772fc1ab_wan22-action-doggystyle-t2v-14b-low | Wan | video | origen=genesis_library; mal ubicado → objetivo comfyui/ |

_… y 66 más_


---
*Catálogo FINAL v3.0 — no commit automático*