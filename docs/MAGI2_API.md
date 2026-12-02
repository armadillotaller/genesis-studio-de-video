# MAGI-2 (Sand AI) — motor de vídeo por API

Motor **opcional y de pago** (`POST https://api.sand.ai/v2/generations`, modelo `magi-2`). Se elige por petición en
*Crear · Imagen → Vídeo* y *Crear · Texto → Vídeo*. **No sustituye** a Comfy/Wan: si no lo eliges, todo sigue igual.

## Dónde poner la clave

1. En la app: **Ajustes → Motores y proveedores → MAGI-2 · vídeo por API (Sand AI)**, pega la clave y guarda.
2. O en `backend/.env`: `MAGI2_API_KEY=...` (también vale `SAND_API_KEY`).

La clave se guarda en el backend como el token de Hugging Face, **nunca se devuelve al navegador** (solo el aviso
"Clave guardada") y solo se envía a `api.sand.ai`. "Quitar clave guardada" la borra.
La clave se obtiene en la API oficial de Sand AI; Renoise es solo un revendedor y no se usa.

## Cómo elegir MAGI-2

- **Imagen → Vídeo**: *Motor* → **MAGI-2**. Escribe el prompt (obligatorio), elige 4–30 s y genera.
  La imagen cargada es referencia; puedes subir hasta 10.
- **Texto → Vídeo**: en el panel lateral, *Motor* → **MAGI-2**, elige duración y genera.

## Límites

- Solo **1080p**; sin 4K.
- Duración **4–30 s**, un clip por petición (sin cadena de escenas).
- Formatos: 16:9, 9:16, 1:1, 4:3, 3:4, 21:9.
- Referencias por API: hasta 10 imágenes, 5 vídeos y 5 audios.
- Sin extender ni editar vídeo, sin movimiento/upscale y **sin primer/último fotograma** (como en Seedance).
- Sand AI aplica su propia moderación; sus rechazos se muestran tal cual y no se eluden.

## Notas

- Cada generación consume créditos de tu cuenta de Sand AI; la creación no se reintenta para evitar cobros dobles.
- Es un servicio en la nube: el prompt y las referencias salen de tu PC.
- El bloqueo de menores sigue activo y se aplica antes de enviar nada. No hay pantallas de consentimiento nuevas.
