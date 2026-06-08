# Estado del módulo de identidad — GAUNTLET 2026-06-08

**Decisión:** **B — IDENTIDAD EXPERIMENTAL · APARCADA**

No usar como base de producción para personaje/comic multi-escena todavía.

## Qué está implementado

| Pieza | Estado técnico |
|-------|----------------|
| FaceID automático (`identity_face_auto.json`) | Implementado · local only |
| Nodo | `IPAdapterFaceID` PLUS V2 |
| Edición manual (`identity_edit.json`) | Operativa para retoques con máscara |
| Cloud / HF fallback identidad | **No** — ComfyUI OFF → 422 |

## Gauntlet — resultados

### FASE 1 — Cambiar rostro automático · **PASS**

| Campo | Valor |
|-------|-------|
| Workflow | `identity_face_auto.json` |
| node_used | `IPAdapterFaceID` |
| visible_change_score | **0.531** (umbral ≥ 0.02) |
| local_only | true |
| cloud_allowed | false |
| Output distinto de base | sí |

**Conclusión:** el cambio de rostro en **una imagen** con referencia clara **sí cambia la cara visiblemente** en condiciones controladas.

### FASE 2 — Personaje en 4 escenas (referencias / `flux_image_ref.json`) · **FAIL**

| Escena | Similitud facial vs ref | Reconocible |
|--------|-------------------------|-------------|
| Mirando a cámara | 0.16 | no |
| Sentado | 0.14 | no |
| Caminando | 0.28 | sí (1/4) |
| Cocina cotidiana | 0.18 | no |

**Criterio:** ≥ 3/4 reconocibles → **1/4** → **FAIL**

**Conclusión:** IP-Adapter PLUS genérico (`flux_image_ref.json`) **no mantiene identidad de personaje** de forma usable en varias escenas simples.

## Qué funciona hoy (uso honesto)

- **Cambiar rostro automático** en foto base + referencia de rostro, escena simple, ComfyUI ON.
- **Edición manual** con máscara para retoques puntuales.
- **Crear Fotografía** texto→imagen (MVP validado aparte).

## Qué no funciona / no garantizar

- Personaje tipo comic («Prudencio») **consistente en 3–4 escenas** con referencia única.
- Sustitución perfecta de identidad en todos los casos reales.
- Torso/cuerpo (bloqueado hasta fase posterior).
- Sin ComfyUI local.

## Tests técnicos automatizados

- `test_identity_face_auto.py` — PASS (con ComfyUI ON)
- `test_identity_edit_ab.py` — PASS (manual + torso 422 esperado)
- `gauntlet_identity_final.py` — F1 PASS · F2 FAIL

## Futuro (si se retoma)

Evaluar, sin prometer fecha:

- ReActor / FaceDetailer
- InstantID avanzado
- Workflow dedicado de personaje (no `flux_image_ref.json` genérico)
- LoRA de personaje entrenada + pipeline comic

## Referencia de commit FaceID

`bd7b354` — feat(photo): add automatic FaceID identity edit mode
