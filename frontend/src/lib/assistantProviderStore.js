/** Proveedor activo del panel Asistente · Génesis (solo localStorage). */
import { getConfiguredProviderIds, loadExternalProviders } from "./externalProvidersStore";

const STORAGE_KEY = "genesis.assistant.provider";

export const ASSISTANT_PROVIDERS = [
    {
        id: "ollama",
        label: "Ollama / Gemma Uncensored",
        short: "Gemma E4B",
        privacy: "local",
        cost: "0 €",
        uses: "Chat conversacional · contexto por pantalla",
        backend: "ollama",
    },
    {
        id: "gemini",
        label: "Google Gemini",
        short: "Gemini",
        privacy: "cloud",
        cost: "Cloud",
        uses: "Asistente · prompts · ayuda creativa",
        backend: "preview",
        storeId: "gemini",
        keyHint: "GEMINI_API_KEY",
    },
    {
        id: "qwen_dashscope",
        label: "Qwen / DashScope",
        short: "Qwen",
        privacy: "cloud",
        cost: "Cloud",
        uses: "Prompts · texto · Story Bible (no vídeo)",
        backend: "preview",
        storeId: "qwen_dashscope",
        keyHint: "DASHSCOPE_API_KEY",
    },
    {
        id: "mock",
        label: "Demo / sin backend",
        short: "Demo",
        privacy: "local",
        cost: "0 €",
        uses: "Respuestas de ejemplo si el servidor no responde",
        backend: "mock",
    },
];

export function loadAssistantProvider() {
    try {
        const id = localStorage.getItem(STORAGE_KEY);
        if (id && ASSISTANT_PROVIDERS.some(p => p.id === id)) return id;
    } catch { /* noop */ }
    return "ollama";
}

export function saveAssistantProvider(id) {
    try {
        localStorage.setItem(STORAGE_KEY, id);
        window.dispatchEvent(new CustomEvent("genesis-assistant-provider", { detail: { id } }));
    } catch { /* noop */ }
}

export function getAssistantProviderMeta(id = loadAssistantProvider()) {
    return ASSISTANT_PROVIDERS.find(p => p.id === id) || ASSISTANT_PROVIDERS[0];
}

export function isCloudProviderConfigured(providerId) {
    const meta = getAssistantProviderMeta(providerId);
    if (!meta?.storeId) return false;
    const cfg = loadExternalProviders();
    const p = cfg.providers?.[meta.storeId];
    return Boolean(p?.enabled && String(p?.apiKey || "").trim());
}

export function assistantProviderStatus(providerId, { ollamaOk = null } = {}) {
    const meta = getAssistantProviderMeta(providerId);
    if (providerId === "ollama") {
        if (ollamaOk === true) return { state: "ok", label: "Conectado" };
        if (ollamaOk === false) return { state: "warn", label: "Ollama apagado" };
        return { state: "idle", label: "Comprobar conexión" };
    }
    if (providerId === "mock") return { state: "demo", label: "Demo" };
    if (meta.storeId && isCloudProviderConfigured(providerId)) {
        return { state: "ok", label: "Clave configurada" };
    }
    if (meta.backend === "preview") return { state: "warn", label: "No configurado" };
    return { state: "idle", label: "—" };
}
