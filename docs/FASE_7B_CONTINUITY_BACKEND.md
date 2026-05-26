# FASE 7B — Continuidad backend (implementado)

> Checkpoint frontend: tag `genesis-continuity-frontend-engine-2026-05-26` @ e9fbf1c

## Objetivo

Persistir y aplicar locks de continuidad en el servidor, no solo en el texto del prompt.

## Gaps que el frontend no puede cerrar solo

| Campo | Estado 7A | Propuesta 7B |
|-------|-----------|--------------|
| `seed` | Texto en narrative / goal / extend prompt | Campo `seed: int` en `GeneratePhotoRequest`, `GenerateI2VRequest`, `GenerateExtendRequest`; pasar a FLUX/Comfy |
| `continuity_profile_id` | Solo localStorage | Opcional en payloads para trazabilidad en jobs y galería |
| `referenceImageUrl` | `style_refs[]` en foto | También `subject_refs` si la ref es identidad; peso configurable |
| `negativeNotes` | Fusionado en `painting_negative_prompt` (foto) | Campo `continuity_negative` en vídeo/extend si el motor lo soporta aparte del prompt |
| Director | Solo prefill UI hacia Llama | Endpoint podría inyectar system context con perfil si `continuity_profile_id` presente |

## Cambios API sugeridos (compatibles)

```python
# GeneratePhotoRequest — campos opcionales nuevos
continuity_profile_id: str = ""
continuity_seed: int | None = None
```

Sin romper clientes antiguos: todos opcionales con default vacío.

## Jobs / historial

- Guardar `continuity_profile_id` y nombre en `params` del job para filtrar en Gallery.
- No requiere nueva página.

## ComfyUI / workflows

- Fuera de alcance 7B inicial: seed y ref deben mapearse en `engines.py` cuando se elija motor.

## Implementación 7B (hecho)

- Request opcional: campos `continuity_*` en `GeneratePhotoRequest`, `GenerateI2VRequest`, `GenerateT2VRequest`, `GenerateExtendRequest`.
- Persistencia: `params.continuity` en Mongo job (`profile_id`, `profile_name`, `locks`, `seed`, `reference_url`, `negative_notes`).
- Helper: `backend/continuity_metadata.py` — extrae y elimina claves planas antes del motor.
- Frontend: `buildContinuityJobMetadata()` + merge en `submitPhoto` / `submit(extend)` cuando hay prefill activo.
- Gallery / Export: sufijo `continuidad: Nombre` en metadatos.

## FASE 7C (pendiente)

1. Aplicar `params.continuity.seed` en FLUX/Comfy (`engines.py`, `_randomize_seeds`).
2. `subject_refs` automático desde `reference_url` con peso.
3. Director: inyectar perfil en contexto Llama server-side.
4. Filtro Gallery por `profile_id`.
5. Export ZIP con JSON de continuidad por job.

## QA 7B

1. Generación sin continuidad — payloads sin campos `continuity_*`.
2. Foto/Extend con perfil aplicado — POST incluye metadata; job.params.continuity presente.
3. Jobs antiguos — sin `params.continuity`, UI no rompe.
