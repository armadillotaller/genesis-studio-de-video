import {
  GHome, GSoul, GOneiric, GAperture, GI2V, GT2V, GExtend, GDirector,
  GSculptor, GCameraAI, GEffects, GUpscale, GSliders,
  GPeople, GTraining, GArtists,
  GHistory, GProjects, GAssets, GQueue,
  GAppearance, GSettings, GAcademia,
  GColecciones, GMovimientos,
  GBooks, GFocusStack,
  GContinuity, GStoryBible, GReview, GExport, GCraft, GMarketplace,
  GIconProps,
} from "./icons";

export type NavIcon = (p: GIconProps) => JSX.Element;

export interface NavItem {
  id: string;
  label: string;
  path: string;
  icon: NavIcon;
}

export interface NavSection {
  title: string;
  items: NavItem[];
}

export const NAV: NavSection[] = [
  {
    title: "Crear",
    items: [
      { id: "hub",           label: "Inicio",            path: "/",              icon: GHome },
      { id: "foto",          label: "Crear Fotografía",  path: "/foto",          icon: GAperture },
      { id: "soul_portrait", label: "Retrato con alma",  path: "/soul-portrait", icon: GSoul },
      { id: "oneiric",       label: "Onírico",           path: "/oneiric",       icon: GOneiric },
      { id: "i2v",           label: "Imagen → Vídeo",    path: "/i2v",           icon: GI2V },
      { id: "t2v",           label: "Texto → Vídeo",     path: "/t2v",           icon: GT2V },
      { id: "extend",        label: "Extender clip",     path: "/extend",        icon: GExtend },
      { id: "narrative",     label: "Director prompts",  path: "/director",      icon: GDirector },
    ],
  },
  {
    title: "Laboratorio",
    items: [
      { id: "effects",     label: "Efectos",        path: "/effects",        icon: GEffects },
      { id: "upscale",     label: "Upscale",        path: "/upscale",        icon: GUpscale },
      { id: "focus_stack", label: "Focus Stacking", path: "/focus-stacking", icon: GFocusStack },
      { id: "camera_ia",   label: "Cámara IA",      path: "/camera-ia",      icon: GCameraAI },
      { id: "sculptor",    label: "Escultor",       path: "/sculptor",       icon: GSculptor },
      { id: "personal",    label: "Personalizador", path: "/personalizador", icon: GSliders },
    ],
  },
  {
    title: "Referentes",
    items: [
      { id: "ref_artistas",    label: "Artistas",    path: "/referentes/artistas",    icon: GArtists },
      { id: "ref_colecciones", label: "Colecciones", path: "/referentes/colecciones", icon: GColecciones },
      { id: "ref_movimientos", label: "Movimientos", path: "/referentes/movimientos", icon: GMovimientos },
    ],
  },
  {
    title: "Personajes",
    items: [
      { id: "characters", label: "Personajes",    path: "/characters",  icon: GPeople },
      { id: "training",   label: "Entrenar LoRA", path: "/training",    icon: GTraining },
      { id: "continuity", label: "Continuidad",   path: "/continuidad", icon: GContinuity },
    ],
  },
  {
    title: "Proyectos",
    items: [
      { id: "projects",    label: "Proyectos",        path: "/projects",    icon: GProjects },
      { id: "story_bible", label: "Story Bible",      path: "/story-bible", icon: GStoryBible },
      { id: "review",      label: "Sala de revisión", path: "/review",      icon: GReview },
      { id: "export",      label: "Export Studio",    path: "/export",      icon: GExport },
      { id: "books",       label: "Libros",           path: "/books",       icon: GBooks },
    ],
  },
  {
    title: "Biblioteca",
    items: [
      { id: "craft",       label: "Biblioteca de oficio", path: "/biblioteca-oficio", icon: GCraft },
      { id: "gallery",     label: "Historial",            path: "/gallery",           icon: GHistory },
      { id: "assets",      label: "Activos",              path: "/assets",            icon: GAssets },
      { id: "marketplace", label: "LoRAs / Marketplace",  path: "/marketplace",       icon: GMarketplace },
    ],
  },
  {
    title: "Sistema",
    items: [
      { id: "queue",      label: "Cola de motores", path: "/queue",      icon: GQueue },
      { id: "settings",   label: "Ajustes",         path: "/settings",   icon: GSettings },
      { id: "appearance", label: "Apariencia",      path: "/appearance", icon: GAppearance },
      { id: "academia",   label: "Academia",        path: "/academia",   icon: GAcademia },
    ],
  },
];

// Footer vacío: Ajustes / Apariencia / Academia viven ahora dentro del bloque Sistema.
export const FOOTER_NAV: NavItem[] = [];
