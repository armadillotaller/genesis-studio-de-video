# 10 · Benchmark motores imagen / 3D para Génesis

**Fecha de redacción**: 2026-06-04
**Estado**: documento de decisión · sin cambios de código
**Audiencia**: propietario del proyecto + Cursor (backend)

---

## 0 · Contexto

Génesis hoy genera imagen vía **FLUX.1-schnell en HuggingFace Inference API** (motor único). Se pregunta si conviene integrar:

- **Lovable AI Gateway** (OpenAI gpt-image-2/1-mini, Gemini 2.5 Flash Image / 3 Pro Image / 3.1 Flash Image).
- **Stability API directa** (SD 3.5 Large / Turbo / Medium, SDXL Turbo, SVD, Stable Fast 3D, Point Aware 3D, Zero123C).
- **Local / ComfyUI** (modelos propios + LoRAs, modo privado).

Y si conviene portar el **Armadillo Image Adapter** (`README_PORTING.md` adjunto) a este repo.

**Este documento NO implementa nada.** Solo decide.

---

## 1 · DECISIÓN FINAL · Gateway

**RESUELTO 2026-06-04.**

- **NO Lovable Gateway.** No se usa en Génesis. No se mete `LOVABLE_API_KEY` en ningún sitio.
- **NO Stability.** No se integra.
- **NO Replicate.** No se integra.
- **SÍ Armadillo Image Gateway propio** (proxy backend custodiado con `OPENAI_API_KEY` y `GOOGLE_API_KEY` solo en server) → estado **PLANNED**, fase **G-IMG-5**, requiere GO explícito. Sin gasto, sin claves en frontend, sin llamadas reales hasta GO.

Justificación: la regla "claves solo en backend, nunca en frontend" del Armadillo Image Adapter se aplica como ley universal también en Génesis. La vía cloud futura de Génesis es un proxy propio (mismo patrón que Armadillo IA / BookFactory), no Lovable Gateway.

---

## 2 · Tabla comparativa maestra

Leyenda calidad: 1 (malo) – 5 (excelente). Puntuaciones = criterio editorial basado en benchmarks públicos (Artificial Analysis, lmarena image arena, papers SD3.5/FLUX/GPT-image, Google AI announcements), **no medición propia**.

Costes en USD, redondeados, **fecha consulta 2026-06-04**. Cloud cambia cada pocas semanas → verificar antes de facturar.

### 2.1 · Motor actual Génesis

| Item | FLUX.1-schnell · HF Inference |
|---|---|
| Coste/imagen | ~$0.003 (tier PRO HF) · gratis con rate limit en free |
| Coste/100 | ~$0.30 |
| Coste/1.000 | ~$3 |
| Calidad general | 4/5 |
| Texto en imagen | 2/5 |
| Mockups web/UI | 3/5 |
| Producto/fotografía | 4/5 |
| Edición/inpainting | parcial (requiere FLUX.1-dev + ControlNet, no schnell) |
| Consistencia personaje | parcial (requiere LoRA o IP-Adapter, ver doc 09) |
| Privacidad | cloud HF (EU/US) |
| Integración | ya hecha, esfuerzo 0 |
| Disponible | sí |
| Clave nueva | no (HF_TOKEN ya existe) |
| Infraestructura | no |
| **Recomendación** | **usar ahora como default barato** |

### 2.2 · Armadillo Image Gateway (PLANNED · G-IMG-5)

> **Estado Génesis: PLANNED.** Activación con GO explícito en fase **G-IMG-5**. Proxy backend propio. Claves `OPENAI_API_KEY` / `GOOGLE_API_KEY` solo en server. Sin Lovable Gateway. Sin `LOVABLE_API_KEY`. Sin gasto sin permiso.

| Motor | $/img | $/100 | $/1.000 | Calidad | Texto | Mockups | Foto | Inpaint | Consistencia | Privacidad | Disponible | Clave (solo backend) | Infra | Recomendación |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **openai/gpt-image-2** (quality low) | ~$0.01 | $1 | $10 | 5/5 | **5/5** | **5/5** | 4/5 | sí (edit_image) | parcial | cloud OpenAI (US) | PLANNED | `OPENAI_API_KEY` (server) | proxy propio | candidato hero texto + mockups (G-IMG-5) |
| **openai/gpt-image-2** (quality medium) | ~$0.04 | $4 | $40 | 5/5 | 5/5 | 5/5 | 5/5 | sí | parcial | cloud | PLANNED | `OPENAI_API_KEY` (server) | proxy propio | hero premium (G-IMG-5) |
| **openai/gpt-image-1-mini** | ~$0.005 | $0.50 | $5 | 4/5 | 4/5 | 4/5 | 3/5 | sí | parcial | cloud | PLANNED | `OPENAI_API_KEY` (server) | proxy propio | dev barato (G-IMG-5) |
| **google/gemini-2.5-flash-image** (Nano Banana) | ~$0.003 | $0.30 | $3 | 4/5 | 3/5 | 4/5 | 4/5 | sí (edit) | sí (best-in-class) | cloud Google | PLANNED | `GOOGLE_API_KEY` (server) | proxy propio | consistencia personaje (G-IMG-5) |
| **google/gemini-3-pro-image-preview** | ~$0.04 (pdte verif.) | $4 | $40 | 5/5 | 5/5 | 5/5 | 5/5 | sí | sí | cloud | PLANNED | `GOOGLE_API_KEY` (server) | proxy propio | hero premium (G-IMG-5) |
| **google/gemini-3.1-flash-image-preview** (Nano Banana 2) | ~$0.005 (pdte verif.) | $0.50 | $5 | 5/5 | 4/5 | 5/5 | 5/5 | sí | sí | cloud | PLANNED | `GOOGLE_API_KEY` (server) | proxy propio | sustituto NB1 (G-IMG-5) |

Notas:
- Todos PLANNED. Nada se activa hasta GO explícito en G-IMG-5.
- Las claves `OPENAI_API_KEY` y `GOOGLE_API_KEY` viven **solo en el backend** propio. Cero claves en frontend. Cero `LOVABLE_API_KEY`.
- Gemini 3 Pro / 3.1 Flash Image están en preview; precio público no estabilizado (pdte verificación en https://ai.google.dev/pricing).

### 2.3 · Stability AI (API directa)

Pricing oficial 2026-06-04 (https://platform.stability.ai/pricing):

| Motor | Créditos/img | $/img (10$=1000cr) | $/100 | $/1.000 | Calidad | Texto | Mockups | Foto | Inpaint | Consistencia | Privacidad | Disponible | Clave | Infra | Recomendación |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **SD 3.5 Large** | 6.5 | ~$0.065 | $6.50 | $65 | 4/5 | 3/5 | 4/5 | 4/5 | sí | parcial | cloud Stability | no | sí (STABILITY_API_KEY) | no | **descartar** (Gateway+FLUX cubren mejor por menos) |
| **SD 3.5 Large Turbo** | 4 | ~$0.04 | $4 | $40 | 4/5 | 3/5 | 4/5 | 4/5 | sí | parcial | cloud | no | sí | no | descartar |
| **SD 3.5 Medium** | 3.5 | ~$0.035 | $3.50 | $35 | 3/5 | 2/5 | 3/5 | 3/5 | sí | parcial | cloud | no | sí | no | descartar |
| **SDXL Turbo** | 0.2 | ~$0.002 | $0.20 | $2 | 3/5 | 2/5 | 3/5 | 3/5 | parcial | parcial | cloud | no | sí | no | descartar (FLUX-schnell mejor mismo precio) |
| **Stable Video Diffusion** | 20 | ~$0.20 | $20 | $200 | 3/5 | – | – | – | – | – | cloud | no | sí | no | **descartar** (Veo/Kling mejores, ver doc 04) |
| **Stable Fast 3D** | 4 | ~$0.04/asset | $4 | $40 | 4/5 (3D) | – | – | – | – | – | cloud | no | sí | no | **lab** — único caso donde Stability gana |
| **Point Aware 3D** | pdte verif. | pdte | – | – | 4/5 (3D) | – | – | – | – | – | cloud | no | sí | no | lab |
| **Zero123C** | pdte verif. | pdte | – | – | 3/5 (3D) | – | – | – | – | – | cloud | no | sí | no | lab |

Veredicto Stability: para **imagen 2D no compensa** frente a Gateway+FLUX. **Solo merece la pena por 3D** (Stable Fast 3D, Point Aware 3D, Zero123C), donde no hay alternativa equivalente en Gateway hoy.

### 2.4 · Local (ComfyUI + modelos propios + LoRAs)

| Item | Local |
|---|---|
| Coste/imagen | 0 (electricidad) |
| Coste/100 | 0 |
| Coste/1.000 | 0 |
| Calidad general | 5/5 (con FLUX-dev/SDXL + LoRAs bien entrenados) |
| Texto en imagen | 2-3/5 |
| Mockups web/UI | 3-4/5 |
| Producto/fotografía | 5/5 |
| Edición/inpainting | sí (ControlNet, IP-Adapter, InstantID) |
| Consistencia personaje | **sí, máxima** (LoRA propia + ver doc 09b) |
| Privacidad | **total** (nada sale del workstation) |
| Integración | media-alta (ComfyUI server + workflows JSON, ver doc 09b §6) |
| Disponible | no en este repo (es responsabilidad backend Cursor) |
| Clave nueva | no |
| Infraestructura | sí: GPU 12-24GB VRAM + ComfyUI |
| **Recomendación** | **usar para modo privado/sensible y consistencia personaje pro** |

---

## 3 · Respuestas a las 10 preguntas obligatorias

### 1. ¿Merece Stability API directa frente al Armadillo Image Gateway propio?
**No para 2D.** Más caro que OpenAI/Gemini vía proxy propio, peor en texto y mockups, igual o peor en foto. Cubierto mejor por gpt-image-2 + Nano Banana 2 + FLUX. **Descartado.**

### 2. ¿Merece Stability solo por 3D?
**Sí, como lab futuro.** Stable Fast 3D, Point Aware 3D y Zero123C son únicos en su categoría. Sin equivalente cloud hoy. Integrar como motor lab cuando aparezca pantalla `Sculptor` real (no ahora).

### 3. ¿Qué motor usar por defecto para mockups web?
**`openai/gpt-image-2` quality low** vía Armadillo Image Gateway propio (PLANNED G-IMG-5). Mejor texto legible y comprensión de layout UI que cualquier Stable Diffusion / FLUX. ~$0.01/img.

### 4. ¿Qué motor usar para fotografía realista?
**`google/gemini-3.1-flash-image-preview` (Nano Banana 2)** por defecto vía proxy propio (PLANNED), **FLUX.1-dev local** para máxima calidad y privacidad, **`gemini-3-pro-image-preview`** para hero shots (PLANNED).

### 5. ¿Qué motor usar para texto legible en imagen?
**`openai/gpt-image-2`** sin discusión (PLANNED vía proxy propio). Único que escribe palabras correctamente de forma consistente. Gemini 3 Pro segundo.

### 6. ¿Qué motor usar para privado/sensible?
**Local ComfyUI + FLUX-dev / SDXL**. Nada sale del workstation. Única opción real cuando el contenido no puede tocar nube de terceros.

### 7. ¿Qué motor usar para barato/desarrollo?
**FLUX-schnell HF** (ya integrado, gratis con rate limit). En PLANNED: **`gemini-2.5-flash-image`** o **`openai/gpt-image-1-mini`** a ~$0.003-0.005/img vía proxy propio.

### 8. ¿Qué integrar ya en Génesis?
- **Mantener FLUX-schnell HF** (ya integrado, único motor cloud activo).
- **Mantener HF Space vídeo** (intacto).
- **NO activar nada nuevo ahora.** OpenAI / Gemini quedan como PLANNED G-IMG-5.

### 9. ¿Qué dejar como PLANNED / lab?
- **G-IMG-5 · Armadillo Image Gateway / Proxy OpenAI-Gemini**: `gpt-image-2`, `gpt-image-2 medium`, `gemini-3.1-flash-image-preview`, `gemini-2.5-flash-image`, `gemini-3-pro-image-preview`. Requiere GO.
- Stability Fast 3D / Point Aware 3D / Zero123C (cuando exista pantalla 3D real).
- Local ComfyUI (cuando Cursor monte el backend, ver doc 09b).

### 10. ¿Qué NO tocar todavía?
- **Lovable Gateway. `LOVABLE_API_KEY`.** Prohibidos.
- **Stability. Replicate.** Descartados.
- Stable Diffusion 3.5 / SDXL Turbo / Stable Video Diffusion.
- Portar el `Armadillo Image Adapter` TS completo (ver §5).
- Fase 1 Crear Fotografía ya commiteada.
- Documentos 01-09b, `06_no_touch.md`.
- `flux_image_service.py`, `engines.py`, `genesis_ai_router.py`, `server.py`, `backend/`, `frontend/`, `src/`, `package.json`, `.env`, edge functions, claves.

---

## 4 · Decisión de arquitectura

### Opción A · FLUX + Lovable Gateway (descartada)
- **Descartada.** Lovable Gateway prohibido por regla universal: claves nunca fuera del backend propio.

### Opción B · Portar Armadillo Image Adapter TS tal cual (descartada)
- **Descartada.** No se porta el adapter completo. Solo se adopta su contrato conceptual.

### Opción C · Híbrido ✅ ADOPTADA
- **Capa de contrato** adoptada del adapter (`ImageUsageContext`, `ImageConsumerProduct`, `ImageAssetMetadata`, `provider: openai|gemini|auto|mock`), implementación específica Génesis en `genesis_ai_router.py`.
- **Default barato actual**: FLUX-schnell HF (ya integrado).
- **Cloud premium PLANNED**: Armadillo Image Gateway propio (OpenAI + Gemini, proxy backend, fase G-IMG-5, requiere GO).
- **Privado**: Local ComfyUI vía backend Cursor (doc 09b §3-6).
- **3D**: Stability Fast 3D como lab cuando llegue pantalla Sculptor.
- **Proxy backend propio obligatorio** para cloud futura. `OPENAI_API_KEY` y `GOOGLE_API_KEY` solo server. Cero claves frontend. Cero `LOVABLE_API_KEY`.

Justificación: respeta la regla universal Armadillo (claves solo backend), mantiene Armadillo IA y Génesis como productos hermanos bajo el mismo patrón arquitectónico (proxy propio), deja la puerta abierta a converger backend si BookFactory lo pide.

---

## 5 · Sobre el Armadillo Image Adapter (README_PORTING.md)

### Qué se adopta en Génesis
- Contrato tipado: `ImageUsageContext`, `ImageConsumerProduct`, `ImageAssetMetadata`, `provider: openai | gemini | auto | mock`.
- Routing por contexto: hero/product/book-cover → OpenAI; mockup/background/interior → Gemini.
- `MockImageAdapter` para Lab sin coste.
- Compatibilidad con BookFactory futuro (metadata seed/styleId/characterId).

### Qué NO se hace
- **NO se porta el adapter TS tal cual.** Génesis no copia el código TS.
- **NO se usa Lovable Gateway.** NO `LOVABLE_API_KEY`.
- **NO se llama OpenAI/Gemini desde frontend.** Solo proxy backend propio.

### Veredicto
1. **Adoptar el contrato conceptual** (metadata estructurada, `usageContext`, provider routing, mock adapter) en `genesis_ai_router.py` y catálogo Génesis.
2. **Mantener Armadillo Image Adapter en su repo** (Armadillo IA / BookFactory).
3. **Génesis llama a su propio proxy backend** (mismo patrón que Armadillo IA) cuando se active G-IMG-5. Nunca a Lovable Gateway. Nunca con claves en frontend.

Esto cumple la regla universal de seguridad (clave nunca en frontend) y mantiene a Génesis bajo el mismo patrón arquitectónico que el resto del ecosistema Armadillo.

---

## 6 · Lo que NO se hace en este documento

- No se toca `src/`.
- No se toca backend.
- No se mete clave OpenAI, Google, Stability ni Replicate.
- No se instala nada.
- No se modifica Fase 1 Crear Fotografía.
- No se toca `06_no_touch.md` ni docs 01-09b.

---

## 7 · Fuentes y fechas de consulta (2026-06-04)

- OpenAI / Gemini image models (referencia para Armadillo Image Gateway propio, PLANNED) — https://docs.lovable.dev/integrations/ai (consultado 2026-06-04).
- OpenAI image pricing — https://openai.com/api/pricing/ (2026-06-04).
- Google Gemini image pricing — https://ai.google.dev/pricing (2026-06-04, Gemini 3 Pro/3.1 Flash Image en preview, precios sujetos a cambio).
- Stability AI pricing — https://platform.stability.ai/pricing (2026-06-04).
- HuggingFace Inference pricing — https://huggingface.co/pricing#inference (2026-06-04).
- FLUX.1 family — https://blackforestlabs.ai (2026-06-04).
- ComfyUI — https://github.com/comfyanonymous/ComfyUI (2026-06-04).
- Benchmarks calidad — https://artificialanalysis.ai/text-to-image y https://lmarena.ai/?image (2026-06-04).

**Pendiente de verificación**: precios exactos de Gemini 3 Pro Image y 3.1 Flash Image (preview, no GA), créditos exactos de Stability Point Aware 3D y Zero123C.

---

## 8 · RESOLUCIÓN

- **Gateway**: Armadillo Image Gateway propio. Estado **PLANNED**. Fase **G-IMG-5**.
- **Proveedores permitidos**: OpenAI (`gpt-image-2`, `gpt-image-1-mini`) y Google Gemini (`gemini-2.5-flash-image`, `gemini-3.1-flash-image-preview`, `gemini-3-pro-image-preview`).
- **Claves**: `OPENAI_API_KEY` y `GOOGLE_API_KEY` **solo en backend propio**.
- **NO Lovable Gateway. NO `LOVABLE_API_KEY`. NO Stability. NO Replicate.**
- **NO activar ahora.** Requiere GO explícito.
- Sin gasto. Sin claves en frontend. Sin llamadas reales hasta GO.

---

## 9 · Fusión con el motor actual de Génesis

```
UI Génesis (Crear Fotografía, Queue, Director Visual IA)
        │  usageContext + consumerProduct
        ▼
genesis_ai_router.py        ← cerebro de decisión (ya existe)
        │
        ├── LOCAL / TALLER         → ComfyUI · Ollama · LoRA           (intacto)
        ├── CLOUD ACTUAL           → flux_image_service.py (HF FLUX)   (intacto)
        │                          → engines.py (HF Space vídeo)        (intacto)
        └── CLOUD FUTURO PLANNED   → Armadillo Image Gateway (G-IMG-5)
                                     ├── OpenAIImageAdapter  (gpt-image-2)
                                     └── GeminiImageAdapter  (nano-banana-2)
                                     proxy backend propio
                                     OPENAI_API_KEY / GOOGLE_API_KEY solo server
                                     GO requerido
```

Contrato compartido (adoptado del adapter Armadillo, **no copiado en TS**):
- `usageContext`, `consumerProduct`, `assetMetadata`.
- `provider: openai | gemini | auto | mock`.
- `routing_decision` en metadata del job.

Coexistencia:
- LOCAL/TALLER y CLOUD ACTUAL **siguen intactos**. Cero cambios en `flux_image_service.py`, `engines.py`, `genesis_ai_router.py`, `server.py`.
- CLOUD FUTURO es una **nueva rama PLANNED** del router, no un reemplazo.
- Activación condicionada a GO explícito en G-IMG-5.
