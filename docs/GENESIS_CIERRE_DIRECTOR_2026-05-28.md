# Cierre Director — Ollama + llama-server (2026-05-28)

**HEAD:** `2f3fec7` · **Rama:** `main`

## Veredicto

| Ámbito | Estado |
|--------|--------|
| **Director (cierre estricto)** | **CERRADO** |
| **Selector UI** | OK — panel Director + diálogo Motor |
| **Ollama** | OK — scene / image-prompt / video-prompt |
| **llama-server :8080** | OK — mismos tres endpoints (latencia ~1.5–3 min) |

## Runtime instalado

| Componente | Valor |
|------------|--------|
| llama-server.exe | `D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe` |
| Origen | `winget install ggml.llamacpp` (Vulkan b9354) |
| GGUF | `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\` (Q5_K_P + mmproj f16) |
| API detección | `GET /api/narrative-prompt/runtimes` |
| Cambio motor | `POST /api/narrative-prompt/engine` |

## Recheck closure (2026-05-28)

`python backend/scripts/recheck_closure_director_camera_sculptor.py` → **9/9 OK**

Incluye: `:8080/v1/models`, llama-health, Director scene/image/video (llama_server), Sculptor máscara, Camera IA mock.

## Validación dual-motor

`python backend/scripts/validate_director_both_engines.py` → **6/6 OK**

## Servicios (último pase)

| Puerto | Servicio |
|--------|----------|
| 3000 | Frontend OK |
| 8000 | Backend OK (`local_comfyui`) |
| 8188 | ComfyUI OK (CUDA) |
| 8080 | llama-server OK |
| 11434 | Ollama OK |

## Recheck runtime global (2026-05-28)

`python backend/scripts/recheck_runtime_post_qa.py` → **13/13 OK**

Incluye: upscale `image_url`, extend `i2v_last_frame_concat`, Director scene (llama_server), Effects multipart, Sculptor, Camera IA.

Artefacto: `docs/GENESIS_RECHECK_RUNTIME_2026-05-28.json`

## Nota sobre QA nocturna anterior

El informe `GENESIS_FULL_QA_REPORT_2026-05-27.md` quedó en **NO CERRADO** por Director sin llama-server. Ese bloque queda **superado** con los commits `00e5937`, `64a6aa9`, `2f3fec7`.

## Uso en la app

1. Director → **Motor Director** → Ollama (recomendado) o llama-server.
2. GGUF: `Iniciar-llama-server-Gemma-HauhauCS.cmd` antes de usar llama-server.
3. Guía: `docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md`
