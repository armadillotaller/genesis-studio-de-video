/**
 * Sprint B · Menús profesionales + motor real visible
 * 7 grupos reorganizados: Crear, Editar, Referentes, Personajes, Galería, Motores, Demo
 *
 * status: "real"     → pantalla real (sin badge principal)
 *         "beta"     → módulo parcial / inestable
 *         "demo"     → modo demo / mock
 *         "upcoming" → PRÓX — deshabilitado (viewId null)
 *
 * requirement: requisito de motor/datos (sublabel, NO es estado de producto)
 *
 * PRÓX items: viewId = null → disabled en flyout.
 */
import {
    Aperture, Beaker, BookOpen, Camera, Clapperboard, Film, FolderOpen,
    Clock, GraduationCap, History, Home, Image as ImageIcon, Landmark, Layers,
    Palette, PenLine, Pencil, Search, Settings2, SlidersHorizontal, Sparkles,
    Star, Users, Video, Wand2,
} from "lucide-react";

/** Tabla plana viewId ↔ bloque. viewId = null → ítem deshabilitado (PRÓX). */
export const NAV_EQUIVALENCE = [

    // ── CREAR ─────────────────────────────────────────────────────────────
    { block: "Crear",      viewId: "home",               label: "Inicio",                icon: Home,              status: "real" },
    { block: "Crear",      viewId: "crear",              label: "Crear (asistente)",     icon: Sparkles,          status: "real",
        requirement: "Te pregunta qué quieres y elige el motor" },
    { block: "Crear",      viewId: "crear_guiado",       label: "Ilustración guiada",    icon: Sparkles,          status: "real",
        requirement: "Pregunta a pregunta. El motor elige el resto." },
    { block: "Crear",      viewId: "foto",               label: "Crear Fotografía",      icon: Aperture,          status: "real",
        requirement: "Menú completo. Se queda hasta probar el camino nuevo." },
    { block: "Crear",      viewId: "foto_refs",          label: "Tú en otra escena",     icon: ImageIcon,         status: "real",
        requirement: "Tú + escenas a imitar · ComfyUI" },
    { block: "Crear",      viewId: "klein_edit",         label: "Tu foto + texto",       icon: Wand2,             status: "real",
        requirement: "Tu foto + botones de acto · mamada, trío, DP · ComfyUI" },
    { block: "Crear",      viewId: "i2v",                label: "Imagen → Vídeo",        icon: Video,             status: "real",     requirement: "Requiere ComfyUI / WAN" },
    { block: "Crear",      viewId: "t2v",                label: "Texto → Vídeo",         icon: Sparkles,          status: "real",     requirement: "Requiere ComfyUI / WAN" },
    { block: "Crear",      viewId: "extend",             label: "Extender clip",         icon: Film,              status: "real",     requirement: "Requiere ComfyUI / WAN" },
    { block: "Crear",      viewId: "motion",             label: "Control de movimiento", icon: Clapperboard,      status: "beta",     requirement: "Foto + vídeo de referencia · ComfyUI" },

    // ── EDITAR ────────────────────────────────────────────────────────────
    { block: "Editar",     viewId: "effects",            label: "Mejora IA",             icon: Palette,           status: "real" },
    { block: "Editar",     viewId: "narrative_prompt",   label: "Director Visual",       icon: PenLine,           status: "real" },
    { block: "Editar",     viewId: "upscale",            label: "Upscale",               icon: Layers,            status: "real",     requirement: "Requiere ComfyUI" },
    { block: "Editar",     viewId: "sculptor",           label: "Escultor / Inpaint",    icon: Wand2,             status: "real",     requirement: "Requiere ComfyUI" },
    { block: "Editar",     viewId: "identity_edit",      label: "Cambiar rostro / cuerpo", icon: Users,           status: "real",     requirement: "Solo local · ComfyUI" },
    { block: "Editar",     viewId: "camera_ia",          label: "Cámara IA · nuevo ángulo", icon: Camera,         status: "beta",     requirement: "Requiere ComfyUI" },
    { block: "Editar",     viewId: "personalizador",     label: "Personalizador",        icon: SlidersHorizontal, status: "beta",     tier: "secondary" },
    { block: "Editar",     viewId: "stub_focus_stacking",label: "Focus Stacking",        icon: Camera,            status: "upcoming", mock: true, stub: true, tier: "secondary" },

    // ── REFERENTES ────────────────────────────────────────────────────────
    { block: "Referentes", viewId: "artist_styles",      label: "Artistas",              icon: Palette,           status: "real" },
    { block: "Referentes", viewId: "ngn_carboncillo",    label: "Carboncillo NGN-01",    icon: Pencil,            status: "real",     requirement: "Requiere ComfyUI" },
    { block: "Referentes", viewId: "ref_collections",    label: "Colecciones",           icon: Landmark,          status: "real",     requirement: "Biblioteca", tier: "secondary" },
    { block: "Referentes", viewId: "ref_movements",      label: "Movimientos",           icon: Layers,            status: "real",     requirement: "Biblioteca", tier: "secondary" },

    // ── PERSONAJES ────────────────────────────────────────────────────────
    { block: "Personajes", viewId: "estudio_personaje",  label: "Estudio de personaje",  icon: Users,             status: "real",
        requirement: "Fotos → recortes → canónigo → LoRA" },
    { block: "Personajes", viewId: "characters",         label: "Biblioteca",            icon: Users,             status: "real" },
    { block: "Personajes", viewId: "char_evolution",    label: "Evolución de personaje", icon: Clock,          status: "beta",     requirement: "Solo local · ComfyUI · adultos" },
    { block: "Personajes", viewId: "training",           label: "Entrenar LoRA",         icon: GraduationCap,     status: "real",     requirement: "Requiere Kohya" },
    { block: "Personajes", viewId: "continuity",         label: "Continuidad",           icon: Clapperboard,      status: "real",     requirement: "Requiere personaje" },
    { block: "Personajes", viewId: "marketplace",        label: "LoRAs / Marketplace",   icon: Sparkles,          status: "real",     requirement: "Biblioteca · local", tier: "secondary" },
    { block: "Personajes", viewId: null,                 label: "Influencer Studio",     icon: Star,              status: "upcoming", tier: "secondary",
        description: "Crear influencers virtuales, avatares, campañas y personajes consistentes · Caso demo: Floppy" },

    // ── GALERÍA ───────────────────────────────────────────────────────────
    { block: "Galería",    viewId: "gallery",            label: "Historial",             icon: History,           status: "real" },
    { block: "Galería",    viewId: "projects",           label: "Proyectos",             icon: FolderOpen,        status: "real" },
    { block: "Galería",    viewId: "story_bible",        label: "Story Bible",           icon: BookOpen,          status: "real" },
    { block: "Galería",    viewId: "export_studio",      label: "Export Studio",         icon: Layers,            status: "real",     requirement: "Requiere proyecto" },
    { block: "Galería",    viewId: "review_room",        label: "Sala de revisión",      icon: PenLine,           status: "real",     requirement: "Requiere contenido", tier: "secondary" },
    { block: "Galería",    viewId: "assets",             label: "Activos",               icon: FolderOpen,        status: "real",     tier: "secondary" },
    { block: "Galería",    viewId: "craft_library",      label: "Biblioteca de oficio",  icon: BookOpen,          status: "real",     tier: "secondary" },
    { block: "Galería",    viewId: "books",              label: "Libros",                icon: BookOpen,          status: "real",     tier: "secondary" },

    // ── MOTORES ───────────────────────────────────────────────────────────
    { block: "Motores",    viewId: "settings_hub",       label: "Estado del motor",      icon: Settings2,         status: "real" },
    { block: "Motores",    viewId: "queue",              label: "Cola de generación",    icon: Layers,            status: "real" },
    { block: "Motores",    viewId: "appearance_hub",     label: "Apariencia",            icon: SlidersHorizontal, status: "real",     tier: "secondary" },
    { block: "Motores",    viewId: "academia",           label: "Academia",              icon: GraduationCap,     status: "real",     tier: "secondary" },
    { block: "Motores",    viewId: null,                 label: "Buscar motores nuevos", icon: Search,            status: "upcoming", tier: "secondary" },

    // ── DEMO / LABORATORIO ────────────────────────────────────────────────
    { block: "Demo",       viewId: "oneiric",            label: "Onírico",               icon: Wand2,             status: "beta" },
    { block: "Demo",       viewId: "img_gen",            label: "Generar imagen (lab)",  icon: ImageIcon,         status: "beta",     tier: "secondary" },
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
        defaultViewId: "crear",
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
        defaultViewId: "oneiric",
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

/** Badge principal visible (solo beta / demo / upcoming). */
export function navItemBadgeLabel(item) {
    if (!item?.status || item.status === "real") return null;
    if (item.status === "beta" || item.status === "semi") return "BETA";
    if (item.status === "demo") return "DEMO";
    if (item.status === "upcoming") return "PRÓX";
    return null;
}

/** Sublabel de requisito (motor, datos, biblioteca). */
export function navItemRequirement(item) {
    return item?.requirement || item?.semiNote || null;
}
