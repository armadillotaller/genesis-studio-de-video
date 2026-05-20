# Génesis Studio de Video — QA Checkpoint

**Fecha QA:** 19 de mayo de 2026  
**Última actualización:** 19 de mayo de 2026 — listo para prueba manual  
**Repo:** `D:\ARMADILLO VIDEO STUDIO\genesis-studio-de-video`  
**Estado:** **LISTO PARA PROBAR** (servicios activos, build OK, sin commit pendiente de revisión)

---

## Resumen ejecutivo

| Área | Estado |
|------|--------|
| Backend (`http://127.0.0.1:8000`) | **OK** |
| ComfyUI (`http://127.0.0.1:8188`) | **OK** (motor `local_comfyui`, GPU conectada) |
| Frontend (`http://localhost:3000`) | **OK** |
| `test_all_generators.py` | **10/10 OK** (exit 0, ~11 min) |
| `test_artist_styles.py` | **OK** (exit 0) |
| `npm run build` | **OK** (`Compiled successfully`) |
| Navegación (topbar / sidebar / volver / inicio) | **OK** |
| UI Pro Pass | **Aplicado** |
| Consola Chrome DevTools | **Pendiente** — revisión manual opcional |

---

## Tests automatizados

### `backend/scripts/test_all_generators.py`

- **Resultado:** OK — **10 OK | 0 FAIL**
- **Motor:** `local_comfyui` · ComfyUI `http://127.0.0.1:8188`
- **Pruebas:** Crear Foto, Serie (2 frames), FLUX, I2V, T2V, Extend, Escultor, Upscale 4K, Cámara IA (mock), Director prompts
- **Nota:** Director prompts marca OK si el endpoint responde; con `llama_server` sin modelo activo el `status` puede ser `error` (esperado).

### `backend/scripts/test_artist_styles.py`

- **Resultado:** OK
- Catálogo `nordic_inge_schuster`, miniaturas, `POST /generate/photo`, job completado
- `/generate/foto` ausente (404 correcto)

---

## UI Pro Pass (frontend)

Pantallas con hero band, empty states, jerarquía visual y ejemplos locales:

- Escultor, Director de prompts, Entrenar LoRA, Crear Fotografía, Efectos / ImageLab
- Personalizador (sidebar con pasos), Preview derecho / Recientes
- CharacterPanel, Cámara IA (sesiones previas)
- Colecciones de Artista (`ArtistStylePanel`)

Assets de ejemplo en `frontend/public/examples/` y miniaturas en `frontend/public/thumbnails/` (55 rutas referenciadas verificadas en disco).

---

## Navegación

- `frontend/src/lib/navigation.js` — mapa `VIEW_PARENT` y `goHome` / `goBack`
- `PageNav` en pantallas full-page (foto, efectos, upscale, personajes, escultor, cámara, director, training, artistas)
- Hub vídeo/imagen (i2v, t2v, extend, img_gen) vía sidebar y pestañas de modo

---

## Cómo probar ahora (rápido)

1. Abre en el navegador: **http://localhost:3000**
2. Comprueba el badge del motor (arriba): debe indicar **ComfyUI** conectado.
3. Si el frontend no carga, en otra terminal:
   - Backend: `cd backend` → `python -m uvicorn server:app --host 0.0.0.0 --port 8000`
   - Frontend: `cd frontend` → `npm start`
4. ComfyUI debe estar en **http://127.0.0.1:8188** (arranque habitual: `D:\ComfyUI_Portable\run_nvidia_gpu.bat`).
5. Recorre menús: **Crear Foto**, **Artistas**, **Escultor**, **Efectos**, **Personajes**, **Director** — usa **Volver** / **Inicio** en cada pantalla.
6. F12 → pestaña **Console**: anota cualquier error rojo.

**Ajustes (⚙):** motor recomendado `local_comfyui` + URL ComfyUI `http://127.0.0.1:8188`.

**Tests opcionales (terminal, desde la raíz del repo):**

```powershell
python backend/scripts/test_artist_styles.py
python backend/scripts/test_all_generators.py
```

*(El de generadores tarda ~10–12 min con GPU.)*

---

## Pendiente (opcional)

- [ ] Pase manual en Chrome DevTools (F12): abrir menús, volver, comprobar consola sin errores en runtime
- [ ] Revisión humana de `git status` y decidir qué incluir en commit (excluir `backend/static/uploads/` generados en pruebas si procede)

---

## Restricciones de este checkpoint

- **No commit** hasta revisión humana explícita
- Código congelado tras este informe salvo hotfixes acordados

---

*Checkpoint actualizado para sesión de prueba manual. Código en disco; commit pendiente de tu revisión.*
