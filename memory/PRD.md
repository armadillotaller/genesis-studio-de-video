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
- 3 generation panels: Img2Vid (upload + prompt + aspect ratio chips + resolution + duration + scenes), Text2Vid (1-4 scene multi-prompt), Video Extend
- Engine config dialog with mode selector (mock / hf_space / local_comfyui), HF token field, ComfyUI URL field, live connectivity check
- Job queue with live stage / progress polling
- Gallery strip with play / download / copy prompt / delete actions
- MongoDB persistence for jobs
- Mock engine that simulates 5 stages over ~6s and returns sample videos so the full UX is exercisable without external services
- HF Space integration ready (`gradio_client.predict(api_name="/generate_i2v"...)`) — user provides HF_TOKEN
- Local ComfyUI integration ready (POST /prompt + poll /history/{id}) — user provides COMFYUI_URL and replaces workflow JSON placeholders

## Backend tests
13/13 passed (iteration_1). Engine reset to `mock` after suite.
File: `/app/backend/tests/backend_test.py`

## Prioritized backlog
### P1
- Replace placeholder workflows in `backend/workflows/*.json` with real ComfyUI export from `selfitcamera/ComfyUIVideo/workflows`
- Verify exact `api_name` strings of the HF Space (depends on Gradio app definition) — may need a `client.view_api()` step when HF_TOKEN is provided
- Stream progress over WebSocket instead of polling (smoother stage updates)

### P2
- Cancel in-flight job button (test agent noted: delete only removes record)
- Authentication (currently public)
- Persisted favorites / collections in gallery
- Custom LoRA picker per generation (UI for ComfyUI mode)
- File size limit on uploads
- Migrate from `@app.on_event` to FastAPI lifespan

### P3
- Re-generate-with-same-params button on gallery items
- Side-by-side compare two generations
- Export gallery as ZIP

## Notes for the user
- "Uncensored" generation requires the **local_comfyui** mode pointing to the user's own ComfyUI with their preferred uncensored checkpoints/LoRAs. Cloud providers (HF / fal / Sora) enforce content policy.
- The provided workflow JSON files are placeholders. To use local mode, replace them with your exported ComfyUI workflows (the **API format** version, not the regular workflow JSON).
- ComfyUI URL must be reachable from this container — use ngrok/cloudflare tunnel to expose your local ComfyUI.
