/**
 * Pantallas Lovable sin motor productivo — UI preview / stub.
 * viewId = clave pasada a setView(); no tocar api.js ni backend.
 */

export const LOVABLE_STUBS = {
    stub_soul_portrait: {
        eyebrow: "Crear · Retrato con alma",
        title: "Retrato con alma",
        titleEm: "alma",
        sub: "Realza piel, volumen y atmósfera en retratos editoriales. Motor dedicado pendiente — usa Crear Fotografía como base de retrato.",
        hero: "/assets/photo/photo/example_foto.jpg",
        lovablePath: "/soul-portrait",
        recommendedViewId: "foto",
        recommendedViewLabel: "Usar Crear Fotografía como base de retrato",
    },
    stub_oneiric: {
        eyebrow: "Crear · Onírico",
        title: "Modo onírico",
        titleEm: "onírico",
        sub: "Escenas poéticas, simbolismo visual y atmósferas de ensueño. UI preview — motor pendiente.",
        hero: "/assets/ui-references/ui-references/illus_indigo_wash.jpg",
        lovablePath: "/oneiric",
    },
    stub_focus_stacking: {
        eyebrow: "Laboratorio · Focus Stacking",
        title: "Focus stacking",
        titleEm: "stacking",
        sub: "Combina planos focales para macro y producto con nitidez extendida. Próximamente en Génesis.",
        hero: "/assets/effects/effects/effect_bloom.jpg",
        lovablePath: "/focus-stacking",
    },
    stub_ref_colecciones: {
        eyebrow: "Referentes · Colecciones",
        title: "Colecciones curatoriales",
        titleEm: "curatoriales",
        sub: "Agrupa referentes por movimiento, época y lenguaje visual. Exploración sin motor de generación aún.",
        hero: "/assets/ui-references/ui-references/paint_oil_baroque.jpg",
        lovablePath: "/referentes/colecciones",
        recommendedViewId: "artist_styles",
    },
    stub_ref_movimientos: {
        eyebrow: "Referentes · Movimientos",
        title: "Movimientos artísticos",
        titleEm: "movimientos",
        sub: "Barroco, impresionismo, folk nórdico y más — como brújula creativa. UI preview.",
        hero: "/assets/ui-references/ui-references/paint_oil_impressionism.jpg",
        lovablePath: "/referentes/movimientos",
        recommendedViewId: "artist_styles",
    },
    stub_continuidad: {
        eyebrow: "Personajes · Continuidad",
        title: "Continuidad visual",
        titleEm: "continuidad",
        sub: "Mantén identidad, vestuario y luz entre planos y escenas. Motor de continuidad pendiente.",
        hero: "/assets/characters/characters/example_sculptor.jpg",
        lovablePath: "/continuidad",
        recommendedViewId: "extend",
    },
    stub_projects: {
        eyebrow: "Proyectos",
        title: "Proyectos",
        titleEm: "proyectos",
        sub: "Organiza producciones, briefings y entregables en un solo espacio. Próximamente.",
        hero: "/assets/ui-references/ui-references/example_director.jpg",
        lovablePath: "/projects",
    },
    stub_story_bible: {
        eyebrow: "Proyectos · Story Bible",
        title: "Story Bible",
        titleEm: "bible",
        sub: "Personajes, arcos, tono visual y reglas del universo narrativo. UI preview.",
        hero: "/assets/ui-references/ui-references/illus_novel.jpg",
        lovablePath: "/story-bible",
        recommendedViewId: "narrative_prompt",
    },
    stub_review: {
        eyebrow: "Proyectos · Revisión",
        title: "Sala de revisión",
        titleEm: "revisión",
        sub: "Compara takes, anota frames y aprueba entregables en equipo. Próximamente.",
        hero: "/assets/video/video/paint_oil_romanticism.jpg",
        lovablePath: "/review",
        recommendedViewId: "gallery",
    },
    stub_export: {
        eyebrow: "Proyectos · Export",
        title: "Export Studio",
        titleEm: "export",
        sub: "Paquetes finales, metadatos y entrega a cliente. UI preview sin motor.",
        hero: "/assets/presets/presets/preset_cinema.jpg",
        lovablePath: "/export",
    },
    stub_books: {
        eyebrow: "Proyectos · Libros",
        title: "Libros ilustrados",
        titleEm: "libros",
        sub: "Maquetación, spreads y series coherentes para álbumes editoriales. Próximamente.",
        hero: "/assets/ui-references/ui-references/illus_woodblock.jpg",
        lovablePath: "/books",
    },
    stub_craft_library: {
        eyebrow: "Biblioteca · Oficio",
        title: "Biblioteca de oficio",
        titleEm: "oficio",
        sub: "Técnicas, referencias históricas y guías curatoriales para el estudio. UI preview.",
        hero: "/assets/ui-references/ui-references/illus_engraving.jpg",
        lovablePath: "/biblioteca-oficio",
        recommendedViewId: "personalizador",
    },
    stub_assets: {
        eyebrow: "Biblioteca · Activos",
        title: "Activos",
        titleEm: "activos",
        sub: "Gestión de referencias, LoRAs, presets y material reutilizable. Motor pendiente.",
        hero: "/assets/presets/presets/preset_wide.jpg",
        lovablePath: "/assets",
        recommendedViewId: "gallery",
    },
    stub_marketplace: {
        eyebrow: "Biblioteca · Marketplace",
        title: "LoRAs / Marketplace",
        titleEm: "marketplace",
        sub: "Descubre e instala estilos entrenados y packs de identidad. Próximamente.",
        hero: "/assets/characters/characters/example_training.jpg",
        lovablePath: "/marketplace",
    },
    stub_queue: {
        eyebrow: "Sistema · Cola",
        title: "Cola de motores",
        titleEm: "motores",
        sub: "Monitoriza trabajos FLUX, WAN, ComfyUI y entrenamientos en un solo panel. UI preview.",
        hero: "/assets/effects/effects/effect_filmgrain.jpg",
        lovablePath: "/queue",
        recommendedViewId: "gallery",
        recommendedViewLabel: "Abrir historial de trabajos",
    },
    stub_settings: {
        eyebrow: "Sistema · Ajustes",
        title: "Ajustes",
        titleEm: "ajustes",
        sub: "Preferencias de estudio, motores y cuentas. Usa el diálogo Motor (⚙) para configuración real.",
        hero: "/assets/ui-references/ui-references/paint_acrylic_pop.jpg",
        lovablePath: "/settings",
    },
    stub_appearance: {
        eyebrow: "Sistema · Apariencia",
        title: "Apariencia",
        titleEm: "apariencia",
        sub: "Temas, radios, glow y tipografía editorial del shell. El tema claro/oscuro ya está en la barra superior; el resto sigue pendiente.",
        hero: "/assets/ui-references/ui-references/illus_cyanotype.jpg",
        lovablePath: "/appearance",
    },
    stub_academia: {
        eyebrow: "Sistema · Academia",
        title: "Academia",
        titleEm: "academia",
        sub: "Tutoriales, flujos recomendados y buenas prácticas del estudio. UI preview.",
        hero: "/assets/ui-references/ui-references/illus_pencil.jpg",
        lovablePath: "/academia",
    },
};

export function isStubView(view) {
    return Boolean(view && view.startsWith("stub_"));
}

export function getStubConfig(view) {
    return LOVABLE_STUBS[view] || null;
}

export function getStubRecommendedView(view) {
    return getStubConfig(view)?.recommendedViewId || null;
}
