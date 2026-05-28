import { useCallback, useState } from "react";
import { BookOpen, Clapperboard, CheckCircle2, Copy, FolderOpen, MapPin, Palette, Plus, Trash2, Users } from "lucide-react";
import {
    addListItem,
    loadStoryBible,
    removeListItem,
    saveStoryBible,
} from "../lib/storyBibleStore";
import { loadProjects, getActiveProjectId, projectTypeLabel } from "../lib/projectsStore";
import "./projects-lovable.css";

function buildDirectorContext(bible, projectName) {
    const lines = [];
    if (projectName) lines.push(`# Story Bible — ${projectName}\n`);
    if (bible.characters?.length) {
        lines.push("## Personajes");
        bible.characters.forEach(c => lines.push(`- ${c.text}`));
    }
    if (bible.locations?.length) {
        lines.push("\n## Lugares");
        bible.locations.forEach(l => lines.push(`- ${l.text}`));
    }
    if (bible.props?.length) {
        lines.push("\n## Props");
        bible.props.forEach(p => lines.push(`- ${p.text}`));
    }
    if (bible.palette?.trim()) lines.push(`\n## Paleta\n${bible.palette.trim()}`);
    if (bible.lutNotes?.trim()) lines.push(`\n## Grading / LUT\n${bible.lutNotes.trim()}`);
    if (bible.styleNotes?.trim()) lines.push(`\n## Estilo visual\n${bible.styleNotes.trim()}`);
    if (bible.references?.trim()) lines.push(`\n## Referencias\n${bible.references.trim()}`);
    return lines.join("\n");
}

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
    const [projects] = useState(() => loadProjects());
    const activeId = getActiveProjectId();
    const [viewProjectId, setViewProjectId] = useState(() => activeId || "");
    const [bible, setBible] = useState(() => loadStoryBible(activeId || null));
    const [copied, setCopied] = useState(false);

    const refresh = useCallback((pid) => {
        setBible(loadStoryBible(pid || null));
    }, []);

    function persist(data, pid) {
        const saved = saveStoryBible({ ...data, projectId: pid || null }, pid || null);
        setBible(saved);
        return saved;
    }

    function saveFields(patch) {
        persist({ ...bible, ...patch }, viewProjectId || null);
    }

    function handleProjectSelect(newPid) {
        persist(bible, viewProjectId || null);
        setViewProjectId(newPid);
        refresh(newPid || null);
    }

    const linkedProject = projects.find(p => p.id === (viewProjectId || bible.projectId)) || null;
    const activeProject = projects.find(p => p.id === activeId) || null;

    function copyContextForDirector() {
        const text = buildDirectorContext(bible, linkedProject?.name || null);
        if (!text.trim()) {
            navigator.clipboard?.writeText("(Story Bible vacía — añade personajes, lugares y estilo primero)");
        } else {
            navigator.clipboard?.writeText(text);
        }
        setCopied(true);
        setTimeout(() => setCopied(false), 2500);
    }

    return (
        <div className="cf-projects-lov" data-testid="page-story-bible">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Proyectos · Story Bible</p>
                <h1 className="cf-projects-hero__title">Universo narrativo local</h1>
                <p className="cf-projects-hero__sub">
                    Personajes, lugares, props y notas de estilo — una biblia por proyecto en este navegador.
                    No sustituye Continuidad ni Personajes del backend — complementa la planificación.
                </p>
                <span className="text-xs" style={{ display: "inline-block", marginTop: "0.5rem", color: "hsl(142 55% 62%)" }}>
                    Workspace local · sin sync cloud
                </span>
            </section>

            <div className="cf-projects-panel" style={{ marginBottom: "0.75rem" }}>
                <h3 className="cf-projects-panel__title">
                    <FolderOpen size={12} style={{ display: "inline", marginRight: 4 }} />
                    Proyecto de esta Story Bible
                </h3>
                <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                    <select
                        value={viewProjectId || ""}
                        onChange={e => handleProjectSelect(e.target.value)}
                        style={{ fontSize: 12, flex: 1, minWidth: 160 }}
                        data-testid="story-bible-project-select"
                    >
                        <option value="">— Biblia global (sin proyecto) —</option>
                        {projects.map(p => (
                            <option key={p.id} value={p.id}>
                                {p.name} ({projectTypeLabel(p.type)})
                            </option>
                        ))}
                    </select>
                    {activeProject && viewProjectId !== activeProject.id && (
                        <button
                            type="button"
                            className="cf-projects-link"
                            onClick={() => handleProjectSelect(activeProject.id)}
                            title={`Abrir biblia de ${activeProject.name}`}
                        >
                            Abrir activo: {activeProject.name}
                        </button>
                    )}
                    {linkedProject && (
                        <span className="text-xs" style={{ color: "hsl(142 55% 62%)" }}>
                            Editando biblia de <strong>{linkedProject.name}</strong>
                        </span>
                    )}
                    {!viewProjectId && (
                        <span className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>
                            Biblia global (legacy)
                        </span>
                    )}
                </div>
                {projects.length === 0 && (
                    <p className="text-xs mt-1" style={{ color: "hsl(var(--lov-muted))" }}>
                        Crea un proyecto en Proyectos para asignarlo aquí.
                    </p>
                )}
            </div>

            <div className="cf-projects-layout" style={{ gridTemplateColumns: "1fr 1fr" }}>
                <ListSection
                    title="Personajes"
                    icon={Users}
                    section="characters"
                    items={bible.characters}
                    onAdd={t => { addListItem("characters", t, viewProjectId || null); refresh(viewProjectId || null); }}
                    onRemove={id => { removeListItem("characters", id, viewProjectId || null); refresh(viewProjectId || null); }}
                />
                <ListSection
                    title="Lugares"
                    icon={MapPin}
                    section="locations"
                    items={bible.locations}
                    onAdd={t => { addListItem("locations", t, viewProjectId || null); refresh(viewProjectId || null); }}
                    onRemove={id => { removeListItem("locations", id, viewProjectId || null); refresh(viewProjectId || null); }}
                />
                <ListSection
                    title="Props"
                    icon={BookOpen}
                    section="props"
                    items={bible.props}
                    onAdd={t => { addListItem("props", t, viewProjectId || null); refresh(viewProjectId || null); }}
                    onRemove={id => { removeListItem("props", id, viewProjectId || null); refresh(viewProjectId || null); }}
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

            <div className="cf-projects-panel" style={{ marginTop: "0.5rem" }}>
                <h3 className="cf-projects-panel__title">Alimentar el Director</h3>
                <p className="text-xs mb-2" style={{ color: "hsl(var(--lov-muted))" }}>
                    Copia el contexto de esta Story Bible al portapapeles y pégalo en el Director de prompts como contexto inicial.
                </p>
                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    <button
                        type="button"
                        className="cf-projects-btn-primary"
                        onClick={copyContextForDirector}
                        data-testid="story-bible-copy-context"
                    >
                        {copied ? <CheckCircle2 size={12} /> : <Copy size={12} />}
                        {copied ? "¡Copiado!" : "Copiar contexto para Director"}
                    </button>
                    <button
                        type="button"
                        className="cf-projects-link"
                        onClick={() => { copyContextForDirector(); onNavigate?.("narrative_prompt"); }}
                        data-testid="story-bible-open-director"
                    >
                        <BookOpen size={12} /> Copiar y abrir Director
                    </button>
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
