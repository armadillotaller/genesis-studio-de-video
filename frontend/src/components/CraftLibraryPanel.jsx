import { useCallback, useEffect, useState } from "react";
import { BookOpen, Copy, FolderOpen, Plus, Sparkles, Store, Trash2 } from "lucide-react";
import {
    CRAFT_CATEGORIES,
    addCraftItem,
    loadCraftLibrary,
    removeCraftItem,
} from "../lib/craftLibraryStore";
import ComfyModelCatalog from "./ComfyModelCatalog";
import "./projects-lovable.css";

export default function CraftLibraryPanel({ onNavigate, onError }) {
    const [lib, setLib] = useState(() => loadCraftLibrary());
    const [section, setSection] = useState("catalog");
    const [cat, setCat] = useState("loras");
    const [name, setName] = useState("");
    const [note, setNote] = useState("");
    const [path, setPath] = useState("");

    const refresh = useCallback(() => setLib(loadCraftLibrary()), []);

    useEffect(() => {
        refresh();
    }, [refresh]);

    function handleAdd(e) {
        e.preventDefault();
        if (!name.trim()) return;
        addCraftItem(cat, { name, note, path });
        setName("");
        setNote("");
        setPath("");
        refresh();
    }

    const items = lib[cat] || [];
    const isLoraOrLut = cat === "loras" || cat === "luts";

    return (
        <div className="cf-projects-lov" data-testid="page-craft-library">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Biblioteca · Oficio</p>
                <h1 className="cf-projects-hero__title">Inventario de craft</h1>
                <p className="cf-projects-hero__sub">
                    Registra LoRAs, LUTs, lentes, película, papeles y recetas de luz que uses en producción.
                    Inventario local — enlaza con Marketplace y Activos para lo que ya está en disco.
                </p>
            </section>

            <div className="cf-projects-links" style={{ flexWrap: "wrap", marginBottom: "0.5rem" }}>
                <button
                    type="button"
                    className="cf-projects-link"
                    data-active={section === "catalog" || undefined}
                    onClick={() => setSection("catalog")}
                    data-testid="craft-section-catalog"
                >
                    Catálogo ComfyUI
                </button>
                <button
                    type="button"
                    className="cf-projects-link"
                    data-active={section === "craft" || undefined}
                    onClick={() => setSection("craft")}
                    data-testid="craft-section-notes"
                >
                    Mis notas craft
                </button>
            </div>

            {section === "catalog" && <ComfyModelCatalog onError={onError} />}

            {section === "craft" && (
            <>
            <div className="cf-projects-links" style={{ flexWrap: "wrap" }}>
                {CRAFT_CATEGORIES.map(c => (
                    <button
                        key={c.id}
                        type="button"
                        className="cf-projects-link"
                        data-active={cat === c.id ? true : undefined}
                        onClick={() => setCat(c.id)}
                    >
                        {c.label}
                    </button>
                ))}
            </div>

            <div className="cf-projects-layout">
                <div className="cf-projects-panel">
                    <h3 className="cf-projects-panel__title">
                        Añadir · {CRAFT_CATEGORIES.find(c => c.id === cat)?.label}
                    </h3>
                    <p className="text-xs mb-2" style={{ color: "hsl(var(--lov-muted))" }}>
                        {CRAFT_CATEGORIES.find(c => c.id === cat)?.hint}
                    </p>
                    <form onSubmit={handleAdd}>
                        <div className="cf-projects-field">
                            <label>Nombre</label>
                            <input value={name} onChange={e => setName(e.target.value)} placeholder="Ej. Kodak 2383 LUT" required />
                        </div>
                        {isLoraOrLut && (
                            <div className="cf-projects-field">
                                <label>Ruta en disco o trigger</label>
                                <input value={path} onChange={e => setPath(e.target.value)} placeholder={cat === "loras" ? "D:\\AI_MODELS\\...lora.safetensors" : "D:\\LUTs\\...cube"} />
                            </div>
                        )}
                        <div className="cf-projects-field">
                            <label>Nota</label>
                            <input value={note} onChange={e => setNote(e.target.value)} placeholder="Trigger word, peso, uso…" />
                        </div>
                        <button type="submit" className="cf-projects-btn-primary">
                            <Plus size={12} /> Añadir
                        </button>
                    </form>
                </div>
                <div className="cf-projects-panel">
                    <h3 className="cf-projects-panel__title">Inventario ({items.length})</h3>
                    {items.length === 0 ? (
                        <p className="cf-projects-empty">Vacío en esta categoría.</p>
                    ) : (
                        items.map(item => (
                            <div key={item.id} className="cf-projects-item" style={{ marginBottom: "0.35rem" }}>
                                <div style={{ flex: 1 }}>
                                    <div className="cf-projects-item__name">{item.name}</div>
                                    {item.path && (
                                        <div className="cf-projects-item__meta" style={{ fontFamily: "monospace", fontSize: 10 }}>
                                            {item.path}
                                        </div>
                                    )}
                                    {item.note && <div className="cf-projects-item__meta">{item.note}</div>}
                                </div>
                                {item.path && (
                                    <button
                                        type="button"
                                        className="cf-projects-link"
                                        style={{ padding: "0.15rem 0.4rem", fontSize: 10 }}
                                        title="Copiar ruta"
                                        onClick={() => navigator.clipboard?.writeText(item.path)}
                                    >
                                        <Copy size={10} />
                                    </button>
                                )}
                                <button type="button" className="cf-projects-item__delete" onClick={() => { removeCraftItem(cat, item.id); refresh(); }}>
                                    <Trash2 size={12} />
                                </button>
                            </div>
                        ))
                    )}
                </div>
            </div>

            <div className="cf-projects-links">
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("marketplace")}>
                    <Store size={12} /> Marketplace LoRAs
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("assets")}>
                    <FolderOpen size={12} /> Activos
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("personalizador")}>
                    <Sparkles size={12} /> Personalizador
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("books")}>
                    <BookOpen size={12} /> Libros
                </button>
            </div>
            </>
            )}
        </div>
    );
}
