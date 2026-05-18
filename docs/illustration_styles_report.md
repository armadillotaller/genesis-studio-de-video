# Illustration Styles — informe ComfyUI / repos

Fecha: 2026-05-16

## 1. Revisión `D:\ComfyUI_Portable\ComfyUI\custom_nodes`

| Repo | Ya instalado | Licencia | Sirve para | Riesgo | Instalar |
|------|--------------|----------|------------|--------|----------|
| **ComfyUI-Easy-Use** | **SÍ** (clonado en esta sesión) | Ver repo (MIT/GPL mix en deps) | `fooocus_styles.json`, nodo `easy stylesSelector` | Medio: muchas deps | **SÍ** |
| **comfyui-controlnet-aux** | NO | Apache-2.0 | Lineart, canny, scribble preprocessors | Modelos auxiliares pesados | Opcional (`-InstallControlNetAux`) |
| **comfyui-comfysketch** | NO | MIT | Lienzo sketch, no presets Fooocus | Bajo | Opcional (`-InstallComfySketch`) |
| Fooocus_Nodes | NO | — | Duplica Easy-Use en parte | Alto (solape) | **NO** |

Otros ya presentes: WanVideoWrapper, VideoHelperSuite, KJNodes, etc. (vídeo, no ilustración SDXL).

## 2. Integración Génesis (sin monstruo paralelo)

- Catálogo: `backend/illustration_styles/catalog.json` → nombres reales en `fooocus_styles.json`.
- Fusión de prompt: misma lógica que `easy stylesSelector` en `prompt_merge.py`.
- FLUX (por defecto): enriquece prompt vía `/api/generate/flux-image` + `illustration_style_id`.
- ComfyUI SDXL (opcional): `illustration_engine=comfyui` + workflow `backend/comfyui_workflows/illustration_styles/illustration_txt2img_easy.json`.
- UI: pestaña **FLUX** del Laboratorio de imagen → grupo **Illustration Styles**.

## 3. Estilos

| Preset UI | Fooocus | Estado |
|-----------|---------|--------|
| Antique Illustration | mre-ancient-illustration | listo |
| Old Book Engraving | MK Aquatint Print, MK Calotype Print | listo |
| Pencil Sketch | Pencil Sketch Drawing | listo |
| Graphite Drawing | Pencil Sketch Drawing, sai-line art | listo |
| Charcoal Drawing | — | **pendiente** |
| Black Ink Drawing | sai-line art | listo |
| Monochrome Line Art | sai-line art | listo |
| Crosshatching | MK Halftone print | listo |
| Etching / Engraving | MK Aquatint Print, MK Bromoil Print | listo |
| Vintage Naturalist Plate | MK Herbarium | listo |
| Noir B&W Illustration | photo-film noir | listo (sesgo foto) |
| Soft Paper Sketch | Colored Pencil Art, Pencil Sketch Drawing | listo |

## 4. LoRA opcional (no integrado)

| Nombre | Licencia | Uso comercial |
|--------|----------|---------------|
| Linaqruf/sketch-style-xl-lora | openrail++ (revisar HF) | DUDA — validar antes |
| prithivMLmods/Monochrome-Pencil | flux-1-dev-non-commercial | **NO** |
| fal/Charcoal-Art-Kontext-Dev-LoRA | flux1-dev-non-commercial | **NO** |
| Datou1111/shou_xin | flux.1-dev-non-commercial | **NO** |

## 5. Prueba generación

- ComfyUI en `127.0.0.1:8188`: **no respondía** en el momento del informe.
- FLUX + estilo: usable con backend + HF_TOKEN (sin ComfyUI).
- ComfyUI SDXL: requiere checkpoint (`GENESIS_SDXL_CHECKPOINT`) y ComfyUI arrancado.

## 6. Comandos

```powershell
# Nodos (Easy-Use ya clonado si ejecutaste el script)
powershell -File scripts/Install-ComfyUI-IllustrationNodes.ps1

# API catálogo
curl http://127.0.0.1:8000/api/illustration-styles
```
