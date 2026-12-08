# Génesis — Studio de Vídeo e Imagen

Estudio local de generación con **React** (interfaz), **FastAPI** (API), **ComfyUI** (imagen/vídeo local) y **Ollama** (texto / prompts).

## Arranque rápido

1. Copia `backend/env.example` → `backend/.env` y ajusta rutas (ComfyUI, LoRAs, tokens HF).
2. Doble clic en **`Abrir-Génesis.bat`** (raíz del repo).
3. Espera el resumen de servicios al final del launcher.

| Servicio | URL | Uso |
|----------|-----|-----|
| Interfaz | http://localhost:3000 | App principal |
| API | http://127.0.0.1:8000 | Backend FastAPI |
| ComfyUI | http://127.0.0.1:8188 | Generación local (refs, escultor, privado) |
| Ollama | http://127.0.0.1:11434 | Gemma Uncensored, asistente de prompts |

## Requisitos

- **Windows** (launcher y scripts PowerShell).
- **ComfyUI** portable en `D:\ComfyUI_Portable` o `GENESIS_COMFYUI_ROOT` en `.env`.
- **Node.js** + `npm` (frontend).
- **Python 3.10+** (backend).
- **Ollama** con modelo uncensored (recomendado):

```bash
ollama pull hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M
```

## Configuración mínima (`backend/.env`)

```env
ENGINE_MODE=local_comfyui
COMFYUI_URL=http://127.0.0.1:8188
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
OLLAMA_DEFAULT_MODEL=hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M
GENESIS_COMFYUI_MAX_CONCURRENT=1
```

Documentación completa de variables: `backend/env.example`.

## Scripts útiles

| Script | Para qué |
|--------|----------|
| `scripts/Patch-ReActor-DisableNSFW.ps1` | Desactiva filtro NSFW de ReActor (cambio de rostro) |
| `scripts/Install-AgeMirrorLoras.ps1` | Instala LoRAs del espejo de edad |
| `scripts/Show-GenesisServicesStatus.ps1` | Estado Backend / UI / ComfyUI / Ollama |

## Motores de generación

- **`local_comfyui`** — ComfyUI en tu PC (recomendado para escultor, identidad, privado local).
- **`hf_space`** — Hugging Face Space para I2V/T2V cloud.
- **`mock`** — Demostración sin GPU.

- **MAGI-2 (Sand AI, API de pago)** — motor extra por petición, no sustituye a Comfy/Wan. Ver [`docs/MAGI2_API.md`](docs/MAGI2_API.md).

La cola ComfyUI (`GENESIS_COMFYUI_MAX_CONCURRENT`, por defecto **1**) evita lanzar varios trabajos pesados a la vez en la misma GPU.

## Asistente de prompts

- **Espejo de edad / asistente**: selecciona **Ollama / Gemma Uncensored** (no Gemini/Qwen si quieres sin censura).
- **Director de prompts**: motor `ollama` en `.env` (`NARRATIVE_PROMPT_ENGINE_MODE=ollama`).

## Plan de mejoras

Ver `docs/PLAN_MEJORAS_GENESIS.md` para el backlog priorizado.

## Estructura del repo

```
frontend/          React (CRA)
backend/           FastAPI + motores
  server.py        API principal
  engines.py       ComfyUI / HF / mock
  character_evolution.py   Espejo de edad
scripts/           Launcher y mantenimiento
docs/              Documentación técnica
```

## Desarrollo manual

```bash
# Backend
cd backend
python -m uvicorn server:app --reload --host 127.0.0.1 --port 8000

# Frontend
cd frontend
npm start
```

---

*Armadillo Video Studio · Génesis*
