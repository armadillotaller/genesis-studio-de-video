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
    /* ── Grupo Tinta Azul / Blue Ink (para BookFactory, Maripili, páginas de diario) ── */
    {
        id: "illus_blue_ink_etching",
        title: "Grabado tinta azul",
        desc: "Líneas finas, aire antiguo, una sola tinta índigo",
        iconKey: "PenLine",
        tone: 6,
        thumb: "/thumbnails/illus_blue_ink_etching.jpg",
        group: "blue_ink",
    },
    {
        id: "illus_indigo_wash",
        title: "Aguada índigo",
        desc: "Sombras suaves, papel envejecido, melancolía",
        iconKey: "Layers",
        tone: 6,
        thumb: "/thumbnails/illus_indigo_wash.jpg",
        group: "blue_ink",
    },
    {
        id: "illus_cyanotype",
        title: "Cianotipia",
        desc: "Azul Prusia profundo, proceso fotográfico histórico",
        iconKey: "Layers",
        tone: 6,
        thumb: "/thumbnails/illus_cyanotype.jpg",
        group: "blue_ink",
    },
    {
        id: "illus_ballpoint_blue",
        title: "Boli azul / cuaderno",
        desc: "Íntimo, trazo de bolígrafo sobre papel cuadriculado",
        iconKey: "PenLine",
        tone: 6,
        thumb: "/thumbnails/illus_ballpoint_blue.jpg",
        group: "blue_ink",
    },
    {
        id: "illus_navy_ink",
        title: "Tinta azul marino",
        desc: "Una sola tinta oscura, papel claro, trazo de plumilla",
        iconKey: "PenLine",
        tone: 6,
        thumb: "/thumbnails/illus_navy_ink.jpg",
        group: "blue_ink",
    },
    {
        id: "illus_manuscript_blue",
        title: "Manuscrito antiguo",
        desc: "Plumilla azul sobre papel gastado, poemas y diarios",
        iconKey: "BookOpen",
        tone: 6,
        thumb: "/thumbnails/illus_manuscript_blue.jpg",
        group: "blue_ink",
    },

    /* ── Grupo Óleo / Oil Painting ─────────────────────────────────────────── */
    {
        id: "paint_oil_baroque",
        title: "Óleo barroco",
        desc: "Luz tenebrista · Caravaggio, Rembrandt, Velázquez",
        iconKey: "Layers",
        tone: 0,
        thumb: "/thumbnails/paint_oil_baroque.jpg",
        group: "oil",
        painters: ["Caravaggio", "Rembrandt", "Velázquez", "Frans Hals"],
    },
    {
        id: "paint_oil_impressionism",
        title: "Óleo impresionista",
        desc: "Pincelada suelta, luz natural · Monet, Renoir, Sisley",
        iconKey: "Layers",
        tone: 1,
        thumb: "/thumbnails/paint_oil_impressionism.jpg",
        group: "oil",
        painters: ["Claude Monet", "Pierre-Auguste Renoir", "Alfred Sisley", "Camille Pissarro"],
    },
    {
        id: "paint_oil_postimpressionism",
        title: "Post-impresionismo",
        desc: "Expresión personal del color · Van Gogh, Cézanne, Gauguin",
        iconKey: "Layers",
        tone: 2,
        thumb: "/thumbnails/paint_oil_postimpressionism.jpg",
        group: "oil",
        painters: ["Vincent van Gogh", "Paul Cézanne", "Paul Gauguin", "Georges Seurat"],
    },
    {
        id: "paint_oil_romanticism",
        title: "Óleo romántico",
        desc: "Paisaje dramático, emoción sublime · Turner, Delacroix, Friedrich",
        iconKey: "Layers",
        tone: 3,
        thumb: "/thumbnails/paint_oil_romanticism.jpg",
        group: "oil",
        painters: ["J.M.W. Turner", "Eugène Delacroix", "Caspar David Friedrich"],
    },
    {
        id: "paint_oil_realism",
        title: "Realismo clásico",
        desc: "Figura y luz académica · Bouguereau, Courbet, Sargent",
        iconKey: "Layers",
        tone: 4,
        thumb: "/thumbnails/paint_oil_realism.jpg",
        group: "oil",
        painters: ["William-Adolphe Bouguereau", "Gustave Courbet", "John Singer Sargent"],
    },
    {
        id: "paint_oil_preraphael",
        title: "Pre-rafaelita",
        desc: "Detalle medieval, colores vivos · Rossetti, Millais, Waterhouse",
        iconKey: "BookOpen",
        tone: 5,
        thumb: "/thumbnails/paint_oil_preraphael.jpg",
        group: "oil",
        painters: ["Dante Gabriel Rossetti", "John Everett Millais", "John William Waterhouse"],
    },

    /* ── Grupo Acuarela / Watercolor ────────────────────────────────────────── */
    {
        id: "paint_watercolor_botanical",
        title: "Acuarela botánica",
        desc: "Naturalista, papel Arches, pincel fino · Redouté, Ehret",
        iconKey: "PenLine",
        tone: 0,
        thumb: "/thumbnails/paint_watercolor_botanical.jpg",
        group: "watercolor",
        painters: ["Pierre-Joseph Redouté", "Georg Dionysius Ehret"],
    },
    {
        id: "paint_watercolor_classic",
        title: "Acuarela clásica",
        desc: "Lavados húmedos, bordes suaves · Turner, Homer, Dürer",
        iconKey: "PenLine",
        tone: 1,
        thumb: "/thumbnails/paint_watercolor_classic.jpg",
        group: "watercolor",
        painters: ["J.M.W. Turner", "Winslow Homer", "Albrecht Dürer"],
    },
    {
        id: "paint_watercolor_editorial",
        title: "Acuarela editorial",
        desc: "Ilustración moderna, mancha libre, tipografía · Matisse, Klee",
        iconKey: "PenLine",
        tone: 2,
        thumb: "/thumbnails/paint_watercolor_editorial.jpg",
        group: "watercolor",
        painters: ["Paul Klee", "Henri Matisse", "Raoul Dufy"],
    },

    /* ── Grupo Pastel ────────────────────────────────────────────────────────── */
    {
        id: "paint_pastel_degas",
        title: "Pastel Degas",
        desc: "Bailarinas, telas, luz interior · Edgar Degas",
        iconKey: "PenLine",
        tone: 0,
        thumb: "/thumbnails/paint_pastel_degas.jpg",
        group: "pastel",
        painters: ["Edgar Degas", "Mary Cassatt", "Berthe Morisot"],
    },
    {
        id: "paint_pastel_soft",
        title: "Pastel suave",
        desc: "Retrato difuminado, piel cálida · Quentin de la Tour, Rosalba Carriera",
        iconKey: "PenLine",
        tone: 1,
        thumb: "/thumbnails/paint_pastel_soft.jpg",
        group: "pastel",
        painters: ["Quentin de la Tour", "Rosalba Carriera", "Odilon Redon"],
    },

    /* ── Grupo Acrílico / Acrylic ────────────────────────────────────────────── */
    {
        id: "paint_acrylic_pop",
        title: "Acrílico pop art",
        desc: "Planos de color, contornos duros · Warhol, Lichtenstein",
        iconKey: "Layers",
        tone: 0,
        thumb: "/thumbnails/paint_acrylic_pop.jpg",
        group: "acrylic",
        painters: ["Andy Warhol", "Roy Lichtenstein", "Keith Haring"],
    },
    {
        id: "paint_acrylic_abstract",
        title: "Expresionismo abstracto",
        desc: "Acción, gestual, gran formato · Pollock, de Kooning, Rothko",
        iconKey: "Layers",
        tone: 1,
        thumb: "/thumbnails/paint_acrylic_abstract.jpg",
        group: "acrylic",
        painters: ["Jackson Pollock", "Willem de Kooning", "Mark Rothko"],
    },
    {
        id: "paint_acrylic_hyperreal",
        title: "Hiperrealismo",
        desc: "Fotorrealista en pintura · Chuck Close, Richard Estes",
        iconKey: "Layers",
        tone: 2,
        thumb: "/thumbnails/paint_acrylic_hyperreal.jpg",
        group: "acrylic",
        painters: ["Chuck Close", "Richard Estes", "Ron Mueck"],
    },

    /* ── Grupo Témpera / Temple / Fresco ─────────────────────────────────────── */
    {
        id: "paint_tempera_medieval",
        title: "Témpera medieval",
        desc: "Fondo dorado, figura plana, panel · Giotto, Fra Angelico, Duccio",
        iconKey: "Landmark",
        tone: 0,
        thumb: "/thumbnails/paint_tempera_medieval.jpg",
        group: "tempera",
        painters: ["Giotto di Bondone", "Fra Angelico", "Duccio di Buoninsegna"],
    },
    {
        id: "paint_fresco_renaissance",
        title: "Fresco renacentista",
        desc: "Arquitectura fingida, cuerpos clásicos · Miguel Ángel, Rafael",
        iconKey: "Landmark",
        tone: 1,
        thumb: "/thumbnails/paint_fresco_renaissance.jpg",
        group: "tempera",
        painters: ["Miguel Ángel", "Rafael Sanzio", "Leonardo da Vinci", "Luca Signorelli"],
    },
    {
        id: "paint_tempera_botticelli",
        title: "Botticelli / Trecento",
        desc: "Figura lineal, perfil puro, flores · Botticelli, Filippino Lippi",
        iconKey: "Landmark",
        tone: 2,
        thumb: "/thumbnails/paint_tempera_botticelli.jpg",
        group: "tempera",
        painters: ["Sandro Botticelli", "Filippino Lippi", "Ghirlandaio"],
    },

    /* ── Ilustración nórdica folk / Nordic Folk Ocean ─────────────────────────
       Ese estilo Instagram danés/sueco: niña + ballena, peces, playa recolectora,
       paleta polvo nórdico, formas orgánicas planas, aire de cuento íntimo
       Referentes: Bodil Jane, Ingela P. Arrhenius, Catarina Sobral, Maja Säfström
    ─────────────────────────────────────────────────────────────────────────── */
    {
        id: "illus_nordic_folk_ocean",
        title: "Folk nórdico oceánico",
        desc: "Niña y ballena · peces · playa · paleta polvo nórdico",
        iconKey: "Layers",
        tone: 7,
        thumb: "/thumbnails/illus_nordic_folk_ocean.jpg",
        group: "nordic_folk",
        painters: ["Bodil Jane", "Ingela P. Arrhenius", "Maja Säfström", "Catarina Sobral"],
    },
    {
        id: "illus_nordic_folk_forest",
        title: "Folk nórdico bosque",
        desc: "Criaturas del bosque, setas, musgo · paleta tierra suave",
        iconKey: "Layers",
        tone: 7,
        thumb: "/thumbnails/illus_nordic_folk_forest.jpg",
        group: "nordic_folk",
        painters: ["Elsa Beskow", "Tove Jansson", "Astrid Lindgren style"],
    },
    {
        id: "illus_nordic_folk_winter",
        title: "Folk nórdico invierno",
        desc: "Hielo, ciervos, nieve · paleta azul frío y blanco roto",
        iconKey: "Layers",
        tone: 7,
        thumb: "/thumbnails/illus_nordic_folk_winter.jpg",
        group: "nordic_folk",
        painters: ["Kay Nielsen", "Arthur Rackham (nordic mood)", "Jenni Tuominen"],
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
    /* Blue Ink */
    illus_blue_ink_etching: "etching_engraving",
    illus_indigo_wash: "pencil_sketch",
    illus_cyanotype: "etching_engraving",
    illus_ballpoint_blue: "pencil_sketch",
    illus_navy_ink: "etching_engraving",
    illus_manuscript_blue: "old_book_engraving",
    /* Oil */
    paint_oil_baroque: "antique_illustration",
    paint_oil_impressionism: "antique_illustration",
    paint_oil_postimpressionism: "antique_illustration",
    paint_oil_romanticism: "antique_illustration",
    paint_oil_realism: "antique_illustration",
    paint_oil_preraphael: "old_book_engraving",
    /* Watercolor */
    paint_watercolor_botanical: "pencil_sketch",
    paint_watercolor_classic: "pencil_sketch",
    paint_watercolor_editorial: "pencil_sketch",
    /* Pastel */
    paint_pastel_degas: "pencil_sketch",
    paint_pastel_soft: "pencil_sketch",
    /* Acrylic */
    paint_acrylic_pop: "antique_illustration",
    paint_acrylic_abstract: "antique_illustration",
    paint_acrylic_hyperreal: "antique_illustration",
    /* Tempera / Fresco */
    paint_tempera_medieval: "antique_illustration",
    paint_fresco_renaissance: "antique_illustration",
    paint_tempera_botticelli: "antique_illustration",
    /* Nordic Folk */
    illus_nordic_folk_ocean: "pencil_sketch",
    illus_nordic_folk_forest: "pencil_sketch",
    illus_nordic_folk_winter: "pencil_sketch",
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
    /* Tinta Azul / Blue Ink */
    illus_blue_ink_etching:
        "Blue ink etching, fine crosshatch lines in indigo ink, aged cream paper, monochrome single tone, archival illustration style, delicate linework, antique engraving aesthetic, no color except deep blue",
    illus_indigo_wash:
        "Indigo ink wash illustration, soft watercolor-like washes in blue-grey tones, aged paper texture, melancholic and intimate mood, one single ink tone, blurred edges, memory and nostalgia aesthetic",
    illus_cyanotype:
        "Cyanotype photographic print, deep prussian blue monochrome, white silhouettes, vintage photographic process, archival document aesthetic, high contrast blue and white, dreamlike and timeless",
    illus_ballpoint_blue:
        "Blue ballpoint pen drawing, intimate sketchbook style, ruled or grid paper, casual hand-drawn strokes, personal diary aesthetic, imperfect and human, ball pen hatching, no color except ink blue",
    illus_navy_ink:
        "Single tone navy ink illustration, dark blue-black ink on pale cream paper, fine nib pen strokes, delicate crosshatch shading, archival manuscript style, no color except navy blue ink",
    illus_manuscript_blue:
        "Old manuscript with blue quill ink, aged paper with foxing marks, hand-lettered calligraphy style, faded indigo ink, intimate diary page or poetry manuscript aesthetic, fragile and historic",

    /* ── Óleo / Oil ──────────────────────────────────────────────────────── */
    paint_oil_baroque:
        "Oil painting in 17th century Baroque style, dramatic chiaroscuro lighting, rich deep shadows, visible brushwork on canvas texture, golden and earthy tones with selective candlelight highlights, style of Caravaggio and Rembrandt, tenebrism, heavy impasto, solemn and powerful atmosphere",
    paint_oil_impressionism:
        "Impressionist oil painting, loose visible brushstrokes, natural outdoor light, vibrant broken color, fleeting moment captured, soft focus edges, dappled sunlight through leaves, style of Claude Monet and Renoir, en plein air atmosphere, warm and luminous palette",
    paint_oil_postimpressionism:
        "Post-Impressionist oil painting, bold expressive brushstrokes with emotional intensity, saturated non-naturalistic colors, thick impasto, swirling energetic marks, style of Van Gogh, Cézanne structural planes or Gauguin Polynesian flat colors, highly personal and emotional",
    paint_oil_romanticism:
        "Romantic oil painting, sublime dramatic landscapes, stormy sky with theatrical light breaking through clouds, heroic scale, emotional grandeur, style of Turner atmospheric light and Caspar David Friedrich solitary figures, nature as overwhelming force, rich warm-to-cool contrast",
    paint_oil_realism:
        "Academic realist oil painting, photorealistic skin tones and fabric rendering, classical figure study, museum quality finish, masterful glazing technique, style of Bouguereau or John Singer Sargent, painterly yet precise, rich shadows with luminous highlights",
    paint_oil_preraphael:
        "Pre-Raphaelite oil painting, jewel-bright saturated colors, intricate medieval detail, flowing hair and draped fabric, flattened perspective, symbolic natural elements flowers and water, style of Rossetti, Millais and Waterhouse, literary and mythological subject, sharp focused detail throughout",

    /* ── Acuarela / Watercolor ───────────────────────────────────────────── */
    paint_watercolor_botanical:
        "Botanical watercolor illustration on white Arches paper, delicate fine brushwork, transparent layered washes, precise scientific observation, luminous white highlights preserved, style of Pierre-Joseph Redouté, soft gradients from light to deep color, natural history plate aesthetic",
    paint_watercolor_classic:
        "Classical watercolor painting, wet-on-wet washes creating soft atmospheric edges, granulation texture, reserved whites for light, style of J.M.W. Turner or Winslow Homer, landscape and water reflections, spontaneous luminous quality, paper texture visible",
    paint_watercolor_editorial:
        "Contemporary editorial watercolor illustration, gestural loose washes with ink line, flat color areas meeting soft passages, modern graphic sensibility, style of Matisse cutout or Paul Klee geometric, playful and expressive, limited palette with confident marks",

    /* ── Pastel ──────────────────────────────────────────────────────────── */
    paint_pastel_degas:
        "Pastel drawing in Degas style, soft blended strokes with directional hatching, warm indoor artificial light, figures in motion with blurred edges suggesting movement, intimate backstage or domestic scene, chalky velvety texture, muted warm-cool contrast on tinted paper",
    paint_pastel_soft:
        "Soft pastel portrait, delicate blended skin tones, powdery texture on velvet or sanded paper, eighteenth century elegance, style of Quentin de la Tour or Rosalba Carriera, gentle atmospheric sfumato effect, intimate cabinet portrait quality, warm candlelight palette",

    /* ── Acrílico / Acrylic ──────────────────────────────────────────────── */
    paint_acrylic_pop:
        "Pop Art acrylic painting, flat bold colors with hard edges, Ben-Day dot patterns or screen print aesthetic, high contrast graphic style of Andy Warhol or Roy Lichtenstein, consumer culture imagery, primary colors and hot pinks, clean graphic reproduction quality",
    paint_acrylic_abstract:
        "Abstract Expressionist acrylic, gestural action painting, drips and pours, large scale dynamic composition, style of Pollock drip technique or de Kooning aggressive brushwork, raw emotional energy, thick impasto and layered paint, monumental canvas feeling",
    paint_acrylic_hyperreal:
        "Hyperrealist acrylic painting, extreme photographic precision, every pore and reflection rendered, trompe l'oeil quality, style of Chuck Close or Richard Estes, flawless smooth surface finish, challenging the boundary between painting and photograph",

    /* ── Témpera / Fresco ────────────────────────────────────────────────── */
    paint_tempera_medieval:
        "Medieval egg tempera panel painting, gold leaf background, flat hieratic figures with stylized drapery, Byzantine icon influence, style of Giotto or Fra Angelico, luminous clear colors, gilded halo, symbolic composition without atmospheric perspective",
    paint_fresco_renaissance:
        "Renaissance fresco painting, architectural illusionism, idealized classical figures in heroic poses, style of Michelangelo Sistine Chapel or Raphael Vatican rooms, soft buon fresco tones, monumental scale, perfect anatomical beauty in marble and sky setting",
    paint_tempera_botticelli:
        "Botticelli tempera painting style, elongated graceful figures with flowing hair and garments, crisp linear outline with no chiaroscuro, mythological allegory, scattered flowers and botanical detail, pale skin with rosy cheeks, gold decorative elements, Spring or Venus aesthetic",

    /* ── Folk nórdico oceánico / Nordic Folk Ocean ───────────────────────── */
    illus_nordic_folk_ocean:
        "Scandinavian folk illustration, whimsical and dreamlike, young girl with a large gentle whale, fish and sea creatures, shells and pebbles gathered on beach, muted Nordic color palette (dusty rose, sage green, soft grey-blue, warm cream, faded coral), flat color areas with delicate hand-drawn line work, children's book aesthetic, naive folk art simplicity, soft organic shapes, gentle overlapping silhouettes, no hard shadows, intimate and tender mood, style of Bodil Jane and Ingela P. Arrhenius, handpainted texture visible, natural linen or cream paper background",
    illus_nordic_folk_forest:
        "Scandinavian folk illustration, enchanted Nordic forest, woodland creatures (fox, hedgehog, owl, deer), mushrooms and moss, berry clusters and fern fronds, muted earthy palette (burnt sienna, forest green, cream, dusty ochre, birch white), flat areas of soft color, gentle naive linework, Tove Jansson and Elsa Beskow inspired, children's book warmth, intimate small-world scale, handpainted texture, no hard shadows, cozy autumnal mood",
    illus_nordic_folk_winter:
        "Scandinavian folk winter illustration, reindeer and birch trees in snow, Northern lights as soft color wash, small figures in traditional Nordic knitwear, muted cool palette (ice blue, white, charcoal, muted red accent, silver grey), flat graphic areas with delicate line detail, Kay Nielsen and Arthur Rackham inspired, folk pattern borders, handpainted texture, intimate greeting card scale, quiet and magical winter atmosphere",
};
