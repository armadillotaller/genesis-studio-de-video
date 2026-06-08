# FaceID automático — dependencias locales (FACEID-1)

## Backend Génesis (`backend/requirements.txt`)

| Paquete | Uso |
|---------|-----|
| `opencv-python-headless` | Detección de rostro / máscara automática (fallback Haar). **Sí, necesario en el backend.** |

El backend **no** ejecuta `IPAdapterFaceID` ni InsightFace directamente. Llama a ComfyUI y, para validar referencias, invoca un helper en el Python embebido de ComfyUI.

## ComfyUI (`D:/ComfyUI_Portable/python_embeded`)

FaceID PLUS V2 en runtime requiere, en el **Python de ComfyUI** (no en el venv del backend):

```text
pip install insightface onnxruntime-gpu
```

Modelos en disco (`ComfyUI/models/`):

| Archivo | Carpeta | Notas |
|---------|---------|-------|
| `ip-adapter-faceid-plusv2_sdxl.bin` | `ipadapter/` | Modelo base FaceID (no solo LoRA) |
| `ip-adapter-faceid-plusv2_sdxl_lora.safetensors` | `loras/` | ComfyUI IPAdapter busca la LoRA en `loras/`, no en `ipadapter/` |

Nodos custom: `ComfyUI_IPAdapter_plus` (`IPAdapterFaceID`, `IPAdapterUnifiedLoaderFaceID`, `IPAdapterInsightFaceLoader`).

## Regla de producto

- `local_only = true`, `cloud_allowed = false`
- ComfyUI OFF → HTTP **422** (`identity_face_auto_requires_comfyui`), sin fallback cloud/HF.
