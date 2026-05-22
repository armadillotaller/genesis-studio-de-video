/**
 * Paso 4 · Equivalencia navegación productiva ↔ bloques Lovable (7 grupos).
 * viewId = id usado en setView(). null + disabled = pantalla pendiente (Paso 7).
 */
import {
    Aperture, Beaker, BookOpen, Camera, Clapperboard, Film, FolderOpen,
    GraduationCap, History, Home, Image as ImageIcon, Landmark, Layers,
    Palette, PenLine, Settings2, SlidersHorizontal, Sparkles, Users, Video, Wand2,
} from "lucide-react";

/** Tabla plana view id ↔ bloque (referencia / docs). */
export const NAV_EQUIVALENCE = [
    { block: "Crear",       viewId: "i2v",              lovablePath: "/",              label: "Inicio",             icon: Home },
    { block: "Crear",       viewId: "foto",             lovablePath: "/foto",          label: "Crear Fotografía",   icon: Aperture },
    { block: "Crear",       viewId: null,               lovablePath: "/soul-portrait", label: "Retrato con alma",   icon: Sparkles, disabled: true, mock: true },
    { block: "Crear",       viewId: null,               lovablePath: "/oneiric",       label: "Onírico",            icon: Wand2, disabled: true, mock: true },
    { block: "Crear",       viewId: "i2v",              lovablePath: "/i2v",           label: "Imagen → Vídeo",     icon: Video },
    { block: "Crear",       viewId: "t2v",              lovablePath: "/t2v",           label: "Texto → Vídeo",      icon: Sparkles },
    { block: "Crear",       viewId: "extend",           lovablePath: "/extend",        label: "Extender clip",      icon: Film },
    { block: "Crear",       viewId: "img_gen",          lovablePath: "/img-gen",       label: "Generar imagen",     icon: ImageIcon },
    { block: "Crear",       viewId: "narrative_prompt", lovablePath: "/director",      label: "Director prompts",   icon: PenLine },
    { block: "Laboratorio", viewId: "effects",          lovablePath: "/effects",       label: "Efectos",            icon: Palette },
    { block: "Laboratorio", viewId: "upscale",          lovablePath: "/upscale",       label: "Upscale",            icon: Layers },
    { block: "Laboratorio", viewId: null,               lovablePath: "/focus-stacking", label: "Focus Stacking",    icon: Camera, disabled: true, mock: true },
    { block: "Laboratorio", viewId: "camera_ia",        lovablePath: "/camera-ia",     label: "Cámara IA",          icon: Camera },
    { block: "Laboratorio", viewId: "sculptor",         lovablePath: "/sculptor",      label: "Escultor",           icon: Wand2 },
    { block: "Laboratorio", viewId: "personalizador",   lovablePath: "/personalizador", label: "Personalizador",  icon: SlidersHorizontal },
    { block: "Referentes",  viewId: "artist_styles",    lovablePath: "/referentes/artistas", label: "Artistas",    icon: Palette },
    { block: "Referentes",  viewId: null,               lovablePath: "/referentes/colecciones", label: "Colecciones", icon: Landmark, disabled: true, mock: true },
    { block: "Referentes",  viewId: null,               lovablePath: "/referentes/movimientos", label: "Movimientos", icon: Layers, disabled: true, mock: true },
    { block: "Personajes",  viewId: "characters",       lovablePath: "/characters",  label: "Personajes",         icon: Users },
    { block: "Personajes",  viewId: "training",         lovablePath: "/training",      label: "Entrenar LoRA",      icon: GraduationCap },
    { block: "Personajes",  viewId: null,               lovablePath: "/continuidad",   label: "Continuidad",        icon: Clapperboard, disabled: true, mock: true },
    { block: "Proyectos",   viewId: null,               lovablePath: "/projects",      label: "Proyectos",          icon: FolderOpen, disabled: true, mock: true },
    { block: "Proyectos",   viewId: null,               lovablePath: "/story-bible",   label: "Story Bible",        icon: BookOpen, disabled: true, mock: true },
    { block: "Proyectos",   viewId: null,               lovablePath: "/review",        label: "Sala de revisión",   icon: PenLine, disabled: true, mock: true },
    { block: "Proyectos",   viewId: null,               lovablePath: "/export",        label: "Export Studio",      icon: Layers, disabled: true, mock: true },
    { block: "Proyectos",   viewId: null,               lovablePath: "/books",         label: "Libros",             icon: BookOpen, disabled: true, mock: true },
    { block: "Biblioteca",  viewId: null,               lovablePath: "/biblioteca-oficio", label: "Biblioteca de oficio", icon: BookOpen, disabled: true, mock: true },
    { block: "Biblioteca",  viewId: "gallery",          lovablePath: "/gallery",       label: "Historial",          icon: History },
    { block: "Biblioteca",  viewId: null,               lovablePath: "/assets",        label: "Activos",            icon: FolderOpen, disabled: true, mock: true },
    { block: "Biblioteca",  viewId: null,               lovablePath: "/marketplace",   label: "LoRAs / Marketplace", icon: Sparkles, disabled: true, mock: true },
    { block: "Sistema",     viewId: null,               lovablePath: "/queue",         label: "Cola de motores",    icon: Layers, disabled: true, mock: true },
    { block: "Sistema",     viewId: null,               lovablePath: "/settings",      label: "Ajustes",            icon: Settings2, disabled: true, mock: true },
    { block: "Sistema",     viewId: null,               lovablePath: "/appearance",    label: "Apariencia",         icon: SlidersHorizontal, disabled: true, mock: true },
    { block: "Sistema",     viewId: null,               lovablePath: "/academia",      label: "Academia",           icon: GraduationCap, disabled: true, mock: true },
];

export const NAV_GROUPS = [
    {
        id: "crear",
        title: "Crear",
        icon: Sparkles,
        defaultViewId: "foto",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Crear"),
    },
    {
        id: "laboratorio",
        title: "Laboratorio",
        icon: Beaker,
        defaultViewId: "effects",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Laboratorio"),
    },
    {
        id: "referentes",
        title: "Referentes",
        icon: Landmark,
        defaultViewId: "artist_styles",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Referentes"),
    },
    {
        id: "personajes",
        title: "Personajes",
        icon: Users,
        defaultViewId: "characters",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Personajes"),
    },
    {
        id: "proyectos",
        title: "Proyectos",
        icon: FolderOpen,
        defaultViewId: null,
        items: NAV_EQUIVALENCE.filter(r => r.block === "Proyectos"),
    },
    {
        id: "biblioteca",
        title: "Biblioteca",
        icon: BookOpen,
        defaultViewId: "gallery",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Biblioteca"),
    },
    {
        id: "sistema",
        title: "Sistema",
        icon: Settings2,
        defaultViewId: null,
        items: NAV_EQUIVALENCE.filter(r => r.block === "Sistema"),
    },
];

const CHARACTER_VIEWS = new Set(["characters", "char_lib", "char_create", "lora_train"]);

export function isNavItemActive(view, item) {
    if (!item.viewId) return false;
    if (item.viewId === "characters") return CHARACTER_VIEWS.has(view);
    return view === item.viewId;
}

export function isNavGroupActive(view, group) {
    return group.items.some(item => isNavItemActive(view, item));
}
