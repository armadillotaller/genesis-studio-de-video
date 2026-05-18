/**
 * Miniaturas de referencia visual (no sustituyen al modelo de IA).
 * — Unsplash: licencia Unsplash (uso en producto UI habitual).
 * — Wikimedia Commons: dominio público u obras antiguas con licencia abierta.
 */

export const PRESET_THUMBS = {
    cinema:   "/thumbnails/preset_cinema.jpg",
    anime:    "/thumbnails/preset_anime.jpg",
    portrait: "/thumbnails/preset_portrait.jpg",
    wide:     "/thumbnails/preset_wide.jpg",
    macro:    "/thumbnails/preset_macro.jpg",
    loop:     "/thumbnails/preset_loop.jpg",
};

export const EFFECT_THUMBS = {
    filmgrain: "/thumbnails/effect_filmgrain.jpg",
    bw:        "/thumbnails/effect_bw.jpg",
    bloom:     "/thumbnails/effect_bloom.jpg",
    vintage:   "/thumbnails/effect_vintage.jpg",
    lowlight:  "/thumbnails/effect_lowlight.jpg",
    vivid:     "/thumbnails/effect_vivid.jpg",
};

/** Ilustración / grabado / novela — prompts listos para Texto → Vídeo o imagen. */
export const ILLUSTRATION_PRESETS = [
    {
        id: "illus_17c",
        title: "Siglo XVII",
        desc: "Óleo barroco, luz tenebrista",
        iconKey: "Landmark",
        tone: 0,
        thumb: "/thumbnails/illus_17c.jpg",
    },
    {
        id: "illus_18c",
        title: "Siglo XVIII",
        desc: "Rococó, pastoral europea",
        iconKey: "Scroll",
        tone: 1,
        thumb: "/thumbnails/illus_18c.jpg",
    },
    {
        id: "illus_19c",
        title: "Siglo XIX",
        desc: "Academicismo / realismo pictórico",
        iconKey: "BookOpen",
        tone: 2,
        thumb: "/thumbnails/illus_19c.jpg",
    },
    {
        id: "illus_novel",
        title: "Novela ilustrada",
        desc: "Victoriana, línea fina, vignette",
        iconKey: "BookOpen",
        tone: 3,
        thumb: "/thumbnails/illus_novel.jpg",
    },
    {
        id: "illus_engraving",
        title: "Grabado / buril",
        desc: "Trama cruzada, alto contraste",
        iconKey: "Layers",
        tone: 4,
        thumb: "/thumbnails/illus_engraving.jpg",
    },
    {
        id: "illus_pencil",
        title: "Lápiz & aguada",
        desc: "Estudio académico, papel crema",
        iconKey: "PenLine",
        tone: 5,
        thumb: "/thumbnails/illus_pencil.jpg",
    },
    {
        id: "illus_woodblock",
        title: "Xilografía / estampa",
        desc: "Bloque de madera, impresión tradicional",
        iconKey: "Layers",
        tone: 3,
        thumb: "/thumbnails/illus_woodblock.jpg",
    },
];

/** Mapa carrusel histórico → ids Illustration Styles (Fooocus/Easy-Use). */
export const ILLUSTRATION_CAROUSEL_TO_STYLE = {
    illus_17c: "antique_illustration",
    illus_18c: "antique_illustration",
    illus_19c: "antique_illustration",
    illus_novel: "old_book_engraving",
    illus_engraving: "etching_engraving",
    illus_pencil: "pencil_sketch",
    illus_woodblock: "crosshatching",
};

export const ILLUSTRATION_PROMPTS = {
    illus_17c:
        "Estética pintura barroca siglo XVII, pinceladas visibles de óleo, luz dramática tenebrista, fondo oscuro profundo, textura lienzo, colores tierra y oro en acentos",
    illus_18c:
        "Ilustración estilo rococó siglo XVIII, escena pastoral europea, colores pastel suaves, detalle ornamental ligero, composición aireada",
    illus_19c:
        "Pintura academicista o realista del siglo XIX, acabado pulido, anatomía clásica, paleta contenida, atmósfera de salón o estudio de arte",
    illus_novel:
        "Ilustración de novela victoriana, línea negra fina sobre papel envejecido, vignette ornamental, figuras estilizadas, sombreado con rayas paralelas estilo grabado editorial",
    illus_engraving:
        "Grabado al buril o aguafuerte monocromo, trama cruzada densa, alto contraste, bordes definidos, aspecto de placa impresa siglo XIX",
    illus_pencil:
        "Dibujo académico a lápiz grafito y aguada sepia, papel crema texturizado, trazo suave con sombreado gradual, boceto de estudio clásico",
    illus_woodblock:
        "Estampa xilográfica tradicional, planos de color planos delimitados por contornos negros, textura papel washi, inspiración ukiyo-e",
};
