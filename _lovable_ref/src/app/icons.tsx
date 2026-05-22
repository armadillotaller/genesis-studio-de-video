import { SVGProps } from "react";

/**
 * Génesis custom icon set.
 * Line-art 24x24, stroke 1.5, currentColor.
 * Each glyph is hand-designed to evoke the meaning of its section,
 * not a generic UI metaphor.
 */
export interface GIconProps extends Omit<SVGProps<SVGSVGElement>, "size"> {
  size?: number;
  strokeWidth?: number;
}

type GIcon = (p: GIconProps) => JSX.Element;

const base = (p: GIconProps) => ({
  width: p.size ?? 24,
  height: p.size ?? 24,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: p.strokeWidth ?? 1.5,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  ...p,
});

// ── Groups ────────────────────────────────────────────────────────────────
// Crear: chispa / semilla creativa
export const GCrear: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8" />
    <circle cx="12" cy="12" r="2.2" />
  </svg>
);

// Fotografía: cámara fotográfica
export const GFoto: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 8.5h3l1.5-2h9L18 8.5h3a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V9.5a1 1 0 0 1 1-1Z" />
    <circle cx="12" cy="13" r="3.5" />
  </svg>
);

// Vídeo: filmstrip con play
export const GVideo: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3" y="5" width="18" height="14" rx="1.5" />
    <path d="M3 9h3M3 15h3M18 9h3M18 15h3" />
    <path d="m10.5 9.5 4.5 3-4.5 3z" fill="currentColor" stroke="none" />
  </svg>
);

// Laboratorio: alambique con destello
export const GLab: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M9 3h6M10 3v5.2L5.2 17a2 2 0 0 0 1.8 2.9h10a2 2 0 0 0 1.8-2.9L14 8.2V3" />
    <path d="M7.4 14h9.2" />
    <circle cx="10" cy="16.5" r="0.6" fill="currentColor" stroke="none" />
    <circle cx="13.5" cy="17.5" r="0.5" fill="currentColor" stroke="none" />
  </svg>
);

// Personajes: máscara dual
export const GMask: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M4 6c3 0 5 1.2 5 5 0 4-2 7-5 7-1 0-2-.6-2-2 0-4 0-10 2-10Z" />
    <path d="M20 6c-3 0-5 1.2-5 5 0 4 2 7 5 7 1 0 2-.6 2-2 0-4 0-10-2-10Z" />
    <path d="M6.5 10.5h1M16.5 10.5h1" />
  </svg>
);

// Biblioteca: libro abierto con marcador
export const GBook: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 5.5C5.5 4.5 8.5 4.5 12 6c3.5-1.5 6.5-1.5 9-.5v12c-2.5-1-5.5-1-9 .5-3.5-1.5-6.5-1.5-9-.5v-12Z" />
    <path d="M12 6v12" />
    <path d="M16 4v4l1.5-1L19 8V4" />
  </svg>
);

// ── Items ─────────────────────────────────────────────────────────────────
// Inicio: hogar con sol naciente
export const GHome: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3.5 11.5 12 4l8.5 7.5" />
    <path d="M5.5 10.5V19a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-8.5" />
    <path d="M10 20v-4.5a2 2 0 0 1 4 0V20" />
  </svg>
);

// Retrato con alma: silueta con aura
export const GSoul: GIcon = (p) => (
  <svg {...base(p)}>
    <circle cx="12" cy="9" r="3.2" />
    <path d="M5.5 19.5c1-3.5 3.7-5.5 6.5-5.5s5.5 2 6.5 5.5" />
    <path d="M3.5 9.5C4.5 6 7.8 3.5 12 3.5s7.5 2.5 8.5 6" strokeDasharray="0.5 2" />
  </svg>
);

// Onírico: luna creciente con estrellas
export const GOneiric: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M19 14.5A7.5 7.5 0 1 1 10.5 5a6 6 0 0 0 8.5 9.5Z" />
    <path d="M5 5.5 5.7 7 7 7.5 5.7 8 5 9.5 4.3 8 3 7.5 4.3 7Z" />
    <path d="M17 4.5 17.4 5.5 18.5 6 17.4 6.5 17 7.5 16.6 6.5 15.5 6 16.6 5.5Z" />
  </svg>
);

// Crear Fotografía: diafragma de cámara
export const GAperture: GIcon = (p) => (
  <svg {...base(p)}>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 3.5 8.5 11M20.5 12 12 11M16.5 19.5 12 11M3.5 12l8 .5M7.5 4.5 12 11M7.5 19.5 12 11" />
  </svg>
);

// Imagen → Vídeo: marco con flecha hacia play
export const GI2V: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="2.5" y="6" width="8" height="8" rx="1.2" />
    <path d="M5 11.5 7 9.5l1.5 1.5L10 9" />
    <path d="M11 13h2.5" />
    <path d="M14.5 10 17 12.5l-2.5 2.5" />
    <path d="M14 18h6.5a1 1 0 0 0 1-1v-6a1 1 0 0 0-1-1H18" />
    <path d="m17 14 3 2.5-3 2.5z" fill="currentColor" stroke="none" />
  </svg>
);

// Texto → Vídeo: líneas de texto con play
export const GT2V: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 6h8M3 9.5h8M3 13h5" />
    <rect x="12.5" y="11" width="9" height="8" rx="1.2" />
    <path d="m16 13.5 3 1.5-3 1.5z" fill="currentColor" stroke="none" />
  </svg>
);

// Extender clip: filmstrip extendido
export const GExtend: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="2.5" y="7" width="11" height="10" rx="1.2" />
    <path d="M5 7v10M11 7v10" />
    <path d="M16 12h6M19 9l3 3-3 3" />
  </svg>
);

// Director de prompts: claqueta con pluma
export const GDirector: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 9h18l-1.2 9.2a1.5 1.5 0 0 1-1.5 1.3H5.7a1.5 1.5 0 0 1-1.5-1.3L3 9Z" />
    <path d="M3 9 5 5h14l2 4" />
    <path d="m8 5-1.5 4M13 5l-1.5 4M18 5l-1.5 4" />
    <path d="M10 13.5c1.5-1 3-1 4.5 0M10 16c1.5-1 3-1 4.5 0" />
  </svg>
);

// Escultor: cincel sobre piedra
export const GSculptor: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M14 4 20 10l-3 3-6-6 3-3Z" />
    <path d="m11 7-7 7v4h4l7-7" />
    <path d="M4 18h6" />
  </svg>
);

// Cámara IA: cámara con chip/circuito
export const GCameraAI: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 8.5h3l1.5-2h5L14 8.5h3.5a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H4.5A1.5 1.5 0 0 1 3 17v-8.5Z" />
    <rect x="8.5" y="10.5" width="5" height="5" rx="0.8" />
    <path d="M10 10.5v-1M12 10.5v-1M10 16.5v-1M12 16.5v-1M8.5 12h-1M8.5 14h-1M13.5 12h1M13.5 14h1" />
  </svg>
);

// Efectos: prisma con haces
export const GEffects: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M11 4 5 14l6 6 6-6-6-10Z" />
    <path d="M5 14h12" />
    <path d="M2.5 9 5 14M21.5 9 17 14M11 4v16" />
  </svg>
);

// Upscale: arrows expand
export const GUpscale: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="7" y="7" width="10" height="10" rx="1" />
    <path d="M3 8V4h4M21 8V4h-4M3 16v4h4M21 16v4h-4" />
    <path d="m5 5 4 4M19 5l-4 4M5 19l4-4M19 19l-4-4" />
  </svg>
);

// Personalizador: sliders verticales
export const GSliders: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M6 3v6M6 13v8M12 3v10M12 17v4M18 3v3M18 10v11" />
    <circle cx="6" cy="11" r="2" />
    <circle cx="12" cy="15" r="2" />
    <circle cx="18" cy="8" r="2" />
  </svg>
);

// Personajes: dos perfiles
export const GPeople: GIcon = (p) => (
  <svg {...base(p)}>
    <circle cx="9" cy="8" r="3" />
    <path d="M3 19c.6-3 3-5 6-5s5.4 2 6 5" />
    <circle cx="17" cy="6.5" r="2.2" />
    <path d="M14.5 14c2 0 4 1 5 3 .4.8-.2 1.5-1 1.5h-2" />
  </svg>
);

// Entrenar LoRA: cerebro con nodos
export const GTraining: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M9 4.5C7 4.5 5.5 6 5.5 8c-1.5.5-2 2-1.5 3.3-.8 1-.5 2.7 1 3.2 0 1.8 1.5 3 3 3 .8 1 2 1.5 3 1V4.5c-.5-.5-1.2-1-2-1Z" />
    <path d="M15 4.5c2 0 3.5 1.5 3.5 3.5 1.5.5 2 2 1.5 3.3.8 1 .5 2.7-1 3.2 0 1.8-1.5 3-3 3-.8 1-2 1.5-3 1" />
    <path d="M9 9h2M13 12h2M9 14h2" />
  </svg>
);

// Colecciones: paleta
export const GArtists: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M12 3.5c-5 0-9 3.5-9 8 0 3 2 5 4.5 5 1 0 1.5-.5 1.5-1.5 0-.5-.3-.8-.3-1.3 0-.8.7-1.5 1.5-1.5H13c4 0 8-2.5 8-6 0-1.7-4-2.7-9-2.7Z" />
    <circle cx="7" cy="9" r="1" fill="currentColor" stroke="none" />
    <circle cx="11" cy="6.5" r="1" fill="currentColor" stroke="none" />
    <circle cx="16" cy="7" r="1" fill="currentColor" stroke="none" />
    <circle cx="18" cy="11" r="1" fill="currentColor" stroke="none" />
  </svg>
);

// Historial: reloj de arena
export const GHistory: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M6 3h12M6 21h12" />
    <path d="M7 3c0 5 10 5 10 9s-10 4-10 9" />
    <path d="M17 3c0 5-10 5-10 9s10 4 10 9" />
  </svg>
);

// Proyectos: carpetas en constelación
export const GProjects: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 7.5a1 1 0 0 1 1-1h4l2 2h9a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7.5Z" />
    <path d="M7 11h4M7 14h7" />
  </svg>
);

// Activos: gema / cristal
export const GAssets: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M12 3 4 10l8 11 8-11-8-7Z" />
    <path d="M4 10h16M9 10l3-7 3 7M9 10l3 11M15 10l-3 11" />
  </svg>
);

// Cola: pila de capas con punto activo
export const GQueue: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3" y="4.5" width="18" height="3.5" rx="1" />
    <rect x="3" y="10.5" width="18" height="3.5" rx="1" />
    <rect x="3" y="16.5" width="18" height="3.5" rx="1" />
    <circle cx="6.5" cy="6.25" r="0.8" fill="currentColor" stroke="none" />
    <circle cx="6.5" cy="12.25" r="0.8" fill="currentColor" stroke="none" />
    <circle cx="6.5" cy="18.25" r="0.8" fill="currentColor" stroke="none" />
  </svg>
);

// Apariencia: media luna sol/luna (tema)
export const GAppearance: GIcon = (p) => (
  <svg {...base(p)}>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 3.5a8.5 8.5 0 0 0 0 17Z" fill="currentColor" stroke="none" opacity=".85" />
    <path d="M12 3.5v17" />
  </svg>
);

// Ajustes: rueda dentada minimalista
export const GSettings: GIcon = (p) => (
  <svg {...base(p)}>
    <circle cx="12" cy="12" r="3" />
    <path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.2 5.2l2.1 2.1M16.7 16.7l2.1 2.1M18.8 5.2l-2.1 2.1M7.3 16.7l-2.1 2.1" />
  </svg>
);

// Academia: columna clásica con capitel y libro
export const GAcademia: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M4 5h16M5 7h14M7 7v11M17 7v11M10 7v11M14 7v11M4 20h16" />
    <path d="M9 11h6M9 14h6" />
  </svg>
);

// Focus Stacking: capas/planos solapados con foco
export const GFocusStack: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3" y="4" width="14" height="10" rx="1.2" />
    <rect x="6" y="7" width="14" height="10" rx="1.2" />
    <circle cx="13" cy="12" r="2.2" />
    <path d="M13 9v-1M13 16v-1M10 12H9M17 12h-1" />
  </svg>
);

// Referentes: marco editorial con punto focal
export const GReferentes: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3.5" y="3.5" width="17" height="17" rx="1.2" />
    <path d="M3.5 16.5l5-4 4 3 3.5-2.5 4.5 3" />
    <circle cx="16" cy="8" r="1.4" />
  </svg>
);

// Colecciones: pila de tarjetas curadas
export const GColecciones: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="6.5" y="3.5" width="13" height="13" rx="1.2" />
    <path d="M4.5 6.5v12a1 1 0 0 0 1 1h12" />
    <path d="M9.5 8h7M9.5 11h5" />
  </svg>
);

// Movimientos: columna clásica / corriente visual
export const GMovimientos: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M4 5h16M5 8h14" />
    <path d="M8 8v10M12 8v10M16 8v10" />
    <path d="M4 19h16" />
  </svg>
);

// Libros: libro abierto editorial con marcador
export const GBooks: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3.5 5.5h5.5a3 3 0 0 1 3 3v10.5" />
    <path d="M20.5 5.5H15a3 3 0 0 0-3 3v10.5" />
    <path d="M3.5 5.5v12.5a1 1 0 0 0 1 1H12" />
    <path d="M20.5 5.5v12.5a1 1 0 0 1-1 1H12" />
    <path d="M16 5.5v5l1.5-1 1.5 1v-5" />
  </svg>
);

// Continuidad: rectángulos enlazados con cadena
export const GContinuity: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3" y="8" width="6" height="8" rx="1" />
    <rect x="15" y="8" width="6" height="8" rx="1" />
    <path d="M9 12h6" />
    <circle cx="11" cy="12" r="0.8" fill="currentColor" stroke="none" />
    <circle cx="13" cy="12" r="0.8" fill="currentColor" stroke="none" />
  </svg>
);

// Story Bible: libro con marca-página + estrella
export const GStoryBible: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M5 4h11a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2V4Z" />
    <path d="M5 18a2 2 0 0 1 2-2h11" />
    <path d="m12 8 .9 1.9 2.1.3-1.5 1.5.4 2.1L12 12.9l-1.9 1 .4-2.1L9 10.2l2.1-.3Z" />
  </svg>
);

// Sala de revisión: paneles A/B con tick
export const GReview: GIcon = (p) => (
  <svg {...base(p)}>
    <rect x="3" y="5" width="8" height="11" rx="1" />
    <rect x="13" y="5" width="8" height="11" rx="1" />
    <path d="M6 19h12" />
    <path d="m15 9.5 1.4 1.4L19 8.5" />
  </svg>
);

// Export: bandeja con flecha + capas
export const GExport: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M12 3v10" />
    <path d="m8.5 9.5 3.5 3.5 3.5-3.5" />
    <path d="M4 14v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4" />
    <path d="M7 16h2M15 16h2" />
  </svg>
);

// Biblioteca de oficio: paleta + regla técnica
export const GCraft: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 11c0-4 4-7 8-7s7 2.5 7 5.5c0 2-1.8 3-3.5 3H12c-1 0-1.5.7-1.5 1.5 0 .6.5 1 .5 1.7 0 1-.8 1.5-1.8 1.5C5.5 17.2 3 14.5 3 11Z" />
    <circle cx="7" cy="9.5" r="0.9" fill="currentColor" stroke="none" />
    <circle cx="11" cy="7" r="0.9" fill="currentColor" stroke="none" />
    <circle cx="15" cy="8" r="0.9" fill="currentColor" stroke="none" />
    <path d="M16 17l4 4M18 19l1-1" />
  </svg>
);

// Marketplace: etiqueta/tag con nodo
export const GMarketplace: GIcon = (p) => (
  <svg {...base(p)}>
    <path d="M3 12V4h8l9.5 9.5a1.5 1.5 0 0 1 0 2.1l-5.9 5.9a1.5 1.5 0 0 1-2.1 0L3 12Z" />
    <circle cx="7.5" cy="7.5" r="1.5" />
  </svg>
);

