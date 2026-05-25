import { isStubView } from "./lovableStubRegistry";

/** Vistas sin preview rail global (paridad Lovable Shell NO_ASIDE). */
const NO_ASIDE = new Set([
    "gallery",
    "effects",
    "characters",
    "artist_styles",
    "training",
    "stub_soul_portrait",
    "stub_oneiric",
    "stub_focus_stacking",
    "stub_ref_colecciones",
    "stub_ref_movimientos",
    "stub_continuidad",
    "stub_projects",
    "stub_story_bible",
    "stub_review",
    "stub_export",
    "stub_books",
    "stub_craft_library",
    "stub_assets",
    "stub_marketplace",
    "stub_queue",
    "stub_settings",
    "stub_appearance",
    "stub_academia",
]);

export function shouldShowPreviewRail(view) {
    if (!view || isStubView(view)) return false;
    return !NO_ASIDE.has(view);
}

export function isHomeView(view) {
    return view === "home";
}
