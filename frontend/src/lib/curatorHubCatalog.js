/**
 * Catálogo curatorial estático — Colecciones y Movimientos (frontend-only).
 * Las cards orientan hacia Artistas; no filtran ni generan por sí solas.
 */

export const COLLECTION_CARDS = [
    {
        id: "blue_ink",
        title: "Tinta azul",
        desc: "Cianotipia, aguada índigo y grabado en una sola tinta — diarios, novela y páginas íntimas.",
        thumb: "/thumbnails/illus_cyanotype.jpg",
        tags: ["índigo", "papel", "editorial"],
    },
    {
        id: "european_oil",
        title: "Óleo europeo",
        desc: "Barroco, impresionismo y romanticismo como brújula de luz, color y composición.",
        thumb: "/thumbnails/paint_oil_baroque.jpg",
        tags: ["óleo", "luz", "historia"],
    },
    {
        id: "illustrated_novel",
        title: "Novela ilustrada",
        desc: "Victoriana, vignette y línea fina para álbumes visuales y capítulos ilustrados.",
        thumb: "/thumbnails/illus_novel.jpg",
        tags: ["vignette", "narrativa", "línea"],
    },
    {
        id: "engraving_print",
        title: "Grabado e impresión",
        desc: "Buril, xilografía y trama cruzada — alto contraste y materialidad gráfica.",
        thumb: "/thumbnails/illus_engraving.jpg",
        tags: ["grabado", "trama", "B/N"],
    },
    {
        id: "nordic_folk",
        title: "Folk nórdico",
        desc: "Ballenas, bosques y figuras tiernas — paleta apagada y formas orgánicas.",
        thumb: "/thumbnails/illus_nordic_folk_ocean.jpg",
        tags: ["nórdico", "folk", "mar"],
    },
    {
        id: "nordic_modern",
        title: "Arte nórdico contemporáneo",
        desc: "Inge Schuster, Lars Elling y referentes actuales — atmósfera poética y escala surreal.",
        thumb: "/thumbnails/nordic_inge_schuster.jpg",
        tags: ["contemporáneo", "atmósfera", "figurativo"],
    },
];

export const MOVEMENT_CARDS = [
    {
        id: "baroque",
        title: "Barroco",
        desc: "Tenebrismo, drama y detalle ornamental — Caravaggio, Rembrandt, Zurbarán.",
        thumb: "/assets/ui-references/ui-references/paint_oil_baroque.jpg",
        tags: ["siglo XVII", "luz", "dramatismo"],
    },
    {
        id: "impressionism",
        title: "Impresionismo",
        desc: "Luz difusa, pincelada suelta y color atmosférico — Monet, Renoir, Degas.",
        thumb: "/assets/ui-references/ui-references/paint_oil_impressionism.jpg",
        tags: ["siglo XIX", "plein air", "color"],
    },
    {
        id: "romanticism",
        title: "Romanticismo",
        desc: "Paisaje sublime, emoción y escala épica — Friedrich, Turner, Delacroix.",
        thumb: "/assets/ui-references/ui-references/paint_oil_romanticism.jpg",
        tags: ["paisaje", "emoción", "sublime"],
    },
    {
        id: "realism",
        title: "Realismo",
        desc: "Observación directa, luz natural y escenas cotidianas — Courbet, Millet.",
        thumb: "/assets/ui-references/ui-references/paint_oil_realism.jpg",
        tags: ["observación", "luz natural", "figura"],
    },
    {
        id: "preraphaelite",
        title: "Prerrafaelismo",
        desc: "Color joya, detalle medieval y simbolismo literario — Rossetti, Waterhouse.",
        thumb: "/assets/ui-references/ui-references/paint_oil_preraphael.jpg",
        tags: ["simbolismo", "detalle", "literatura"],
    },
    {
        id: "nordic_surreal",
        title: "Surrealismo poético nórdico",
        desc: "Escala invertida, niebla y acento rojo — fairytale para adultos, no motor aparte.",
        thumb: "/assets/ui-references/ui-references/illus_indigo_wash.jpg",
        tags: ["nórdico", "surreal", "poético"],
    },
];
