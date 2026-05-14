/**
 * Miniaturas de referencia visual (no sustituyen al modelo de IA).
 * — Unsplash: licencia Unsplash (uso en producto UI habitual).
 * — Wikimedia Commons: dominio público u obras antiguas con licencia abierta.
 */

export const PRESET_THUMBS = {
    cinema:
        "https://images.unsplash.com/photo-1485846234645-a62644f84728?auto=format&fit=crop&w=360&q=78",
    anime:
        "https://images.unsplash.com/photo-1578632767117-6bbb4b6c1269?auto=format&fit=crop&w=360&q=78",
    portrait:
        "https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?auto=format&fit=crop&w=360&q=78",
    wide:
        "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=360&q=78",
    macro:
        "https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=360&q=78",
    loop:
        "https://images.unsplash.com/photo-1492691527719-9d1e07e534b4?auto=format&fit=crop&w=360&q=78",
};

export const EFFECT_THUMBS = {
    filmgrain:
        "https://images.unsplash.com/photo-1440404653325-ab12749d9d1d?auto=format&fit=crop&w=360&q=78",
    bw: "https://images.unsplash.com/photo-1509021436665-8f07dbf5bf1e?auto=format&fit=crop&w=360&q=78",
    bloom:
        "https://images.unsplash.com/photo-1500462918059-b01a61cb521f?auto=format&fit=crop&w=360&q=78",
    vintage:
        "https://images.unsplash.com/photo-1529333166437-7750a6dd5a70?auto=format&fit=crop&w=360&q=78",
    lowlight:
        "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=360&q=78",
    vivid:
        "https://images.unsplash.com/photo-1502082553048-f009c37129b9?auto=format&fit=crop&w=360&q=78",
};

/** Ilustración / grabado / novela — prompts listos para Texto → Vídeo o imagen. */
export const ILLUSTRATION_PRESETS = [
    {
        id: "illus_17c",
        title: "Siglo XVII",
        desc: "Óleo barroco, luz tenebrista",
        iconKey: "Landmark",
        tone: 0,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/2/28/De_nachtwacht.jpg/340px-De_nachtwacht.jpg",
    },
    {
        id: "illus_18c",
        title: "Siglo XVIII",
        desc: "Rococó, pastoral europea",
        iconKey: "Scroll",
        tone: 1,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/2/29/Jean-Honor%C3%A9_Fragonard_-_The_Swing.jpg/340px-Jean-Honor%C3%A9_Fragonard_-_The_Swing.jpg",
    },
    {
        id: "illus_19c",
        title: "Siglo XIX",
        desc: "Academicismo / realismo pictórico",
        iconKey: "BookOpen",
        tone: 2,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Jean-L%C3%A9on_G%C3%A9r%C3%B4me_-_The_Truth_at_the_Bottom_of_a_Well.jpg/340px-Jean-L%C3%A9on_G%C3%A9r%C3%B4me_-_The_Truth_at_the_Bottom_of_a_Well.jpg",
    },
    {
        id: "illus_novel",
        title: "Novela ilustrada",
        desc: "Victoriana, línea fina, vignette",
        iconKey: "BookOpen",
        tone: 3,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f8/Alice_par_John_Tenniel_04.png/320px-Alice_par_John_Tenniel_04.png",
    },
    {
        id: "illus_engraving",
        title: "Grabado / buril",
        desc: "Trama cruzada, alto contraste",
        iconKey: "Layers",
        tone: 4,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Gustave_Dor%C3%A9_-_Dante_Alighieri_-_Inferno_-_Plate_9_%28Canto_III_-_Charon_herds_the_sinners_onto_his_boat%29.jpg/340px-Gustave_Dor%C3%A9_-_Dante_Alighieri_-_Inferno_-_Plate_9_%28Canto_III_-_Charon_herds_the_sinners_onto_his_boat%29.jpg",
    },
    {
        id: "illus_pencil",
        title: "Lápiz & aguada",
        desc: "Estudio académico, papel crema",
        iconKey: "PenLine",
        tone: 5,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/4/44/Leonardo_da_Vinci_-_Study_of_horses_for_the_Adorazione_dei_Magi.jpg/340px-Leonardo_da_Vinci_-_Study_of_horses_for_the_Adorazione_dei_Magi.jpg",
    },
    {
        id: "illus_woodblock",
        title: "Xilografía / estampa",
        desc: "Bloque de madera, impresión tradicional",
        iconKey: "Layers",
        tone: 3,
        thumb: "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a5/Tsunami_by_hokusai_19th_century.jpg/340px-Tsunami_by_hokusai_19th_century.jpg",
    },
];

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
