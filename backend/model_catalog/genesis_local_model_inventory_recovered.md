# Génesis — Inventario recuperado de modelos locales
**Fecha:** 2026-06-04  
**Método:** Recuperación del catálogo existente + validación contra disco  
**Estado:** SOLO LECTURA — no se ha movido, borrado ni renombrado nada

---

## A) Fuente recuperada

| Archivo | Rol | Estado |
|---------|-----|--------|
| `backend/model_catalog/genesis_model_catalog.json` | **Catálogo canónico** — generado automáticamente por `builder.py` | ✅ Base de verdad |
| `docs/GENESIS_COMFYUI_MODEL_CATALOG_REPORT_2026-05-28.md` | Reporte Markdown del catálogo | ✅ Vigente |
| `backend/scripts/build_genesis_model_catalog.py` | Script de regeneración | ✅ Funcional |
| `backend/model_catalog/builder.py` | Constructor del catálogo | ✅ Funcional |

**Base canónica tomada:** `genesis_model_catalog.json` (generado 2026-05-29, refrescado 2026-06-04)

**Rutas escaneadas por el builder:**
- `D:\ComfyUI_Portable\ComfyUI\models\checkpoints`
- `D:\ComfyUI_Portable\ComfyUI\models\loras`
- `D:\ComfyUI_Portable\ComfyUI\models\ipadapter`
- `D:\ComfyUI_Portable\ComfyUI\models\diffusion_models`

**⚠️ Ruta NO escaneada por el builder:**
- `backend/data/loras/library` → **300 modelos propios de Génesis** — no están en el catálogo ComfyUI

---

## B) Resumen numérico

### ComfyUI (catálogo canónico)

| Tipo | Cantidad | Estado |
|------|----------|--------|
| Checkpoints | 15 | ✅ Todos en disco |
| LoRAs ComfyUI | 19 | ✅ (+1 nuevo: `isa_identity_v1_sdxl.safetensors`) |
| IP-Adapters | 4 | ✅ Todos SDXL |
| Modelos vídeo | 13 | ⚠️ 2 descargas incompletas (`.crdownload`) |
| Activos | 43 | |
| Por revisar | 8 | |

### Genesis LoRA Library (NO en catálogo ComfyUI)

| Prefijo / Categoría | Cantidad | Tipo | NSFW |
|--------------------|----------|------|------|
| `Explicito_*` | 176 | LoRAs y checkpoints adulto | ✅ SÍ — LOCAL ONLY |
| `Estilo_Foto_*` | 74 | Estilos foto (mix LoRA+checkpoint) | Mixto |
| `no_civitai_*` | 32 | LoRAs Wan video + encoders TAESD | Mixto |
| `Estilo_Arte_*` | 9 | Estilos artísticos | No |
| `Artista_*` | 4 | Referencias artista (ControlNet/IP-Adapter) | No |
| `SIN_PREFIJO` | 2 | Sin clasificar | Probable SÍ |
| `flux-*` | 1 | FLUX anatomy | ✅ SÍ — LOCAL ONLY |
| `Estilo_Pincel_*` | 1 | Impasto/pincel | No |
| `Estilo_Acuarela_*` | 1 | Acuarela | No |
| **TOTAL** | **300** | | |

---

## C) Estado de validación

### ✅ Válidos (sin cambios desde catálogo)
Todos los 14 checkpoints catalogados siguen en disco con el mismo tamaño.  
Todos los 18 LoRAs ComfyUI originales siguen en disco.  
Los 4 IP-Adapters siguen en disco.  
Los 13 modelos vídeo siguen en disco (2 aún incompletos como `.crdownload`).

### 🆕 Nuevos sin catalogar (desde 2026-05-29)
| Archivo | Ruta | Tamaño | Acción |
|---------|------|--------|--------|
| `isa_identity_v1_sdxl.safetensors` | `ComfyUI/models/loras/characters/` | 217.9 MB | Añadido al catálogo en refresh de hoy |

### ⚠️ Descargas incompletas
| Archivo | Tamaño parcial | Nota |
|---------|---------------|------|
| `wan2.2_i2v_high_noise_14B_fp16.safetensors.crdownload` | 4834 MB | Descarga interrumpida |
| `wan2.2_i2v_low_noise_14B_fp16.safetensors.crdownload` | 3509 MB | Descarga interrumpida |

### ⚠️ Modelos en Genesis library que son CHECKPOINTS completos (no LoRAs)
Estos archivos están en `backend/data/loras/library/` pero pesan 6GB+ → son checkpoints completos, no LoRAs:

| Nombre | Tamaño | Familia probable |
|--------|--------|-----------------|
| `Estilo_Foto_Juggernaut_XL.safetensors` | 6776 MB | SDXL checkpoint |
| `Estilo_Foto_Juggernaut_XL_2.safetensors` | 6776 MB | SDXL checkpoint |
| `Estilo_Foto_DreamShaper_XL.safetensors` | 6618 MB | SDXL checkpoint |
| `Estilo_Foto_Animagine_XL_V3.1.safetensors` | 6617 MB | SDXL checkpoint |
| `Estilo_Foto_AutismMix_SDXL.safetensors` | 6617 MB | SDXL checkpoint |
| `Estilo_Foto_CyberRealistic_XL.safetensors` | 6617 MB | SDXL checkpoint |
| `Estilo_Foto_FeMix_HassakuXL.safetensors` | 6617 MB | SDXL checkpoint |
| `Estilo_Foto_Nova_Reality_XL.safetensors` | 6617 MB | SDXL checkpoint |
| `Estilo_Foto_ReaPony.safetensors` | 6617 MB | Pony SDXL checkpoint |
| `Explicito_CyberRealistic_CyberIllustrious.safetensors` | 6617 MB | SDXL checkpoint NSFW |
| `Explicito_CyberRealistic_Pony_Catalyst.safetensors` | 6617 MB | Pony checkpoint NSFW |
| `Explicito_CocksXL_Tgirls_and_Males.safetensors` | 6617 MB | SDXL checkpoint NSFW |
| `Explicito_ChronoEdit.safetensors` | 31271 MB | **Wan video model NSFW** |
| `no_civitai_8606dad6_Wan21-WanMove_fp16.safetensors` | 31272 MB | **Wan 2.1 WanMove** |
| `no_civitai_5f21e98a_hunyuan_3d_v2.1.safetensors` | 7025 MB | **Hunyuan 3D 2.1** |

---

## D) Tabla de perfiles sugeridos

| Perfil visual | Candidatos reales (disponibles en disco) | Family | Local/Cloud | Estado | Notas |
|---------------|------------------------------------------|--------|-------------|--------|-------|
| **Auto** | Juggernaut XL v9 (ComfyUI) / HF FLUX cloud | SDXL/FLUX | Ambos | ✅ Funciona YA | Sin cambios |
| **Realista editorial** | `Juggernaut-XL_v9_RunDiffusionPhoto_v2` · `dreamshaperXL_lightningDPMSDE` · `realvisxlV50` | SDXL | Local+Cloud | ✅ Funciona YA | Checkpoint injection en engines.py |
| **Retrato belleza** | `realvisxlV50_v50LightningBakedvae` (SDXL Lightning) | SDXL | Local | ✅ Funciona YA | Solo ComfyUI — sin workflow SD15 |
| **Rápido** | `dreamshaperXL_lightningDPMSDE` / HF cloud | SDXL | Ambos | ✅ Funciona YA | Lightning DPM-SDE |
| **Anime** | `animagineXLV31_v31` (SDXL) · `animenaiv3stylemixNAIV3` (SD15) | SDXL/SD15 | Local | ⚠️ Requiere workflow anime | `flux_image_anime.json` no existe todavía |
| **Cómic** | `Estilo_Arte_Western_Comic_Art_Style` (Genesis lib) | Pony/SDXL | Local | ⚠️ Sin workflow | Necesita workflow SD15 o Pony |
| **Ilustración** | `Estilo_Foto_Counterfeit-V3.0` (4GB SD15) · `Estilo_Foto_Illustrij` (7GB) | SD15 | Local | ⚠️ Sin workflow | Checkpoints en Genesis lib — sin workflow SD15 |
| **Acuarela** | `Estilo_Acuarela_Autor_Better_Watercolor` (LoRA 3MB) | SD15/Flux | Local | ⚠️ Tiny LoRA SD15 | Necesita base SD15 compatible |
| **Carboncillo** | `MonochromeDark-17.safetensors` (ComfyUI) | SD15 | Local | ⚠️ LoRA SD15 | Inyectarse sobre checkpoint SD15 |
| **Oscuro/lúgubre** | `darkSoulsDiffusion_v13` (SD15) · `Deep_Dark_Studio_XL-000003` (SDXL LoRA) | SD15/SDXL | Local | ⚠️ darkSouls necesita workflow SD15 | Deep Dark XL funciona en SDXL workflows existentes |
| **Terror/vampiro** | `vampire_ntc.safetensors` (needs_review) · `Estilo_Arte_Classic_Vampire_European` (LoRA) | SD15/SDXL | Local | ⚠️ Necesita revisión | `vampire_ntc` sin clasificación confirmada |
| **Personaje/LoRA** | `Reika_LoRA` · `Riley_Andersen` · `isa_identity_v1_sdxl` (NUEVO) · `xxSDXL_Sevenof9` | SD15/SDXL | Local | ✅ Funciona con `flux_image_lora.json` | SDXL LoRAs inyectables |
| **Referencias visuales** | IP-Adapters: `ip-adapter_sdxl` · `ip-adapter-plus_sdxl_vit-h` · `ip-adapter-plus-face_sdxl_vit-h` · `ip-adapter-faceid-plusv2_sdxl_lora` | SDXL | Local | ✅ Funciona YA con `flux_image_ref*.json` | Todos SDXL — no SD15 |
| **Adulto local/privado** | 176 `Explicito_*` LoRAs · `xxlustifySDXLNSFW_oltINPAINTING` · `XXXNsfwPovAllInOneLoraSdxl` | SDXL/Pony/Wan | **LOCAL ONLY** | ✅ Modelos disponibles | Necesita privado_local routing (ya implementado) |
| **Vídeo/Wan** | Wan 2.2: `t2v_high/low_noise` · `animate_14B` · `fun_camera` · `fun_control` | Wan | Local | ✅ Modelos disponibles | Pipeline Wan separado — no imagen fija |

---

## E) Siguiente paso recomendado

### ✅ Perfiles que funcionan YA sin descargar nada ni crear workflows nuevos
1. **Auto** — funciona (routing existente)
2. **Realista** — Juggernaut XL v9 disponible, `_inject_checkpoint` ya implementado
3. **Retrato** — realvisxlV50 disponible, hint `realvis` ya en engines.py
4. **Rápido** — dreamshaperXL Lightning disponible, hint `dreamshaper` ya en engines.py
5. **Personaje/LoRA** — `flux_image_lora.json` + LoRAs SDXL disponibles
6. **Referencias visuales** — `flux_image_ref*.json` + 4 IP-Adapters SDXL disponibles
7. **Privado local** — routing `privado_local` ya implementado en server.py; LoRAs disponibles

### ⚠️ Perfiles que requieren workflow nuevo (Fase 2)
| Perfil | Qué falta |
|--------|-----------|
| **Anime** | `flux_image_anime.json` con animagineXLV31 o similar SDXL |
| **Cómic** | Workflow Pony/SDXL con LoRA comic |
| **Ilustración** | Workflow para checkpoints SD15 completos |
| **Acuarela / Carboncillo** | Workflow SD15 base |
| **Oscuro (darkSouls)** | Workflow SD15 |

### ✅ Perfiles que requieren solo UI (Fase 1 actual)
Todos los perfiles Fase 1 ya tienen routing en `server.py` + `engines.py` + `series_batch_engine.py`.  
Solo falta completar los **chips de UI** en `CrearFotografiaPanel.jsx` (trabajo ya iniciado).

### 📋 Catálogo suficiente para pasar a visual_profile Fase 1
**SÍ.** El catálogo es suficiente. Los checkpoints clave para Fase 1 están todos verificados en disco:
- `Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors` ✅
- `realvisxlV50_v50LightningBakedvae.safetensors` ✅
- `dreamshaperXL_lightningDPMSDE.safetensors` ✅
- IP-Adapters ×4 ✅
- LoRAs personaje (Reika, Riley, isa_identity_v1_sdxl) ✅

---

## Notas importantes

1. **Genesis LoRA library (`backend/data/loras/library`) no está en el catálogo ComfyUI.**  
   Son 300 modelos gestionados por Génesis directamente. Muchos son checkpoints completos (6GB+) clasificados como LoRAs por convención de nombres.  
   El builder.py podría ampliarse para escanearlos también (Fase futura).

2. **SD15 y SDXL no se mezclan.** Los workflows actuales son SDXL. Los checkpoints SD15 (`epicrealism`, `darkSouls`, `realistic-vision`) no son inyectables en los workflows existentes sin crear workflows SD15 específicos.

3. **Adulto/privado = LOCAL ONLY siempre.** El routing `privado_local` ya bloquea cloud. Los 176 LoRAs `Explicito_*` más los modelos ComfyUI NSFW deben servirse solo si ComfyUI está activo.

4. **2 descargas incompletas** de Wan I2V no están operativas. No bloquean nada — Wan T2V sí funciona.

---

*Generado: 2026-06-04 | Sin commit | Sin push | Stop humano*
