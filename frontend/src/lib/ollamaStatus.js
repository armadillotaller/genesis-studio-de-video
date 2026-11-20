/** Estado Ollama / modelos Gemma instalados (GET /api/ollama/status). */
import { api } from "./api";

let cache = null;
let cacheAt = 0;
const TTL_MS = 30_000;

export async function fetchOllamaStatus({ force = false } = {}) {
    const now = Date.now();
    if (!force && cache && now - cacheAt < TTL_MS) {
        return cache;
    }
    const r = await api.get("/ollama/status");
    cache = r.data;
    cacheAt = now;
    return cache;
}

export function pickDisplayGemmaModel(status) {
    const live = status?.recommended_prompt_models || [];
    if (live.length) return live[0];
    return status?.default_model || status?.hf_gemma_e4b_uncensored || "";
}

export function ollamaReadySummary(status) {
    if (!status?.ollama_reachable) {
        return { ok: false, label: "Ollama apagado" };
    }
    const model = pickDisplayGemmaModel(status);
    const short = model.includes("/") ? model.split("/").pop() : model;
    return { ok: true, label: short ? `Gemma · ${short}` : "Conectado" };
}
