# Génesis — Proveedores externos (hybrid-ready)

Contratos y registry para motores **cloud del usuario**. No incluye claves ni implementación de inferencia real en esta fase.

## Archivos

| Archivo | Rol |
|---------|-----|
| `provider_registry.py` | Definiciones de proveedores + `test_connection_placeholder()` |
| `config.example.json` | Ejemplo de config **sin secretos** |

## Uso desde API

- `GET /api/providers/registry` — catálogo público de proveedores.
- `POST /api/providers/test` — prueba **placeholder** (valida forma, no llama APIs de pago).

La configuración con API key vive en el **cliente** (`localStorage`) hasta el instalador escriba `%AppData%`.

## Añadir un proveedor real (futuro)

1. Registrar en `PROVIDER_REGISTRY`.
2. Implementar adapter en `adapters/` (nuevo módulo) sin tocar ComfyUI.
3. Enrutar solo capas permitidas (p. ej. narrative / batch) desde `narrative_prompt_engine` o job tipo `prompt_batch`.
4. Nunca hardcodear keys; leer de config usuario.

## Qwen / DashScope

Primer candidato para texto y batch. El usuario debe definir `DASHSCOPE_API_KEY` en su entorno o en la UI de Settings.

Imagen/vídeo vía DashScope solo si el modelo/endpoint elegido lo soporta — validar coste antes de UI comercial.
