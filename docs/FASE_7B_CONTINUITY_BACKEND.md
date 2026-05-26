# FASE 7B — Continuidad backend (propuesta, no implementada en 7A)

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

## QA 7B

1. Mismo perfil → mismas seeds en dos generaciones foto.
2. Extend con perfil → backend recibe seed si está definido.
3. Jobs muestran perfil en metadatos.
