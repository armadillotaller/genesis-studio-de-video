# FrameAI4687/Omni-Video-Factory — I2V Gradio API

- **view_api guardado:** `docs/hf_omni_video_factory_view_api.json` (JSON completo).
- **Endpoints que devuelven vídeo (`Generated video` → dict `video` + `subtitles`):**
  - `/_submit_i2v`
  - `/_submit_i2v_manual`
- **Endpoints que solo devuelven texto (5 strings, sin vídeo):**
  - `/_generate_i2v_scenes` — plan de escenas; **no** usar para generación I2V en Génesis.
- **Prueba manual (2026-05-15):** `client.predict(..., api_name='/_submit_i2v')` con PNG 320×240 y prompt neutro → tupla 5; índice 1 = `dict` con clave `video` (path `.mp4` local tras descarga en cliente).

**Config recomendada:** `GENESIS_HF_API_NAME=/_submit_i2v` (o alias `HF_API_NAME`).
