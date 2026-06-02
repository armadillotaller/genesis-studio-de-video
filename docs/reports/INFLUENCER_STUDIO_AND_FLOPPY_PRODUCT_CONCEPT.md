# Influencer Studio & Floppy — Concepto de producto
**Fecha:** 2 de junio de 2026  
**Estado:** Módulo futuro — PRÓXIMAMENTE en menú · Sin implementación

---

## 1. Qué es Influencer Studio

Influencer Studio es un módulo de Génesis Studio orientado a crear, gestionar y producir contenido para **personajes/influencers virtuales**. No es un generador de imágenes más — es un **estudio de identidad visual y producción de contenido** construido sobre los motores de imagen y vídeo de Génesis.

Un influencer virtual en Génesis Studio tiene:
- Una **identidad** (nombre, historia, personalidad, estética)
- Una **biblia visual** (rostro, cuerpo, poses, outfits, escenarios)
- Un **motor de consistencia** (LoRA propio, referencias IP, prompts base)
- Un **pipeline de contenido** (posts, reels, stories, campañas, vídeos)

---

## 2. Dónde vive en el menú

```
PERSONAJES
  ├── Biblioteca              [REAL]
  ├── Entrenar LoRA           [BETA]
  ├── Continuidad             [BETA]
  ├── LoRAs / Marketplace     [BETA]
  └── Influencer Studio       [PRÓXIMAMENTE]
```

Alternativa futura: también podría aparecer como módulo propio de nivel superior si crece lo suficiente.

---

## 3. Funciones futuras del módulo

### 3.1 Crear identidad

| Campo | Descripción |
|---|---|
| Nombre | Nombre artístico del influencer virtual |
| Historia | Origen narrativo, contexto, mundo |
| Personalidad | Tono, voz, actitud, peculiaridades |
| Estética | Estilo visual dominante, referencias |
| Paleta visual | Colores característicos, mood |
| Ropa y accesorios | Elementos recurrentes del personaje |
| Escenarios habituales | Fondos y lugares icónicos |

### 3.2 Biblia visual del personaje

| Elemento | Uso |
|---|---|
| Rostro de referencia | Imagen base de la cara (para IPAdapter/LoRA) |
| Cuerpo y proporciones | Full body shot de referencia |
| Poses frecuentes | 5–10 poses estándar del personaje |
| Expresiones | Alegría, sorpresa, misterio, etc. |
| Outfits catalogados | Conjuntos etiquetados por contexto |
| LoRA asociado | Checkpoint de identidad si existe |
| Prompt base | Texto de arranque optimizado |
| Negative prompt | Filtros para mantener consistencia |

### 3.3 Crear contenido

| Tipo | Motor | Estado futuro |
|---|---|---|
| Posts estáticos | Crear Fotografía | Conectable hoy vía Crear Foto |
| Reels / vídeo corto | I2V + Control movimiento | Requiere motores de vídeo |
| Stories | Crear Fotografía + crop | Conectable hoy |
| Campañas temáticas | Batch de Crear Foto | Requiere batch output |
| Sesiones fotográficas | Batch + composición | Requiere batch + compo |
| Calendario editorial | Módulo de planificación | Requiere módulo nuevo |

### 3.4 Mantener consistencia

El motor de consistencia de Influencer Studio usa exactamente los mismos mecanismos que el módulo de Personajes/Continuidad:
- **Referencias de sujeto** (`subject_refs`) para IPAdapter
- **LoRA del personaje** (si entrenado)
- **Checkpoint recomendado** (según estética)
- **Prompt base fijo** + variaciones de sesión

### 3.5 Exportar y publicar

| Función | Descripción |
|---|---|
| Pack de imágenes | ZIP con todas las generaciones de una sesión |
| Clips de vídeo | Exportación de reels generados |
| Textos de post | Propuestas de copy según tono del personaje |
| Hashtags sugeridos | Basados en estética y temática |
| Metadata | Campos para publicación en redes |
| Calendario | Vista mensual de publicaciones planificadas |

---

## 4. Conexión con módulos existentes de Génesis

| Módulo Génesis | Rol en Influencer Studio |
|---|---|
| **Crear Fotografía** | Motor principal de imágenes del personaje |
| **Personajes / Biblioteca** | Gestor del LoRA y referencias del influencer |
| **Entrenar LoRA** | Crear el "alma visual" del influencer virtual |
| **Continuidad** | Mantener coherencia visual entre sesiones |
| **Imagen → Vídeo** | Animar imágenes del personaje |
| **Control de movimiento** | Dar movimiento específico al personaje |
| **Galería / Historial** | Archivo histórico de contenido generado |
| **Export Studio** | Empaquetar y preparar contenido final |

---

## 5. Caso demo: FLOPPY

### Quién es Floppy

Floppy es un influencer virtual ficticio creado como caso de uso demo de Génesis Studio. Es la **mascota y personaje de demostración** del estudio.

### Historia

> Floppy era un pequeño archivo olvidado en un viejo disquete de 1,44 MB.  
> Durante años quedó perdido entre carpetas, copias de seguridad, fotos antiguas y programas abandonados.  
> Un día despierta dentro de Génesis Studio y empieza a reconstruir su identidad a partir de fragmentos:  
> memorias pixeladas, fotografías incompletas, vídeos rotos, música sintética y sueños de internet antiguo.  
>  
> Floppy no es solo un avatar. Es un personaje con historia, tono, universo visual y capacidad para generar contenido.

### Estética

| Elemento | Descripción |
|---|---|
| Referencia visual | Disquete / floppy disk, interfaz retro-digital |
| Paleta | Cian, magenta, violeta, gris grafito, neón gastado |
| Texturas | Plástico translúcido, píxel suave, pantalla CRT |
| Atmósfera | Archivo perdido, sistema recuperado, nostalgia digital |
| Era | Mezcla de años 80/90 con IA moderna |
| Estilo | Retro-futurista, pop digital, melancólico |

### Personalidad y tono

| Rasgo | Descripción |
|---|---|
| Curioso | Siempre explorando, preguntando |
| Irónico | Humor sutil, auto-consciente de ser IA |
| Creativo | Mezcla referencias de épocas distintas |
| Melancólico | Obsesionado con recuperar recuerdos visuales |
| Lenguaje | Mezcla lenguaje humano y lenguaje de sistema |

### Usos de Floppy en la demo

| Uso | Módulo | Estado |
|---|---|---|
| Demo de personaje consistente | Personajes / Biblia | Futuro |
| Demo de sesión fotográfica | Crear Fotografía | Requiere LoRA |
| Demo de reels / animación | Imagen → Vídeo | Requiere WAN |
| Demo de control de movimiento | Motion Control | PRÓX |
| Demo de posts y campañas | Batch + Export | Futuro |
| Mascota del estudio | Home / Hub | Futuro |
| Demo de voz (futuro) | Módulo audio futuro | Muy futuro |

---

## 6. Reglas de seguridad y producto

### Permitido

- Influencers ficticios creados por el usuario
- Avatares propios / OC (Original Characters)
- Personajes para libros, redes, vídeos, storytelling
- Marcas personales visuales
- Campañas editoriales con personajes ficticios
- Demos con personajes propios del equipo (como Floppy)

### NO permitido

| Caso | Razón |
|---|---|
| Suplantar personas reales sin consentimiento | Ético y legal |
| Deepfakes de personas reales con fines dañinos | Legal, reputacional |
| Menores sexualizados | Legal obligatorio |
| Personajes protegidos por copyright para explotación comercial | Legal |
| Contenido que simule ser una persona real sin etiquetar | Ético, desinformación |

### Medidas técnicas recomendadas

1. Campo obligatorio "Tipo de personaje": Ficticio / OC / Propio
2. Disclaimer visible en Export: "Generado por IA — Personaje ficticio"
3. No guardar datos biométricos de terceros sin consentimiento
4. Feature flag `INFLUENCER_STUDIO_ENABLED=false` por defecto hasta validación legal
5. Revisión de términos de uso del proveedor de LoRA/motor antes de activar

---

## 7. Sprints de desarrollo propuestos

### Sprint 0 — Groundwork (sin UI nueva, reutilizar existente)
1. Crear estructura de datos `InfluencerProfile` en backend
2. Conectar con `characters` existente como base
3. Definir `prompt_base` y `negative_base` como campos del perfil

### Sprint 1 — UI básica de identidad
1. Panel `InfluencerStudioPanel.jsx`
2. Formulario de creación de identidad
3. Biblia visual básica (galería de referencias)

### Sprint 2 — Motor de consistencia
1. Integrar IPAdapter / LoRA del personaje en Crear Fotografía
2. Opción "Usar influencer activo" en el panel de Foto
3. Batch de sesión fotográfica básica

### Sprint 3 — Producción de contenido
1. Generación en batch de posts/stories
2. Export Studio: pack ZIP de sesión
3. Copy y hashtags sugeridos (futuro con LLM)

### Sprint 4 — Floppy como demo
1. Crear LoRA de Floppy (requiere dataset + entrenamiento)
2. Sesión demo de Floppy en Crear Fotografía
3. Demo de animación Floppy en I2V
4. Integrar Floppy como mascota en Home/Hub

---

## 8. Qué NO implementar todavía

- No crear panel `InfluencerStudioPanel.jsx` hasta Sprint 0 aprobado
- No entrenar LoRA de Floppy hasta dataset listo
- No activar calendario editorial hasta módulo de proyectos maduro
- No integrar redes sociales hasta revisión legal
- No usar API de terceros (CapCut, Meta, TikTok) sin contrato
- No mostrar Influencer Studio como funcional en el menú (mantener PRÓX)

---

*Documento estratégico. Sin implementación de código. Revisión recomendada en sprint planning.*
