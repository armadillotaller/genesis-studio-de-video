import { api } from "./api";

function fold(s) {
    return String(s || "")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");
}

/** Elige una opcion si el dictado se parece a su etiqueta. */
export function matchSpokenOption(transcript, options) {
    const t = fold(transcript);
    if (!t || !Array.isArray(options)) return null;
    let best = null;
    let bestLen = 0;
    for (const opt of options) {
        const label = fold(opt.label || "");
        if (label.length >= 4 && t.includes(label) && label.length > bestLen) {
            best = opt;
            bestLen = label.length;
        }
        const id = fold(opt.id || "");
        if (id && t.includes(id) && id.length > bestLen) {
            best = opt;
            bestLen = id.length;
        }
    }
    if (best) return best;
    const hits = [
        [["solo", "penes", "cara", "pov"], "pov"],
        [["torso"], "torso"],
        [["cuerpo"], "bodies"],
        [["dentro", "labios"], "inside"],
        [["lengua", "lamiendo"], "tongue"],
        [["varias", "secuencia", "tomas"], "seq"],
        [["una sola", "una foto"], "one"],
        [["negro", "negros"], "negro"],
        [["blanco", "blancos"], "blanco"],
        [["semen", "cara"], "face"],
        [["boca"], "mouth"],
        [["sin semen"], "none"],
    ];
    for (const [words, id] of hits) {
        if (words.some((w) => t.includes(w))) {
            const opt = options.find((row) => row.id === id);
            if (opt) return opt;
        }
    }
    return null;
}

export async function askKleinPrompt({ message, act, pairing, partner }) {
    const r = await api.post("/assistant/klein-prompt", {
        message: message || "",
        act: act || "libre",
        pairing: pairing || "yo",
        partner: partner || "auto",
        stage: "ask",
        provider_id: "ollama",
    });
    return r.data || {};
}

export async function writeKleinPrompt({ message, act, pairing, partner, answers }) {
    const r = await api.post("/assistant/klein-prompt", {
        message: message || "",
        act: act || "libre",
        pairing: pairing || "yo",
        partner: partner || "auto",
        answers: answers || [],
        stage: "write",
        provider_id: "ollama",
    });
    return r.data || {};
}
