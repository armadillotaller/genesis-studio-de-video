# Director — arranque llama-server (:8080)

## Instalación en este equipo (2026-05-28)

| Componente | Ruta / detalle |
|------------|----------------|
| **llama-server.exe (uso recomendado)** | `D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe` |
| **Origen** | `winget install ggml.llamacpp` (paquete **ggml.llamacpp**, build **b9354**, **Vulkan** win-x64). Copia estable en `D:\AI_TOOLS\llama.cpp\`. |
| **Copia winget original** | `C:\Users\info\AppData\Local\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe\llama-server.exe` |
| **Backend GPU** | **Vulkan** (no CUDA/cuBLAS en este binario). ComfyUI sigue usando CUDA por separado. |
| **GGUF principal** | `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf` |
| **mmproj (visión)** | `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf` |

No modificar ni borrar los GGUF. Ollama permanece instalado como alternativa.

## Arrancar llama-server

**Opción A — script del repo (recomendado):**

```bat
cd /d "D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video"
Iniciar-llama-server-Gemma-HauhauCS.cmd
```

**Opción B — variable de entorno + script:**

```bat
set LLAMA_SERVER_EXE=D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe
Iniciar-llama-server-Gemma-HauhauCS.cmd
```

**Opción C — comando manual:**

```bat
"D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe" ^
  -m "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf" ^
  --mmproj "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf" ^
  --host 127.0.0.1 --port 8080 --ctx-size 8192
```

La primera carga del modelo puede tardar 10–30 s antes de que responda `:8080`.

## Verificar llama-server

1. Navegador o curl: `GET http://127.0.0.1:8080/v1/models` → HTTP 200 y modelo `Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf`.
2. Con backend en marcha: `GET http://127.0.0.1:8000/api/narrative-prompt/llama-health` → `"ok": true`.

## Backend (modo Director cerrado)

En `backend/.env`:

```env
NARRATIVE_PROMPT_ENGINE_MODE=llama_server
NARRATIVE_PROMPT_LLAMA_SERVER_URL=http://127.0.0.1:8080
NARRATIVE_PROMPT_LLAMA_MODEL=gpt-4
NARRATIVE_PROMPT_TIMEOUT_MS=420000
```

El timeout por defecto (120 s) suele ser insuficiente para este GGUF; ver `httpx.ReadTimeout` en logs si `status: error` sin mensaje.

Reiniciar uvicorn **sin** sobrescribir `NARRATIVE_PROMPT_ENGINE_MODE` en la shell (si se exporta `ollama`, ignora el `.env`).

```bat
cd backend
python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

Pruebas API: `POST /api/narrative-prompt/scene`, `image-prompt`, `video-prompt`.

## Alternativa: Ollama (modo fácil)

Si no quieres llama-server ni GGUF locales:

```env
NARRATIVE_PROMPT_ENGINE_MODE=ollama
NARRATIVE_PROMPT_BASE_URL=http://127.0.0.1:11434
```

Arrancar `ollama serve` y tener un modelo chat cargado. Director funciona sin puerto `:8080`.

## Usuario nuevo — qué instalar

| Objetivo | Instalar |
|----------|----------|
| **A) Modo fácil** | [Ollama](https://ollama.com) + modelo chat; `NARRATIVE_PROMPT_ENGINE_MODE=ollama` |
| **B) Modo GGUF avanzado (HauhauCS Gemma-4 E4B)** | Descargar los dos archivos GGUF a `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\`; instalar llama.cpp: `winget install ggml.llamacpp` o release [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp/releases) (Windows x64; Vulkan o CUDA según GPU); copiar binarios a `D:\AI_TOOLS\llama.cpp\`; arrancar con este doc; `NARRATIVE_PROMPT_ENGINE_MODE=llama_server` |

## Instalación nueva de llama.cpp (referencia)

```powershell
winget install ggml.llamacpp
```

Abrir terminal nueva, localizar binario:

```powershell
where.exe llama-server
```

Opcional: copiar a ruta fija del estudio:

```powershell
$dst = "D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64"
New-Item -ItemType Directory -Force -Path $dst
Copy-Item "$((Get-Command llama-server).Source | Split-Path -Parent)\*" $dst -Recurse -Force
```

Build **CUDA** (solo si Vulkan falla o quieres máximo rendimiento NVIDIA): descargar `llama-*-bin-win-cuda-*.zip` del release oficial y descomprimir en `D:\AI_TOOLS\llama.cpp\` (no sustituye los GGUF).
