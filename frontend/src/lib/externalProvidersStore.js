/** Config de proveedores cloud del usuario — solo localStorage, nunca en repo. */
const STORAGE_KEY = "genesis_external_providers";

export const ROUTING_MODES = [
    { id: "local", label: "Local", desc: "ComfyUI + Director local (por defecto)." },
    { id: "cloud", label: "Cloud", desc: "Preferir API externa cuando esté cableada (Preview)." },
    { id: "auto", label: "Auto", desc: "Local si OK; si no, sugerir cloud (Preview)." },
];

const DEFAULT_USAGE = {
    director: false,
    image: false,
    video: false,
    batch_prompts: false,
};

function defaultProvider(overrides = {}) {
    return {
        enabled: false,
        apiKey: "",
        baseUrl: "",
        model: "",
        batchMode: false,
        estimatedCostNote: "",
        usage: { ...DEFAULT_USAGE },
        ...overrides,
    };
}

export const DEFAULT_EXTERNAL_PROVIDERS = {
    routingMode: "local",
    providers: {
        qwen_dashscope: defaultProvider({
            baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
            model: "qwen-plus",
            batchMode: true,
            usage: { director: true, image: false, video: false, batch_prompts: true },
        }),
        gemini: defaultProvider({
            baseUrl: "https://generativelanguage.googleapis.com/v1beta",
            model: "gemini-2.0-flash",
            usage: { director: true, image: false, video: false, batch_prompts: true },
        }),
        custom_api: defaultProvider({
            baseUrl: "",
            model: "",
            usage: { ...DEFAULT_USAGE },
        }),
    },
};

function mergeDeep(base, patch) {
    if (!patch || typeof patch !== "object") return base;
    const out = { ...base };
    for (const k of Object.keys(patch)) {
        if (patch[k] && typeof patch[k] === "object" && !Array.isArray(patch[k])) {
            out[k] = mergeDeep(base[k] || {}, patch[k]);
        } else {
            out[k] = patch[k];
        }
    }
    return out;
}

export function loadExternalProviders() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return { ...DEFAULT_EXTERNAL_PROVIDERS, providers: { ...DEFAULT_EXTERNAL_PROVIDERS.providers } };
        const parsed = JSON.parse(raw);
        return mergeDeep(DEFAULT_EXTERNAL_PROVIDERS, parsed);
    } catch {
        return { ...DEFAULT_EXTERNAL_PROVIDERS, providers: { ...DEFAULT_EXTERNAL_PROVIDERS.providers } };
    }
}

export function saveExternalProviders(config) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
        window.dispatchEvent(new CustomEvent("genesis-external-providers", { detail: config }));
    } catch {
        /* quota */
    }
}

export function isExternalProviderConfigured(config = loadExternalProviders()) {
    return Object.values(config.providers || {}).some(
        p => p.enabled && String(p.apiKey || "").trim().length > 0,
    );
}

export function getConfiguredProviderIds(config = loadExternalProviders()) {
    return Object.entries(config.providers || {})
        .filter(([, p]) => p.enabled && String(p.apiKey || "").trim())
        .map(([id]) => id);
}
