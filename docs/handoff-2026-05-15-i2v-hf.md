# Handoff 2026-05-15 — I2V Hugging Face (Omni-Video-Factory)

## Estado cerrado hoy

- **Space:** `FrameAI4687/Omni-Video-Factory` — **apta** para I2V.
- **Bug:** el autoselect llamaba `/_generate_i2v_scenes` (solo 5 strings, sin vídeo).
- **Endpoint correcto:** `/_submit_i2v` (alternativa `/_submit_i2v_manual`).
- **Código:** `backend/engines.py` — `_pick_hf_endpoint` prioriza submit; lista negra de endpoints solo-planificación; `load_from` no pisa `hf_api_name` vacío en BD si hay `GENESIS_HF_API_NAME` / `HF_API_NAME` en `.env`.
- **Config:** `backend/.env` — `GENESIS_HF_API_NAME=/_submit_i2v` y `HF_API_NAME=/_submit_i2v`. Ver también `backend/env.example`.
- **Otros:** `backend/server.py` (`_reload_engine_from_db` en generación); parser HF + probe; docs `hf_omni_video_factory_view_api.json`, `hf_omni_i2v_endpoint_report.md`.
- **Prueba API:** job I2V neutro → `completed` con `video_url` = ruta local `.mp4` bajo `Temp\gradio\...` (salida típica de `gradio_client`).

## Mañana / seguimiento

- **Preview en navegador:** si `video_url` es ruta `C:\...`, el `<video>` del frontend puede no cargar; valorar copiar a `static/` o usar URL `https` si el Space la expone.
- Reiniciar backend tras cambios de `.env` si hace falta.
- Probar flujo completo en UI: imagen neutra + prompt `test cinematic camera movement` → Generar video.

## No tocar (acuerdo reciente)

Director, Cámara IA/fal, ComfyUI, Flux, TrainingPanel, navegación — salvo error real o ticket explícito.
