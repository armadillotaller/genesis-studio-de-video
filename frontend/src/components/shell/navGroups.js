/**
 * Sprint B · Menús profesionales + motor real visible
 * 7 grupos reorganizados: Crear, Editar, Referentes, Personajes, Galería, Motores, Demo
 *
 * status: "real"     → REAL  (sin badge — es el estado normal)
 *         "semi"     → BETA  (badge ámbar, requiere motor/configuración)
 *         "demo"     → DEMO  (badge naranja, modo mock/demo)
 *         "upcoming" → PRÓX  (badge gris, ítem deshabilitado, no funcional todavía)
 *
 * PRÓX items: viewId = null → disabled en flyout, no ruta, no stub page.
 */
import {
    Aperture, Beaker, BookOpen, Camera, Clapperboard, Film, FolderOpen,
    GraduationCap, History, Home, Image as ImageIcon, Landmark, Layers,
    Palette, PenLine, Search, Settings2, SlidersHorizontal, Sparkles,
    Star, Users, Video, Wand2,
} from "lucide-react";

/** Tabla plana viewId ↔ bloque. viewId = null → ítem deshabilitado (PRÓX). */
export const NAV_EQUIVALENCE = [

    // ── CREAR ─────────────────────────────────────────────────────────────
    { block: "Crear",      viewId: "home",               label: "Inicio",                icon: Home,              status: "real" },
    { block: "Crear",      viewId: "foto",               label: "Crear Fotografía",      icon: Aperture,          status: "real" },
    { block: "Crear",      viewId: "i2v",                label: "Imagen → Vídeo",        icon: Video,             status: "semi",     semiNote: "Requiere ComfyUI + WAN configurado" },
    { block: "Crear",      viewId: "t2v",                label: "Texto → Vídeo",         icon: Sparkles,          status: "semi",     semiNote: "Requiere ComfyUI + WAN configurado" },
    { block: "Crear",      viewId: "extend",             label: "Extender clip",         icon: Film,              status: "semi",     semiNote: "Requiere ComfyUI + WAN configurado" },
    { block: "Crear",      viewId: null,                 label: "Control de movimiento", icon: Clapperboard,      status: "upcoming", tier: "secondary" },

    // ── EDITAR ────────────────────────────────────────────────────────────
    { block: "Editar",     viewId: "effects",            label: "Mejora IA",             icon: Palette,           status: "real" },
    { block: "Editar",     viewId: "narrative_prompt",   label: "Director Visual",       icon: PenLine,           status: "real" },
    { block: "Editar",     viewId: "upscale",            label: "Upscale",               icon: Layers,            status: "semi",     semiNote: "Requiere ComfyUI conectado" },
    { block: "Editar",     viewId: "sculptor",           label: "Escultor / Inpaint",    icon: Wand2,             status: "semi",     semiNote: "Requiere ComfyUI conectado" },
    { block: "Editar",     viewId: "personalizador",     label: "Personalizador",        icon: SlidersHorizontal, status: "semi",     tier: "secondary" },
    { block: "Editar",     viewId: "stub_focus_stacking",label: "Focus Stacking",        icon: Camera,            status: "upcoming", mock: true, stub: true, tier: "secondary" },

    // ── REFERENTES ────────────────────────────────────────────────────────
    { block: "Referentes", viewId: "artist_styles",      label: "Artistas",              icon: Palette,           status: "real" },
    { block: "Referentes", viewId: "ref_collections",    label: "Colecciones",           icon: Landmark,          status: "semi",     tier: "secondary" },
    { block: "Referentes", viewId: "ref_movements",      label: "Movimientos",           icon: Layers,            status: "semi",     tier: "secondary" },

    // ── PERSONAJES ────────────────────────────────────────────────────────
    { block: "Personajes", viewId: "characters",         label: "Biblioteca",            icon: Users,             status: "real" },
    { block: "Personajes", viewId: "training",           label: "Entrenar LoRA",         icon: GraduationCap,     status: "semi" },
    { block: "Personajes", viewId: "continuity",         label: "Continuidad",           icon: Clapperboard,      status: "semi" },
    { block: "Personajes", viewId: "marketplace",        label: "LoRAs / Marketplace",   icon: Sparkles,          status: "semi",     tier: "secondary" },
    { block: "Personajes", viewId: null,                 label: "Influencer Studio",     icon: Star,              status: "upcoming", tier: "secondary",
        description: "Crear influencers virtuales, avatares, campañas y personajes consistentes · Caso demo: Floppy" },

    // ── GALERÍA ───────────────────────────────────────────────────────────
    { block: "Galería",    viewId: "gallery",            label: "Historial",             icon: History,           status: "real" },
    { block: "Galería",    viewId: "projects",           label: "Proyectos",             icon: FolderOpen,        status: "semi" },
    { block: "Galería",    viewId: "story_bible",        label: "Story Bible",           icon: BookOpen,          status: "semi" },
    { block: "Galería",    viewId: "export_studio",      label: "Export Studio",         icon: Layers,            status: "semi" },
    { block: "Galería",    viewId: "review_room",        label: "Sala de revisión",      icon: PenLine,           status: "semi",     tier: "secondary" },
    { block: "Galería",    viewId: "assets",             label: "Activos",               icon: FolderOpen,        status: "semi",     tier: "secondary" },
    { block: "Galería",    viewId: "craft_library",      label: "Biblioteca de oficio",  icon: BookOpen,          status: "semi",     tier: "secondary" },
    { block: "Galería",    viewId: "books",              label: "Libros",                icon: BookOpen,          status: "semi",     tier: "secondary" },

    // ── MOTORES ───────────────────────────────────────────────────────────
    { block: "Motores",    viewId: "settings_hub",       label: "Estado del motor",      icon: Settings2,         status: "real" },
    { block: "Motores",    viewId: "queue",              label: "Cola de generación",    icon: Layers,            status: "real" },
    { block: "Motores",    viewId: "appearance_hub",     label: "Apariencia",            icon: SlidersHorizontal, status: "semi",     tier: "secondary" },
    { block: "Motores",    viewId: "academia",           label: "Academia",              icon: GraduationCap,     status: "semi",     tier: "secondary" },
    { block: "Motores",    viewId: null,                 label: "Buscar motores nuevos", icon: Search,            status: "upcoming", tier: "secondary" },

    // ── DEMO / LABORATORIO ────────────────────────────────────────────────
    { block: "Demo",       viewId: "camera_ia",          label: "Cámara IA encuadre",    icon: Camera,            status: "demo" },
    { block: "Demo",       viewId: "oneiric",            label: "Onírico",               icon: Wand2,             status: "semi" },
    { block: "Demo",       viewId: "img_gen",            label: "Generar imagen (lab)",  icon: ImageIcon,         status: "semi",     tier: "secondary" },
    { block: "Demo",       viewId: "stub_soul_portrait", label: "Retrato con alma",      icon: Sparkles,          status: "upcoming", mock: true, stub: true, tier: "secondary" },
];

export function splitNavItems(items) {
    const primary = items.filter(i => i.tier !== "secondary");
    const secondary = items.filter(i => i.tier === "secondary");
    return { primary, secondary };
}

export const NAV_GROUPS = [
    {
        id: "crear",
        title: "Crear",
        icon: Aperture,
        defaultViewId: "foto",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Crear"),
    },
    {
        id: "editar",
        title: "Editar",
        icon: Wand2,
        defaultViewId: "effects",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Editar"),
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
        id: "galeria",
        title: "Galería",
        icon: FolderOpen,
        defaultViewId: "gallery",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Galería"),
    },
    {
        id: "motores",
        title: "Motores",
        icon: Settings2,
        defaultViewId: "settings_hub",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Motores"),
    },
    {
        id: "demo",
        title: "Demo",
        icon: Beaker,
        defaultViewId: "camera_ia",
        items: NAV_EQUIVALENCE.filter(r => r.block === "Demo"),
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
