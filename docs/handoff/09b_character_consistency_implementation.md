# 09b · Character Consistency Implementation Manual

Manual técnico ejecutable para Cursor. Convierte el documento **09 · Character Consistency Reference Mode** en pasos de implementación concretos.

**Estado:** documentación únicamente. **No implementar** hasta orden explícita del usuario.

---

## 1. Objetivo del modo

**Character Consistency Reference Mode** mantiene la misma identidad visual de un personaje entre:

- generaciones de imagen (Crear Fotografía),
- edición posterior (Mejora IA),
- y (fase futura) clips de vídeo.

Génesis ya cubre parte del flujo con **LoRA + trigger** (modo Con personaje). Este modo añade **referencias visuales bloqueadas** (cara, outfit, seed) cuando LoRA no basta o no existe.

---

## 2. Conceptos (glosario)

| Término | Significado en Génesis |
|--------|-------------------------|
| **Trigger** | Token en prompt (`isa_person`) ligado al LoRA |
| **LoRA Pro** | `.safetensors` entrenado (Kohya) + ficha en Personajes |
| **Personaje rápido** | Ficha + refs sin entrenar; menor fidelidad |
| **Reference lock** | Imagen(es) de referencia con peso fijo en el motor |
| **Continuity profile** | Perfil persistido (seed, refs, negative) — ver FASE 7B |
| **Generation profile** | `GET /api/characters/{id}/generation-profile` |

---

## 3. Arquitectura objetivo (sin código aún)

```
Personajes (ficha + dataset + LoRA)
        │
        ▼
generation-profile ──► Crear Fotografía · modo Con personaje
        │
        ▼
[ NUEVO ] consistency-reference payload
        │
        ├── subject_ref (opcional, peso bajo si hay LoRA)
        ├── style_ref (opcional)
        ├── seed lock (opcional)
        └── continuity_profile_id (opcional, 7B)
        │
        ▼
Motor (ComfyUI / FLUX) → Galería → metadata en job
```

**Regla de producto:** en modo Con personaje, **no** usar referencia de sujeto/cara que compita con el LoRA (ya documentado en Fase 1 UI).

---

## 4. Fases de implementación (orden recomendado)

### Fase A — Contrato API (backend)

**Archivos previstos:** `backend/server.py`, `backend/continuity_metadata.py` (o módulo nuevo `character_consistency.py`).

1. Extender `GeneratePhotoRequest` (y equivalentes I2V si aplica) con campos opcionales:
   - `consistency_mode`: `"lora_only"` | `"reference_only"` | `"lora_plus_reference"`
   - `reference_face_url`: URL `/static/uploads/...`
   - `reference_weight`: float 0.0–1.0 (default 0.35 si `lora_plus_reference`)
   - `lock_seed`: int | null
2. Validar URLs solo bajo `/static/uploads/`.
3. Persistir en `job.params.consistency` junto a metadata 7B existente.
4. **No tocar** UI en esta fase; probar con curl/Postman.

**Criterio de aceptación:** job guardado con `params.consistency` completo; generación mock o ComfyUI recibe el payload.

### Fase B — Resolución desde personaje

**Archivos previstos:** `backend/server.py`, `backend/character_pipeline.py`.

1. Extender `GET /api/characters/{id}/generation-profile` con:
   - `default_reference_url` (thumbnail o mejor cara del dataset)
   - `recommended_consistency_mode`
   - `reference_weight_default`
2. Si `has_lora` → `recommended_consistency_mode: "lora_only"`.
3. Si solo referencias → `"reference_only"`.

**Criterio:** Crear Fotografía puede leer el perfil sin campos manuales extra.

### Fase C — UI mínima (Crear Fotografía)

**Archivos previstos:** `CrearFotografiaPanel.jsx`, `CharacterPicker.jsx` — **solo** si el usuario aprueba tocar esta pantalla.

1. En modo Con personaje: toggle avanzado «Bloquear referencia de identidad» (off por defecto).
2. Si on: subir o elegir una ref de pose/entorno, **no** cara duplicada.
3. Enviar `consistency_mode` en POST de generación.

**No rediseñar** tabs ni Shell.

### Fase D — Motor ComfyUI

**Archivos previstos:** `backend/engines.py`, workflow JSON en `backend/workflows/`.

1. Mapear `reference_face_url` a nodo IP-Adapter / Reference-only según workflow existente.
2. Mapear `lock_seed` a nodo KSampler.
3. Documentar en `docs/` qué checkpoint soporta referencia + LoRA simultánea.

**Criterio:** 3 samples mismo personaje, misma seed, variación solo en prompt de escena.

### Fase E — Galería y Asistente

**Archivos previstos:** `Gallery` panel, `assistant_context.py` (ya contextual).

1. Exponer `job.params.consistency` en detalle de job.
2. Asistente en `gallery`: sugerir comparar por seed/LoRA/ref (metadata si existe).

---

## 5. Reglas de negocio (obligatorias)

1. **LoRA vs referencia de cara:** en `lora_only`, prohibir `reference_face_url` de sujeto (400 o warning).
2. **Dataset:** referencias deben salir de fotos consentidas del personaje; no URLs externas arbitrarias.
3. **Local only** para entrenamiento y refs de identidad (sin subir dataset a cloud en este modo).
4. **Idempotencia:** re-registrar personaje no duplica perfiles de consistencia.
5. **Fallback:** si ComfyUI no soporta ref+LoRA, degradar a `lora_only` y log claro.

---

## 6. Pruebas manuales (checklist Cursor)

| # | Escenario | Resultado esperado |
|---|-----------|-------------------|
| 1 | Isa + modo Con personaje + sin ref sujeto | Identidad vía LoRA/trigger |
| 2 | Personaje sin LoRA + reference_only | Aproximación por ref (peor que LoRA) |
| 3 | Misma seed, dos prompts de escena | Misma cara, distinto fondo |
| 4 | Galería muestra metadata consistency | Usuario ve modo y pesos |
| 5 | Asistente en Personajes pregunta «no se parece» | Respuesta alineada con doc 09b |

---

## 7. Qué NO hacer en la primera implementación

- No IP-Adapter masivo ni modelos nuevos sin permiso.
- No character sheet automático por IA.
- No BookFactory, vídeo largo, ni Director Visual IA completo.
- No sustituir el Asistente canónico (`AssistantTripleMenu`).
- No mover datasets ni carpetas de entrenamiento.

---

## 8. Dependencias con documentos existentes

| Doc | Relación |
|-----|----------|
| **09** Character Consistency Reference Mode | Especificación de producto (referencia) |
| **FASE 7B** `docs/FASE_7B_CONTINUITY_BACKEND.md` | `continuity_profile_id`, seed en jobs |
| **Fase 1 Crear Fotografía** | Modo Con personaje, `generation-profile` |
| **GENESIS_CHARACTER_LORA_TRAINING_PLAN** | Calidad dataset / trigger / validation |

---

## 9. Entregables por PR (cuando se implemente)

1. PR-A: API + persistencia job (sin UI).
2. PR-B: `generation-profile` extendido.
3. PR-C: UI toggle avanzado (opcional, aprobación humana).
4. PR-D: ComfyUI workflow + 3 samples Isa.
5. PR-E: Galería metadata + asistente (si falta).

Cada PR: build frontend, backend arranca, sin mezclar dataset ni entrenamiento en el mismo commit.

---

## 10. STOP

Este archivo es **solo manual**. No ejecutar fases hasta orden **GO** del usuario.
