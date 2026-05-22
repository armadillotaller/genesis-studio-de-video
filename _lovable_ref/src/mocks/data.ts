// Mock data realista con assets reales curados (public/assets/*). Variedad sin repetir.

export interface Job {
  id: string;
  kind: "foto" | "i2v" | "t2v" | "extend" | "sculptor" | "effects" | "upscale" | "lora";
  title: string;
  prompt: string;
  thumb: string;
  duration?: string;
  ts: string;
  status: "done" | "running" | "queued" | "failed";
  progress?: number;
}

const A = (p: string) => `/assets/${p}`;

export const BRAND_ICON = A("branding/genesis-armadillo-icon.png");

// Pool: todas únicas
export const PHOTOS = [
  A("photo/example_foto.jpg"),
  A("photo/paint_watercolor_editorial.jpg"),
  A("photo/paint_oil_impressionism.jpg"),
  A("photo/paint_acrylic_hyperreal.jpg"),
  A("photo/paint_fresco_renaissance.jpg"),
  A("photo/paint_pastel_soft.jpg"),
  A("photo/paint_oil_realism.jpg"),
  A("photo/paint_watercolor_botanical.jpg"),
];

export const PRESETS_IMG = [
  A("presets/preset_cinema.jpg"),
  A("presets/preset_portrait.jpg"),
  A("presets/preset_wide.jpg"),
  A("presets/preset_macro.jpg"),
  A("presets/preset_loop.jpg"),
  A("presets/preset_anime.jpg"),
];

export const EFFECTS_IMG = [
  A("effects/effect_filmgrain.jpg"),
  A("effects/effect_bw.jpg"),
  A("effects/effect_bloom.jpg"),
  A("effects/effect_vintage.jpg"),
  A("effects/effect_lowlight.jpg"),
  A("effects/effect_vivid.jpg"),
];

export const ARTISTS_IMG = [
  A("artists/style_rita_cabellut.jpg"),
  A("artists/nordic_inge_schuster.jpg"),
  A("artists/nordic_stina_wirsen.jpg"),
  A("artists/nordic_lars_elling.jpg"),
  A("artists/nordic_mats_gustafson.jpg"),
  A("artists/nordic_rolf_lidberg.jpg"),
  A("artists/nordic_inge_look.jpg"),
];

export const VIDEO_IMG = [
  A("video/paint_oil_romanticism.jpg"),
  A("video/illus_nordic_folk_ocean.jpg"),
  A("video/449b204200074f31b79b501bb6bd7552.jpeg"),
];

export const CHARACTERS_IMG = [
  A("characters/example_sculptor.jpg"),
  A("characters/example_training.jpg"),
  A("characters/test_last2.png"),
  A("characters/flux_3940c0a75b2b4a2ca1e9459c2c393faf.jpg"),
  A("characters/10e676c4652d4776b870df769795d92d.jpeg"),
];

export const ILLUS_IMG = [
  A("ui-references/illus_17c.jpg"),
  A("ui-references/illus_18c.jpg"),
  A("ui-references/illus_19c.jpg"),
  A("ui-references/illus_engraving.jpg"),
  A("ui-references/illus_woodblock.jpg"),
  A("ui-references/illus_cyanotype.jpg"),
  A("ui-references/illus_novel.jpg"),
  A("ui-references/illus_pencil.jpg"),
  A("ui-references/illus_indigo_wash.jpg"),
  A("ui-references/illus_ballpoint_blue.jpg"),
  A("ui-references/illus_nordic_folk_winter.jpg"),
  A("ui-references/illus_nordic_folk_forest.jpg"),
];

export const PAINT_IMG = [
  A("ui-references/paint_oil_baroque.jpg"),
  A("ui-references/paint_tempera_botticelli.jpg"),
  A("ui-references/paint_acrylic_pop.jpg"),
  A("ui-references/paint_acrylic_abstract.jpg"),
  A("ui-references/paint_oil_preraphael.jpg"),
  A("ui-references/paint_oil_postimpressionism.jpg"),
];

export const DIRECTOR_IMG = A("ui-references/example_director.jpg");

// ===== Pools curados por disciplina para Referentes / Artistas =====
// Importante: no mezclar pinturas con fotógrafos. Curaduría, no decoración.

// Fotógrafos: sólo assets fotográficos / efectos fotográficos (B&N, grano, baja luz, retrato).
export const PHOTOG_IMG = [
  A("effects/effect_bw.jpg"),
  A("effects/effect_filmgrain.jpg"),
  A("effects/effect_lowlight.jpg"),
  A("presets/preset_portrait.jpg"),
  A("photo/example_foto.jpg"),
];

// Diseñadores / cartelistas: gráfica plana, grabado, xilografía, cianotipo.
export const DESIGN_IMG = [
  A("ui-references/illus_woodblock.jpg"),
  A("ui-references/illus_engraving.jpg"),
  A("ui-references/illus_cyanotype.jpg"),
];

// Cine / dirección de fotografía: preset cinematográfico, grano, vintage, baja luz.
export const CINEMA_IMG = [
  A("presets/preset_cinema.jpg"),
  A("effects/effect_vintage.jpg"),
  A("effects/effect_filmgrain.jpg"),
  A("effects/effect_lowlight.jpg"),
];

// Pool unificado para fallbacks variados
const ALL_THUMBS = [
  ...PHOTOS, ...PRESETS_IMG, ...EFFECTS_IMG, ...ARTISTS_IMG,
  ...VIDEO_IMG, ...CHARACTERS_IMG, ...ILLUS_IMG, ...PAINT_IMG,
];

export const thumb = (i: number) => ALL_THUMBS[i % ALL_THUMBS.length];

export const JOBS: Job[] = [
  { id: "j1", kind: "i2v",      title: "Retrato girando",     prompt: "Slow turn, golden hour", thumb: PHOTOS[0],         duration: "00:06", ts: "hace 3 min",  status: "running", progress: 64 },
  { id: "j2", kind: "foto",     title: "Editorial acuarela",  prompt: "Editorial portrait, watercolor", thumb: PHOTOS[1], ts: "hace 14 min", status: "done" },
  { id: "j3", kind: "t2v",      title: "Costa romántica",     prompt: "Aerial reveal, oil paint",       thumb: VIDEO_IMG[0],duration: "00:08", ts: "hace 22 min", status: "done" },
  { id: "j4", kind: "effects",  title: "Cinemascope teal",    prompt: "Apply cinemascope grade",        thumb: EFFECTS_IMG[0], ts: "hace 1 h",   status: "done" },
  { id: "j5", kind: "upscale",  title: "Upscale 4K",          prompt: "4K detail enhance",              thumb: PHOTOS[3],   ts: "hace 1 h",   status: "done" },
  { id: "j6", kind: "sculptor", title: "Retoque escultor",    prompt: "Refine jawline subtly",          thumb: CHARACTERS_IMG[0], ts: "hace 2 h", status: "failed" },
  { id: "j7", kind: "extend",   title: "Extender clip",       prompt: "+3s natural motion",             thumb: VIDEO_IMG[1], duration: "00:11", ts: "hace 3 h", status: "queued" },
  { id: "j8", kind: "foto",     title: "Estudio fresco",      prompt: "Renaissance fresco vibe",        thumb: PHOTOS[4],   ts: "ayer",       status: "done" },
];

export interface Preset { id: string; name: string; category: string; thumb: string; }

export const PHOTO_PRESETS: Preset[] = [
  { id: "p1", name: "Editorial acuarela", category: "Foto", thumb: PHOTOS[1] },
  { id: "p2", name: "Óleo impresionista", category: "Foto", thumb: PHOTOS[2] },
  { id: "p3", name: "Acrílico hiperreal", category: "Foto", thumb: PHOTOS[3] },
  { id: "p4", name: "Fresco renacimiento",category: "Foto", thumb: PHOTOS[4] },
  { id: "p5", name: "Pastel suave",       category: "Foto", thumb: PHOTOS[5] },
  { id: "p6", name: "Óleo realista",      category: "Foto", thumb: PHOTOS[6] },
];

export const VIDEO_PRESETS: Preset[] = [
  { id: "v1", name: "Cinemascope",  category: "Vídeo", thumb: PRESETS_IMG[0] },
  { id: "v2", name: "Retrato",      category: "Vídeo", thumb: PRESETS_IMG[1] },
  { id: "v3", name: "Wide pan",     category: "Vídeo", thumb: PRESETS_IMG[2] },
  { id: "v4", name: "Macro detalle",category: "Vídeo", thumb: PRESETS_IMG[3] },
  { id: "v5", name: "Loop seamless",category: "Vídeo", thumb: PRESETS_IMG[4] },
];

export type EffectStatus = "real" | "mock" | "pendiente";
export type EffectCategory = "Fotográfico" | "Técnico" | "Composición" | "Creativo" | "Luz";
export interface Effect {
  id: string;
  name: string;
  category: EffectCategory;
  desc: string;
  thumb: string;
  status: EffectStatus;
  route?: string;
}

export const EFFECTS_CATALOG: Effect[] = [
  // Fotográficos
  { id: "filmgrain",   name: "Film Grain 16mm",   category: "Fotográfico", desc: "Grano analógico de película, ajustable por intensidad y tamaño.",   thumb: EFFECTS_IMG[0], status: "real" },
  { id: "bw",          name: "Blanco y negro",    category: "Fotográfico", desc: "Conversión monocromo con curvas y filtro de color.",                  thumb: EFFECTS_IMG[1], status: "real" },
  { id: "vintage",     name: "Vintage 70s",       category: "Fotográfico", desc: "Paleta cálida, halación suave y desvanecido de sombras.",             thumb: EFFECTS_IMG[3], status: "real" },
  { id: "lowlight",    name: "Low light",         category: "Fotográfico", desc: "Recuperación de sombras manteniendo grano natural.",                  thumb: EFFECTS_IMG[4], status: "mock" },
  { id: "bloom",       name: "Soft bloom",        category: "Fotográfico", desc: "Halo suave en altas luces, glow cinematográfico.",                    thumb: EFFECTS_IMG[2], status: "real" },
  { id: "vivid",       name: "Vivid color",       category: "Fotográfico", desc: "Saturación y contraste editorial sin reventar pieles.",               thumb: EFFECTS_IMG[5], status: "real" },
  { id: "sepia",       name: "Sepia",             category: "Fotográfico", desc: "Virado clásico cálido, controlable en intensidad.",                   thumb: PHOTOS[4],      status: "mock" },
  { id: "teal",        name: "Cinemascope teal",  category: "Fotográfico", desc: "Sombras teal, pieles cálidas. Grado cine moderno.",                   thumb: PRESETS_IMG[0], status: "real" },
  { id: "softfocus",   name: "Soft focus",        category: "Fotográfico", desc: "Difusión suave estilo retrato clásico.",                              thumb: PHOTOS[5],      status: "pendiente" },
  { id: "halation",    name: "Halation",          category: "Fotográfico", desc: "Sangrado rojo en altas luces típico de Kodak Vision3.",               thumb: PHOTOS[2],      status: "pendiente" },
  { id: "golden",      name: "Golden hour",       category: "Fotográfico", desc: "Luz cálida envolvente al ocaso, pieles doradas.",                     thumb: PHOTOS[0],      status: "real" },

  // Técnicos
  { id: "upscale",     name: "Upscale 4K",        category: "Técnico", desc: "Aumenta resolución preservando microdetalle.",     thumb: PRESETS_IMG[3], status: "real",  route: "/upscale" },
  { id: "denoise",     name: "Denoise",           category: "Técnico", desc: "Reducción de ruido respetando textura.",           thumb: PHOTOS[6],      status: "mock" },
  { id: "sharpen",     name: "Sharpen",           category: "Técnico", desc: "Nitidez perceptual sin halos.",                    thumb: PHOTOS[3],      status: "mock" },
  { id: "dehaze",      name: "Dehaze",            category: "Técnico", desc: "Quita neblina y recupera contraste atmosférico.",   thumb: VIDEO_IMG[1],   status: "pendiente" },
  { id: "colorgrade",  name: "Color grade",       category: "Técnico", desc: "LUTs y curvas profesionales.",                      thumb: PRESETS_IMG[0], status: "pendiente" },
  { id: "contrast",    name: "Contrast +",        category: "Técnico", desc: "Curva de contraste editorial.",                     thumb: PHOTOS[1],      status: "real" },
  { id: "skinretouch", name: "Skin retouch",      category: "Técnico", desc: "Suavizado de piel preservando poro.",               thumb: CHARACTERS_IMG[1], status: "pendiente" },
  { id: "bgremove",    name: "Background remove", category: "Técnico", desc: "Recorte automático con bordes finos.",              thumb: CHARACTERS_IMG[3], status: "real" },
  { id: "objremove",   name: "Object remove",     category: "Técnico", desc: "Eliminación de objetos con relleno generativo.",    thumb: PHOTOS[0],      status: "mock" },

  // Composición
  { id: "focus_stack", name: "Focus stacking",    category: "Composición", desc: "Combina varios enfoques en una imagen nítida de extremo a extremo.", thumb: PHOTOS[2], status: "real", route: "/focus-stacking" },
  { id: "hdr",         name: "HDR merge",         category: "Composición", desc: "Une bracketing de exposiciones en alta gama dinámica.",               thumb: VIDEO_IMG[0],   status: "mock" },
  { id: "panorama",    name: "Panorama stitch",   category: "Composición", desc: "Cosido panorámico con corrección de paralaje.",                       thumb: ILLUS_IMG[10],  status: "pendiente" },
  { id: "outpaint",    name: "Outpainting",       category: "Composición", desc: "Expande el encuadre manteniendo coherencia.",                          thumb: PAINT_IMG[0],   status: "pendiente" },
  { id: "doubleexp",   name: "Double exposure",   category: "Composición", desc: "Fusión de dos imágenes con máscara de luminancia.",                   thumb: PHOTOS[2],      status: "mock" },
  { id: "bgreplace",   name: "Replace background",category: "Composición", desc: "Sustituye el fondo manteniendo iluminación coherente.",               thumb: VIDEO_IMG[0],   status: "mock" },
  { id: "bgexpand",    name: "Expand background", category: "Composición", desc: "Amplía el escenario más allá del encuadre original.",                 thumb: PAINT_IMG[3],   status: "pendiente" },

  // Creativos
  { id: "oilpaint",    name: "Oil paint",         category: "Creativo", desc: "Reinterpretación al óleo con pinceladas visibles.", thumb: PAINT_IMG[0], status: "real" },
  { id: "watercolor",  name: "Watercolor",        category: "Creativo", desc: "Acuarela editorial con sangrado de pigmento.",      thumb: PHOTOS[1],    status: "real" },
  { id: "charcoal",    name: "Charcoal",          category: "Creativo", desc: "Carboncillo expresivo, alto contraste.",            thumb: ILLUS_IMG[7], status: "mock" },
  { id: "ink",         name: "Ink",               category: "Creativo", desc: "Tinta china, trazo firme y manchas controladas.",   thumb: ILLUS_IMG[1], status: "mock" },
  { id: "cyanotype",   name: "Cyanotype",         category: "Creativo", desc: "Proceso azul prusia clásico.",                       thumb: ILLUS_IMG[5], status: "real" },
  { id: "posterize",   name: "Posterize",         category: "Creativo", desc: "Reducción de tonos, look serigráfico.",              thumb: PAINT_IMG[2], status: "mock" },
  { id: "glitch",      name: "Glitch",            category: "Creativo", desc: "Artefactos digitales, RGB shift y datamosh.",        thumb: EFFECTS_IMG[5], status: "pendiente" },
  { id: "comic",       name: "Comic",             category: "Creativo", desc: "Estilo cómic con tramas y línea entintada.",         thumb: ILLUS_IMG[6], status: "pendiente" },
  { id: "engraving",   name: "Engraving",         category: "Creativo", desc: "Grabado clásico con líneas paralelas y cruzadas.",   thumb: ILLUS_IMG[3], status: "mock" },
  { id: "manuscript",  name: "Old manuscript",    category: "Creativo", desc: "Pergamino antiguo, tinta sepia y textura envejecida.", thumb: ILLUS_IMG[0], status: "pendiente" },
  { id: "anime_glow",  name: "Anime glow",        category: "Creativo", desc: "Look anime con neones, halo de luz y saturación pop.", thumb: PRESETS_IMG[5], status: "mock" },

  // Luz / atmósfera
  { id: "fog",         name: "Fog",               category: "Luz", desc: "Niebla volumétrica con profundidad.",               thumb: VIDEO_IMG[1],   status: "mock" },
  { id: "dust",        name: "Dust particles",    category: "Luz", desc: "Partículas suspendidas, atmósfera.",                thumb: EFFECTS_IMG[2], status: "mock" },
  { id: "volumetric",  name: "Volumetric light",  category: "Luz", desc: "Rayos de luz visibles a través del aire.",          thumb: PHOTOS[4],      status: "pendiente" },
  { id: "flare",       name: "Lens flare",        category: "Luz", desc: "Reflejos ópticos analógicos.",                      thumb: PRESETS_IMG[0], status: "real" },
  { id: "moonlight",   name: "Moonlight",         category: "Luz", desc: "Luz lunar azulada con sombras suaves.",             thumb: VIDEO_IMG[1],   status: "mock" },
  { id: "candlelight", name: "Candlelight",       category: "Luz", desc: "Luz cálida de vela, parpadeo y profundidad íntima.",thumb: PHOTOS[4],      status: "pendiente" },
  { id: "rainmood",    name: "Rain mood",         category: "Luz", desc: "Ambiente lluvioso con reflejos húmedos y bokeh.",   thumb: EFFECTS_IMG[4], status: "pendiente" },
  { id: "dreamglow",   name: "Dream glow",        category: "Luz", desc: "Glow onírico difuminado con halos de ensueño.",     thumb: PRESETS_IMG[5], status: "mock" },
  { id: "nightglow",   name: "Night glow",        category: "Luz", desc: "Glow nocturno cálido sobre luces puntuales.",       thumb: EFFECTS_IMG[4], status: "real" },
];

// Back-compat alias.
export const EFFECTS: Preset[] = EFFECTS_CATALOG.slice(0, 8).map(e => ({
  id: e.id, name: e.name, category: "Efecto", thumb: e.thumb,
}));

export const ILLUSTRATIONS: Preset[] = [
  { id: "i1", name: "Grabado siglo XVII", category: "Ilustración", thumb: ILLUS_IMG[0] },
  { id: "i2", name: "Tinta siglo XVIII",  category: "Ilustración", thumb: ILLUS_IMG[1] },
  { id: "i3", name: "Lámina siglo XIX",   category: "Ilustración", thumb: ILLUS_IMG[2] },
  { id: "i4", name: "Engraving clásico",  category: "Ilustración", thumb: ILLUS_IMG[3] },
  { id: "i5", name: "Woodblock japonés",  category: "Ilustración", thumb: ILLUS_IMG[4] },
  { id: "i6", name: "Cianotipo",          category: "Ilustración", thumb: ILLUS_IMG[5] },
  { id: "i7", name: "Novela ilustrada",   category: "Ilustración", thumb: ILLUS_IMG[6] },
  { id: "i8", name: "Lápiz suave",        category: "Ilustración", thumb: ILLUS_IMG[7] },
];

export const TOOLS: Preset[] = [
  { id: "t1", name: "Escultor",         category: "Herramienta", thumb: CHARACTERS_IMG[0] },
  { id: "t2", name: "Cámara IA",        category: "Herramienta", thumb: PRESETS_IMG[2] },
  { id: "t3", name: "Director prompts", category: "Herramienta", thumb: DIRECTOR_IMG },
  { id: "t4", name: "Personalizador",   category: "Herramienta", thumb: ILLUS_IMG[8] },
];

export interface Character { id: string; name: string; refs: number; trained: boolean; thumb: string; }

export const CHARACTERS: Character[] = [
  { id: "c1", name: "Lumen",  refs: 24, trained: true,  thumb: CHARACTERS_IMG[3] },
  { id: "c2", name: "Halia",  refs: 18, trained: true,  thumb: CHARACTERS_IMG[4] },
  { id: "c3", name: "Néstor", refs: 12, trained: false, thumb: CHARACTERS_IMG[0] },
  { id: "c4", name: "Idris",  refs: 32, trained: true,  thumb: CHARACTERS_IMG[1] },
  { id: "c5", name: "Mira",   refs: 9,  trained: false, thumb: CHARACTERS_IMG[2] },
  { id: "c6", name: "Cael",   refs: 21, trained: true,  thumb: PHOTOS[0] },
];

export type ArtistDiscipline = "Pintores" | "Ilustradores" | "Fotógrafos" | "Diseñadores" | "Cine";
export interface Artist {
  id: string;
  name: string;
  era: string;
  works: number;
  thumb: string;
  discipline: ArtistDiscipline;
  language: string;   // descripción técnica segura del lenguaje visual
  living?: boolean;
}

export const ARTISTS: Artist[] = [
  // Pintores
  { id: "a1",  name: "Rita Cabellut",     era: "Contemporáneo", works: 48, thumb: ARTISTS_IMG[0], discipline: "Pintores",     living: true,  language: "Retrato matérico, textura humana expandida, piel erosionada, gesto expresivo, paleta emocional." },
  { id: "a2",  name: "Claude Monet",      era: "1840 — 1926",   works: 64, thumb: PAINT_IMG[0],   discipline: "Pintores",                    language: "Luz atmosférica, pincelada suelta, vibración cromática, paisaje impresionista." },
  { id: "a3",  name: "Pablo Picasso",     era: "1881 — 1973",   works: 72, thumb: PAINT_IMG[2],   discipline: "Pintores",                    language: "Cubismo, fragmentación geométrica, síntesis expresiva, ruptura del plano." },
  { id: "a4",  name: "Caravaggio",        era: "1571 — 1610",   works: 38, thumb: PAINT_IMG[4],   discipline: "Pintores",                    language: "Claroscuro dramático, luz dirigida, composición teatral, materia densa." },
  { id: "a5",  name: "Lars Elling",       era: "Contemporáneo", works: 28, thumb: ARTISTS_IMG[3], discipline: "Pintores",     living: true,  language: "Atmósfera narrativa nórdica, figura difusa, paleta apagada y memoria visual." },

  // Ilustradores
  { id: "a6",  name: "Stina Wirsén",      era: "Contemporáneo", works: 56, thumb: ARTISTS_IMG[2], discipline: "Ilustradores", living: true,  language: "Trazo suelto, color directo, figura sintética y editorial infantil contemporánea." },
  { id: "a7",  name: "Rolf Lidberg",      era: "1930 — 2005",   works: 41, thumb: ARTISTS_IMG[5], discipline: "Ilustradores",                language: "Folk nórdico, bosque, criatura mítica, acuarela y detalle botánico." },
  { id: "a8",  name: "Mats Gustafson",    era: "Contemporáneo", works: 18, thumb: ARTISTS_IMG[4], discipline: "Ilustradores", living: true,  language: "Acuarela editorial de moda, silueta limpia, color reducido y trazo elegante." },
  { id: "a9",  name: "Inge Schuster",     era: "Contemporáneo", works: 32, thumb: ARTISTS_IMG[1], discipline: "Ilustradores", living: true,  language: "Ilustración nórdica, línea fina, color plano y composición simbólica." },

  // Fotógrafos
  { id: "a10", name: "Annie Leibovitz",   era: "Contemporáneo", works: 52, thumb: PHOTOG_IMG[3],  discipline: "Fotógrafos",   living: true,  language: "Retrato editorial dramático, luz lateral, composición teatral y dirección de actor." },
  { id: "a11", name: "Helmut Newton",     era: "1920 — 2004",   works: 44, thumb: PHOTOG_IMG[0],  discipline: "Fotógrafos",                  language: "Blanco y negro de alto contraste, erotismo elegante, escena urbana y luz dura." },
  { id: "a12", name: "Vivian Maier",      era: "1926 — 2009",   works: 36, thumb: PHOTOG_IMG[1],  discipline: "Fotógrafos",                  language: "Calle en blanco y negro, autorretrato, geometría urbana y mirada anónima." },
  { id: "a17", name: "Irving Penn",       era: "1917 — 2009",   works: 47, thumb: PHOTOG_IMG[4],  discipline: "Fotógrafos",                  language: "Retrato de estudio depurado, fondo neutro, luz suave envolvente y composición silenciosa." },
  { id: "a18", name: "Paolo Roversi",     era: "Contemporáneo", works: 39, thumb: PHOTOG_IMG[2],  discipline: "Fotógrafos",   living: true,  language: "Retrato pictórico de moda, luz cenital tenue, gran formato instantáneo y atmósfera onírica." },

  // Diseñadores / cartelistas
  { id: "a13", name: "Alphonse Mucha",    era: "1860 — 1939",   works: 30, thumb: DESIGN_IMG[1],  discipline: "Diseñadores",                 language: "Cartelismo art nouveau, línea orgánica, ornamento vegetal y tipografía decorativa." },
  { id: "a14", name: "Saul Bass",         era: "1920 — 1996",   works: 26, thumb: DESIGN_IMG[0],  discipline: "Diseñadores",                 language: "Cartel cinematográfico moderno, silueta sintética, color plano y geometría narrativa." },

  // Cine / dirección de fotografía
  { id: "a15", name: "Roger Deakins",     era: "Contemporáneo", works: 34, thumb: CINEMA_IMG[0],  discipline: "Cine",         living: true,  language: "Dirección de fotografía sobria, luz natural ampliada, gran formato y atmósfera contenida." },
  { id: "a16", name: "Vittorio Storaro",  era: "Contemporáneo", works: 28, thumb: CINEMA_IMG[1],  discipline: "Cine",         living: true,  language: "Color simbólico, contraste cromático intencional, teatralidad pictórica." },
];

export interface Project { id: string; name: string; jobs: number; updated: string; cover: string; }

export const PROJECTS: Project[] = [
  { id: "pr1", name: "Campaña otoño",   jobs: 24, updated: "hace 2 h",  cover: PHOTOS[0] },
  { id: "pr2", name: "Libro Halia",     jobs: 41, updated: "ayer",      cover: PAINT_IMG[0] },
  { id: "pr3", name: "Reel Idris",      jobs: 18, updated: "hace 3 d",  cover: VIDEO_IMG[0] },
  { id: "pr4", name: "Editorial sepia", jobs: 12, updated: "hace 5 d",  cover: PHOTOS[1] },
];
