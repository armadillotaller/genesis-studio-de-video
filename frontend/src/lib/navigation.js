/** Vista por defecto (Inicio / hub vídeo). */
export const HOME_VIEW = "i2v";

/** Vista padre sugerida al pulsar «Volver» (no historial de pila). */
export const VIEW_PARENT = {
    foto: HOME_VIEW,
    t2v: HOME_VIEW,
    extend: HOME_VIEW,
    img_gen: HOME_VIEW,
    gallery: HOME_VIEW,
    effects: HOME_VIEW,
    upscale: HOME_VIEW,
    personalizador: HOME_VIEW,
    sculptor: HOME_VIEW,
    camera_ia: HOME_VIEW,
    narrative_prompt: HOME_VIEW,
    characters: HOME_VIEW,
    training: "characters",
    char_lib: "characters",
    char_create: "characters",
    lora_train: "characters",
    artist_styles: "i2v",
};

export function parentViewFor(current) {
    return VIEW_PARENT[current] || HOME_VIEW;
}
