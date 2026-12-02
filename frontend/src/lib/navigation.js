/** Vista por defecto (Inicio / hub). */
export const HOME_VIEW = "home";

/** Vista padre sugerida al pulsar «Volver» (no historial de pila). */
export const VIEW_PARENT = {
    crear: HOME_VIEW,
    estudio_personaje: "characters",
    foto: HOME_VIEW,
    crear_guiado: HOME_VIEW,
    i2v: HOME_VIEW,
    t2v: HOME_VIEW,
    extend: HOME_VIEW,
    motion: HOME_VIEW,
    img_gen: HOME_VIEW,
    gallery: HOME_VIEW,
    effects: HOME_VIEW,
    upscale: HOME_VIEW,
    personalizador: HOME_VIEW,
    sculptor: HOME_VIEW,
    camera_ia: HOME_VIEW,
    narrative_prompt: HOME_VIEW,
    characters: HOME_VIEW,
    char_evolution: "characters",
    identity_edit: HOME_VIEW,
    training: "characters",
    char_lib: "characters",
    char_create: "characters",
    lora_train: "characters",
    artist_styles: HOME_VIEW,
    ngn_carboncillo: HOME_VIEW,
    ref_collections: HOME_VIEW,
    ref_movements: HOME_VIEW,
    marketplace: HOME_VIEW,
    export_studio: HOME_VIEW,
    academia: HOME_VIEW,
    books: HOME_VIEW,
    projects: HOME_VIEW,
    oneiric: HOME_VIEW,
    continuity: HOME_VIEW,
    queue: HOME_VIEW,
    assets: HOME_VIEW,
    story_bible: "projects",
    review_room: "projects",
    craft_library: HOME_VIEW,
    settings_hub: HOME_VIEW,
    appearance_hub: HOME_VIEW,
};

[
    "stub_soul_portrait", "stub_focus_stacking",
    "stub_story_bible", "stub_review",
    "stub_craft_library",
    "stub_settings", "stub_appearance",
].forEach((id) => { VIEW_PARENT[id] = HOME_VIEW; });

export function parentViewFor(current) {
    return VIEW_PARENT[current] || HOME_VIEW;
}
