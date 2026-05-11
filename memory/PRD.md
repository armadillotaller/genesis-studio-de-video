# Génesis — Omni-Video-Factory Studio

## Original problem statement
> Omni-Video-Factory  https://huggingface.co/spaces/FrameAI4687/Omni-Video-Factory  https://github.com/selfitcamera/ComfyUIVideo

User wants a Komiko-style image-to-video / text-to-video AI tool ("Génesis") inspired by Omni-Video-Factory, plugged into a dual backend: HuggingFace Space (gradio_client) for quick prototyping AND a Local ComfyUI server with the user's own LoRAs/motion modules for production with uncensored content.

## Tech stack
- Backend: FastAPI + MongoDB (Motor) + httpx + gradio_client
- Frontend: React 19 + Tailwind + lucide-react (Outfit / Manrope / JetBrains Mono fonts)
- Engines: `mock` (default placeholder), `hf_space` (gradio_client → FrameAI4687/Omni-Video-Factory), `local_comfyui` (HTTP API to user's ComfyUI URL)

## Architecture
```
Frontend (React, port 3000)
  ├── 3-column layout: left nav | center canvas | right controls
  ├── Tabs: Img→Video, Texto→Video, Extender
  ├── Engine badge with config dialog (mode + HF token + ComfyUI URL)
  ├── Live progress bar with stage updates
  ├── Bottom gallery strip with play / download / delete / copy prompt
  └── Dark / Light theme toggle (persisted in localStorage)

Backend (FastAPI, port 8001)
  ├── /api/engine/{status,config}      → runtime engine selection
  ├── /api/upload                       → image / video upload to /static/uploads
  ├── /api/generate/{i2v,t2v,extend}    → create job + run in BackgroundTask
  ├── /api/jobs[/{id}]                  → list / poll / delete
  └── engines.py                        → mock | hf_space | local_comfyui
       ├─ hf_space uses gradio_client.predict() on FrameAI4687/Omni-Video-Factory
       └─ local_comfyui POSTs workflow JSON to /prompt, polls /history/{id}

ComfyUI workflows live in backend/workflows/{i2v,t2v,extend}.json — placeholders the
user must replace with their own (with LoRAs / AnimateDiff / SVD-XT etc.)
```

## What's implemented (2026-05-11) — v2 (WanVideoWrapper-based)
- 3-column Komiko-style studio UI (dark default + light theme toggle)
- 3 generation panels: Img2Vid (upload + prompt + LoRA picker + UNet override), Text2Vid (multi-scene + LoRA + UNet override), Video Extend (VACE movement-clone)
- Engine config dialog with mode selector + connectivity check + latency badge
- **Persistent engine config in MongoDB**
- Job queue with live stage / progress polling + queue position
- Gallery strip with play / download / copy prompt / delete
- **Three NEW workflows built for Kijai's `ComfyUI-WanVideoWrapper`** (`i2v.json`, `t2v.json`, `extend.json`):
   - `WanVideoModelLoader` + `WanVideoBlockSwap` (blocks_to_swap=20 for 8GB VRAM)
   - `WanVideoVAELoader` (wan2.2_vae)
   - `LoadWanVideoT5TextEncoder` (umt5_xxl_fp8)
   - `WanVideoTextEncode` (positive + sensible negative defaults)
   - `WanVideoImageToVideoEncode` / `WanVideoEmptyEmbeds` / `WanVideoVACEEncode`
   - `WanVideoSampler` (unipc, 20 steps, cfg 6.0, shift 5.0)
   - `WanVideoDecode` with tiling enabled
   - `VHS_VideoCombine` → MP4 h264 yuv420p crf 19
   - `WanVideoLoraSelectMulti` chained into the model loader (up to 5 LoRAs)
- New injection helpers in `engines.py`:
   - `_inject_resolution` maps UI (aspect ratio + short side + seconds) → width/height/num_frames (Wan-native, multiples of 16)
   - `_inject_model` overrides `WanVideoModelLoader.model` from `unet`/`unet_high` param
   - `_inject_loras` fills `WanVideoLoraSelectMulti` (up to 5 LoRAs) or falls back to legacy `LoraLoader`
   - `_inject_prompts` now targets both `WanVideoTextEncode.positive_prompt` AND legacy `CLIPTextEncode`
- `_adapt_unet_loaders` kept as legacy fallback (still handles selfitcamera GGUF workflows if reinstalled)
- **Workflows validated against the live ComfyUI**: t2v.json and i2v.json submitted via `/prompt` → HTTP 200 + valid prompt_id (cancelled immediately to free GPU). extend.json structural validation pending an MP4 upload.

## Connected user environment (verified 2026-05-11, second run)
- ComfyUI 0.6.0 on Windows · PyTorch 2.9.1+cu130
- GPU: Quadro RTX 4000 8GB · 32GB RAM
- **Custom nodes (7 packages, 218 nodes)**:
   - ComfyUI-WanVideoWrapper (142 nodes — main engine)
   - ComfyUI-VideoHelperSuite (40 — video I/O)
   - ComfyUI-SAM3DBody / SAM3DObjects (29 — 3D mocap & objects)
   - ComfyUI-Ovi (5 — audio+video sync)
   - simple_lora_selector, websocket_image_save
- Models: 194 LoRAs, 10 diffusion_models (Wan 2.2 family incl. ti2v_5B_fp16, t2v 14B high/low noise, animate, fun_camera/control/inpaint), 7 VAEs, 1 CLIP (umt5_xxl_fp8)
- Tunnel: https://plant-trademark-industry-meters.trycloudflare.com (Cloudflare quick tunnel — ephemeral)

## Backlog (prioritized)
### P1 (next iteration)
- Actually verify a real generation succeeds against user's ComfyUI once they download a GGUF model
- Better resolution-to-model auto-mapping (since 8GB → 480p only)
- Workflow auto-detection (which `class_type` to substitute if model missing)

### P2 (significant features — separate workstreams)
- **Story Narrator**: LLM (Gemini/GPT) that splits a long story into N scene prompts → would need integration with Emergent LLM key
- **Frame-stitching multi-clip**: take last frames of clip A → seed clip B (requires server-side ffmpeg + extension of extend workflow)
- **IPAdapter face slot**: upload 3-10 reference images → inject into IPAdapter nodes for character consistency
- **TTS + lip-sync**: Edge-TTS / XTTS for voiceover + SadTalker/Wav2Lip muxing — would need additional Python deps + GPU on user's side
- **Preset shelf**: save (prompt + LoRA + seed) tuples as reusable recipes
- **Cancel running job** (cleans queue on ComfyUI side)
- Migrate from `@app.on_event` to FastAPI lifespan

## Notes for the user
- "Uncensored" generation requires the **local_comfyui** mode pointing to the user's own ComfyUI with their preferred uncensored checkpoints/LoRAs. Cloud providers (HF / fal / Sora) enforce content policy.
- The provided workflow JSON files are placeholders. To use local mode, replace them with your exported ComfyUI workflows (the **API format** version, not the regular workflow JSON).
- ComfyUI URL must be reachable from this container — use ngrok/cloudflare tunnel to expose your local ComfyUI.
