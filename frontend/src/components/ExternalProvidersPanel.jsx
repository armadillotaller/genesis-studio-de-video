import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Cloud, Key, Loader2, PlugZap } from "lucide-react";
import { api } from "../lib/api";
import {
    DEFAULT_EXTERNAL_PROVIDERS,
    ROUTING_MODES,
    loadExternalProviders,
    saveExternalProviders,
} from "../lib/externalProvidersStore";

const PROVIDER_UI = [
    {
        id: "qwen_dashscope",
        label: "Qwen / DashScope",
        hint: "Director, prompts, Story Bible, batch JSON. Imagen/vídeo según modelo. El usuario aporta DASHSCOPE_API_KEY y asume costes.",
    },
    {
        id: "custom_api",
        label: "API personalizada",
        hint: "OpenAI-compatible, RunPod, Replicate, fal u otro endpoint.",
    },
];

function UsageToggles({ usage, onChange, disabled }) {
    const fields = [
        { key: "director", label: "Director" },
        { key: "image", label: "Imagen" },
        { key: "video", label: "Vídeo" },
        { key: "batch_prompts", label: "Batch prompts" },
    ];
    return (
        <div className="flex flex-wrap gap-2 mt-2">
            {fields.map(f => (
                <label key={f.key} className="cf-foto-chip" style={{ cursor: disabled ? "not-allowed" : "pointer", opacity: disabled ? 0.5 : 1 }}>
                    <input
                        type="checkbox"
                        checked={!!usage?.[f.key]}
                        disabled={disabled}
                        onChange={e => onChange({ ...usage, [f.key]: e.target.checked })}
                        style={{ marginRight: 4 }}
                    />
                    {f.label}
                </label>
            ))}
        </div>
    );
}

export default function ExternalProvidersPanel({ compact = false }) {
    const [cfg, setCfg] = useState(() => loadExternalProviders());
    const [registry, setRegistry] = useState([]);
    const [testMsg, setTestMsg] = useState({});
    const [testing, setTesting] = useState(null);
    const [saved, setSaved] = useState(false);

    useEffect(() => {
        api.get("/providers/registry")
            .then(r => setRegistry(Array.isArray(r.data?.providers) ? r.data.providers : []))
            .catch(() => setRegistry([]));
    }, []);

    const persist = useCallback((next) => {
        setCfg(next);
        saveExternalProviders(next);
        setSaved(true);
        setTimeout(() => setSaved(false), 2000);
    }, []);

    function setProvider(id, patch) {
        persist({
            ...cfg,
            providers: {
                ...cfg.providers,
                [id]: { ...cfg.providers[id], ...patch },
            },
        });
    }

    function setUsage(id, usage) {
        setProvider(id, { usage });
    }

    async function testProvider(providerId) {
        const p = cfg.providers[providerId];
        setTesting(providerId);
        setTestMsg(m => ({ ...m, [providerId]: "" }));
        try {
            const r = await api.post("/providers/test", {
                provider_id: providerId,
                base_url: p?.baseUrl || "",
                model: p?.model || "",
                has_api_key: Boolean(String(p?.apiKey || "").trim()),
            });
            setTestMsg(m => ({ ...m, [providerId]: r.data?.message || (r.data?.ok ? "OK" : "Error") }));
        } catch (e) {
            setTestMsg(m => ({ ...m, [providerId]: e?.response?.data?.detail || e?.message || "No se pudo probar" }));
        } finally {
            setTesting(null);
        }
    }

    const regMap = Object.fromEntries(registry.map(p => [p.id, p]));

    return (
        <div
            className={compact ? "" : "cf-projects-panel"}
            data-testid="external-providers-panel"
        >
            {!compact && (
                <h3 className="cf-projects-panel__title">
                    <Cloud size={12} style={{ display: "inline", marginRight: 4 }} />
                    Proveedores externos
                    <span className="cf-hub-badge-preview" style={{ marginLeft: 8, fontSize: 10 }}>Preview</span>
                </h3>
            )}

            <p className="cf-projects-hero__sub" style={{ marginBottom: "0.75rem" }}>
                Conecta <strong>tu</strong> API (Qwen, RunPod, Replicate…). Las claves se guardan solo en este navegador.
                No sustituyen ComfyUI local hasta que un adapter esté cableado.
            </p>

            <div className="mb-3">
                <div className="label text-xs mb-1">Modo de enrutamiento</div>
                <div className="flex flex-wrap gap-2">
                    {ROUTING_MODES.map(m => (
                        <button
                            key={m.id}
                            type="button"
                            className="cf-foto-chip"
                            data-active={cfg.routingMode === m.id || undefined}
                            onClick={() => persist({ ...cfg, routingMode: m.id })}
                            data-testid={`routing-mode-${m.id}`}
                        >
                            {m.label}
                        </button>
                    ))}
                </div>
                <p className="text-xs mt-1" style={{ color: "hsl(var(--lov-muted))" }}>
                    {ROUTING_MODES.find(m => m.id === cfg.routingMode)?.desc}
                    {" "}
                    <em>(Preview — no cambia el motor de píxeles activo.)</em>
                </p>
            </div>

            {PROVIDER_UI.map(({ id, label, hint }) => {
                const p = cfg.providers[id] || DEFAULT_EXTERNAL_PROVIDERS.providers[id];
                const meta = regMap[id];
                const isPreview = meta?.implementation_status === "preview" || !meta;

                return (
                    <div
                        key={id}
                        className="mb-4 p-3 rounded-lg"
                        style={{ border: "1px solid hsl(var(--lov-accent) / 0.2)", background: "hsl(var(--lov-panel) / 0.5)" }}
                        data-testid={`provider-block-${id}`}
                    >
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                            <strong className="text-sm">{label}</strong>
                            <label className="text-xs flex items-center gap-1">
                                <input
                                    type="checkbox"
                                    checked={!!p.enabled}
                                    onChange={e => setProvider(id, { enabled: e.target.checked })}
                                />
                                Activar
                            </label>
                        </div>
                        {isPreview && (
                            <p className="text-xs mt-1" style={{ color: "hsl(45 90% 55%)" }}>
                                <AlertCircle size={11} className="inline mr-1" />
                                Experimental — sin generación cloud real en esta versión.
                            </p>
                        )}
                        <p className="text-xs mt-1" style={{ color: "hsl(var(--lov-muted))" }}>{hint}</p>

                        <div className="grid gap-2 mt-2" style={{ maxWidth: compact ? "100%" : 520 }}>
                            <label className="text-xs">
                                <Key size={10} className="inline mr-1" />
                                API Key
                                <input
                                    type="password"
                                    className="input w-full mt-1"
                                    placeholder={meta?.env_key_hint || "sk-..."}
                                    value={p.apiKey}
                                    onChange={e => setProvider(id, { apiKey: e.target.value })}
                                    autoComplete="off"
                                    data-testid={`provider-key-${id}`}
                                />
                            </label>
                            <label className="text-xs">
                                Base URL
                                <input
                                    className="input w-full mt-1"
                                    placeholder={meta?.default_base_url || "https://..."}
                                    value={p.baseUrl}
                                    onChange={e => setProvider(id, { baseUrl: e.target.value })}
                                    data-testid={`provider-url-${id}`}
                                />
                            </label>
                            <label className="text-xs">
                                Modelo
                                <input
                                    className="input w-full mt-1"
                                    placeholder={meta?.default_model || "model-id"}
                                    value={p.model}
                                    onChange={e => setProvider(id, { model: e.target.value })}
                                    data-testid={`provider-model-${id}`}
                                />
                            </label>
                            <label className="text-xs flex items-center gap-2">
                                <input
                                    type="checkbox"
                                    checked={!!p.batchMode}
                                    onChange={e => setProvider(id, { batchMode: e.target.checked })}
                                />
                                Modo batch (prompts / JSON)
                            </label>
                            <UsageToggles
                                usage={p.usage}
                                disabled={!p.enabled}
                                onChange={u => setUsage(id, u)}
                            />
                            <button
                                type="button"
                                className="cf-projects-btn-ghost text-xs"
                                disabled={testing === id}
                                onClick={() => testProvider(id)}
                                data-testid={`provider-test-${id}`}
                            >
                                {testing === id ? (
                                    <><Loader2 size={12} className="animate-spin inline" /> Probando…</>
                                ) : (
                                    <><PlugZap size={12} className="inline" /> Test connection</>
                                )}
                            </button>
                            {testMsg[id] && (
                                <p className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>{testMsg[id]}</p>
                            )}
                        </div>
                    </div>
                );
            })}

            {saved && (
                <p className="text-xs" style={{ color: "hsl(142 55% 62%)" }}>Configuración guardada localmente.</p>
            )}
        </div>
    );
}
