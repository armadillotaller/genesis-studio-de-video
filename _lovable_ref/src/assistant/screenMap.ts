import type { OutputTarget } from "./assistantBridge";

export interface ScreenInfo {
  screen: string;
  label: string;
  outputTarget: OutputTarget;
  chips: string[];
}

const MAP: Record<string, ScreenInfo> = {
  "/":                       { screen: "hub",       label: "Génesis · Hub",            outputTarget: "editor",     chips: ["Idea", "Brief", "Empezar"] },
  "/director":               { screen: "director",  label: "Director · Crear",         outputTarget: "prompt",     chips: ["Brief", "Lista de planos", "Prompt FLUX"] },
  "/foto":                   { screen: "foto",      label: "Crear Fotografía",         outputTarget: "prompt",     chips: ["Prompt", "LoRA", "LUT"] },
  "/books":                  { screen: "books",     label: "Libros · Narrativa",       outputTarget: "scene",      chips: ["Escena", "Capítulo", "Personaje"] },
  "/soul-portrait":          { screen: "soul",      label: "Retrato con alma",         outputTarget: "prompt",     chips: ["Mirada", "Luz", "Atmósfera"] },
  "/oneiric":                { screen: "oneiric",   label: "Onírico",                  outputTarget: "prompt",     chips: ["Símbolo", "Color", "Sueño"] },
  "/referentes/artistas":    { screen: "artistas",  label: "Referentes · Artistas",    outputTarget: "brief",      chips: ["Disciplina", "Periodo", "Estilo"] },
  "/referentes/colecciones": { screen: "colec",     label: "Referentes · Colecciones", outputTarget: "brief",      chips: ["Tema", "Moodboard"] },
  "/referentes/movimientos": { screen: "mov",       label: "Referentes · Movimientos", outputTarget: "brief",      chips: ["Movimiento", "Época"] },
  "/continuidad":            { screen: "cont",      label: "Continuidad",              outputTarget: "continuity", chips: ["Color", "Luz", "LoRA"] },
  "/story-bible":            { screen: "bible",     label: "Story Bible",              outputTarget: "brief",      chips: ["Personajes", "Mundo", "Tramas"] },
  "/review":                 { screen: "review",    label: "Review Room",              outputTarget: "scene",      chips: ["Feedback", "Notas"] },
  "/export":                 { screen: "export",    label: "Export Studio",            outputTarget: "export",     chips: ["Formato", "Pack"] },
};

export function getScreenInfo(pathname: string): ScreenInfo {
  return MAP[pathname] ?? {
    screen: "global",
    label: "Génesis",
    outputTarget: "editor",
    chips: ["Idea", "Brief", "Generar"],
  };
}
