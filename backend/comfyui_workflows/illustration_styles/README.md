# Illustration Styles (ComfyUI)

Workflows para el módulo **Illustration Styles** de Génesis.

## Requisitos

1. **ComfyUI-Easy-Use** en `custom_nodes` (aporta `fooocus_styles.json`).
2. **Checkpoint SDXL** en `models/checkpoints` (editar `ckpt_name` en el JSON o vía env `GENESIS_SDXL_CHECKPOINT`).
3. ComfyUI accesible con `COMFYUI_URL` y motor Génesis en `local_comfyui`.

## Archivos

| Archivo | Uso |
|---------|-----|
| `illustration_txt2img_easy.json` | txt2img SDXL; prompts inyectados por el backend |
| `fooocus_styles.snapshot.json` | (opcional) copia local si Easy-Use no está en la ruta por defecto |

## Estilos

El catálogo UI → nombres Fooocus está en `backend/illustration_styles/catalog.json`.
La fusión de prompts replica `easy stylesSelector` en Python (`prompt_merge.py`).

## Pendientes

- `charcoal_drawing`: sin entrada clara en Fooocus (ver catálogo).
- Preprocessors lineart (controlnet-aux): fase img2img, no instalados por defecto.

## LoRA opcional (no integrado)

- `Linaqruf/sketch-style-xl-lora` — candidato SDXL; licencia revisar en HF antes de producción.
