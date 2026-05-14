/** Sincroniza controles de LoRA (edad + fuerza identidad) entre Entren. LoRA y paneles de vídeo. */
const KEY = "genesis_lora_pack_v1";

export function defaultLoraPack() {
    return { ageLoraName: "", ageLoraStrength: 0, identityStrength: 1, loraName: "" };
}

export function loadLoraPack() {
    try {
        const raw = localStorage.getItem(KEY);
        if (!raw) return defaultLoraPack();
        const o = JSON.parse(raw);
        return {
            ageLoraName: typeof o.ageLoraName === "string" ? o.ageLoraName : "",
            ageLoraStrength: typeof o.ageLoraStrength === "number" ? o.ageLoraStrength : 0,
            identityStrength: typeof o.identityStrength === "number" ? o.identityStrength : 1,
            loraName: typeof o.loraName === "string" ? o.loraName : "",
        };
    } catch {
        return defaultLoraPack();
    }
}

export function saveLoraPack(partial) {
    const next = { ...loadLoraPack(), ...partial };
    localStorage.setItem(KEY, JSON.stringify(next));
    try {
        window.dispatchEvent(new CustomEvent("genesis-lora-pack", { detail: next }));
    } catch {
        /* SSR */
    }
}
