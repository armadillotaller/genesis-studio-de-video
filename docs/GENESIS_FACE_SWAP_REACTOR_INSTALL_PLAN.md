# Plan de instalación — ComfyUI-ReActor (FACE-SWAP-REAL)

**Fecha:** 2026-06-08  
**Proyecto:** `D:/ARMADILLO VIDEO STUDIO/genesis-studio-de-video`  
**ComfyUI:** `D:/ComfyUI_Portable/ComfyUI/`  
**Python:** `D:/ComfyUI_Portable/python_embeded/python.exe`

## Objetivo

Integrar **ReActor** como motor principal de cambio de rostro (face swap real), sin cloud, sin HF fallback.

## Estado pre-instalación (FASE 0–1)

| Check | Resultado |
|-------|-----------|
| Repo Génesis | Limpio salvo `genesis_private_local_link_dryrun_report.json` (no relacionado) |
| ComfyUI :8188 | OK (`system_stats` responde) |
| ReActor en `custom_nodes` | **NO** instalado |
| Nodos ReActor en `/object_info` | **NINGUNO** |
| InstantID (Easy-Use) | `easy instantIDApply` presente |
| FaceDetailer (Impact-Pack) | **NO** instalado |
| IPAdapterFaceID | Presente (ComfyUI_IPAdapter_plus) |

## Qué se instalará

| Componente | Ruta |
|------------|------|
| Custom node | `D:/ComfyUI_Portable/ComfyUI/custom_nodes/ComfyUI-ReActor` |
| Origen | `git clone https://github.com/Gourieff/ComfyUI-ReActor.git` |
| Dependencias | `python_embeded -m pip install -r requirements.txt` (o `install.bat` del repo) |
| Modelo swap (mínimo) | `inswapper_128.onnx` → `ComfyUI/models/insightface/` (descarga automática en install o manual HF dataset ReActor) |

## Candidatos de apoyo (NO instalar en esta fase salvo bloqueo)

- `ComfyUI_InstantID` — ya parcial vía Easy-Use
- `ComfyUI-Impact-Pack` — FaceDetailer (futuro)

## Cómo revertir

```powershell
# 1. Parar ComfyUI
taskkill /F /IM python.exe  # solo si es el proceso ComfyUI portable

# 2. Eliminar nodo
Remove-Item -Recurse -Force "D:\ComfyUI_Portable\ComfyUI\custom_nodes\ComfyUI-ReActor"

# 3. (Opcional) Desinstalar pip packages añadidos por ReActor — solo si causan conflicto
# Revisar requirements.txt del repo antes de pip uninstall

# 4. Reiniciar ComfyUI
D:\ComfyUI_Portable\run_nvidia_gpu.bat
```

Génesis: eliminar `identity_face_reactor.json`, endpoint `/generate/identity-face-swap`, y selector ReActor en UI (commits locales sin push).

## Riesgos

| Riesgo | Mitigación |
|--------|------------|
| Conflicto numpy/opencv/insightface | Instalar solo `requirements.txt` ReActor; documentar error; STOP si ComfyUI no arranca |
| VRAM en Quadro RTX 4000 8GB | Workflow sin restore pesado por defecto; inswapper_128 |
| NSFW detector ReActor | Usar imágenes neutras en pruebas; detector integrado en nodo |
| Modelos faltantes | Verificar `inswapper_128.onnx` antes de declarar operativo |

## Reglas de producto

- `local_only = true`, `cloud_allowed = false`
- ComfyUI OFF → HTTP 422
- ReActor ausente → 422 claro, **sin** fallback silencioso a IPAdapterFaceID
- Output ≈ base → `face_swap_no_visible_change`

## NO hacer

- NO push
- NO cloud / HF / OpenAI / Stability / Replicate
- NO instalar Impact-Pack + InstantID + ReActor a la vez sin necesidad

## Siguiente paso tras install

1. Reiniciar ComfyUI  
2. `python backend/scripts/check_comfyui_faceswap_nodes.py`  
3. Workflow `backend/workflows/identity_face_reactor.json`  
4. API `POST /api/generate/identity-face-swap`  
5. Pruebas neutras A–E
