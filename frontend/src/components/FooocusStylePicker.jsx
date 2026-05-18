/**
 * FooocusStylePicker — selector de los 275 estilos de Fooocus/Easy-Use
 * agrupados por categoría (prefijo del nombre).
 *
 * Uso:
 *   <FooocusStylePicker value={styleId} onChange={fn} />
 *
 * Devuelve al onChange el objeto completo { name, prompt, negative_prompt }
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { Brush, ChevronDown, ChevronUp, Search, X } from "lucide-react";
import { api } from "../lib/api";

/* ─── Mapa de prefijos → etiqueta legible en español ── */
const PREFIX_LABELS = {
    Fooocus:         "Fooocus (base)",
    sai:             "Stable AI",
    mre:             "MRE / Artístico",
    artstyle:        "Estilos artísticos",
    misc:            "Varios",
    MK:              "Técnicas especiales",
    ads:             "Publicidad / comercial",
    photo:           "Fotografía",
    game:            "Videojuegos",
    papercraft:      "Papercraft",
    futuristic:      "Futurista",
    cinematic:       "Cinematográfico",
    /* Movimientos con nombre completo */
    Baroque:         "Barroco",
    Impressionism:   "Impresionismo",
    "Neo-Baroque":   "Neo-barroco",
    "Neo-Impressionism": "Neo-impresionismo",
    Expressionism:   "Expresionismo",
    "Abstract Expressionism": "Expresionismo abstracto",
    Cubism:          "Cubismo",
    Dadaism:         "Dadaísmo",
    Surrealism:      "Surrealismo",
    Fauvism:         "Fauvismo",
    Futurism:        "Futurismo",
    Constructivism:  "Constructivismo",
    Suprematism:     "Suprematismo",
    Minimalism:      "Minimalismo",
    Bauhaus:         "Bauhaus",
    "Art Nouveau":   "Art Nouveau",
    Rococo:          "Rococó",
    Neoclassicism:   "Neoclasicismo",
    Classicism:      "Clasicismo",
    Medievalism:     "Medievalismo",
    Harlem:          "Harlem Renaissance",
    "Pop Art":       "Pop Art",
    "Color Field":   "Color Field",
    Watercolor:      "Acuarela",
    Colored:         "Lápices de color",
    Pencil:          "Lápiz / sketch",
    Sketchup:        "Sketch",
    Dripping:        "Dripping / salpicado",
};

function getPrefix(name) {
    // Primero comprobar nombres exactos conocidos
    if (PREFIX_LABELS[name]) return name;
    // Prefijo antes del primer espacio o guión
    const m = name.match(/^([A-Za-z\s]+?)(?:\s*-|\s+[a-z]|$)/);
    return m ? m[1].trim() : name.split(" ")[0];
}

function getGroupLabel(prefix) {
    return PREFIX_LABELS[prefix] || prefix;
}

/* ─── Componente principal ─────────────────────────────────────── */
export default function FooocusStylePicker({ value, onChange, compact = false }) {
    const [styles, setStyles]   = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError]     = useState(null);
    const [query, setQuery]     = useState("");
    const [openGroups, setOpenGroups] = useState({});

    // Grupos de pintura/arte siempre abiertos por defecto
    const DEFAULT_OPEN = useMemo(() => ({
        "Barroco": true, "Impresionismo": true, "Estilos artísticos": true,
        "Acuarela": true, "Expresionismo": true, "Art Nouveau": true,
        "Rococó": true,
    }), []);

    useEffect(() => {
        api.get("/fooocus-styles")
            .then(r => {
                setStyles(r.data || []);
                setOpenGroups(DEFAULT_OPEN);
            })
            .catch(() => setError("No se pudo cargar Fooocus styles. ¿Está el backend activo?"))
            .finally(() => setLoading(false));
    }, [DEFAULT_OPEN]);

    const filtered = useMemo(() => {
        if (!query.trim()) return styles;
        const q = query.toLowerCase();
        return styles.filter(s =>
            s.name?.toLowerCase().includes(q) ||
            s.prompt?.toLowerCase().includes(q)
        );
    }, [styles, query]);

    const groups = useMemo(() => {
        const map = new Map();
        filtered.forEach(s => {
            const prefix = getPrefix(s.name);
            if (!map.has(prefix)) map.set(prefix, []);
            map.get(prefix).push(s);
        });
        return map;
    }, [filtered]);

    const selectedStyle = useMemo(() => styles.find(s => s.name === value), [styles, value]);

    if (loading) return (
        <div className="text-xs text-center py-4" style={{ color: "var(--text-muted)" }}>
            Cargando 275 estilos Fooocus…
        </div>
    );
    if (error) return (
        <div className="text-xs py-2 px-3 rounded-lg" style={{ color: "var(--err)", background: "color-mix(in srgb, var(--err) 10%, var(--surface-2))" }}>
            {error}
        </div>
    );

    return (
        <div className="space-y-2">
            {/* Búsqueda */}
            <div className="relative">
                <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
                <input
                    type="text"
                    className="input pl-8 text-sm"
                    placeholder="Buscar estilo, pintor, movimiento…"
                    value={query}
                    onChange={e => setQuery(e.target.value)}
                />
                {query && (
                    <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2" onClick={() => setQuery("")}>
                        <X size={13} style={{ color: "var(--text-muted)" }} />
                    </button>
                )}
            </div>

            {/* Selección actual */}
            {selectedStyle && (
                <div
                    className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs"
                    style={{ background: "color-mix(in srgb, var(--accent) 12%, var(--surface-2))", color: "var(--accent)" }}
                >
                    <Brush size={12} className="shrink-0" />
                    <span className="flex-1 font-medium">{selectedStyle.name}</span>
                    <button type="button" onClick={() => onChange?.(null)} style={{ color: "var(--text-muted)" }}>
                        <X size={12} />
                    </button>
                </div>
            )}

            {/* Grupos */}
            <div className="space-y-1 max-h-80 overflow-y-auto pr-1" style={{ scrollbarWidth: "thin" }}>
                {[...groups.entries()].map(([prefix, items]) => {
                    const label = getGroupLabel(prefix);
                    const isOpen = openGroups[label] !== false;
                    const hasActive = items.some(s => s.name === value);
                    return (
                        <div
                            key={prefix}
                            className="rounded-lg border overflow-hidden"
                            style={{ borderColor: hasActive ? "var(--accent)" : "var(--border)" }}
                        >
                            <button
                                type="button"
                                className="w-full flex items-center gap-2 px-3 py-1.5 text-left"
                                style={{ background: "var(--surface-2)" }}
                                onClick={() => setOpenGroups(s => ({ ...s, [label]: !isOpen }))}
                            >
                                <span className="text-[11px] font-semibold flex-1" style={{ color: hasActive ? "var(--accent)" : "var(--text)" }}>
                                    {label}
                                    <span className="ml-1 font-normal opacity-60">({items.length})</span>
                                    {hasActive && <span className="ml-2 opacity-70">· {selectedStyle?.name}</span>}
                                </span>
                                {isOpen ? <ChevronUp size={11} style={{ color: "var(--text-muted)" }} />
                                        : <ChevronDown size={11} style={{ color: "var(--text-muted)" }} />}
                            </button>
                            {isOpen && (
                                <div className="px-2 pb-2 pt-1 flex flex-wrap gap-1" style={{ background: "var(--surface-2)" }}>
                                    {items.map(s => (
                                        <button
                                            key={s.name}
                                            type="button"
                                            title={s.prompt}
                                            className="px-2 py-0.5 rounded text-[11px] transition-all"
                                            style={{
                                                border: `1px solid ${value === s.name ? "var(--accent)" : "var(--border)"}`,
                                                background: value === s.name ? "color-mix(in srgb, var(--accent) 15%, var(--surface-2))" : "transparent",
                                                color: value === s.name ? "var(--accent)" : "var(--text-muted)",
                                                fontWeight: value === s.name ? 600 : 400,
                                            }}
                                            onClick={() => onChange?.(s)}
                                        >
                                            {s.name.replace(/^(sai-|mre-|artstyle-|misc-|MK |ads-|photo-)/, "")}
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>

            {filtered.length === 0 && (
                <p className="text-xs text-center py-3" style={{ color: "var(--text-muted)" }}>
                    Sin resultados para "{query}"
                </p>
            )}

            <p className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                {styles.length} estilos · Fooocus / ComfyUI-Easy-Use · prompt positivo + negativo incluidos
            </p>
        </div>
    );
}
