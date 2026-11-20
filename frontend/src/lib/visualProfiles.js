/** Perfiles visuales y routing explícito (Crear Fotografía). */

export const VISUAL_PROFILES = [
    { id: "auto", label: "Auto", hint: "Sin refs → cloud si está disponible · Con refs → ComfyUI local" },
    { id: "realista", label: "Realista", hint: "Juggernaut XL · foto editorial" },
    { id: "rapido", label: "Rápido", hint: "Lightning · generación rápida" },
    { id: "retrato", label: "Retrato", hint: "RealVis XL · belleza y retrato" },
    { id: "referencias", label: "Referencias", hint: "IP-Adapter · requiere imágenes de referencia" },
    { id: "personaje_lora", label: "Personaje/LoRA", hint: "Solo ComfyUI local · LoRA de personaje" },
    { id: "privado_local", label: "Privado local", hint: "LOCAL ONLY · nunca cloud · contenido adulto/explícito" },
];

const ROUTING_MODE_KEY = "genesis_visual_routing_mode";

const ADULT_LOCAL_SIGNALS = [
    "adulto", "privado", "explicit", "nude", "nsfw", "desnud", "erót", "erot",
    "porn", "sexo", "sexual", "vagina", "pene", "polla", "penetr", "xxx", "intim",
    "genital", "pezon", "topless", "naked", "gangbang", "mamada", "oral", "blowjob",
];

export function detectAdultLocalIntent(text) {
    const low = (text || "").toLowerCase();
    return ADULT_LOCAL_SIGNALS.some((s) => low.includes(s));
}

export function hasSavedVisualRoutingMode() {
    try {
        return localStorage.getItem(ROUTING_MODE_KEY) != null;
    } catch {
        return false;
    }
}

/** @returns {"explicit"|"auto"} */
export function loadVisualRoutingMode() {
    try {
        const v = localStorage.getItem(ROUTING_MODE_KEY);
        return v === "auto" ? "auto" : "explicit";
    } catch {
        return "explicit";
    }
}

export function saveVisualRoutingMode(mode) {
    try {
        localStorage.setItem(ROUTING_MODE_KEY, mode === "auto" ? "auto" : "explicit");
    } catch {
        /* ignore */
    }
}

export function allowAutoPrivadoRouting(routingMode = loadVisualRoutingMode()) {
    return routingMode === "auto";
}
