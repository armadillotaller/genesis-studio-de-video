# Motor de texto: Gemma E4B Uncensored (Ollama)

Génesis usa **Ollama** como vía recomendada para redactar y refinar prompts en local, sin censura corporativa. El modelo por defecto es **Gemma 4 E4B Uncensored** (cuantización Q4_K_M desde Hugging Face).

## Resumen rápido

| Uso | Endpoint / pantalla | Motor |
|-----|---------------------|-------|
| Refinar prompt espejo de edad | `POST /api/assistant/age-mirror-prompt` | Ollama → Gemma |
| Asistente IA (chat) | `POST /api/assistant/chat` | Ollama → Gemma |
| Director narrativo | `NARRATIVE_PROMPT_ENGINE_MODE=ollama` | Ollama → Gemma |
| Estado en UI | `GET /api/ollama/status` | — |

## Instalación

1. Instala [Ollama](https://ollama.com/download) (Windows: el launcher `Abrir-Génesis.bat` puede arrancarlo con `scripts/Start-Ollama.ps1`).
2. Descarga el modelo en una terminal:

```powershell
ollama pull hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M
```

3. Copia `backend/env.example` → `backend/.env` y confirma:

```env
OLLAMA_DEFAULT_MODEL=hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M
OLLAMA_E4B_MODEL=hf.co/HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive:Q4_K_M
NARRATIVE_PROMPT_ENGINE_MODE=ollama
```

4. Comprueba que responde:

```powershell
curl http://127.0.0.1:11434/api/tags
curl http://127.0.0.1:8000/api/ollama/status
```

## Ollama vs llama-server

| | **Ollama (recomendado)** | llama-server (legacy) |
|---|--------------------------|------------------------|
| Arranque | `ollama serve` o app de escritorio | Script manual con GGUF |
| API | `:11434` OpenAI-compatible | Puerto custom |
| Modelos | `ollama pull` + HF refs | Archivo `.gguf` local |
| Integración Génesis | Completa (`ollama_bridge.py`) | Solo si `NARRATIVE_PROMPT_ENGINE_MODE=llama_server` |
| Mantenimiento | Activo, usado por launcher | No documentado como vía principal |

**Recomendación:** usa solo Ollama. `llama-server` queda como alternativa histórica para entornos sin Ollama; no mezcles ambos modos en la misma sesión.

## Variables útiles

| Variable | Descripción |
|----------|-------------|
| `OLLAMA_HOST` | URL base (por defecto `http://127.0.0.1:11434`) |
| `OLLAMA_DEFAULT_MODEL` | Modelo chat/refinado por defecto |
| `OLLAMA_E4B_MODEL` | Alias E4B; si vacío, usa `OLLAMA_DEFAULT_MODEL` |
| `NARRATIVE_PROMPT_ENGINE_MODE` | `ollama` \| `mock` \| `llama_server` |

## Solución de problemas

- **«Ollama apagado» en la UI** — ejecuta `Abrir-Génesis.bat` o `ollama serve`.
- **Modelo no listado** — `ollama pull` con el nombre exacto del `.env`.
- **Refinado devuelve el texto español sin traducir** — Ollama no respondió; el backend hace fallback al mensaje original (revisa logs del backend).
- **Gemini / Qwen en espejo de edad** — el refinado vía nube se hace en el navegador con tu clave; el endpoint backend solo acepta `ollama` o `mock`.

## Archivos relacionados

- `backend/ollama_bridge.py` — cliente y fallbacks
- `backend/routes/ollama.py` — `/api/ollama/status`, proxy chat
- `backend/routes/assistant.py` — `/api/assistant/age-mirror-prompt`
- `frontend/src/lib/ollamaStatus.js` — banner y selector de modelo en UI
- `scripts/Start-Ollama.ps1` — arranque automático
