import { useEffect, useMemo, useState } from "react";
import { api, loraPreviewUrl } from "../lib/api";
import { X, Search, Sparkles, Box, ChevronRight, Lock, ShoppingBag } from "lucide-react";
import LoraMarketplace from "./LoraMarketplace";

const CATEGORY_ORDER = [
    "fotografía/realismo",
    "retrato/personaje",
    "pose/cuerpo",
    "estilos artísticos",
    "ilustración/arte",
    "concept art",
    "acuarela",
    "tinta/grabado",
    "anime/manga",
    "iluminación",
    "entornos",
    "efectos",
    "técnica/calidad",
    "otros",
    "adulto",
    "sin clasificar",
];

const CATEGORY_LABELS = {
    "fotografía/realismo": "Fotografía · Realismo",
    "retrato/personaje": "Retrato · Personaje",
    "pose/cuerpo": "Pose · Anatomía",
    "estilos artísticos": "Estilos Artísticos",
    "ilustración/arte": "Ilustración · Arte",
    "concept art": "Concept Art",
    "acuarela": "Acuarela",
    "tinta/grabado": "Tinta · Grabado",
    "anime/manga": "Anime · Manga",
    "iluminación": "Iluminación",
    "entornos": "Entornos",
    "efectos": "Efectos",
    "técnica/calidad": "Técnica · Calidad",
    "otros": "Otros",
    "adulto": "Adulto (SFW+)",
    "sin clasificar": "Sin clasificar",
    "_explicit": "🔞 Contenido Explícito (NSFW)",
};

/**
 * ModelPicker — generic picker for any ComfyUI model list.
 *
 * Props:
 *   kind          → key in /api/engine/models (e.g. "loras", "diffusion_models")
 *   value         → current selected filename (string)
 *   onChange      → (filename) => void
 *   strength      → optional, when present renders a slider
 *   onStrengthChange
 *   strengthRange → [min, max, step] tuple, defaults to [0, 2, 0.05]
 *   label         → user-visible label
 *   testid        → base testid
 *   richMetadata       → si kind==="loras", fusiona /api/loras/library (nombre legible + preview)
 *   loraSplitExplicit  → si true (defecto con loras+richMetadata), lista explícita aparte en el desplegable
 */
export default function ModelPicker({
    kind,
    value,
    onChange,
    strength,
    onStrengthChange,
    strengthRange = [0, 2, 0.05],
    label = "Modelo",
    testid = "model",
    icon: IconCmp = Box,
    richMetadata = false,
    loraSplitExplicit = true,
    emptyText = "",
}) {
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(false);
    const [query, setQuery] = useState("");
    const [open, setOpen] = useState(false);
    const [available, setAvailable] = useState(false);
    const [reachable, setReachable] = useState(false);
    const [loraMeta, setLoraMeta] = useState({});
    const [openCats, setOpenCats] = useState({});
    const [showMarketplace, setShowMarketplace] = useState(false);

    useEffect(() => {
        let alive = true;
        setLoading(true);
        api.get("/engine/models").then((r) => {
            if (!alive) return;
            const list = r.data[kind] || [];
            setItems(list);
            setAvailable(list.length > 0);
            setReachable(!r.data.note && !r.data.error);
        }).catch(() => { setAvailable(false); setReachable(false); })
        .finally(() => alive && setLoading(false));
        return () => { alive = false; };
    }, [kind]);

    useEffect(() => {
        if (kind !== "loras" || !richMetadata) {
            setLoraMeta({});
            return;
        }
        let alive = true;
        api.get("/loras/library").then((r) => {
            if (!alive) return;
            const map = {};
            for (const it of r.data.items || []) {
                const fn = it.filename;
                if (fn) map[fn] = it;
            }
            setLoraMeta(map);
        }).catch(() => alive && setLoraMeta({}));
        return () => { alive = false; };
    }, [kind, richMetadata]);

    const splitExplicit = kind === "loras" && richMetadata && loraSplitExplicit;

    const grouped = useMemo(() => {
        const q = query.trim().toLowerCase();
        const matchFn = (fn) => {
            if (!q) return true;
            const m = loraMeta[fn];
            const blob = `${fn} ${m?.display_name || ""} ${m?.trigger_word || ""} ${(m?.tags || []).join(" ")} ${m?.category || ""}`.toLowerCase();
            return blob.includes(q);
        };

        if (!splitExplicit) {
            // Sin agrupación
            const matched = items.filter(matchFn).slice(0, 200);
            return { _all: matched };
        }

        const groups = {};
        for (const fn of items) {
            if (!matchFn(fn)) continue;
            const m = loraMeta[fn];
            const isExplicit = m?.content_tier === "explicit";
            const cat = isExplicit ? "_explicit" : (m?.category || "sin clasificar").toLowerCase();
            if (!groups[cat]) groups[cat] = [];
            groups[cat].push(fn);
        }
        return groups;
    }, [items, query, loraMeta, splitExplicit]);

    // Orden de categorías para renderizar
    const sortedCats = useMemo(() => {
        const keys = Object.keys(grouped);
        const explicit = keys.filter(k => k === "_explicit");
        const rest = keys.filter(k => k !== "_explicit");
        rest.sort((a, b) => {
            const ia = CATEGORY_ORDER.indexOf(a);
            const ib = CATEGORY_ORDER.indexOf(b);
            if (ia === -1 && ib === -1) return a.localeCompare(b);
            if (ia === -1) return 1;
            if (ib === -1) return -1;
            return ia - ib;
        });
        return [...rest, ...explicit];
    }, [grouped]);

    const toggleCat = (cat) => {
        setOpenCats(prev => ({ ...prev, [cat]: !prev[cat] }));
    };

    useEffect(() => {
        if (!open) {
            setQuery("");
            return;
        }
        setOpenCats((prev) => {
            if (Object.keys(prev).length > 0) return prev;
            const firstNonExplicit = sortedCats.find((c) => c !== "_explicit");
            if (!firstNonExplicit) return prev;
            return { [firstNonExplicit]: true };
        });
    }, [open, sortedCats]);

    useEffect(() => {
        if (!query.trim()) return;
        setOpenCats(() => {
            const all = {};
            sortedCats.forEach((c) => {
                all[c] = true;
            });
            return all;
        });
    }, [query, sortedCats]);

    const labelFor = (fn) => {
        const m = loraMeta[fn];
        if (m?.display_name && m.display_name !== fn) return m.display_name;
        // limpiar nombre de archivo
        return fn.replace(/\.(safetensors|pt|ckpt)$/i, "").replace(/_/g, " ").replace(/^\w/, c => c.toUpperCase());
    };

    const triggerHint = (fn) => {
        const m = loraMeta[fn];
        if (!m?.trigger_word) return "";
        return m.trigger_word.length > 48 ? `${m.trigger_word.slice(0, 48)}…` : m.trigger_word;
    };

    const renderLoraOption = (fn) => {
        const m = loraMeta[fn];
        const prev = m?.has_preview && m.preview_rel != null
            ? loraPreviewUrl(m.root_index ?? 0, m.preview_rel)
            : "";
        const isExplicit = m?.content_tier === "explicit";
        return (
            <button
                key={fn}
                type="button"
                onClick={() => { onChange(fn); setOpen(false); setQuery(""); }}
                className="w-full text-left px-3 py-1.5 flex items-center gap-2 transition-colors hover:bg-white/5"
                style={{
                    borderBottom: "1px solid var(--border)",
                    background: value === fn ? "color-mix(in srgb, var(--local) 15%, transparent)" : "transparent",
                }}
                data-testid={`${testid}-option`}
            >
                {prev ? (
                    <img src={prev} alt="" className="w-9 h-9 rounded object-cover shrink-0 bg-black/20" loading="lazy" />
                ) : (
                    <div className="w-9 h-9 rounded shrink-0 flex items-center justify-center text-[9px] font-mono bg-[var(--surface-3)] text-[var(--text-muted)]">—</div>
                )}
                <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1 min-w-0">
                        <span className="block text-xs font-medium truncate">{labelFor(fn)}</span>
                        {isExplicit && (
                            <span className="shrink-0 rounded px-1 py-px text-[8px] font-bold uppercase tracking-wide"
                                style={{ background: "#7f1d1d55", color: "#fca5a5" }}>
                                18+
                            </span>
                        )}
                    </span>
                    {triggerHint(fn) && (
                        <span className="block text-[10px] truncate mt-0.5" style={{ color: "var(--text-muted)" }}>
                            trigger: {triggerHint(fn)}
                        </span>
                    )}
                </span>
            </button>
        );
    };

    if (!available && !loading) {
        return (
            <div className="text-xs p-3 rounded-lg" style={{ background: "var(--surface-2)", color: "var(--text-muted)" }} data-testid={`${testid}-unavailable`}>
                {reachable && emptyText ? emptyText : `Conecta ComfyUI Local para ver ${label.toLowerCase()}.`}
            </div>
        );
    }

    const triggerText = value ? labelFor(value) : "";
    const selectedMeta = value ? loraMeta[value] : null;
    const isSelectedExplicit = selectedMeta?.content_tier === "explicit";

    const totalCount = Object.values(grouped).reduce((acc, arr) => acc + arr.length, 0);

    return (
        <div className="space-y-2" data-testid={`${testid}-picker`}>
            <div className="relative">
                {/* ---- Botón trigger ---- */}
                <button
                    type="button"
                    className="w-full text-left input flex items-center justify-between gap-2"
                    onClick={() => setOpen(o => !o)}
                    data-testid={`${testid}-trigger`}
                >
                    <span className="truncate flex items-center gap-2 min-w-0">
                        <IconCmp size={11} style={{ color: value ? "var(--local)" : "var(--text-muted)" }} />
                        <span className="min-w-0 truncate flex flex-col items-start leading-tight">
                            {value ? (
                                <>
                                    <span className="flex items-center gap-1.5 min-w-0 w-full">
                                        <span className="truncate text-sm">{triggerText}</span>
                                        {isSelectedExplicit && (
                                            <span className="shrink-0 rounded px-1 py-px text-[8px] font-bold"
                                                style={{ background: "#7f1d1d55", color: "#fca5a5" }}>18+</span>
                                        )}
                                    </span>
                                    <span className="truncate text-[10px] font-mono opacity-50">{value}</span>
                                </>
                            ) : (
                                <span style={{ color: "var(--text-muted)" }}>
                                    {loading ? `Cargando ${label.toLowerCase()}...` : `Auto (${items.length} disponibles)`}
                                </span>
                            )}
                        </span>
                    </span>
                    <span className="flex items-center gap-1 shrink-0">
                        {value && (
                            <span
                                role="button"
                                tabIndex={0}
                                onClick={(e) => { e.stopPropagation(); onChange(""); }}
                                data-testid={`${testid}-clear`}
                                className="p-0.5 hover:text-red-400"
                            >
                                <X size={12} />
                            </span>
                        )}
                        <ChevronRight
                            size={12}
                            className="transition-transform opacity-40"
                            style={{ transform: open ? "rotate(90deg)" : "rotate(0deg)" }}
                        />
                    </span>
                </button>

                {/* ---- Dropdown ---- */}
                {open && (
                    <div
                        className="absolute z-20 mt-1 w-full rounded-lg shadow-2xl fade-up"
                        style={{
                            background: "var(--surface)",
                            border: "1px solid var(--border)",
                            maxHeight: 480,
                            overflowY: "auto",
                            minWidth: 280,
                        }}
                    >
                        {/* Búsqueda + botón marketplace */}
                        <div className="sticky top-0 z-10 p-2 flex items-center gap-2" style={{ background: "var(--surface)", borderBottom: "1px solid var(--border)" }}>
                            <div className="relative flex-1">
                                <Search size={11} className="absolute left-2 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
                                <input
                                    className="input pl-7 text-xs w-full"
                                    placeholder={`Buscar en ${totalCount} ${kind === "diffusion_models" ? "modelos" : "LoRAs"}…`}
                                    value={query}
                                    onChange={(e) => setQuery(e.target.value)}
                                    autoFocus
                                    data-testid={`${testid}-search`}
                                />
                            </div>
                            <button
                                type="button"
                                title="Explorar y descargar LoRAs de CivitAI / HuggingFace"
                                onClick={(e) => { e.stopPropagation(); setShowMarketplace(true); }}
                                className="shrink-0 flex items-center gap-1 px-2 py-1.5 rounded text-[11px] font-medium transition-opacity hover:opacity-90"
                                style={{ background: "var(--local-fill)", color: "#fff", whiteSpace: "nowrap" }}
                            >
                                <ShoppingBag size={11} />
                                Descargar más
                            </button>
                        </div>

                        {totalCount === 0 ? (
                            <div className="p-3 text-xs" style={{ color: "var(--text-muted)" }}>Sin resultados</div>
                        ) : !splitExplicit ? (
                            <div>{(grouped._all || []).map((fn) => renderLoraOption(fn))}</div>
                        ) : (
                            <div>
                                {sortedCats.map((cat) => {
                                    const fns = grouped[cat] || [];
                                    if (fns.length === 0) return null;
                                    const catLabel = CATEGORY_LABELS[cat] || cat;
                                    const isOpen = !!openCats[cat];
                                    const isExplicitCat = cat === "_explicit";
                                    return (
                                        <div key={cat} style={{ borderBottom: "1px solid var(--border)" }}>
                                            {/* Cabecera categoría */}
                                            <button
                                                type="button"
                                                className="w-full text-left px-3 py-2 flex items-center gap-2 select-none"
                                                style={{
                                                    background: isExplicitCat
                                                        ? "color-mix(in srgb, var(--surface-2) 70%, #7f1d1d)"
                                                        : "var(--surface-2)",
                                                    position: "sticky",
                                                    top: 42,
                                                    zIndex: 5,
                                                }}
                                                onClick={() => toggleCat(cat)}
                                            >
                                                <ChevronRight
                                                    size={13}
                                                    className="shrink-0 transition-transform"
                                                    style={{ transform: isOpen ? "rotate(90deg)" : "rotate(0deg)", opacity: 0.6 }}
                                                />
                                                {isExplicitCat && <Lock size={11} style={{ color: "#fca5a5", flexShrink: 0 }} />}
                                                <span className="text-[11px] font-semibold uppercase tracking-wider flex-1"
                                                    style={{ color: isExplicitCat ? "#fca5a5" : "var(--text-muted)" }}>
                                                    {catLabel}
                                                </span>
                                                <span className="text-[10px] tabular-nums opacity-50">{fns.length}</span>
                                            </button>

                                            {/* Items de la categoría */}
                                            {isOpen && (
                                                <div>
                                                    {fns.map((fn) => renderLoraOption(fn))}
                                                </div>
                                            )}
                                        </div>
                                    );
                                })}
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Slider de fuerza */}
            {value && strength !== undefined && onStrengthChange && (
                <div>
                    <div className="flex justify-between mb-1">
                        <span className="label">Fuerza</span>
                        <span className="font-mono text-xs">{strength.toFixed(2)}</span>
                    </div>
                    <input
                        type="range"
                        min={strengthRange[0]} max={strengthRange[1]} step={strengthRange[2]}
                        value={strength}
                        onChange={(e) => onStrengthChange(+e.target.value)}
                        data-testid={`${testid}-strength`}
                    />
                </div>
            )}

            {/* Modal marketplace */}
            {showMarketplace && (
                <LoraMarketplace onClose={() => {
                    setShowMarketplace(false);
                    // Refrescar lista tras posibles descargas
                    api.get("/engine/models").then((r) => {
                        const list = r.data[kind] || [];
                        setItems(list);
                    }).catch(() => {});
                }} />
            )}
        </div>
    );
}
