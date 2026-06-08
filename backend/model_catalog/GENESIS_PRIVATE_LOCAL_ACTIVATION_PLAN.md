# Génesis — Plan de activación privado/local

## Diagnóstico: catálogo vs runtime

| Capa | Qué hace | Estado |
|------|----------|--------|
| **Biblioteca Génesis** | Almacena 300+ assets en `backend/data/loras/library/` | Hecho |
| **Catálogo / auditoría** | Inventaria, clasifica, documenta | Hecho |
| **Routing `privado_local`** | Elige checkpoint/LoRA por keywords en listas ComfyUI | Hecho |
| **Runtime ComfyUI** | Solo carga `D:/ComfyUI_Portable/ComfyUI/models/` | **Gap** |

**Conclusión:** El material existe; ComfyUI no lo ve hasta enlazarlo/copiarlo a `models/checkpoints` o `models/loras`.

## Arquitectura de rutas

### Biblioteca Génesis (inventario, no runtime)

- `backend/data/loras/library/nude/` — 176 `Explicito_*`
- `backend/data/loras/library/estilos/` — estilos foto/arte
- `backend/data/loras/library/artistas/` — referencias artista
- `backend/data/loras/library/_POR_CLASIFICAR/` — pendientes

### ComfyUI runtime (generación real)

- `D:/ComfyUI_Portable/ComfyUI/models/checkpoints/` — 15 checkpoints (ninguno adulto por nombre)
- `D:/ComfyUI_Portable/ComfyUI/models/loras/` — 19 LoRAs (4–5 adultas ya)
- `D:/ComfyUI_Portable/ComfyUI/models/ipadapter/` — FaceID / IP-Adapter

## Visibles hoy en ComfyUI

**Checkpoints:** Juggernaut XL, EpicRealism, RealVis, DreamShaper, etc. (generales)  
**LoRAs adulto:** lustify, XXXNsfwPovAllInOne, Sevenof9  
**Checkpoint adulto dedicado:** ninguno en `checkpoints/`

## En library pero no visibles

- ~127 `Explicito_*` SDXL en `library/nude/`
- Checkpoints NSFW de 6+ GB (`Explicito_CocksXL…`, etc.)

## Shortlist mínima (activación controlada)

Ver `PRIVATE_LOCAL_ACTIVATION_SHORTLIST.md` y `private_local_activation_shortlist.json`.

- **1 checkpoint:** `Explicito_CocksXL_Tgirls_and_Males.safetensors` → `models/checkpoints/`
- **7 LoRAs:** POV, NSFW, anatomía, escenas — → `models/loras/`

## Scripts creados

| Script | Rol |
|--------|-----|
| `scripts/link-private-local-assets-to-comfyui.ps1` | Motor: dry-run / apply, reporte JSON |
| `scripts/activate-private-local-assets.ps1` | Wrapper operativo (delega en link script) |

**Por defecto:** `-DryRun` — no mueve, no borra, no copia.

## Verificación post-apply (humano)

1. Reiniciar ComfyUI
2. `GET /api/engine/status` y `/api/engine/identity-edit-preview`
3. Confirmar:
   - `privado_local_available: true`
   - `loras_available: true` / `lora_count` aumentado
   - Warning “Sin checkpoint adulto” desaparece si `Explicito_CocksXL` está en checkpoints
4. Opcional: regenerar catálogo (`POST /api/model-catalog/rebuild`)

## Riesgos

- Symlinks en Windows: puede requerir **Developer Mode** o PowerShell **como administrador**
- Hardlinks: mismo volumen `D:` (origen y ComfyUI están en D: — OK)
- No sobrescribe si destino ya existe
- Reinicio ComfyUI obligatorio tras apply

## Siguiente paso humano

```powershell
# 1. Revisar dry-run (ya ejecutado en esta entrega)
powershell -ExecutionPolicy Bypass -File scripts/activate-private-local-assets.ps1 -DryRun

# 2. Si el plan es correcto, aplicar
powershell -ExecutionPolicy Bypass -File scripts/activate-private-local-assets.ps1 -Apply

# 3. Reiniciar ComfyUI y comprobar /api/engine/status
```

**NO aplicado en esta entrega.** STOP HUMANO.
