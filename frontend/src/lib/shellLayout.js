import { isStubView } from "./lovableStubRegistry";

/** Vistas sin preview rail global (paridad Lovable Shell NO_ASIDE). */
const NO_ASIDE = new Set([
    "gallery",
    "effects",
    "characters",
    "artist_styles",
    "ngn_carboncillo",
    "training",
    "stub_soul_portrait",
    "oneiric",
    "ref_collections",
    "ref_movements",
    "stub_focus_stacking",
    "continuity",
    "projects",
    "story_bible",
    "review_room",
    "export_studio",
    "books",
    "craft_library",
    "assets",
    "marketplace",
    "queue",
    "settings_hub",
    "appearance_hub",
    "academia",
]);

export function shouldShowPreviewRail(view) {
    if (!view || isStubView(view)) return false;
    return !NO_ASIDE.has(view);
}

export function isHomeView(view) {
    return view === "home";
}
