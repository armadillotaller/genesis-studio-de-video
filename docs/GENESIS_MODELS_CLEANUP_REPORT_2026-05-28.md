# Limpieza modelos IA_MODELOS → ComfyUI (2026-05-28)

**Operación:** mover (no copiar) solo archivos útiles sin duplicar.  
**Origen:** `D:\IA_MODELOS\models\Stable-diffusion`  
**Destino activo:** `D:\ComfyUI_Portable\ComfyUI\models\`  
**Script:** `backend/scripts/cleanup_models_to_comfyui.py` (re-ejecutable; genera JSON temporal en `docs/_models_cleanup_run.json`)

---

## Resumen

| Acción | Cantidad |
|--------|----------|
| **Movidos a ComfyUI** | **22** |
| Duplicados ignorados (ya en ComfyUI) | 9 |
| Desconocidos / sin tocar | 1 |
| Errores | 0 |

**Espacio liberado en origen (archivos movidos):** ~52 GB aprox.  
**Origen no borrado:** quedan **10 archivos** (9 duplicados + 1 `.txt` placeholder).

---

## Movidos (22)

### Checkpoints → `models\checkpoints\` (11)

| Archivo | MB |
|---------|-----|
| animagineXLV31_v31.safetensors | 6617 |
| animenaiv3stylemixNAIV3_cuteversion10.safetensors | 2034 |
| darkSoulsDiffusion_v13.ckpt | 2034 |
| realistic-vision-v60-b1.safetensors | 2034 |
| realisticVisionV60B1_v51HyperVAE.safetensors | 2034 |
| realisticVisionV60B1_v60B1VAE.safetensors | 2034 |
| realvisxlV50_v50LightningBakedvae.safetensors | 6617 |
| sd_xl_base_1.0.safetensors | 2525 |
| sd_xl_refiner_1.0.safetensors | 5795 |
| v1-5-pruned-emaonly.safetensors | 4068 |

### LoRAs → `models\loras\` (10)

| Archivo | MB |
|---------|-----|
| Arlequin.safetensors | 18 |
| casting20style v3.safetensors | 870 |
| Deep_Dark_Studio_XL-000003.safetensors | 870 |
| MonochromeDark-17.safetensors | 218 |
| RandoseruXLv10.safetensors | 163 |
| Reika_LoRA.safetensors | 144 |
| Riley_Andersen.safetensors | 96 |
| Subspecies style.safetensors | 870 |
| vampire_ntc.safetensors | 33 |
| WanNudeArt.safetensors | 293 |

### IP-Adapter → `models\ipadapter\` (1)

| Archivo | MB |
|---------|-----|
| ip-adapter_sdxl.safetensors | 670 |

### Vídeo → `models\diffusion_models\` (1)

| Archivo | MB |
|---------|-----|
| svd_xt.safetensors | 9117 |

---

## Duplicados ignorados (9) — siguen en origen

Ya existían en ComfyUI con el mismo nombre; **no se movieron** (evita duplicar ~27 GB).

| Archivo | Ya en |
|---------|--------|
| dreamshaperXL_lightningDPMSDE.safetensors | checkpoints |
| Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors | checkpoints |
| juggernautXL_version6Rundiffusion.safetensors | checkpoints |
| epicrealism_naturalSinRC1VAE.safetensors | checkpoints |
| detail-enhancer-lora.safetensors | loras |
| xxaxix.safetensors | loras |
| ip-adapter-plus_sdxl_vit-h.safetensors | ipadapter |
| ip-adapter-plus-face_sdxl_vit-h.safetensors | ipadapter |
| ip-adapter-faceid-plusv2_sdxl_lora.safetensors | ipadapter |

---

## Sin tocar (1)

| Archivo | Motivo |
|---------|--------|
| Put Stable Diffusion checkpoints here.txt | Placeholder A1111, no es modelo |

---

## Qué queda en `D:\IA_MODELOS\models\Stable-diffusion`

Los 9 duplicados listados arriba + el `.txt`.  
**No hay checkpoints únicos pendientes** en origen.

---

## Uso en Génesis

Tras reiniciar ComfyUI (si estaba en marcha), en **Foto** / **Engine Dialog** (`local_comfyui`) deberían listarse los nuevos checkpoints vía `GET /api/engine/models`.  
LoRAs nuevos aparecen en biblioteca ComfyUI / motores que carguen `loras`.

Nada se copió al repo `genesis-studio-de-video`.

---

## Recomendación carpeta antigua

| Veredicto | Acción |
|-----------|--------|
| **NO BORRAR aún** la carpeta `D:\IA_MODELOS\models\Stable-diffusion` | Esperar 1–2 sesiones de prueba en Génesis (Foto + LoRA + IP-Adapter). |
| **Después de validar** | Puedes **borrar solo los 9 duplicados** en origen (~27 GB) — son copias redundantes. |
| **Borrar carpeta completa** | Solo cuando confirmes que ComfyUI tiene todo lo que necesitas y no usas otra app que apunte a `IA_MODELOS`. |

**NO BORRAR** `D:\IA_MODELOS\` entero sin revisar si hay otros subfolders (`loras`, `VAE`, etc.) fuera de `Stable-diffusion`.

---

## Repetir operación

```bash
cd backend
python scripts/cleanup_models_to_comfyui.py
```

Idempotente: duplicados por nombre se saltan; solo mueve lo nuevo.
