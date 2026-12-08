/** @typedef {'prompt'|'brief'|'shotlist'|'scene'|'export'|'continuity'|'editor'} OutputTarget */

/**
 * @typedef {Object} ScreenInfo
 * @property {string} screen
 * @property {string} label
 * @property {OutputTarget} outputTarget
 * @property {string[]} chips
 */

/** @type {Record<string, ScreenInfo>} */
const VIEW_MAP = {
    i2v:              { screen: "i2v",       label: "Imagen → Vídeo",           outputTarget: "prompt",     chips: ["Prompt", "Keyframes", "LoRA"] },
    t2v:              { screen: "t2v",       label: "Texto → Vídeo",            outputTarget: "prompt",     chips: ["Prompt", "Duración", "Estilo"] },
    extend:           { screen: "extend",    label: "Extender clip",            outputTarget: "scene",      chips: ["Clip", "Continuidad", "Duración"] },
    motion:           { screen: "motion",    label: "Control de movimiento",    outputTarget: "scene",      chips: ["Pose", "Vídeo de referencia", "Escena"] },
    img_gen:          { screen: "img_gen",   label: "Generar imagen",           outputTarget: "prompt",     chips: ["Prompt", "LoRA", "Ratio"] },
    foto:             { screen: "foto",      label: "Crear Fotografía",         outputTarget: "prompt",     chips: ["Prompt", "LoRA", "LUT"] },
    crear_guiado:     { screen: "crear",     label: "Crear",                    outputTarget: "prompt",     chips: ["Ilustración", "Fotografía", "Frase"] },
    klein_edit:       { screen: "klein_edit", label: "Tu foto + texto",         outputTarget: "prompt",     chips: ["Prompt", "Acto", "Pareja"] },
    sculptor:         { screen: "sculptor",  label: "Escultor",                 outputTarget: "prompt",     chips: ["Máscara", "Inpaint", "LoRA"] },
    identity_edit:    { screen: "identity_edit", label: "Cambiar rostro/cuerpo", outputTarget: "prompt", chips: ["Inpaint", "Identidad", "Local"] },
    characters:       { screen: "characters", label: "Personajes",               outputTarget: "brief",      chips: ["Personaje", "LoRA", "Referencia"] },
    char_evolution:   { screen: "char_evolution", label: "Evolución de personaje", outputTarget: "prompt", chips: ["Edad", "Foto", "Local"] },
    char_lib:         { screen: "char_lib",  label: "Biblioteca personajes",    outputTarget: "brief",      chips: ["Personaje", "Pack", "LoRA"] },
    char_create:      { screen: "char_create", label: "Crear personaje",        outputTarget: "brief",      chips: ["Nombre", "Rasgos", "LoRA"] },
    lora_train:       { screen: "lora_train", label: "Entrenar LoRA personaje", outputTarget: "brief",      chips: ["Dataset", "Épocas", "LoRA"] },
    camera_ia:        { screen: "camera_ia", label: "Cámara IA",                outputTarget: "shotlist",   chips: ["Plano", "Ángulo", "Movimiento"] },
    narrative_prompt: { screen: "director",  label: "Director · Crear",         outputTarget: "prompt",     chips: ["Brief", "Lista de planos", "Prompt FLUX"] },
    training:         { screen: "training",  label: "Entrenar LoRA",            outputTarget: "brief",      chips: ["Dataset", "Épocas", "LoRA"] },
    personalizador:   { screen: "personalizador", label: "Personalizador",     outputTarget: "prompt",     chips: ["Estilo", "LoRA", "Preset"] },
    effects:          { screen: "effects",   label: "Efectos",                  outputTarget: "prompt",     chips: ["Efecto", "Intensidad", "LUT"] },
    upscale:          { screen: "upscale",   label: "Upscale 4K",               outputTarget: "export",     chips: ["Escala", "Detalle", "Export"] },
    ngn_carboncillo:  { screen: "ngn_carboncillo", label: "Carboncillo NGN-01", outputTarget: "brief", chips: ["Trazo", "Tonos", "Perfil"] },
    artist_styles:    { screen: "artistas",  label: "Referentes · Artistas",    outputTarget: "brief",      chips: ["Disciplina", "Periodo", "Estilo"] },
    gallery:          { screen: "gallery",   label: "Historial",                outputTarget: "export",     chips: ["Jobs", "Descargar", "Reusar"] },
};

/**
 * @param {string} viewId
 * @returns {ScreenInfo}
 */
export function getScreenInfo(viewId) {
    return VIEW_MAP[viewId] ?? {
        screen: "global",
        label: "Génesis",
        outputTarget: "editor",
        chips: ["Idea", "Brief", "Generar"],
    };
}
