# Director — arranque llama-server (:8080)

## Estado en este equipo (2026-05-27)

- **GGUF + mmproj:** presentes en `D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\`
- **llama-server.exe:** **no encontrado** en PATH ni rutas habituales (`D:\llama.cpp\build\bin\...`)
- **Ollama:** instalado (`ollama 0.24.0`), API `http://127.0.0.1:11434` operativa

## Arrancar llama-server (cuando exista el binario)

```bat
set LLAMA_SERVER_EXE=D:\ruta\a\llama-server.exe
Iniciar-llama-server-Gemma-HauhauCS.cmd
```

Comando manual:

```bat
llama-server -m "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q5_K_P.gguf" ^
  --mmproj "D:\AI_MODELS\HauhauCS\Gemma4E4B-Aggressive\mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf" ^
  --host 127.0.0.1 --port 8080 --ctx-size 8192
```

Backend:

```env
NARRATIVE_PROMPT_ENGINE_MODE=llama_server
NARRATIVE_PROMPT_LLAMA_SERVER_URL=http://127.0.0.1:8080
```

Comprobar: `GET http://127.0.0.1:8080/v1/models` y `GET /api/narrative-prompt/llama-health`

## Alternativa operativa (sin llama-server)

```env
NARRATIVE_PROMPT_ENGINE_MODE=ollama
```

Reiniciar backend. Director scene / image-prompt / video-prompt probados OK con Ollama.
