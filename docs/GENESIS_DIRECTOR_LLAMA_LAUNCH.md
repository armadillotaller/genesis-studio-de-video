# Director — motores de texto (Ollama + llama-server)

## Resumen

| Motor | Uso | ¿Descarga modelos? |
|-------|-----|-------------------|
| **Ollama** (recomendado) | Fácil: `ollama pull`, chat local | **Sí** — Ollama gestiona modelos |
| **llama-server** (avanzado) | GGUF HauhauCS Gemma-4 E4B en `:8080` | **No** — tú colocas los `.gguf` en disco |

## Cambiar motor en la app

1. Abre **Director de prompts** → bloque **Motor Director** (selector con estado).
2. O abre **Configuración → Motor de generación** → sección **Motor Director** al final del diálogo.
3. Pulsa **Ollama (recomendado)** o **llama-server GGUF (avanzado)** → **Usar este motor** (se guarda en `backend/data/narrative_engine_config.json`).
4. **Probar conexión** comprueba Ollama (`:11434`) o llama-server (`:8080`).
5. **Instalar llama.cpp** abre el release oficial en GitHub.

API equivalente:

- `GET /api/narrative-prompt/runtimes` — detección completa
- `POST /api/narrative-prompt/engine` — `{"engine_mode":"ollama"|"llama_server"}`

## Comprobar health

| Motor | Comprobación |
|-------|----------------|
| Ollama | `GET http://127.0.0.1:11434/api/tags` · `GET /api/narrative/ollama-health` |
| llama-server | `GET http://127.0.0.1:8080/v1/models` · `GET /api/narrative-prompt/llama-health` |

En la UI, el banner bajo el selector muestra **conectado / apagado**.

---

## Opción A — Ollama (recomendado)

1. Instalar [Ollama](https://ollama.com) y ejecutar `ollama serve`.
2. Descargar un modelo chat, p. ej. `ollama pull llama3.2`.
3. En la app, elegir **Ollama** en el selector (o en `backend/.env`):

```env
NARRATIVE_PROMPT_ENGINE_MODE=ollama
NARRATIVE_PROMPT_BASE_URL=http://127.0.0.1:11434
```

Director **no necesita** puerto `:8080`.

---

## Opción B — llama-server GGUF (avanzado)

### Instalación en este equipo (2026-05-28)

| Componente | Ruta / detalle |
|------------|----------------|
| **llama-server.exe** | `D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe` |
| **Origen** | `winget install ggml.llamacpp` (build **b9354**, **Vulkan** win-x64) |
| **Winget original** | `C:\Users\info\AppData\Local\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe\llama-server.exe` |
| **Inferencia** | **Vulkan** (ComfyUI sigue en CUDA aparte) |
| **GGUF** | `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf` |
| **mmproj** | `...\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf` |

No borrar GGUF ni Ollama.

### Instalar llama-server (usuario nuevo)

```powershell
winget install ggml.llamacpp
# Terminal nueva:
where.exe llama-server
```

O descargar ZIP Windows x64 desde [ggml-org/llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) y descomprimir en `D:\AI_TOOLS\llama.cpp\`.

### Arrancar HauhauCS

```bat
cd /d "D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video"
Iniciar-llama-server-Gemma-HauhauCS.cmd
```

Comando manual:

```bat
"D:\AI_TOOLS\llama.cpp\b9354-win-vulkan-x64\llama-server.exe" ^
  -m "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf" ^
  --mmproj "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf" ^
  --host 127.0.0.1 --port 8080 --ctx-size 8192
```

Primera carga: 10–30 s hasta que responda `:8080`.

### Backend

```env
NARRATIVE_PROMPT_ENGINE_MODE=llama_server
NARRATIVE_PROMPT_LLAMA_SERVER_URL=http://127.0.0.1:8080
NARRATIVE_PROMPT_LLAMA_MODEL=gpt-4
NARRATIVE_PROMPT_TIMEOUT_MS=420000
```

`scene` puede tardar ~5 min en este GGUF; no bajar el timeout por debajo de 300 s.

### Si llama-server no está instalado

La app muestra **no instalado** en el selector. Director sigue funcionando con **Ollama** sin bloquear el flujo.

---

## Rutas que busca el backend

`llama-server.exe` en (orden):

- `LLAMA_SERVER_EXE` (variable de entorno)
- `D:\AI_TOOLS\llama.cpp\` (y subcarpetas)
- `D:\ARMADILLO VIDEO STUDIO\tools\llama.cpp\`
- WinGet / PATH (`where llama-server`)
- Opcional: `GET /api/narrative-prompt/runtimes?deep_scan=true` (búsqueda en C/D/E/F, lenta)
