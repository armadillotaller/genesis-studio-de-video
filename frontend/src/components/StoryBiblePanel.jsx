import { useCallback, useEffect, useState } from "react";
import { BookOpen, Clapperboard, MapPin, Palette, Plus, Trash2, Users } from "lucide-react";
import {
    addListItem,
    loadStoryBible,
    removeListItem,
    saveStoryBible,
} from "../lib/storyBibleStore";
import "./projects-lovable.css";

function ListSection({ title, icon: Icon, section, items, onAdd, onRemove }) {
    const [draft, setDraft] = useState("");
    return (
        <div className="cf-projects-panel">
            <h3 className="cf-projects-panel__title">
                <Icon size={12} style={{ display: "inline", marginRight: 4 }} />
                {title}
            </h3>
            <div className="cf-projects-field" style={{ flexDirection: "row", gap: "0.5rem" }}>
                <input
                    value={draft}
                    onChange={e => setDraft(e.target.value)}
                    placeholder={`Añadir ${title.toLowerCase()}…`}
                    onKeyDown={e => {
                        if (e.key === "Enter") {
                            e.preventDefault();
                            onAdd(draft);
                            setDraft("");
                        }
                    }}
                />
                <button type="button" className="cf-projects-btn-primary" onClick={() => { onAdd(draft); setDraft(""); }}>
                    <Plus size={12} />
                </button>
            </div>
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                {(items || []).map(item => (
                    <li key={item.id} className="cf-projects-item" style={{ marginBottom: "0.35rem" }}>
                        <span style={{ flex: 1 }}>{item.text}</span>
                        <button type="button" className="cf-projects-item__delete" onClick={() => onRemove(item.id)}>
                            <Trash2 size={12} />
                        </button>
                    </li>
                ))}
            </ul>
        </div>
    );
}

export default function StoryBiblePanel({ onNavigate }) {
    const [bible, setBible] = useState(() => loadStoryBible());

    const refresh = useCallback(() => setBible(loadStoryBible()), []);

    useEffect(() => {
        refresh();
    }, [refresh]);

    function saveFields(patch) {
        setBible(saveStoryBible({ ...bible, ...patch }));
    }

    return (
        <div className="cf-projects-lov" data-testid="page-story-bible">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Proyectos · Story Bible</p>
                <h1 className="cf-projects-hero__title">Universo narrativo local</h1>
                <p className="cf-projects-hero__sub">
                    Personajes, lugares, props y notas de estilo guardados en este navegador.
                    No sustituye Continuidad ni Personajes del backend — complementa la planificación.
                </p>
                <span className="text-xs" style={{ display: "inline-block", marginTop: "0.5rem", color: "hsl(142 55% 62%)" }}>
                    Workspace local · sin sync cloud
                </span>
            </section>

            <div className="cf-projects-layout" style={{ gridTemplateColumns: "1fr 1fr" }}>
                <ListSection
                    title="Personajes"
                    icon={Users}
                    section="characters"
                    items={bible.characters}
                    onAdd={t => { addListItem("characters", t); refresh(); }}
                    onRemove={id => { removeListItem("characters", id); refresh(); }}
                />
                <ListSection
                    title="Lugares"
                    icon={MapPin}
                    section="locations"
                    items={bible.locations}
                    onAdd={t => { addListItem("locations", t); refresh(); }}
                    onRemove={id => { removeListItem("locations", id); refresh(); }}
                />
                <ListSection
                    title="Props"
                    icon={BookOpen}
                    section="props"
                    items={bible.props}
                    onAdd={t => { addListItem("props", t); refresh(); }}
                    onRemove={id => { removeListItem("props", id); refresh(); }}
                />
                <div className="cf-projects-panel">
                    <h3 className="cf-projects-panel__title">
                        <Palette size={12} style={{ display: "inline", marginRight: 4 }} />
                        Paleta / LUT / estilo
                    </h3>
                    <div className="cf-projects-field">
                        <label>Paleta de color</label>
                        <textarea value={bible.palette} onChange={e => saveFields({ palette: e.target.value })} rows={2} />
                    </div>
                    <div className="cf-projects-field">
                        <label>Notas LUT / grading</label>
                        <textarea value={bible.lutNotes} onChange={e => saveFields({ lutNotes: e.target.value })} rows={2} />
                    </div>
                    <div className="cf-projects-field">
                        <label>Notas de estilo</label>
                        <textarea value={bible.styleNotes} onChange={e => saveFields({ styleNotes: e.target.value })} rows={3} />
                    </div>
                    <div className="cf-projects-field">
                        <label>Referencias (URLs o notas)</label>
                        <textarea value={bible.references} onChange={e => saveFields({ references: e.target.value })} rows={2} />
                    </div>
                </div>
            </div>

            <div className="cf-projects-links">
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("continuity")}>
                    <Clapperboard size={12} /> Continuidad 7D
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("characters")}>
                    <Users size={12} /> Personajes (fichas API)
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("narrative_prompt")}>
                    <BookOpen size={12} /> Director de prompts
                </button>
            </div>
        </div>
    );
}
