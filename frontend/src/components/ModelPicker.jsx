import { useEffect, useMemo, useState } from "react";
import { api, loraPreviewUrl } from "../lib/api";
import { X, Search, Sparkles, Box, ChevronRight } from "lucide-react";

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
}) {
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(false);
    const [query, setQuery] = useState("");
    const [open, setOpen] = useState(false);
    const [available, setAvailable] = useState(false);
    const [loraMeta, setLoraMeta] = useState({});
    const [nsfwSectionOpen, setNsfwSectionOpen] = useState(false);

    useEffect(() => {
        let alive = true;
        setLoading(true);
        api.get("/engine/models").then((r) => {
            if (!alive) return;
            const list = r.data[kind] || [];
            setItems(list);
            setAvailable(list.length > 0);
        }).catch(() => setAvailable(false))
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

    const filtered = useMemo(() => {
        const q = query.trim().toLowerCase();
        const base = items.slice(0, 200);
        const matchFn = (fn) => {
            if (!q) return true;
            const m = loraMeta[fn];
            const blob = `${fn} ${m?.display_name || ""} ${m?.trigger_word || ""} ${(m?.tags || []).join(" ")}`.toLowerCase();
            return blob.includes(q);
        };
        const main = [];
        const explicit = [];
        for (const fn of base) {
            if (!matchFn(fn)) continue;
            if (splitExplicit && loraMeta[fn]?.content_tier === "explicit") explicit.push(fn);
            else main.push(fn);
        }
        if (!splitExplicit) {
            const merged = [...main, ...explicit];
            return { main: merged.slice(0, 80), explicit: [] };
        }
        return { main: main.slice(0, 80), explicit: explicit.slice(0, 48) };
    }, [items, query, loraMeta, splitExplicit]);

    const labelFor = (fn) => {
        const m = loraMeta[fn];
        if (m?.display_name && m.display_name !== fn) return m.display_name;
        return fn;
    };

    const triggerHint = (fn) => {
        const m = loraMeta[fn];
        if (!m?.trigger_word) return "";
        return m.trigger_word.length > 48 ? `${m.trigger_word.slice(0, 48)}…` : m.trigger_word;
    };

    const badgeStyle = (badge) => {
        if (badge === "Explicit") {
            return {
                background: "color-mix(in srgb, var(--surface-3) 75%, #7f1d1d)",
                color: "var(--text-muted)",
            };
        }
        if (badge === "Sin clasificar") {
            return { background: "var(--surface-3)", color: "var(--text-muted)" };
        }
        return { background: "color-mix(in srgb, var(--surface-3) 80%, #14532d)", color: "var(--text-muted)" };
    };

    const renderLoraOption = (fn) => {
        const m = loraMeta[fn];
        const prev = m?.has_preview && m.preview_rel != null
            ? loraPreviewUrl(m.root_index ?? 0, m.preview_rel)
            : "";
        const badge = m?.library_badge || (m?.content_tier === "explicit" ? "Explicit" : "");
        return (
            <button
                key={fn}
                type="button"
                onClick={() => { onChange(fn); setOpen(false); setNsfwSectionOpen(false); setQuery(""); }}
                className="w-full text-left px-2 py-1.5 flex items-center gap-2 transition-colors hover:bg-opacity-50"
                style={{ borderBottom: "1px solid var(--border)", background: value === fn ? "var(--surface-2)" : "transparent" }}
                data-testid={`${testid}-option`}
            >
                {prev ? (
                    <img src={prev} alt="" className="w-10 h-10 rounded object-cover shrink-0 bg-black/20" loading="lazy" />
                ) : (
                    <div className="w-10 h-10 rounded shrink-0 flex items-center justify-center text-[9px] font-mono bg-[var(--surface-3)] text-[var(--text-muted)]">—</div>
                )}
                <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1.5 min-w-0">
                        <span className="block text-xs font-medium truncate">{labelFor(fn)}</span>
                        {badge && (
                            <span
                                className="shrink-0 rounded px-1 py-px font-semibold uppercase tracking-wide"
                                style={{ fontSize: "9px", lineHeight: 1.2, ...badgeStyle(badge) }}
                            >
                                {badge === "Explicit" ? "Explicit" : badge === "Sin clasificar" ? "Sin clasificar" : "SFW"}
                            </span>
                        )}
                    </span>
                    <span className="block text-[10px] font-mono truncate opacity-75">{fn}</span>
                    {triggerHint(fn) && (
                        <span className="block text-[10px] text-[var(--text-muted)] truncate mt-0.5">trigger: {triggerHint(fn)}</span>
                    )}
                </span>
            </button>
        );
    };

    if (!available && !loading) {
        return (
            <div className="text-xs p-3 rounded-lg" style={{ background: "var(--surface-2)", color: "var(--text-muted)" }} data-testid={`${testid}-unavailable`}>
                Conecta ComfyUI Local para ver {label.toLowerCase()}.
            </div>
        );
    }

    const triggerText = value ? labelFor(value) : "";

    const selectedMeta = value ? loraMeta[value] : null;
    const selectedBadge =
        selectedMeta?.library_badge
        || (selectedMeta?.content_tier === "explicit" ? "Explicit" : "");

    return (
        <div className="space-y-2" data-testid={`${testid}-picker`}>
            <div className="relative">
                <button
                    type="button"
                    className="w-full text-left input flex items-center justify-between gap-2"
                    onClick={() => {
                        setOpen((o) => {
                            if (o) setNsfwSectionOpen(false);
                            return !o;
                        });
                    }}
                    data-testid={`${testid}-trigger`}
                >
                    <span className="truncate flex items-center gap-2 min-w-0">
                        <IconCmp size={11} style={{ color: value ? "var(--local)" : "var(--text-muted)" }} />
                        <span className="min-w-0 truncate flex flex-col items-start leading-tight">
                            {value ? (
                                <>
                                    <span className="flex items-center gap-1.5 min-w-0 w-full">
                                        <span className="truncate text-sm">{triggerText}</span>
                                        {selectedBadge && (
                                            <span
                                                className="shrink-0 rounded px-1 py-px font-semibold uppercase"
                                                style={{ fontSize: "9px", ...badgeStyle(selectedBadge) }}
                                            >
                                                {selectedBadge === "Explicit" ? "Explicit" : selectedBadge === "Sin clasificar" ? "Sin clasificar" : "SFW"}
                                            </span>
                                        )}
                                    </span>
                                    <span className="truncate text-[10px] font-mono opacity-70">{value}</span>
                                </>
                            ) : (
                                <span>{loading ? `Cargando ${label.toLowerCase()}...` : `Auto (${items.length} disponibles)`}</span>
                            )}
                        </span>
                    </span>
                    {value && (
                        <span
                            role="button"
                            tabIndex={0}
                            onClick={(e) => { e.stopPropagation(); onChange(""); }}
                            data-testid={`${testid}-clear`}
                            className="shrink-0"
                        >
                            <X size={12} />
                        </span>
                    )}
                </button>

                {open && (
                    <div
                        className="absolute z-10 mt-1 w-full rounded-lg shadow-xl scroll-y fade-up"
                        style={{
                            background: "var(--surface)",
                            border: "1px solid var(--border)",
                            maxHeight: 320,
                        }}
                    >
                        <div className="p-2 sticky top-0" style={{ background: "var(--surface)", borderBottom: "1px solid var(--border)" }}>
                            <div className="relative">
                                <Search size={11} className="absolute left-2 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
                                <input
                                    className="input pl-7"
                                    placeholder="Filtrar por nombre o trigger…"
                                    value={query}
                                    onChange={(e) => setQuery(e.target.value)}
                                    autoFocus
                                    data-testid={`${testid}-search`}
                                />
                            </div>
                        </div>
                        {filtered.main.length === 0 && filtered.explicit.length === 0 ? (
                            <div className="p-3 text-xs" style={{ color: "var(--text-muted)" }}>Sin resultados</div>
                        ) : (
                            <>
                                {filtered.main.map((fn) => renderLoraOption(fn))}
                                {splitExplicit && filtered.explicit.length > 0 && (
                                    <div className="border-t" style={{ borderColor: "var(--border)" }}>
                                        <button
                                            type="button"
                                            className="w-full text-left px-2 py-2 flex items-center gap-2 text-[10px]"
                                            style={{ color: "var(--text-muted)", background: "var(--surface-2)" }}
                                            onClick={(e) => {
                                                e.preventDefault();
                                                e.stopPropagation();
                                                setNsfwSectionOpen((v) => !v);
                                            }}
                                            data-testid={`${testid}-nsfw-toggle`}
                                        >
                                            <ChevronRight
                                                size={14}
                                                className="shrink-0 transition-transform"
                                                style={{ transform: nsfwSectionOpen ? "rotate(90deg)" : "rotate(0deg)" }}
                                            />
                                            <span className="font-medium">Contenido explícito (NSFW)</span>
                                            <span className="ml-auto opacity-70 tabular-nums">{filtered.explicit.length}</span>
                                        </button>
                                        {nsfwSectionOpen ? (
                                            <div className="pb-1" data-testid={`${testid}-nsfw-list`}>
                                                {filtered.explicit.map((fn) => renderLoraOption(fn))}
                                            </div>
                                        ) : null}
                                    </div>
                                )}
                            </>
                        )}
                    </div>
                )}
            </div>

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
        </div>
    );
}
