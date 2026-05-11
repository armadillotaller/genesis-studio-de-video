import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { X, Search, Sparkles, Box } from "lucide-react";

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
}) {
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(false);
    const [query, setQuery] = useState("");
    const [open, setOpen] = useState(false);
    const [available, setAvailable] = useState(false);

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

    const filtered = query
        ? items.filter((l) => l.toLowerCase().includes(query.toLowerCase())).slice(0, 80)
        : items.slice(0, 80);

    if (!available && !loading) {
        return (
            <div className="text-xs p-3 rounded-lg" style={{ background: "var(--surface-2)", color: "var(--text-muted)" }} data-testid={`${testid}-unavailable`}>
                Conecta ComfyUI Local para ver {label.toLowerCase()}.
            </div>
        );
    }

    return (
        <div className="space-y-2" data-testid={`${testid}-picker`}>
            <div className="relative">
                <button
                    type="button"
                    className="w-full text-left input flex items-center justify-between"
                    onClick={() => setOpen(!open)}
                    data-testid={`${testid}-trigger`}
                >
                    <span className="truncate flex items-center gap-2">
                        <IconCmp size={11} style={{ color: value ? "var(--local)" : "var(--text-muted)" }} />
                        {value || (loading ? `Cargando ${label.toLowerCase()}...` : `Auto (${items.length} disponibles)`)}
                    </span>
                    {value && (
                        <span
                            role="button"
                            tabIndex={0}
                            onClick={(e) => { e.stopPropagation(); onChange(""); }}
                            data-testid={`${testid}-clear`}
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
                            maxHeight: 280,
                        }}
                    >
                        <div className="p-2 sticky top-0" style={{ background: "var(--surface)", borderBottom: "1px solid var(--border)" }}>
                            <div className="relative">
                                <Search size={11} className="absolute left-2 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
                                <input
                                    className="input pl-7"
                                    placeholder="Filtrar..."
                                    value={query}
                                    onChange={(e) => setQuery(e.target.value)}
                                    autoFocus
                                    data-testid={`${testid}-search`}
                                />
                            </div>
                        </div>
                        {filtered.length === 0 ? (
                            <div className="p-3 text-xs" style={{ color: "var(--text-muted)" }}>Sin resultados</div>
                        ) : (
                            filtered.map((l) => (
                                <button
                                    key={l}
                                    type="button"
                                    onClick={() => { onChange(l); setOpen(false); setQuery(""); }}
                                    className="w-full text-left px-3 py-1.5 text-xs font-mono hover:bg-opacity-50 transition-colors truncate"
                                    style={{ borderBottom: "1px solid var(--border)", background: value === l ? "var(--surface-2)" : "transparent" }}
                                    data-testid={`${testid}-option`}
                                >
                                    {l}
                                </button>
                            ))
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
