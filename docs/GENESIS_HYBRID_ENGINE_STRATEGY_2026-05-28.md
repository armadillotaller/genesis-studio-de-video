# Génesis Studio — Estrategia híbrida de motores (2026-05-28)

**Veredicto:** **HYBRID-READY / NO CERRADO** — arquitectura y UI preparadas; generación cloud real y licencia comercial pendientes.

---

## 1. Local-first

Génesis se distribuye como **app local descargable** (Windows). El flujo por defecto usa:

- **ComfyUI local** — imagen y vídeo (Foto, FLUX, I2V, T2V, Extend, Upscale, Effects).
- **Ollama** — Director textual (modo recomendado).
- **llama-server** — Director avanzado (GGUF local).

El usuario aporta GPU, modelos y rutas. Génesis no paga GPUs en esta fase.

---

## 2. Cloud opcional (API del usuario)

Si el usuario **no tiene GPU** o quiere un modelo externo, conecta **su propio proveedor**:

- Su API key (nunca en el repo ni hardcodeada en el servidor de desarrollo compartido).
- Su base URL y modelo.
- **Él asume el coste** por llamada.

Génesis actúa como **orquestador local**; no somos SaaS ni hosting de inferencia en Fase híbrida inicial.

---

## 3. Modos de enrutamiento (conceptual)

| Modo | Comportamiento |
|------|----------------|
| **Local** | Solo motores locales (ComfyUI + Director local). |
| **Cloud** | Preferir proveedor externo configurado (cuando esté cableado). |
| **Auto** | Local si ComfyUI/Director OK; si no, sugerir cloud del usuario (futuro). |

Hoy: selector en UI marcado **Preview** — no cambia `engines.config.mode` ni motores cerrados.

---

## 4. Tipos de motor

| ID | Tipo | Uso principal | Estado en repo |
|----|------|---------------|----------------|
| `local_comfyui` | Local | Imagen / vídeo píxeles | **Real** — `engines.py` |
| `ollama` | Local | Director / texto | **Real** |
| `llama_server` | Local | Director avanzado | **Real** |
| `qwen_dashscope` | Cloud usuario | Texto, prompts, batch JSON, metadata; imagen/vídeo si el endpoint lo permite | **Preview** — registry + UI |
| `custom_api` | Cloud usuario | Endpoint OpenAI-compatible, RunPod, Replicate, fal, etc. | **Preview** |
| `hf_space` | Cloud tercero | Vídeo vía Space HF (token usuario) | **Real** — ya en Engine Dialog |

---

## 5. Qué puede ir a cloud (mapa)

### Prioridad alta (Qwen / DashScope barato — candidato #1)

- Director cloud (alternativa a Ollama).
- Expansión Story Bible.
- Generación de prompts por lote.
- Nombres de jobs, captions, metadata.
- Revisión automática de outputs (texto).
- Planificación de escenas.

### Posible según endpoint/modelo (validar coste por job antes de prometer)

- Generación de imagen.
- Generación de vídeo.

### Siempre local recomendado (hoy)

- ComfyUI workflows cerrados.
- LoRAs y checkpoints en disco del usuario.
- Export ZIP, proyectos, Review Room.

---

## 6. Qué NO se implementa en esta fase

- SaaS multiusuario, cuentas, login.
- Pagos, Stripe, créditos gestionados por Génesis.
- Cloud GPU **propio** de Armadillo (Runway-style).
- Llamadas reales a DashScope / OpenAI / RunPod desde motores de imagen/vídeo.
- Cambios en ComfyUI, workflows o lógica pesada de `engines.py`.

---

## 7. Contrato de proveedor (backend)

Ver [`backend/providers/README.md`](../backend/providers/README.md) y [`provider_registry.py`](../backend/providers/provider_registry.py).

Interfaz conceptual:

- `name`, `type`, `supports_text`, `supports_image`, `supports_video`, `supports_batch`
- `test_connection()` — placeholder seguro (sin red obligatoria)
- `estimate_cost()` — informativo
- `submit_job()` / `poll_job()` — futuro

---

## 8. Almacenamiento de secretos

- **API keys:** solo `localStorage` del navegador (`genesis_external_providers`) o config local del usuario en instalación futura (`%AppData%`).
- **Nunca** en git, `.env` de ejemplo con claves reales, ni commits.

---

## 9. Frase de producto

> **Génesis funciona localmente.**  
> **Y si quieres más potencia o modelos externos, conecta tu proveedor cloud.**

---

## 10. Roadmap inmediato (post HYBRID-READY)

1. Instalador Windows + runtime checker producto.
2. Licencia Trial / Pro Local.
3. Primer adapter real: DashScope solo para Director/texto (con key del usuario).
4. Adapters imagen/vídeo solo tras benchmark de coste.

---

## 11. Validación UI (2026-05-28)

Con frontend `:3000` + API `:8000` y `node scripts/visual_qa_full_nav.mjs`:

| Check | Resultado |
|-------|-----------|
| Navegación completa (33 vistas) | **OK** |
| Settings (`page-settings-hub`) | **OK** |
| `ExternalProvidersPanel` | **OK** |
| `StudioRuntimeChecker` | **OK** |
| Engine Dialog + proveedores externos | **OK** |
| Pantalla blanca | **No** |
| Errores consola bloqueantes | **0** |

**Hybrid-ready UI:** validado en runtime local.
