/** Rutas locales de miniaturas para empty states y héroes de módulo (public/). */

const T = (name) => `${process.env.PUBLIC_URL || ""}/thumbnails/${name}`;
const E = (name) => `${process.env.PUBLIC_URL || ""}/examples/${name}`;

export const MODULE_HERO = {
    characters: T("preset_portrait.jpg"),
    camera: T("preset_wide.jpg"),
    director: T("preset_cinema.jpg"),
    sculptor: T("preset_portrait.jpg"),
    training: T("preset_anime.jpg"),
    effects: T("effect_filmgrain.jpg"),
};

export const CHARACTER_EXAMPLES = [
    T("preset_portrait.jpg"),
    T("preset_anime.jpg"),
    T("preset_cinema.jpg"),
];

export const CAMERA_EXAMPLES = [
    T("preset_wide.jpg"),
    T("preset_macro.jpg"),
    T("preset_portrait.jpg"),
];

export const EFFECT_CATALOG = [
    { id: "filmgrain", title: "Film grain", desc: "Grano fotoquímico", cat: "Film", thumb: T("effect_filmgrain.jpg") },
    { id: "bw", title: "Blanco y negro", desc: "Alto contraste", cat: "B/N", thumb: T("effect_bw.jpg") },
    { id: "vintage", title: "Vintage", desc: "Look años 70", cat: "Vintage", thumb: T("effect_vintage.jpg") },
    { id: "bloom", title: "Bloom suave", desc: "Brillo difuso", cat: "Luz", thumb: T("effect_bloom.jpg") },
    { id: "lowlight", title: "Low light", desc: "Ambiente nocturno", cat: "Luz", thumb: T("effect_lowlight.jpg") },
    { id: "vivid", title: "Vivid", desc: "Color saturado", cat: "Color", thumb: T("effect_vivid.jpg") },
    { id: "sharpen", title: "Nitidez", desc: "Enfocado", cat: "Técnica", thumb: T("effect_filmgrain.jpg") },
];
