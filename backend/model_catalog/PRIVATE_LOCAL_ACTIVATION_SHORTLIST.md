# Shortlist privado/local — activación mínima

**Política:** 1 checkpoint SDXL + 7 LoRAs SDXL. Sin Pony / SD1.5 / Wan / FLUX.  
**Método preferido:** enlace simbólico (0 GB duplicados). Hardlink para LoRAs <50 MB.

## A. Checkpoint recomendado

| Campo | Valor |
|-------|-------|
| Nombre | `Explicito_CocksXL_Tgirls_and_Males.safetensors` |
| Origen | `backend/data/loras/library/nude/` |
| Tamaño | ~6.94 GB |
| Familia | SDXL |
| Compatible workflow actual | Sí |
| Ya en ComfyUI | No |
| Destino | `D:/ComfyUI_Portable/ComfyUI/models/checkpoints/` |
| Recomendar | **Sí** — keyword `cocksxl` para routing `privado_local` |

## B. LoRAs recomendadas (7)

| # | Archivo | MB | Familia | En ComfyUI | Recomendar |
|---|---------|-----|---------|------------|------------|
| 1 | `Explicito_POV_Squatting_Cowgirl_LoRA_1_MB.safetensors` | 0.9 | SDXL | No | Sí (pov) |
| 2 | `Explicito_Japanese_JAV_magazine_cover_NSFW.safetensors` | 228.5 | SDXL | No | Sí (nsfw) |
| 3 | `Explicito_Prominent_Nipples.safetensors` | 228.5 | SDXL | No | Sí |
| 4 | `Explicito_Airtight_Interracial_BBC_Gangbang_airtightintrrcl.safetensors` | 311.6 | SDXL | No | Sí |
| 5 | `Explicito_Amorous_Lesbian_Kisses.safetensors` | 153.5 | SDXL | No | Sí |
| 6 | `Explicito_BBCBlow_XL.safetensors` | 57.4 | SDXL | No | Sí |
| 7 | `Explicito_Realistic_Cameltoe_Vision_XL.safetensors` | 7.0 | SDXL | No | Sí |

## Ya visibles en ComfyUI (no reactivar)

- `xxlustifySDXLNSFW_oltINPAINTING.safetensors` (en `loras/`, 6.4 GB — no cuenta como checkpoint)
- `XXXNsfwPovAllInOneLoraSdxl-000009.safetensors`
- `XXXNsfwPovAllInOneLoraSdxl-000009-fooocus.safetensors`
- `xxSDXL_Sevenof9_5th_NSFW_32.safetensors`

## Totales si se aplica shortlist

- Archivos nuevos: **8**
- Tamaño referenciado: **~7.76 GB**
- Con symlink: **0 GB** duplicados
- Con copia: **~7.76 GB** adicionales (no recomendado)

## Comando dry-run

```powershell
powershell -ExecutionPolicy Bypass -File scripts/activate-private-local-assets.ps1 -DryRun
```

## Comando aplicar (humano, después)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/activate-private-local-assets.ps1 -Apply
```

Si symlink falla por permisos:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/activate-private-local-assets.ps1 -Apply -UseHardLink
```
