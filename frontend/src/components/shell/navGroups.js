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
    { block: "Crear",       viewId: "home",             lovablePath: "/",              label: "Inicio",             icon: Home },
    { block: "Crear",       viewId: "foto",             lovablePath: "/foto",          label: "Crear Fotografía",   icon: Aperture },
    { block: "Crear",       viewId: "stub_soul_portrait", lovablePath: "/soul-portrait", label: "Retrato con alma",   icon: Sparkles, mock: true, stub: true },
    { block: "Crear",       viewId: "stub_oneiric",       lovablePath: "/oneiric",       label: "Onírico",            icon: Wand2, mock: true, stub: true },
    { block: "Crear",       viewId: "i2v",              lovablePath: "/i2v",           label: "Imagen → Vídeo",     icon: Video },
    { block: "Crear",       viewId: "t2v",              lovablePath: "/t2v",           label: "Texto → Vídeo",      icon: Sparkles },
    { block: "Crear",       viewId: "extend",           lovablePath: "/extend",        label: "Extender clip",      icon: Film },
    { block: "Crear",       viewId: "img_gen",          lovablePath: "/img-gen",       label: "Generar imagen",     icon: ImageIcon },
    { block: "Crear",       viewId: "narrative_prompt", lovablePath: "/director",      label: "Director prompts",   icon: PenLine },
    { block: "Laboratorio", viewId: "effects",          lovablePath: "/effects",       label: "Efectos",            icon: Palette },
    { block: "Laboratorio", viewId: "upscale",          lovablePath: "/upscale",       label: "Upscale",            icon: Layers },
    { block: "Laboratorio", viewId: "stub_focus_stacking", lovablePath: "/focus-stacking", label: "Focus Stacking",    icon: Camera, mock: true, stub: true },
    { block: "Laboratorio", viewId: "camera_ia",        lovablePath: "/camera-ia",     label: "Cámara IA",          icon: Camera },
    { block: "Laboratorio", viewId: "sculptor",         lovablePath: "/sculptor",      label: "Escultor",           icon: Wand2 },
    { block: "Laboratorio", viewId: "personalizador",   lovablePath: "/personalizador", label: "Personalizador",  icon: SlidersHorizontal },
    { block: "Referentes",  viewId: "artist_styles",    lovablePath: "/referentes/artistas", label: "Artistas",    icon: Palette },
    { block: "Referentes",  viewId: "stub_ref_colecciones", lovablePath: "/referentes/colecciones", label: "Colecciones", icon: Landmark, mock: true, stub: true },
    { block: "Referentes",  viewId: "stub_ref_movimientos", lovablePath: "/referentes/movimientos", label: "Movimientos", icon: Layers, mock: true, stub: true },
    { block: "Personajes",  viewId: "characters",       lovablePath: "/characters",  label: "Personajes",         icon: Users },
    { block: "Personajes",  viewId: "training",         lovablePath: "/training",      label: "Entrenar LoRA",      icon: GraduationCap },
    { block: "Personajes",  viewId: "stub_continuidad",   lovablePath: "/continuidad",   label: "Continuidad",        icon: Clapperboard, mock: true, stub: true },
    { block: "Proyectos",   viewId: "stub_projects",      lovablePath: "/projects",      label: "Proyectos",          icon: FolderOpen, mock: true, stub: true },
    { block: "Proyectos",   viewId: "stub_story_bible",   lovablePath: "/story-bible",   label: "Story Bible",        icon: BookOpen, mock: true, stub: true },
    { block: "Proyectos",   viewId: "stub_review",        lovablePath: "/review",        label: "Sala de revisión",   icon: PenLine, mock: true, stub: true },
    { block: "Proyectos",   viewId: "stub_export",        lovablePath: "/export",        label: "Export Studio",      icon: Layers, mock: true, stub: true },
    { block: "Proyectos",   viewId: "stub_books",         lovablePath: "/books",         label: "Libros",             icon: BookOpen, mock: true, stub: true },
    { block: "Biblioteca",  viewId: "stub_craft_library", lovablePath: "/biblioteca-oficio", label: "Biblioteca de oficio", icon: BookOpen, mock: true, stub: true },
    { block: "Biblioteca",  viewId: "gallery",          lovablePath: "/gallery",       label: "Historial",          icon: History },
    { block: "Biblioteca",  viewId: "stub_assets",        lovablePath: "/assets",        label: "Activos",            icon: FolderOpen, mock: true, stub: true },
    { block: "Biblioteca",  viewId: "stub_marketplace",   lovablePath: "/marketplace",   label: "LoRAs / Marketplace", icon: Sparkles, mock: true, stub: true },
    { block: "Sistema",     viewId: "stub_queue",         lovablePath: "/queue",         label: "Cola de motores",    icon: Layers, mock: true, stub: true },
    { block: "Sistema",     viewId: "stub_settings",      lovablePath: "/settings",      label: "Ajustes",            icon: Settings2, mock: true, stub: true },
    { block: "Sistema",     viewId: "stub_appearance",    lovablePath: "/appearance",    label: "Apariencia",         icon: SlidersHorizontal, mock: true, stub: true },
    { block: "Sistema",     viewId: "stub_academia",      lovablePath: "/academia",      label: "Academia",           icon: GraduationCap, mock: true, stub: true },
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
        defaultViewId: "stub_projects",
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
        /** Flyout «Ajustes» sigue en stub; clic en icono del grupo abre motor real. */
        defaultViewId: "stub_settings",
        defaultClick: "engine_dialog",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Sistema"),
    },
];

const CHARACTER_VIEWS = new Set(["characters", "char_lib", "char_create", "lora_train"]);

export function isNavItemActive(view, item) {
    if (!item.viewId) return false;
    if (item.viewId === "characters") return CHARACTER_VIEWS.has(view);
    if (item.stub) return view === item.viewId;
    return view === item.viewId;
}

export function isNavGroupActive(view, group) {
    return group.items.some(item => isNavItemActive(view, item));
}
