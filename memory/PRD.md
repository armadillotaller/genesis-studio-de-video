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

## What's implemented (2026-05-11)
- 3-column Komiko-style studio UI (dark default + light theme toggle)
- 3 generation panels: Img2Vid (upload + prompt + aspect ratio + resolution + duration + scenes + **LoRA picker with search & strength slider**), Text2Vid (1-4 scene multi-prompt + LoRA), Video Extend
- Engine config dialog with mode selector (mock / hf_space / local_comfyui), HF token field, ComfyUI URL field, live connectivity check, **latency badge**
- **Persistent engine config in MongoDB** (`engine_config` collection, singleton doc) — survives hot reloads
- Job queue with live stage / progress polling, queue position shown for local ComfyUI
- Gallery strip with play / download / copy prompt / delete actions
- **Real selfitcamera workflows downloaded** (`video_i2v_api.json`, `video_t2v_api.json`, `video_v2v_api.json`) in `/app/backend/workflows/`
- **Workflow injection** in `engines.py` `_generate_comfyui`:
   - Image upload to ComfyUI `/upload/image` before submitting workflow
   - Prompt injection into `CLIPTextEncode` positive nodes (preserves negatives)
   - Video file injection into `VHS_LoadVideo` for extend mode
   - LoRA injection into `LoraLoader` nodes if present
   - Seed randomisation (replaces -1/0 with random ints)
   - Polls `/history/{prompt_id}` for output video URL
- `GET /api/engine/models` lists LoRAs / Checkpoints / VAEs / IPAdapters via ComfyUI `/object_info`
- Mock engine retained for offline UI testing (simulates 5 stages over ~6s)
- Backend tests 13/13 ✅

## Connected user environment (verified 2026-05-11)
- ComfyUI 0.6.0 on Windows, PyTorch 2.9.1 + CUDA 13.0
- GPU: Quadro RTX 4000 · 8GB VRAM (7GB free) · 32GB RAM
- 194 LoRAs · 16 checkpoints · 7 VAEs (incl. `wan_2.1_vae`, `wan2.2_vae`) · 1 CLIP (`umt5_xxl_fp8_e4m3fn_scaled`)
- **10 diffusion_models** (Wan 2.2 family): t2v_high_noise_14B_fp16, t2v_low_noise_14B_fp16, ti2v_5B_fp16, animate_14B_bf16, fun_camera/control/inpaint variants
- 0 GGUF unets (selfitcamera workflows reference GGUF — solved via auto-adaptation)
- Custom nodes ✅ all present: OmniVideo Painter*, UnetLoaderGGUF, UNETLoader, VHS, rgthree, IPAdapter, ImageBatchMulti, FindPerfectResolution
- Tunnel URL (session): https://plant-trademark-industry-meters.trycloudflare.com — ephemeral, re-issue per session

## Workflow auto-adaptation (new)
`engines._adapt_unet_loaders` runs before every ComfyUI submission:
- Reads `/object_info/UNETLoader` and `/object_info/UnetLoaderGGUF` to see what the user actually has
- If a `UnetLoaderGGUF` node references a file the user doesn't have but they DO have diffusion_models, the node is rewritten:
   - `class_type: UnetLoaderGGUF` → `UNETLoader`
   - `inputs: {unet_name: ..., weight_dtype: "default"}`
   - Best match selected by filename keywords: HIGH/LOW noise, Wan 2.2, 5B preference for low-VRAM cards
- User can override via `unet_high` / `unet_low` / `unet` params (UI: "Avanzado · UNet manual" expander)

## ⚠️ VRAM caveat for the user's setup
The default auto-pick selects `wan2.2_t2v_high_noise_14B_fp16` + `wan2.2_t2v_low_noise_14B_fp16` (~28GB each). With 8GB VRAM + 32GB RAM, ComfyUI WILL offload to system RAM but generation will be SLOW (~10-30 min/clip). For faster iteration, manually pick `wan2.2_ti2v_5B_fp16.safetensors` in BOTH UNet HIGH and UNet LOW slots in the "Avanzado" section.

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
