# Plan de entrenamiento LoRA de personaje (2026-05-28)

Documento de referencia tras **Character Dataset Audit** local. No entrena automáticamente.

---

## Cuántas fotos usar

| Objetivo | Rango recomendado |
|----------|-------------------|
| Identidad mínima | 25–40 en **train_core** |
| Identidad sólida | 50–90 en **train_core** |
| Máximo útil (SDXL/Flux LoRA) | 120–150 (más → riesgo de sobreajuste) |

**validation:** 8–15 fotos que no entrenen (reservadas por el audit).

**train_optional:** reserva para subir a train_core tras revisión manual.

---

## Tipos de fotos que deberían estar

- Rostro: frontal, 3/4, perfil (sin gafas de sol en todas).
- Medio cuerpo y **cuerpo completo** (postura de pie, variedad de ángulos).
- Interior y exterior, luz suave y luz contrastada.
- Ropa distinta en varias tomas (etiqueta técnica `clothed`).
- Desnudo o ropa mínima **solo si es consentido y propio** — categoría técnica privada; revisar manualmente antes de train (el audit no infiere `nude_or_minimal_clothing` automáticamente).

## Qué suele faltar

- Perfil puro y espalda con pelo visible.
- Cuerpo entero con pies visibles.
- Escenas con iluminación distinta (no 40 fotos del mismo set).
- Expresión neutra + una expresión alternativa (no todas iguales).

---

## Riesgos del dataset

| Riesgo | Mitigación |
|--------|------------|
| Duplicados (burst) | Audit marca `duplicate_exact` / `duplicate_visual` |
| Borrosas / oscuras | `rejected` o train_optional |
| Mismo outfit 80% | Mover a optional; añadir variedad |
| Overfit a fondo | Más fondos en train_core |
| EXIF / GPS | Derivados sin EXIF en `prepared/` |

---

## Configuración sugerida (Kohya / red LoRA)

- **network_dim:** 16–32 (persona realista)
- **network_alpha:** igual a dim o dim/2
- **repeat:** 50–80 en carpeta `N_trigger` (ajustar según tamaño train_core)
- **steps:** 1500–2500 (vigilar overfit en validation)
- **resolution:** alinear con lado largo de `prepared/` (1024–1536)
- **trigger:** palabra única, sin espacios (`mi_personaje_x`)

---

## Trigger sugerido

Usar el **trigger_word** de la ficha Génesis. En captions generados: `<CHARACTER_TRIGGER>` sustituido por ese token.

---

## Pruebas de validación post-entrenamiento

1. **Retrato** — Foto, primer plano, trigger + prompt corto.
2. **Medio cuerpo** — mismas condiciones de luz que en validation.
3. **Cuerpo completo** — postura distinta a las fotos de entrenamiento.
4. **Ropa distinta** — comprobar que no memoriza un outfit.
5. **Interior / exterior** — generalización de fondo.
6. **I2V corto** — clip 2–3 s desde imagen de validation (motor local).

Si falla identidad en uno de los puntos, no subir steps: revisar train_core y duplicados.

---

## Próximo paso en Génesis

1. Ejecutar **Dataset Audit** en Personajes → Fotos y dataset.
2. Revisar `reports/character_dataset_audit.md`.
3. Aprobar lista **train_core** (edición manual de JSON si hace falta).
4. **Preparar copias** → `prepared/train_core/`.
5. Usar **Preparar dataset (train/ + captions)** o Kohya con esa carpeta.
