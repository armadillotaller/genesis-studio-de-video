/**
 * Pantallas Lovable sin motor productivo — UI preview / stub.
 * viewId = clave pasada a setView(); no tocar api.js ni backend.
 */

/** Stubs sin motor productivo — preview honesta + CTA a herramientas reales. */
export const FUTURE_MODULE_NOTE =
    "Módulo en preparación · requiere motor dedicado · disponible en fase de motores.";

export const LOVABLE_STUBS = {
    stub_soul_portrait: {
        eyebrow: "Crear · Retrato con alma",
        title: "Retrato con alma",
        titleEm: "alma",
        sub: "Realza piel, volumen y atmósfera en retratos editoriales. Sin motor propio aún: usa Crear Fotografía como base de retrato.",
        hero: "/assets/photo/photo/example_foto.jpg",
        lovablePath: "/soul-portrait",
        futureModule: true,
        recommendedViewId: "foto",
        recommendedViewLabel: "Abrir Crear Fotografía",
    },
    stub_focus_stacking: {
        eyebrow: "Laboratorio · Focus Stacking",
        title: "Focus stacking",
        titleEm: "stacking",
        sub: "Combina planos focales para macro y producto. Pipeline propio pendiente; no sustituye Efectos ni Upscale.",
        hero: "/assets/effects/effects/effect_bloom.jpg",
        lovablePath: "/focus-stacking",
        futureModule: true,
        recommendedViewId: "upscale",
        recommendedViewLabel: "Abrir Upscale (alternativa actual)",
    },
    stub_story_bible: {
        eyebrow: "Proyectos · Story Bible",
        title: "Story Bible",
        titleEm: "bible",
        sub: "Universo narrativo, arcos y reglas visuales. Pantalla preparada; el motor de biblia llegará en una fase posterior.",
        hero: "/assets/ui-references/ui-references/illus_novel.jpg",
        lovablePath: "/story-bible",
        futureModule: true,
        recommendedViewId: "narrative_prompt",
        recommendedViewLabel: "Abrir Director de prompts",
    },
    stub_review: {
        eyebrow: "Proyectos · Revisión",
        title: "Sala de revisión",
        titleEm: "revisión",
        sub: "Comparar takes, anotar frames y aprobar entregables. Requiere sala colaborativa dedicada; de momento usa el Historial.",
        hero: "/assets/video/video/paint_oil_romanticism.jpg",
        lovablePath: "/review",
        futureModule: true,
        recommendedViewId: "gallery",
        recommendedViewLabel: "Abrir Historial / Gallery",
    },
    stub_craft_library: {
        eyebrow: "Biblioteca · Oficio",
        title: "Biblioteca de oficio",
        titleEm: "oficio",
        sub: "Técnicas, referencias históricas y guías curatoriales. Catálogo ampliado pendiente; el Personalizador cubre prompts locales hoy.",
        hero: "/assets/ui-references/ui-references/illus_engraving.jpg",
        lovablePath: "/biblioteca-oficio",
        futureModule: true,
        recommendedViewId: "personalizador",
        recommendedViewLabel: "Abrir Personalizador",
    },
    stub_settings: {
        eyebrow: "Sistema · Ajustes",
        title: "Ajustes",
        titleEm: "ajustes",
        sub: "Preferencias de estudio, motores y cuentas. La configuración operativa del motor está en el diálogo ⚙ de la barra superior.",
        hero: "/assets/ui-references/ui-references/paint_acrylic_pop.jpg",
        lovablePath: "/settings",
        futureModule: true,
        recommendedViewId: "queue",
        recommendedViewLabel: "Ver cola de motores",
    },
    stub_appearance: {
        eyebrow: "Sistema · Apariencia",
        title: "Apariencia",
        titleEm: "apariencia",
        sub: "Temas, radios, glow y tipografía del shell. El interruptor claro/oscuro ya funciona en la barra; el resto llegará con el módulo de apariencia.",
        hero: "/assets/ui-references/ui-references/illus_cyanotype.jpg",
        lovablePath: "/appearance",
        futureModule: true,
        recommendedViewId: "home",
        recommendedViewLabel: "Volver al Hub",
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
