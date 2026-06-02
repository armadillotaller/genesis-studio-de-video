# Génesis Studio — Auditoría de Competencia, UX y Motores IA
**Fecha:** 2 de junio de 2026  
**Alcance:** SeaArt, Adobe Firefly, Framia, Canva, Midjourney, Black Forest Labs/FLUX, Google Flow, Wan  
**Actualización Sprint B:** 2 de junio de 2026

---

## 1. Resumen ejecutivo

Génesis Studio tiene motores reales y funcionales (SDXL vía ComfyUI, FLUX vía HF API, Wan 2.2 para vídeo), pero su presentación visual sigue siendo la de una maqueta técnica. Los competidores revisados demuestran que la diferencia no está en los motores sino en tres patrones de UX que nosotros aún no dominamos:

1. **El prompt es el protagonista absoluto** — las opciones avanzadas van debajo, colapsadas
2. **La navegación habla de tareas, no de tecnología** — "Crear", "Editar", "Personajes" en vez de "flux_image", "i2v", "t2v"
3. **El preview nunca desaparece** — siempre visible a la derecha, incluso vacío

El mayor punto ciego actual es la **confusión entre motores**: `flux_image` no es FLUX en ComfyUI — es SDXL (Juggernaut/DreamShaper). El usuario ve "FLUX" en la interfaz pero el motor real es otro. Esto genera desconfianza.

---

## 2. Tabla de competidores

| Competidor | Qué hace bien | Patrón a adaptar | Qué NO copiar |
|---|---|---|---|
| **SeaArt** | Sidebar visual con iconos, cards grandes con thumbnails, separación clara de comunidad/herramientas | Grid de estilo visual con imágenes reales; navegación lateral con iconos grandes | El modelo de comunidad (Génesis es estudio local, no red social) |
| **Adobe Firefly** | Prompt central y prominente; action cards limpias ("Genera imagen", "Edita foto", "Crea vídeo"); estilos como chips con preview visual | Header de módulo con acción principal inmediata; estilos como chips visuales con imagen | Dependencia de la nube; suscripción por créditos |
| **Framia (Control Movimiento)** | Dos columnas: inputs izquierda / preview derecha; sin ruido visual; workflow de una tarea; dropzones compactas en vez de listas | Layout 2 columnas para herramientas de generación; dropzones compactas para subir imágenes; preview siempre visible | UI blanca/clara (Génesis tiene tema oscuro premium) |
| **Canva** | Módulos de IA como tarjetas grandes; jerarquía clara; lo importante primero | Cards de acceso con imagen o icono grande; bloques separados por categoría (Crear, Editar, etc.) | El modelo conversacional (no es nuestro flujo) |
| **Midjourney** | Galería densa de imágenes como inspiración; navegación simple; foco total en el output visual | Galería reciente como primer elemento visual tras el prompt | La estética de chat/commands |
| **Black Forest Labs** | Claridad sobre qué modelo está activo; distinción FLUX.1-dev vs schnell; playground limpio | Mostrar claramente el motor activo (checkpoint + modo) en la UI | La presentación técnica de API weights (Génesis es estudio visual, no dev tool) |
| **Google Flow** | Estudio creativo integral con agente IA; Plan/Create/Refine; herramientas creadas por usuarios y Google; Characters + Avatars + Vídeo en un solo producto; modelos distintos por tarea (Gemini Omni, Nano Banana, Veo 3.1) | Estructura de producto en 3 capas Plan/Create/Refine; personajes con consistencia; módulos como "Storyboard Studio", "Character X-ray"; herramientas reutilizables por módulo | El modelo cloud cerrado con créditos ($7.99–$199.99/mes). El agente conversacional como interfaz principal (Génesis es estudio visual directo, no chat) |
| **Wan (wan.video)** | Motor local open-source de alta calidad para T2V e I2V; disponible en ComfyUI; licencia comercial aceptable; ya integrado en stack de Génesis como Wan 2.2 | Motor de vídeo local premium — WAN 2.2 ya en nuestro stack, capitalizar en menú con label "Wan 2.2 local" vs "HF Space" | La plataforma web de Wan AI (es de Alibaba; términos y disponibilidad pueden cambiar; no depender del servicio cloud chino) |

---

## 3. Patrones de UX a adoptar

### P1 — Prompt + Generar siempre visibles sin scroll
Adobe Firefly y Framia colocan el prompt + botón en el primer viewport. Opciones avanzadas van debajo colapsadas.

### P2 — Preview permanente a la derecha
Framia y Krea: la columna derecha (preview) está siempre visible, incluso cuando está vacía. Nuestro `cf-foto-aside` va en la dirección correcta pero la columna de parámetros domina.

### P3 — Referencias como dropzones compactas, no barras acordeón
Ningún competidor muestra las referencias de sujeto/pose/lugar/estilo como 4 barras verticales apiladas vacías. Framia y Firefly las muestran como iconos o zonas pequeñas de drop.

### P4 — Navegación por tareas, no por tecnología
"Crear" > "Editar" > "Personajes" en lugar de "flux_image" > "i2v" > "t2v".

### P5 — Estado del motor siempre visible pero sin ruido
Un pill pequeño verde/rojo es suficiente. No hace falta una barra entera.

---

## 4. Auditoría de la app actual

| Pantalla | ¿Real? | Motor | Endpoint | Qué debería prometer | Qué NO debería prometer | Menú recomendado |
|---|---|---|---|---|---|---|
| **Home / Hub** | — | — | — | Entrada al estudio, navegación clara | Features no implementados | Inicio |
| **Crear Fotografía** | REAL | SDXL (Juggernaut/DreamShaper) vía ComfyUI · FLUX vía HF API | `POST /generate/photo` | Imágenes realistas o artísticas de alta calidad | "FLUX" si usa SDXL localmente | Crear > Fotografía |
| **Mejora IA / Efectos** | REAL | ComfyUI (upscale, sculptor, efectos) + edición directa | `POST /apply-effect`, `/upscale`, etc. | Edición IA local, efectos reales, upscale | Resultados sin ComfyUI activo | Editar > Mejora IA |
| **Director Visual** | REAL básico | Procesamiento de imagen + presets | `/api/director/...` | Presets cinematográficos aplicados | Generación nueva | Editar > Director Visual |
| **Cámara IA** | DEMO/MOCK | fal.ai (parcial) o mock | `POST /generate/camera-angle` | Exploración de encuadres (modo demo) | Generación en producción | Demo > Cámara IA |
| **Imagen → Vídeo** | SEMI-REAL | Wan 2.2 local (ComfyUI) o HF Space | `POST /generate/i2v` | Animación de imagen con motor local si ComfyUI activo | Vídeo HD sin motor local | Crear > Imagen→Vídeo |
| **Texto → Vídeo** | SEMI-REAL | Wan 2.2 (ComfyUI) o HF Space | `POST /generate/t2v` | Vídeo desde texto con motor local | Calidad 4K sin configuración | Crear > Texto→Vídeo |
| **Extender vídeo** | SEMI-REAL | Wan 2.2 vía I2V sobre último frame | `POST /generate/extend` | Continuación de vídeo | Resultados garantizados sin Wan activo | Crear > Extender |
| **Personajes** | SEMI-REAL | Catálogo local de LoRAs | `GET/POST /characters`, `/loras` | Gestión de identidades visuales, galería de personajes | Entrenamiento instantáneo | Personajes > Biblioteca |
| **Entrenar LoRA** | SEMI-REAL | Kohya + dataset local | `POST /training/...` | Entrenamiento local de LoRA SDXL | Resultados en minutos | Personajes > Entrenar |
| **Galería** | REAL | Jobs del historial | `GET /jobs` | Historial real de generaciones | Generaciones de ejemplo como propias | Galería |
| **Configurar motor** | REAL | Estado ComfyUI/HF | `GET /engine/status` | Estado real del motor + checkpoints | Que todo funciona si ComfyUI está apagado | Motor > Estado |

### Clasificación A/B/C

**A — Producción real:**
- Crear Fotografía (con ComfyUI o HF token)
- Mejora IA / Efectos
- Director Visual básico
- Galería (jobs reales)
- Configurar motor

**B — Semi-real / requiere configuración:**
- Imagen → Vídeo (requiere ComfyUI + Wan)
- Texto → Vídeo (requiere ComfyUI + Wan)
- Extender vídeo
- Personajes (catálogo funciona, entrenamiento requiere Kohya)
- Entrenar LoRA

**C — Demo / pendiente:**
- Cámara IA (mock o fal.ai incompleto)
- Control de movimiento (no existe aún)
- Seedance 2.0 (no hay integración)

---

## 5. Auditoría FLUX — La verdad sobre el motor

### El problema de naming

`flux_image` es el **nombre del job_type interno** para generación de imagen. **NO indica que use modelos FLUX** en todos los casos.

### Tabla de motores reales

| Modo | Job type | Workflow | Checkpoint/Modelo real | ¿FLUX real? | Evidencia |
|---|---|---|---|---|---|
| ComfyUI `quality` | `flux_image` | `flux_image.json` | `Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors` (SDXL) | **NO** | `engines.py` L1739, workflow JSON línea 7 |
| ComfyUI `fast` | `flux_image` | `flux_image.json` | `dreamshaperXL_lightningDPMSDE.safetensors` (SDXL) | **NO** | `engines.py` L1780-1790 |
| HF API (`hf_api`) | `flux_image` | Sin ComfyUI | `shauray/FLUX-UNCENSORED-merged` (HF Hub) | **SÍ** (FLUX vía API) | `flux_image_service.py` L39 |
| HF API fallback | `flux_image` | Sin ComfyUI | `black-forest-labs/FLUX.1-schnell` | **SÍ** (FLUX real) | `flux_image_service.py` L41 |
| local diffusers | `flux_image` | Sin ComfyUI | `GENESIS_FLUX_LOCAL_MODEL` env | **SÍ** | `flux_image_service.py` |

### Lo que NO tenemos

- `flux1-dev.safetensors` ni `flux1-schnell.safetensors` en disco local
- Nodos ComfyUI FLUX (no hay `UNETLoader` FLUX en los workflows)
- API directa de Black Forest Labs (solo HF Router)
- ControlNet FLUX ni LoRA FLUX en ComfyUI

### Recomendación inmediata

Cambiar el label en la UI: cuando `ENGINE_MODE=local_comfyui`, mostrar "SDXL · Juggernaut XL" en vez de insinuar FLUX. Cuando `ENGINE_MODE` no es ComfyUI, mostrar "FLUX · HF API".

---

## 6. Auditoría Seedance 2.0

### Qué es

Seedance 2.0 es el modelo de generación de vídeo de ByteDance/Dreamina. Presentado como el mejor modelo vídeo-a-vídeo con control de movimiento a fecha junio 2026. Capacidades: text-to-video, image-to-video, motion control, alta coherencia temporal.

### Disponibilidad

| Canal | Estado | Restricciones |
|---|---|---|
| **Dreamina** (ByteDance) | Disponible vía web/app | Créditos, plataforma cerrada, registro |
| **CapCut** (mismo grupo) | Integrado en producto | No API pública |
| **Replicate** | NO disponible | — |
| **fal.ai** | NO disponible | — |
| **Hugging Face** | NO disponible (weights cerrados) | — |
| **API pública BFL-style** | NO existe | Modelo cerrado |
| **SeaArt** | Integrado como producto | No API externa |

### Riesgos

- **Disponibilidad**: No hay API pública para integración de terceros en junio 2026
- **Legal**: ByteDance/TikTok tiene restricciones en algunos mercados (EE.UU., UE en proceso)
- **Dependencia**: Si ByteDance lo cierra para terceros (como hizo Meta con algunos modelos), toda la integración cae
- **Coste**: Desconocido; no hay pricing público API

### Recomendación

**NO integrar ahora.** Marcar como "Proveedor vídeo externo — pendiente de API pública". Revisar en 6 meses cuando haya integración vía Replicate o fal.ai.

---

## 7. Módulo futuro — Control de Movimiento (tipo Framia)

### Descripción funcional

Genera un vídeo donde un personaje/sujeto adopta el movimiento de un vídeo de referencia.

### Wireframe textual

```
┌─────────────────────────────────────┬─────────────────────┐
│ CONTROL DE MOVIMIENTO               │ PREVIEW / RESULTADO │
│ [DEMO] En desarrollo                │                     │
├─────────────────────────────────────┤  [Vacío / último    │
│ 1. Imagen sujeto                    │   resultado]        │
│   [Dropzone compacta — 200x200px]   │                     │
├─────────────────────────────────────┤                     │
│ 2. Vídeo de movimiento de referencia│                     │
│   [Dropzone vídeo — con preview]    │                     │
├─────────────────────────────────────┤                     │
│ 3. Prompt (opcional)                │                     │
│   [textarea pequeño]                │                     │
├─────────────────────────────────────┤                     │
│ 4. Motor                            │                     │
│   ○ Local (Wan + ControlNet)        │                     │
│   ○ Cloud (próximamente)            │                     │
├─────────────────────────────────────┤                     │
│ [Generar vídeo]  ⚙ Motor: Local    │                     │
└─────────────────────────────────────┴─────────────────────┘
```

### Endpoints sugeridos

```
POST /api/generate/motion-control
{
  "subject_image_url": "string",
  "motion_video_url": "string",
  "prompt": "string (opcional)",
  "motor": "local_comfyui" | "cloud_seedance" | "cloud_kling",
  "quality_mode": "fast" | "quality"
}
```

### Motores candidatos

| Motor | Estado | Calidad | API disponible |
|---|---|---|---|
| **Wan 2.2 + ControlNet vídeo** | Local (ComfyUI) | Media | SÍ (local) |
| **Kling AI** | Cloud | Alta | API pública (pago) |
| **Seedance 2.0** | Cloud | Muy alta | NO disponible aún |
| **AnimateDiff + ControlNet** | Local (ComfyUI) | Media-baja | SÍ (local) |

### Qué tenemos hoy / qué falta

| Componente | Tenemos | Falta |
|---|---|---|
| Wan 2.2 en ComfyUI | ✅ | Workflow de motion transfer |
| Upload de imagen | ✅ | — |
| Upload de vídeo | Parcial | Endpoint específico |
| Preview de vídeo | ✅ | — |
| Backend endpoint | ❌ | `POST /generate/motion-control` |
| Frontend panel | ❌ | `MotionControlPanel.jsx` |
| Modelo ControlNet vídeo | ❌ | Descarga + workflow |

---

## 8. Nueva organización de menús propuesta

```
CREAR
  ├── Crear Fotografía    [REAL]
  ├── Imagen → Vídeo      [REAL si ComfyUI]
  ├── Texto → Vídeo       [REAL si ComfyUI]
  ├── Extender vídeo      [REAL si ComfyUI]
  └── Control movimiento  [PRÓXIMAMENTE]

EDITAR
  ├── Mejora IA           [REAL]
  ├── Director Visual     [REAL básico]
  └── Upscale             [REAL si ComfyUI]

PERSONAJES
  ├── Biblioteca          [REAL]
  ├── Crear personaje     [REAL]
  └── Entrenar LoRA       [SEMI-REAL]

GALERÍA                   [REAL]

MOTOR
  ├── Estado              [REAL]
  ├── Modelos / checkpoints [REAL]
  └── Proveedores cloud   [PRÓXIMAMENTE]

LABORATORIO / DEMO
  └── Cámara IA encuadre  [DEMO]
```

**Regla:** Lo real arriba. Lo demo abajo. Lo futuro no debe parecer funcional.

---

## 9. Sprint recomendado

### Sprint A — Visual (sin backend, bajo riesgo) ✅ COMPLETADO
1. ~~Arreglar las 4 barras de referencias en Crear Fotografía → dropzones compactas~~ ✅
2. Aplicar label correcto del motor activo (SDXL vs FLUX) — pendiente
3. ~~Max-width centrado global~~ ✅

### Sprint B — UX navegación (solo frontend)
1. Reorganizar el menú lateral según la estructura propuesta (sección 8)
2. Añadir badges REAL/DEMO/PRÓX a todos los módulos
3. Mostrar motor real activo en header de Crear Fotografía (SDXL vs FLUX)

### Sprint C — Motor de vídeo (requiere ComfyUI + modelos)
1. Validar Wan 2.2 en ComfyUI local
2. Smoke test I2V real con imagen de prueba
3. Probar T2V real

### Sprint D — Motores avanzados e integraciones (ver FASE 2)
Ver sección 11.

---

## 10. Qué NO tocar todavía

- **Backend de generación** — funciona correctamente
- **Estilos artísticos** — 37 presets, 8 grupos, todos intactos (IDs sin cambiar)
- **Motores Wan / ComfyUI** — correctamente integrados
- **Director Visual** — funcional, no tocar hasta validación
- **Dataset / trainer** — en desarrollo paralelo, no mezclar
- **Package.json / dependencias** — sin cambios
- **Control de movimiento** — no implementar hasta tener API validada (ver FASE 2-B)
- **Seedance 2.0** — no integrar hasta API pública disponible (ver FASE 2-C)

---

## 11. FASE 2 · Motores avanzados y control de movimiento

> **Estado:** Planificado — NO implementado. Sin cambios de código.

---

### 11-A · FLUX real vs naming interno

#### Problema actual

El nombre `flux_image` (job_type) confunde al usuario. En `local_comfyui` usa SDXL (Juggernaut/DreamShaper); en `hf_api` usa FLUX real. No hay indicador claro en la UI.

#### Auditoría de checkpoints disponibles

Para `local_comfyui` hay que ejecutar `GET /engine/checkpoints` y evaluar si el usuario tiene:
- `flux1-dev.safetensors` / `flux1-schnell.safetensors` (FLUX de Black Forest Labs)
- `Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors` (SDXL fotorrealista)
- `dreamshaperXL_lightningDPMSDE.safetensors` (SDXL rápido)

#### Workflows ComfyUI necesarios para FLUX local

Para FLUX nativo en ComfyUI (no SDXL) se necesitan nodos diferentes:
- `UNETLoader` (en lugar de `CheckpointLoaderSimple`)
- `DualCLIPLoader` (en lugar de `CLIPTextEncode` simple)
- `VAELoader` para el VAE FLUX

Los workflows actuales (`flux_image*.json`) son workflows SDXL. Para FLUX nativo habría que crear `flux_real_image.json`.

#### Propuesta de selector de motor (Fase 2)

```
┌─ Motor de imagen ────────────────────────────────────────┐
│  ○ SDXL Fotográfico  (ComfyUI local · Juggernaut XL)     │
│  ○ FLUX Schnell      (ComfyUI local · flux1-schnell)     │
│  ○ FLUX Dev          (ComfyUI local · flux1-dev)         │
│  ● FLUX API          (Hugging Face · sin ComfyUI)        │
└──────────────────────────────────────────────────────────┘
```

Impacto: solo frontend + backend selector. Los workflows SDXL actuales no se tocan.

**Prerequisito:** El usuario debe descargar `flux1-dev.safetensors` (~24 GB) o `flux1-schnell.safetensors` (~24 GB) en su carpeta de ComfyUI.

---

### 11-B · Control de movimiento (tipo Framia)

#### Descripción del módulo

Un módulo que genera un vídeo donde un personaje/sujeto adopta el movimiento de un vídeo de referencia. Inspirado en Framia, adaptado al stack de Génesis.

#### Diseño funcional

```
Ruta: Crear > Control de movimiento [PRÓXIMAMENTE]

┌─────────────────────────────────────────┬───────────────────┐
│ CONTROL DE MOVIMIENTO                   │ PREVIEW           │
│ [badge: PRÓXIMAMENTE]                   │                   │
├─────────────────────────────────────────┤  (placeholder     │
│ 1. Imagen del sujeto                    │   animado o       │
│   [dropzone compacta 200×200px]         │   último resultado│
│   JPG / PNG / WEBP                      │   si existe)      │
├─────────────────────────────────────────┤                   │
│ 2. Vídeo de referencia de movimiento    │                   │
│   [dropzone vídeo con preview inline]   │                   │
│   MP4 / MOV / WEBM                      │                   │
├─────────────────────────────────────────┤                   │
│ 3. Descripción del resultado (opcional) │                   │
│   [textarea 2 líneas]                   │                   │
├─────────────────────────────────────────┤                   │
│ 4. Motor                                │                   │
│   ● Local (Wan 2.2 + ControlNet)        │                   │
│   ○ Kling API (próximamente)            │                   │
│   ○ Seedance 2.0 (pendiente API)        │                   │
├─────────────────────────────────────────┤                   │
│ [Generar vídeo] ← deshabilitado si      │                   │
│ no hay workflow real disponible         │                   │
└─────────────────────────────────────────┴───────────────────┘
```

#### Endpoints sugeridos (Fase 2)

```http
POST /api/generate/motion-control
Content-Type: application/json

{
  "subject_image_url": "string",
  "motion_video_url":  "string",
  "prompt":            "string (opcional)",
  "motor":             "local_comfyui" | "kling" | "seedance",
  "quality_mode":      "fast" | "quality",
  "duration_seconds":  4 | 6 | 8
}
```

#### Motores candidatos y estado

| Motor | Estado | Calidad esperable | API disponible | Coste estimado |
|---|---|---|---|---|
| **Wan 2.2 + ControlNet vídeo** | Local ComfyUI | Media | SÍ (local) | Sin coste |
| **AnimateDiff + ControlNet** | Local ComfyUI | Media-baja | SÍ (local) | Sin coste |
| **Kling AI** | Cloud externo | Alta | SÍ (tier gratuito) | ~$0.01–0.05/s |
| **Seedance 2.0** | ByteDance closed | Muy alta | NO pública aún | Desconocido |

#### Qué tenemos hoy vs qué falta

| Componente | Disponible hoy | Qué falta para Fase 2 |
|---|---|---|
| Upload de imagen | ✅ | — |
| Upload de vídeo | Parcial | Endpoint específico `/upload/video` |
| Preview inline de vídeo | ✅ | — |
| Backend endpoint motion-control | ❌ | `POST /generate/motion-control` |
| Frontend panel | ❌ | `MotionControlPanel.jsx` |
| Workflow ComfyUI motion | ❌ | `motion_control.json` (Wan + ControlNet) |
| Modelo ControlNet vídeo | ❌ | Descarga manual de checkpoint |
| Galería de vídeos motion | ✅ parcial | Filtro por tipo `motion_control` |

---

### 11-C · Seedance 2.0 como proveedor candidato

#### Estado en junio 2026

Seedance 2.0 (ByteDance/Dreamina) es el modelo de vídeo con mejores resultados para motion control a fecha de este documento. Sus características:
- Text-to-video, image-to-video, motion control
- Alta coherencia temporal
- Disponible en Dreamina/CapCut como producto cerrado
- **No tiene API pública para terceros en junio 2026**

#### Vías de acceso investigadas

| Canal | Estado junio 2026 | Acción recomendada |
|---|---|---|
| **BytePlus ModelArk** | API enterprise en fase beta | Solicitar acceso de prueba |
| **fal.ai** | No disponible | Monitorear — suelen agregar modelos ByteDance |
| **Replicate** | No disponible | Monitorear |
| **Hugging Face** | Weights cerrados | No esperar apertura próxima |
| **Dreamina directo** | Solo web/app, sin API pública | No integrable |

#### Requisitos mínimos para integrar (cuando esté disponible)

1. API key válida de proveedor verificado
2. Coste por segundo de vídeo documentado
3. Términos de uso comercial aprobados
4. Límites de contenido revisados
5. Prueba controlada en rama aislada (feature flag `SEEDANCE_ENABLED=false` por defecto)
6. No presentar como botón funcional sin API validada end-to-end

#### Riesgos

- **Geopolítico:** ByteDance tiene restricciones en mercados EU/US que pueden crecer
- **Disponibilidad:** Puede cerrarse para terceros sin previo aviso
- **Coste:** Sin pricing público, imposible presupuestar
- **Dependencia única:** Si cae el proveedor, el módulo queda inutilizado

#### Posición de Génesis Studio

Seedance 2.0 se incluye como **"proveedor candidato de Fase 2"** en el selector de motor del módulo Control de Movimiento. Aparece en la UI como opción deshabilitada con etiqueta "Pendiente de API" hasta que se valide la integración.

---

*Sección FASE 2 añadida el 2 de junio de 2026. Sin implementación de código. Revisión recomendada en sprint planning de Fase 2.*

---

## 12. Google Flow — Patrones de producto aplicables a Génesis

> **Referencia:** https://labs.google/flow/about  
> **Estatus:** Referencia de diseño — no copiar marca ni diseño exacto

### Qué es Google Flow

Google Flow es un estudio creativo integral con IA que permite generar y editar imágenes y vídeos usando los modelos de Google (Gemini Omni, Nano Banana imagen, Veo 3.1 vídeo). Lo diferenciador no es solo la calidad — es la **estructura de producto**.

### La estructura Plan / Create / Refine

Google Flow organiza el trabajo creativo en tres capas:

| Capa | Descripción | Equivalente en Génesis |
|---|---|---|
| **Plan** | Agente IA que ayuda a explorar ideas, storyboards, conceptos | Director de prompts (base) |
| **Create** | Generación de imágenes y vídeos con los motores | Crear Fotografía + Vídeo IA |
| **Refine** | Edición iterativa con lenguaje natural, ajustes finos | Mejora IA + Director Visual |

**Patrón a adoptar:** En Génesis, mostrar estas tres etapas como flujo natural, no como módulos separados sin conexión.

### Herramientas creadas por la comunidad y por Google

Google Flow tiene herramientas reutilizables que cualquiera puede crear y compartir:

| Herramienta Google | Descripción | Adaptación para Génesis |
|---|---|---|
| Storyboard Studio | Escribe guion, define personajes, visualiza storyboard | Story Bible + Director de prompts |
| Character X-ray | Desarrolla personaje, historia y trasfondo | Influencer Studio (futuro) |
| Image Editor | Capas, transformaciones, ajustes de imagen | Mejora IA + Escultor |
| Video Resizer | Cambia formato del vídeo | Export Studio |
| Shader Effects | Filtros visuales personalizables | Efectos + Personalizador |
| pixelBento | Post-procesado lo-fi, glitch | Efectos artísticos |
| Grid Architect | Crea grids de imágenes | Batch + Galería |

**Patrón a adoptar:** El concepto de herramientas modulares reutilizables encaja con la arquitectura de Génesis. En Sprint D, considerar "mini-herramientas" dentro de módulos.

### Characters + Avatars como categoría de producto

Google Flow incluye **Characters** y **Avatars** como características de primer nivel (visibles en pricing desde el tier gratuito). Esto confirma la dirección de Génesis:

> Personajes y consistencia visual NO son características secundarias — son una propuesta de valor central.

**Acción recomendada:** Elevar Personajes en el menú (ya hecho en Sprint B) y desarrollar Influencer Studio como módulo de primer nivel en el futuro.

### Modelos separados por capacidad

Google Flow muestra claramente qué modelo hace qué:
- **Gemini Omni** → vídeo creativo, edición multimodal
- **Nano Banana** → imagen, edición precisa, consistencia de sujeto
- **Veo 3.1** → vídeo cinematic, audio nativo

**Patrón a adoptar:** En Génesis, el selector de motor debe mostrar de forma igualmente clara qué motor hace qué. No ocultar la complejidad — presentarla de forma comprensible.

---

## 13. Wan — Motor de vídeo local prioritario

> **Referencia:** https://wan.video  
> **Estatus:** Motor YA integrado en Génesis Studio como Wan 2.2

### Qué es Wan

Wan (万象, de Alibaba/Tongyi) es una familia de modelos de generación de vídeo open-source de alta calidad. A junio 2026, Wan 2.2 es el motor de vídeo local más accesible con resultados cinematográficos para I2V y T2V.

### Capacidades documentadas de Wan 2.2

| Capacidad | Estado en Génesis |
|---|---|
| Text-to-Video (T2V) | ✅ integrado — `backend/workflows/t2v.json` |
| Image-to-Video (I2V) | ✅ integrado — `backend/workflows/i2v.json` |
| Video extension | ✅ integrado — vía I2V sobre último frame |
| Motion transfer / ControlNet | ❓ posible con workflow adicional |
| Reference-to-video (personaje) | ❓ posible con IPAdapter + WAN |

### Requisitos técnicos para Wan 2.2

| Recurso | Mínimo | Recomendado |
|---|---|---|
| VRAM | 8 GB | 16 GB |
| Modelo T2V | `wan2.2_t2v_14B_fp16.safetensors` | ~24 GB en disco |
| Modelo I2V | `wan2.2_ti2v_5B_fp16.safetensors` | ~14 GB en disco |
| ComfyUI | Obligatorio | Con nodos WAN instalados |

> **Nota para la Quadro RTX 4000 8GB:** El modelo `wan2.2_ti2v_5B_fp16` (~14 GB) NO cabe en 8 GB de VRAM directamente. Se puede probar con offloading a CPU + RAM, pero será significativamente más lento. El modelo T2V 14B es inviable en 8 GB. Para uso fluido se recomienda GPU con ≥16 GB VRAM.

### Wan en el ecosistema de Génesis

| Situación | Motor activo |
|---|---|
| ComfyUI conectado + Wan instalado | Wan 2.2 local |
| ComfyUI conectado, Wan no instalado | Error claro + instrucciones de instalación |
| Sin ComfyUI | HF Space (`FrameAI4687/Omni-Video-Factory`) |
| ENGINE_MODE=mock | Demo estático |

### Label honesto en UI (Sprint B implementado)

Los módulos I2V, T2V y Extender ahora muestran badge **BETA** en el menú con tooltip:  
`"Requiere ComfyUI + WAN configurado"`

Esto evita que el usuario crea que el vídeo funciona sin configuración previa.

### Wan como motor candidato para Control de Movimiento

Para el futuro módulo de Control de Movimiento, Wan 2.2 con ControlNet de vídeo es el candidato local principal. Requiere:
1. Workflow `motion_control.json` (no existe aún)
2. Checkpoint ControlNet para vídeo (descarga manual)
3. Validación en GPU ≥16 GB VRAM

---

## 14. Sprint B completado — Resumen de cambios

> **Fecha:** 2 de junio de 2026

| Cambio | Archivo | Estado |
|---|---|---|
| Menú reorganizado en 7 grupos profesionales | `navGroups.js` | ✅ |
| Badges BETA/DEMO/PRÓX en flyout | `StudioNavRail.jsx` + `studio-nav-rail.css` | ✅ |
| I2V/T2V/Extend marcados BETA | `navGroups.js` | ✅ |
| Cámara IA marcada DEMO | `navGroups.js` | ✅ |
| Control de movimiento como PRÓX | `navGroups.js` | ✅ |
| Influencer Studio / Floppy como PRÓX | `navGroups.js` | ✅ |
| Buscar motores nuevos como PRÓX | `navGroups.js` | ✅ |
| "Laboratorio" → "Editar" | `navGroups.js` | ✅ |
| "Sistema" → "Motores" | `navGroups.js` | ✅ |
| Proyectos + Biblioteca → "Galería" | `navGroups.js` | ✅ |
| Director de prompts → grupo "Editar" | `navGroups.js` | ✅ |
| `narrative_prompt` etiquetado como "Director Visual" | `navGroups.js` | ✅ |

*Actualización Sprint B — 2 de junio de 2026. Sin cambios de backend.*
