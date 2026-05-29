import { useCallback, useEffect, useState } from "react";
import { Copy, Cpu, Loader2, RefreshCw, Tag } from "lucide-react";
import { api, formatAxiosDetail } from "../lib/api";

const TABS = [
    { id: "checkpoints", label: "Checkpoints" },
    { id: "loras", label: "LoRAs" },
    { id: "ipadapters", label: "IP-Adapter" },
    { id: "video_models", label: "Vídeo" },
];

function CatalogRow({ item }) {
    const trigger = item.filename?.replace(/\.[^.]+$/, "").replace(/[_\-%]+/g, " ").trim();
    const needsReview = item.status === "needs_review";

    return (
        <div className="cf-projects-item" style={{ alignItems: "flex-start", marginBottom: "0.5rem" }} data-testid={`catalog-${item.id}`}>
            <div style={{ flex: 1, minWidth: 0 }}>
                <div className="cf-projects-item__name" style={{ display: "flex", alignItems: "center", gap: "0.35rem", flexWrap: "wrap" }}>
                    {item.display_name || item.filename}
                    {needsReview && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded" style={{ background: "hsl(45 80% 40% / 0.25)", color: "hsl(45 90% 65%)" }}>
                            por revisar
                        </span>
                    )}
                    {item.status === "duplicate" && (
                        <span className="text-[10px] opacity-70">duplicado</span>
                    )}
                </div>
                <div className="cf-projects-item__meta">
                    <Tag size={10} className="inline mr-1" />
                    {item.type} · {item.family} · {item.size_mb} MB
                </div>
                {item.description && (
                    <div className="cf-projects-item__meta" style={{ marginTop: "0.2rem" }}>{item.description}</div>
                )}
                {item.recommended_for?.length > 0 && (
                    <div className="cf-projects-item__meta">
                        Recomendado: {item.recommended_for.join(", ")}
                    </div>
                )}
                {item.lora_tags?.length > 0 && (
                    <div className="cf-projects-item__meta">
                        Etiquetas: {item.lora_tags.join(", ")}
                    </div>
                )}
                <div className="cf-projects-item__meta" style={{ fontFamily: "monospace", fontSize: 10, wordBreak: "break-all" }}>
                    {item.path}
                </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                <button
                    type="button"
                    className="cf-projects-link"
                    style={{ padding: "0.2rem 0.45rem", fontSize: 10 }}
                    title="Copiar ruta"
                    onClick={() => navigator.clipboard?.writeText(item.path || "")}
                >
                    <Copy size={10} /> Ruta
                </button>
                {item.type === "lora" && (
                    <button
                        type="button"
                        className="cf-projects-link"
                        style={{ padding: "0.2rem 0.45rem", fontSize: 10 }}
                        title="Copiar trigger sugerido"
                        onClick={() => navigator.clipboard?.writeText(trigger)}
                    >
                        <Copy size={10} /> Trigger
                    </button>
                )}
            </div>
        </div>
    );
}

export default function ComfyModelCatalog({ onError }) {
    const [tab, setTab] = useState("loras");
    const [catalog, setCatalog] = useState(null);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);

    const load = useCallback(async () => {
        setLoading(true);
        try {
            const r = await api.get("/models/catalog");
            setCatalog(r.data);
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setLoading(false);
        }
    }, [onError]);

    useEffect(() => {
        load();
    }, [load]);

    async function refresh() {
        setRefreshing(true);
        try {
            const r = await api.post("/models/catalog/refresh");
            setCatalog(r.data);
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setRefreshing(false);
        }
    }

    const items = catalog?.[tab] || [];
    const stats = catalog?.stats || {};
    const pending = catalog?.pending_safe_delete;

    return (
        <div className="cf-model-catalog" data-testid="comfy-model-catalog">
            <div className="cf-projects-panel" style={{ marginBottom: "0.75rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "0.5rem" }}>
                    <div>
                        <h3 className="cf-projects-panel__title">
                            <Cpu size={12} style={{ display: "inline", marginRight: 4 }} />
                            Catálogo ComfyUI
                        </h3>
                        <p className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>
                            Inventario local en disco — no sube a cloud. Usado por Foto, I2V y Craft cuando el motor es ComfyUI.
                        </p>
                    </div>
                    <button type="button" className="cf-projects-btn-ghost" disabled={refreshing} onClick={refresh} data-testid="catalog-refresh">
                        {refreshing ? <Loader2 size={12} className="animate-spin" /> : <RefreshCw size={12} />}
                        {" "}Reescanear disco
                    </button>
                </div>
                {stats && (
                    <p className="text-xs mt-2" style={{ color: "hsl(var(--lov-muted))" }}>
                        Checkpoints {stats.checkpoints} · LoRAs {stats.loras} · IP-Adapter {stats.ipadapters} · Vídeo {stats.video_models}
                        {" "}· Por revisar {stats.needs_review}
                    </p>
                )}
            </div>

            <div className="cf-projects-links" style={{ marginBottom: "0.5rem" }}>
                {TABS.map(t => (
                    <button
                        key={t.id}
                        type="button"
                        className="cf-projects-link"
                        data-active={tab === t.id || undefined}
                        onClick={() => setTab(t.id)}
                    >
                        {t.label} ({catalog?.[t.id]?.length ?? 0})
                    </button>
                ))}
            </div>

            <div className="cf-projects-panel">
                {loading ? (
                    <Loader2 className="animate-spin" size={20} />
                ) : items.length === 0 ? (
                    <p className="cf-projects-empty">Sin entradas en esta categoría.</p>
                ) : (
                    items.map(item => <CatalogRow key={`${item.path}-${item.filename}`} item={item} />)
                )}
            </div>

            {pending?.files?.length > 0 && (
                <div className="cf-projects-panel mt-3" style={{ borderColor: "hsl(45 50% 40% / 0.4)" }}>
                    <h3 className="cf-projects-panel__title">Pendiente de borrado seguro</h3>
                    <p className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>
                        Duplicados en `{pending.location}` (~{pending.recoverable_mb_approx} MB).
                        Confirmación requerida: <code>{pending.confirmation_token}</code>
                    </p>
                    <ul className="text-xs" style={{ color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                        {pending.files.map(f => (
                            <li key={f.path}>{f.filename} — {f.size_mb} MB</li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
}
