import { useState, useEffect, useRef, useCallback } from "react";
import { api } from "../lib/api";
import {
    X, Search, Download, ExternalLink,
    CheckCircle, AlertCircle, Loader, RefreshCw, Star, Copy,
} from "lucide-react";
import "./marketplace-lovable.css";

const FAV_KEY = "genesis_marketplace_favorites_v1";
function loadFavorites() {
    try { return new Set(JSON.parse(localStorage.getItem(FAV_KEY)) || []); } catch { return new Set(); }
}
function saveFavorites(set) {
    localStorage.setItem(FAV_KEY, JSON.stringify([...set]));
}
function toggleFavorite(id) {
    const favs = loadFavorites();
    if (favs.has(id)) favs.delete(id); else favs.add(id);
    saveFavorites(favs);
    return favs;
}

const SOURCES = [
    { id: "civitai", label: "CivitAI", color: "#60a5fa" },
    { id: "huggingface", label: "HuggingFace", color: "#facc15" },
];

const BROWSE_HINTS = [
    { id: "lora", label: "LoRAs", q: "portrait lora" },
    { id: "lut", label: "LUT / color", q: "film lut" },
    { id: "style", label: "Estilos", q: "editorial style" },
    { id: "char", label: "Personaje", q: "character consistent" },
];

function formatNum(n) {
    if (!n) return "0";
    if (n >= 1000000) return `${(n / 1000000).toFixed(1)}M`;
    if (n >= 1000) return `${(n / 1000).toFixed(1)}K`;
    return String(n);
}

function ModelCard({ item, onDownload, downloading, downloadState, favorites, onToggleFav }) {
    const [imgError, setImgError] = useState(false);
    const isDone = downloadState?.status === "ok" || downloadState?.status === "already_exists";
    const isErr = downloadState?.status === "error";
    const isFav = favorites?.has(item.id);

    function copyTriggerForFoto() {
        const parts = [];
        if (item.trigger_words) parts.push(item.trigger_words);
        if (item.name) parts.push(`# ${item.name}`);
        navigator.clipboard?.writeText(parts.join(" ") || item.name || "");
    }

    return (
        <div
            className="rounded-lg overflow-hidden flex flex-col"
            style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
        >
            <div className="relative" style={{ height: 140, background: "#111" }}>
                {item.preview_url && !imgError ? (
                    <img
                        src={item.preview_url}
                        alt={item.name}
                        className="w-full h-full object-cover"
                        onError={() => setImgError(true)}
                        loading="lazy"
                    />
                ) : (
                    <div className="w-full h-full flex items-center justify-center text-xs" style={{ color: "var(--text-muted)" }}>
                        Sin preview
                    </div>
                )}
                {item.nsfw && (
                    <span className="absolute top-1 right-1 text-[9px] font-bold px-1 py-px rounded"
                        style={{ background: "#7f1d1d", color: "#fca5a5" }}>18+</span>
                )}
                <span
                    className="absolute top-1 left-1 text-[9px] font-bold px-1 py-px rounded uppercase"
                    style={{ background: item.source === "civitai" ? "#1e3a5f" : "#3b2e00", color: item.source === "civitai" ? "#60a5fa" : "#facc15" }}
                >
                    {item.source}
                </span>
            </div>

            <div className="p-2 flex flex-col gap-1 flex-1">
                <p className="text-xs font-semibold leading-tight line-clamp-2">{item.name}</p>

                {item.trigger_words && (
                    <p className="text-[10px] truncate" style={{ color: "var(--text-muted)" }}>
                        trigger: {item.trigger_words}
                    </p>
                )}

                <div className="flex items-center gap-2 text-[10px] mt-auto pt-1" style={{ color: "var(--text-muted)" }}>
                    <span title="Descargas">⬇ {formatNum(item.downloads)}</span>
                    {item.rating > 0 && <span title="Rating">★ {typeof item.rating === "number" ? item.rating.toFixed(1) : item.rating}</span>}
                    {item.size_mb > 0 && <span>{item.size_mb} MB</span>}
                </div>

                <div className="flex items-center gap-1 mt-1 flex-wrap">
                    <button
                        type="button"
                        onClick={() => onToggleFav?.(item.id)}
                        className="flex items-center gap-1 text-[10px] px-2 py-1 rounded"
                        style={{ background: "var(--surface-3)", color: isFav ? "#facc15" : "var(--text-muted)" }}
                        title={isFav ? "Quitar de favoritos" : "Añadir a favoritos"}
                    >
                        <Star size={9} fill={isFav ? "currentColor" : "none"} />
                    </button>
                    {item.trigger_words && (
                        <button
                            type="button"
                            onClick={copyTriggerForFoto}
                            className="flex items-center gap-1 text-[10px] px-2 py-1 rounded"
                            style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}
                            title="Copiar trigger para Foto/FLUX"
                        >
                            <Copy size={9} /> trigger
                        </button>
                    )}
                    {item.civitai_url && (
                        <a href={item.civitai_url} target="_blank" rel="noopener noreferrer"
                            className="flex items-center gap-1 text-[10px] px-2 py-1 rounded"
                            style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}
                            title="Ver en CivitAI"
                        >
                            <ExternalLink size={9} />
                        </a>
                    )}
                    {item.hf_url && (
                        <a href={item.hf_url} target="_blank" rel="noopener noreferrer"
                            className="flex items-center gap-1 text-[10px] px-2 py-1 rounded"
                            style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}
                            title="Ver en HuggingFace"
                        >
                            <ExternalLink size={9} />
                        </a>
                    )}
                    <button
                        type="button"
                        disabled={!item.download_url || downloading || isDone}
                        onClick={() => onDownload(item)}
                        className="flex-1 flex items-center justify-center gap-1 text-[11px] font-medium px-2 py-1 rounded transition-opacity disabled:opacity-50"
                        style={{
                            background: isDone ? "#14532d" : isErr ? "#7f1d1d" : "var(--local-fill)",
                            color: "#fff",
                        }}
                    >
                        {downloading ? (
                            <><Loader size={10} className="animate-spin" /> Bajando…</>
                        ) : isDone ? (
                            <><CheckCircle size={10} /> Guardada</>
                        ) : isErr ? (
                            <><AlertCircle size={10} /> Error</>
                        ) : !item.download_url ? (
                            "Sin enlace"
                        ) : (
                            <><Download size={10} /> Descargar</>
                        )}
                    </button>
                </div>

                {isErr && downloadState.msg && (
                    <p className="text-[9px] text-red-400 truncate" title={downloadState.msg}>{downloadState.msg}</p>
                )}
                {isDone && downloadState.filename && (
                    <p className="text-[9px] truncate" style={{ color: "var(--text-muted)" }}>{downloadState.filename}</p>
                )}
            </div>
        </div>
    );
}

/**
 * @param {"modal"|"page"} mode — modal (ModelPicker) o pantalla completa del estudio
 * @param {() => void} [onClose] — solo modal
 */
export default function LoraMarketplace({ mode = "modal", onClose }) {
    const isPage = mode === "page";
    const [source, setSource] = useState("civitai");
    const [query, setQuery] = useState("");
    const [nsfw, setNsfw] = useState(false);
    const [results, setResults] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [page, setPage] = useState(1);
    const [nextCursor, setNextCursor] = useState("");
    const [total, setTotal] = useState(0);
    const [downloadingId, setDownloadingId] = useState(null);
    const [downloadStates, setDownloadStates] = useState({});
    const [favorites, setFavorites] = useState(() => loadFavorites());
    const [showFavsOnly, setShowFavsOnly] = useState(false);
    const searchRef = useRef();
    const searchParamsRef = useRef({ query, source, nsfw });

    function handleToggleFav(id) {
        setFavorites(toggleFavorite(id));
    }
    searchParamsRef.current = { query, source, nsfw };

    const doSearch = useCallback(async (p = 1, cur = "") => {
        const { query: q, source: src, nsfw: ns } = searchParamsRef.current;
        setLoading(true);
        setError("");
        try {
            const r = await api.get("/loras/marketplace/search", {
                params: { q, source: src, nsfw: ns, page: p, cursor: cur, limit: 20 },
            });
            setResults(r.data.items || []);
            setTotal(r.data.total || 0);
            setPage(p);
            setNextCursor(r.data.nextCursor || "");
        } catch (e) {
            setResults([]);
            setError(e?.response?.data?.detail || e.message || "No se pudo conectar con el marketplace. Comprueba el backend.");
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        doSearch(1);
    }, [source, doSearch]);

    const handleDownload = async (item) => {
        const key = item.id;
        if (!item.download_url || !item.filename) return;
        setDownloadingId(key);
        try {
            const r = await api.post("/loras/marketplace/download", {
                url: item.download_url,
                filename: item.filename,
            });
            setDownloadStates(s => ({ ...s, [key]: { status: r.data.status, filename: r.data.filename } }));
        } catch (e) {
            const msg = e?.response?.data?.detail || e.message || "Error";
            setDownloadStates(s => ({ ...s, [key]: { status: "error", msg } }));
        } finally {
            setDownloadingId(null);
        }
    };

    const panel = (
        <div
            className={`cf-marketplace-panel${isPage ? "" : " cf-marketplace-panel--modal"}`}
            style={isPage ? undefined : { background: "var(--surface)", border: "1px solid var(--border)" }}
        >
            <div className="cf-marketplace-panel__head">
                <div className="flex items-center gap-3 flex-wrap">
                    <span className="font-bold text-sm">
                        {isPage ? "Buscar en CivitAI / HuggingFace" : "Explorar & Descargar LoRAs"}
                    </span>
                    <div className="flex items-center gap-1 rounded-lg p-0.5" style={{ background: "var(--surface-2)" }}>
                        {SOURCES.map(s => (
                            <button
                                key={s.id}
                                type="button"
                                onClick={() => { setSource(s.id); setResults([]); setError(""); }}
                                className="text-xs px-3 py-1 rounded-md font-medium transition-all"
                                style={{
                                    background: source === s.id ? "var(--surface-3)" : "transparent",
                                    color: source === s.id ? s.color : "var(--text-muted)",
                                }}
                            >
                                {s.label}
                            </button>
                        ))}
                    </div>
                </div>
                {!isPage && onClose && (
                    <button type="button" onClick={onClose} className="opacity-60 hover:opacity-100" aria-label="Cerrar">
                        <X size={16} />
                    </button>
                )}
            </div>

            {isPage && (
                <div className="flex flex-wrap gap-2 mb-3" data-testid="marketplace-category-hints">
                    <span className="text-xs" style={{ color: "var(--text-muted)", alignSelf: "center" }}>Explorar:</span>
                    {BROWSE_HINTS.map(h => (
                        <button
                            key={h.id}
                            type="button"
                            className="text-xs px-2 py-1 rounded"
                            style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
                            onClick={() => { setQuery(h.q); searchParamsRef.current = { ...searchParamsRef.current, query: h.q }; doSearch(1); }}
                        >
                            {h.label}
                        </button>
                    ))}
                    <button
                        type="button"
                        className="text-xs px-2 py-1 rounded"
                        style={{ background: showFavsOnly ? "#78350f" : "var(--surface-2)", border: "1px solid var(--border)", color: showFavsOnly ? "#fde68a" : "var(--text-muted)" }}
                        onClick={() => setShowFavsOnly(f => !f)}
                    >
                        <Star size={10} className="inline mr-1" fill={showFavsOnly ? "currentColor" : "none"} />
                        {showFavsOnly ? `Favoritos (${favorites.size})` : "Mis favoritos"}
                    </button>
                    <span className="text-xs opacity-60" style={{ alignSelf: "center" }}>Sin compra/venta integrada</span>
                </div>
            )}

            <div className="cf-marketplace-panel__toolbar">
                <div className="relative flex-1">
                    <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 opacity-40" />
                    <input
                        ref={searchRef}
                        className="input pl-8 text-sm w-full"
                        placeholder={`Buscar LoRAs en ${source === "civitai" ? "CivitAI" : "HuggingFace"}…`}
                        value={query}
                        onChange={e => setQuery(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && doSearch(1)}
                        autoFocus={!isPage}
                        data-testid="marketplace-search-input"
                    />
                </div>
                {source === "civitai" && (
                    <label className="flex items-center gap-1.5 text-xs cursor-pointer whitespace-nowrap select-none">
                        <input
                            type="checkbox"
                            checked={nsfw}
                            onChange={e => setNsfw(e.target.checked)}
                            className="cursor-pointer"
                        />
                        <span style={{ color: nsfw ? "#fca5a5" : "var(--text-muted)" }}>Incluir NSFW</span>
                    </label>
                )}
                <button
                    type="button"
                    onClick={() => doSearch(1)}
                    disabled={loading}
                    className="btn btn-primary text-xs px-3 py-1.5 flex items-center gap-1 shrink-0"
                    data-testid="marketplace-search-btn"
                >
                    {loading ? <Loader size={11} className="animate-spin" /> : <Search size={11} />}
                    Buscar
                </button>
            </div>

            <div className="cf-marketplace-panel__body">
                {error && (
                    <div className="flex items-center gap-2 p-3 rounded-lg mb-3 text-sm"
                        style={{ background: "#7f1d1d30", color: "#fca5a5", border: "1px solid #7f1d1d" }}
                        data-testid="marketplace-error"
                    >
                        <AlertCircle size={14} />
                        {error}
                        <button type="button" onClick={() => doSearch(1)} className="ml-auto" aria-label="Reintentar">
                            <RefreshCw size={12} />
                        </button>
                    </div>
                )}

                {loading && results.length === 0 ? (
                    <div className="flex items-center justify-center py-16 gap-3" style={{ color: "var(--text-muted)" }}>
                        <Loader size={20} className="animate-spin" />
                        <span className="text-sm">Buscando en {source === "civitai" ? "CivitAI" : "HuggingFace"}…</span>
                    </div>
                ) : results.length === 0 && !error ? (
                    <div className="flex flex-col items-center justify-center py-16 gap-2" style={{ color: "var(--text-muted)" }}
                        data-testid="marketplace-empty"
                    >
                        <Search size={28} className="opacity-30" />
                        <p className="text-sm">Escribe algo y pulsa Buscar</p>
                        <p className="text-xs opacity-60">p.ej: &quot;portrait&quot;, &quot;anime style&quot;, &quot;realistic skin&quot;…</p>
                    </div>
                ) : (
                    <>
                        {total > 0 && (
                            <p className="text-xs mb-3" style={{ color: "var(--text-muted)" }}>
                                {total.toLocaleString()} resultados · página {page}
                                {loading && <Loader size={10} className="inline ml-1 animate-spin" />}
                            </p>
                        )}
                        <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))" }}>
                            {results.filter(item => !showFavsOnly || favorites.has(item.id)).map(item => (
                                <ModelCard
                                    key={`${item.source}-${item.id}`}
                                    item={item}
                                    onDownload={handleDownload}
                                    downloading={downloadingId === item.id}
                                    downloadState={downloadStates[item.id]}
                                    favorites={favorites}
                                    onToggleFav={handleToggleFav}
                                />
                            ))}
                        </div>

                        {(nextCursor || (results.length === 20 && source !== "civitai")) && (
                            <div className="flex justify-center gap-2 mt-4">
                                {page > 1 && source !== "civitai" && (
                                    <button type="button"
                                        onClick={() => doSearch(page - 1)}
                                        className="btn text-xs px-3 py-1.5"
                                        style={{ background: "var(--surface-2)" }}
                                    >
                                        ← Anterior
                                    </button>
                                )}
                                {(nextCursor || results.length === 20) && (
                                    <button type="button"
                                        onClick={() => doSearch(page + 1, nextCursor)}
                                        className="btn text-xs px-3 py-1.5"
                                        style={{ background: "var(--surface-2)" }}
                                    >
                                        Siguiente →
                                    </button>
                                )}
                            </div>
                        )}
                    </>
                )}
            </div>

            <div className="cf-marketplace-panel__foot">
                Las LoRAs descargadas se guardan en tu carpeta de ComfyUI y aparecen en el picker de generación.
            </div>
        </div>
    );

    if (isPage) {
        return (
            <div className="cf-marketplace-lov" data-testid="page-marketplace">
                <section className="cf-marketplace-hero">
                    <p className="cf-marketplace-hero__eyebrow">Biblioteca · LoRAs</p>
                    <h1 className="cf-marketplace-hero__title">Explora e instala LoRAs compatibles</h1>
                    <p className="cf-marketplace-hero__sub">
                        Busca en CivitAI y HuggingFace, descarga adaptadores compatibles con ComfyUI y úsalos en Crear Fotografía o Entrenar LoRA.
                        No es una tienda cerrada: depende de fuentes externas y de tu configuración local.
                    </p>
                </section>
                {panel}
            </div>
        );
    }

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            style={{ background: "rgba(0,0,0,0.75)" }}
            onClick={(e) => { if (e.target === e.currentTarget) onClose?.(); }}
            data-testid="lora-marketplace-modal"
        >
            {panel}
        </div>
    );
}
