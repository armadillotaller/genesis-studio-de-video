# Qwen-Image 2.1 uncensored — qué copiar y cuándo

Referencia viva (28 oct 2026). Space real, no DeepSite:

- https://huggingface.co/spaces/wank3r/qwen-image-2.1-uncensored-aio-loras-2
- Duplicado de `Anygork/qwen-image-2.1-uncensored-aio-loras-2`
- SDK Gradio, GPU Hugging Face **ZeroGPU A10G (24 GB)**
- Solo **fotos**. No es I2V.

El PornFlux I2V (`Tanyakhan/pornflux-i2v-6e9et`) es web estática falsa. Este no.

## Hardware

| | Space HF | Génesis ahora |
|---|---|---|
| GPU | A10G 24 GB | Quadro RTX 4000 **8 GB** |
| Modelo | Qwen-Image 2.1 UC GGUF Q4_K_M, luego BF16 en GPU | Klein 9B GGUF Q5 (editar tu foto) |
| Vídeo | No | Wan 2.2 I2V A14B GGUF |

No instalar Qwen-Image 2.1 “como ellos” en 8 GB: el transformer en BF16 no cabe.

## Modelo y LoRAs (cuando haya GPU ≥ 24 GB)

Base:

- `KasugaiSakura/Qwen-Image-2.1-Uncensored-Abenzerps-GGUF`
- Fichero: `qwen-image-2.1-UC-Q4_K_M.gguf` (~4.6 GB en disco; en el Space lo pasan a BF16)
- Compañeros: `Qwen/Qwen-Image-2.1` (VAE + text encoder)

LoRAs de **esa** arquitectura (no sirven en Klein ni en SDXL):

- Turbo 4 pasos: `Viggle/Qwen-Image-2.1-viggle-turbo` (`…-4step-lora-r64.safetensors`)
- Turbo 6 pasos: misma repo, `…-v0.2.1-6step-lora-r256.safetensors`
- Acc 4 pasos: `alibaba-pai/Qwen-Image-2.1-Fun-Acc-LoRAs`
- Realismo: `prithivMLmods/Qwen-Image-2.1-Natural-Exposure-LoRA`
- Face swap: `Alissonerdx/BFS-Best-Face-Swap`
- Detalle: `reverentelusarca/elusarcas-qwen-2.1-detail-enhancer-lora`
- Estilos: `WarmBloodAban/Qwen-Image-2.1-LoRAs`

Pipeline (diffusers, no ComfyUI en el Space): `QwenImage21Pipeline`, CFG 1.0 con turbo, prompt rewriter **fuera** de la GPU.

## Ideas que sí se pueden copiar ya (8 GB)

1. Reescritor de prompt en local (Gemma) — **hecho** (Ayúdame / Hablar en Tu foto + texto).
2. Modo rápido 4 pasos, CFG 1.0 — **hecho** (Klein Rápida).
3. Una LoRA que encaje con el motor; no mezclar SDXL en Klein — **hecho** (router).
4. Metadatos PNG (prompt, seed, LoRA) — pendiente, barato.
5. Enganche Gradio al Space — **hecho**, **opt-in** en Tu foto + texto (apagado por defecto). Nunca en privado_local.

## Enganche API (nube)

Génesis **ya** habla con Spaces para vídeo (`engines.py` → `gradio_client` → `FrameAI4687/Omni-Video-Factory`).

Para este Space de fotos:

- Cliente: `gradio_client.Client("wank3r/qwen-image-2.1-uncensored-aio-loras-2", token=HF_TOKEN)`
- Endpoint: `api_name="generate"`
- Modos útiles: `"Edit Image (1 Ref)"` (tu foto + texto) o `"Multi-Image Reference (1-6 Refs)"`
- GPU del Space: 90 s por llamada (`@gpu duration=90`), cola ZeroGPU, cuota HF
- Las fotos **salen del PC** (identidad / nudes). No usar si el perfil es solo local.

Activado solo si pulsas **Hugging Face · sale de tu PC**. Aviso en la UI. `remote_hf=true` en `/api/generate/klein-edit`. `HF_TOKEN` ayuda con la cuota.

## Cómo distinguirlo de un Space de adorno

- `sdk: gradio` (o docker) y `hardware` con GPU (zero-a10g, a100, etc.) → real.
- `sdk: static` + tag `deepsite` → escaparate, no genera.
