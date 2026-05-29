# Character Dataset Audit Pipeline (2026-05-28)

**Veredicto:** pipeline **local-only** operativo para auditoría y preparación; entrenamiento LoRA sigue vía Kohya existente.

---

## Qué se creó

| Componente | Ruta |
|------------|------|
| Módulo audit | [`backend/character_dataset_audit/`](../backend/character_dataset_audit/) |
| CLI | [`backend/scripts/run_character_dataset_audit.py`](../backend/scripts/run_character_dataset_audit.py) |
| API | `POST /api/characters/{id}/dataset-audit`, `GET .../report`, `POST .../prepare` |
| UI | [`CharacterDatasetPrepPanel.jsx`](../frontend/src/components/CharacterDatasetPrepPanel.jsx) en Personajes → Fotos y dataset |
| Plan LoRA | [`GENESIS_CHARACTER_LORA_TRAINING_PLAN_2026-05-28.md`](GENESIS_CHARACTER_LORA_TRAINING_PLAN_2026-05-28.md) |

---

## Local-only

- Análisis con **Pillow + numpy** en tu PC.
- **No** envía imágenes a Qwen, OpenAI, Claude, Gemini ni APIs cloud.
- **No** borra ni recorta originales.
- Copias derivadas en `data/datasets/characters/<slug>/prepared/` con proporción conservada y EXIF eliminado al guardar JPEG.

---

## Dependencias

| Paquete | Uso | En requirements.txt |
|---------|-----|---------------------|
| Pillow | lectura / resize | sí |
| numpy | blur, luminancia | sí |
| imagehash | no requerido | no (duplicados visuales vía average hash propio) |

No instalar dependencias pesadas (OpenCV, insightface) en esta fase.

---

## Cómo ejecutar (carpeta real)

### Desde la UI

1. Personajes → abrir ficha → **Fotos y dataset**.
2. Indicar ruta absoluta de la carpeta raíz (ej. `D:\Fotos\MiPersonaje`).
3. **Ejecutar auditoría** (límite 500 por defecto; marcar confirmación si hay más).
4. Revisar resumen y archivos en  
   `backend/data/datasets/characters/<slug>/reports/`.
5. Opcional: **Generar copias + captions** o botón **Solo preparar copias**.

### Desde CLI (prueba con pocas imágenes primero)

```bash
cd backend
python scripts/run_character_dataset_audit.py --source "D:\ruta\carpeta" --slug mi_personaje --max-images 30
python scripts/run_character_dataset_audit.py --source "D:\ruta\carpeta" --slug mi_personaje --max-images 500 --confirm-large --prepare --trigger mi_trigger
```

---

## Salidas

| Archivo | Contenido |
|---------|-----------|
| `.../reports/character_dataset_audit.json` | inventario + entradas + particiones |
| `.../reports/character_dataset_audit.md` | resumen legible |
| `.../work/audit/master_index.json` | índice de trabajo |
| `.../prepared/train_core/` | copias redimensionadas + `.txt` caption |
| `reports/character_dataset_audit.json` (repo) | resumen sin imágenes (solo metadata) |

---

## Clasificación `nude_or_minimal_clothing`

Etiqueta **técnica** prevista en el esquema; el pipeline automático deja `clothing_unknown` y `clothed` por defecto. **Revisión humana** antes de entrenar para contenido sensible/privado.

---

## Qué NO hace

- No entrena LoRA (usar Kohya / botón existente).
- No sube a cloud.
- No publica previews.
- No toca ComfyUI ni `engines.py`.

---

## Próximos pasos

1. Validar con carpeta pequeña (30–50 fotos).
2. Revisar train_core / rejected en el MD.
3. Ajustar manualmente JSON si hace falta.
4. Preparar → entrenar según plan LoRA.
5. (Futuro) detector local opcional para encuadre/rostro sin cloud.
