import { useCallback, useEffect, useState } from "react";
import {
    ArrowUpRight, BookOpen, FolderOpen, History, Layers, PenLine,
    Plus, Sparkles, Trash2, Users, Video,
} from "lucide-react";
import {
    PROJECT_TYPES,
    createProject,
    deleteProject,
    formatProjectDate,
    getActiveProjectId,
    loadProjects,
    projectTypeLabel,
    setActiveProjectId,
    updateProject,
} from "../lib/projectsStore";
import "./projects-lovable.css";

const TOOL_LINKS = [
    { id: "foto", label: "Crear Foto", viewId: "foto", icon: Sparkles },
    { id: "i2v", label: "Imagen → Vídeo", viewId: "i2v", icon: Video },
    { id: "director", label: "Director", viewId: "narrative_prompt", icon: PenLine },
    { id: "characters", label: "Personajes", viewId: "characters", icon: Users },
    { id: "gallery", label: "Gallery", viewId: "gallery", icon: History },
    { id: "export", label: "Export", viewId: "export_studio", icon: Layers },
    { id: "books", label: "Books", viewId: "books", icon: BookOpen },
];

export default function ProjectsHubPanel({ onNavigate }) {
    const [projects, setProjects] = useState([]);
    const [selectedId, setSelectedId] = useState(null);
    const [name, setName] = useState("");
    const [type, setType] = useState("foto");
    const [note, setNote] = useState("");
    const [formError, setFormError] = useState("");
    const [activeId, setActiveId] = useState(() => getActiveProjectId());
    const [editName, setEditName] = useState("");
    const [editType, setEditType] = useState("foto");
    const [editNote, setEditNote] = useState("");

    const refresh = useCallback(() => {
        setProjects(loadProjects());
        setActiveId(getActiveProjectId());
    }, []);

    useEffect(() => {
        refresh();
    }, [refresh]);

    const selected = projects.find(p => p.id === selectedId) || null;
    const activeProject = projects.find(p => p.id === activeId) || null;

    useEffect(() => {
        if (!selected) return;
        setEditName(selected.name);
        setEditType(selected.type);
        setEditNote(selected.note || "");
    }, [selectedId, selected?.name, selected?.type, selected?.note]);

    function handleCreate(e) {
        e.preventDefault();
        const trimmed = name.trim();
        if (!trimmed) {
            setFormError("Escribe un nombre para el proyecto.");
            return;
        }
        const project = createProject({ name: trimmed, type, note });
        if (!project) return;
        setFormError("");
        setName("");
        setNote("");
        setType("foto");
        refresh();
        setSelectedId(project.id);
    }

    function handleDelete(id, e) {
        e.stopPropagation();
        deleteProject(id);
        refresh();
        if (selectedId === id) setSelectedId(null);
    }

    return (
        <div className="cf-projects-lov" data-testid="page-projects">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Proyectos</p>
                <h1 className="cf-projects-hero__title">Organizador local de proyectos</h1>
                <p className="cf-projects-hero__sub">
                    Agrupa intención, tipo y notas de cada producción. Guardado en este navegador —
                    sin sincronización cloud, equipos ni adjuntos a jobs todavía.
                </p>
                {activeProject && (
                    <p className="text-xs mt-2" style={{ color: "hsl(142 55% 62%)" }} data-testid="active-project-banner">
                        Proyecto activo: <strong>{activeProject.name}</strong> ({projectTypeLabel(activeProject.type)})
                    </p>
                )}
            </section>

            <div className="cf-projects-layout">
                <div className="cf-projects-panel">
                    <h2 className="cf-projects-panel__title">Nuevo proyecto</h2>
                    <form onSubmit={handleCreate}>
                        <div className="cf-projects-field">
                            <label htmlFor="project-name">Nombre</label>
                            <input
                                id="project-name"
                                value={name}
                                onChange={e => setName(e.target.value)}
                                placeholder="Ej. Campaña otoño 2026"
                                data-testid="project-name-input"
                            />
                        </div>
                        <div className="cf-projects-field">
                            <label htmlFor="project-type">Tipo</label>
                            <select
                                id="project-type"
                                value={type}
                                onChange={e => setType(e.target.value)}
                                data-testid="project-type-select"
                            >
                                {PROJECT_TYPES.map(t => (
                                    <option key={t.id} value={t.id}>{t.label}</option>
                                ))}
                            </select>
                        </div>
                        <div className="cf-projects-field">
                            <label htmlFor="project-note">Nota breve</label>
                            <textarea
                                id="project-note"
                                value={note}
                                onChange={e => setNote(e.target.value)}
                                placeholder="Brief, cliente, tono visual…"
                                data-testid="project-note-input"
                            />
                        </div>
                        {formError && (
                            <p className="text-xs mb-2" style={{ color: "#f87171" }}>{formError}</p>
                        )}
                        <button type="submit" className="cf-projects-btn-primary" data-testid="project-create-btn">
                            <Plus size={13} /> Crear proyecto
                        </button>
                    </form>
                </div>

                <div className="cf-projects-panel">
                    <h2 className="cf-projects-panel__title">Tus proyectos ({projects.length})</h2>
                    {projects.length === 0 ? (
                        <p className="cf-projects-empty" data-testid="projects-empty">
                            Aún no hay proyectos locales. Crea uno a la izquierda.
                        </p>
                    ) : (
                        <div className="cf-projects-list" data-testid="projects-list">
                            {projects.map(p => (
                                <button
                                    key={p.id}
                                    type="button"
                                    className="cf-projects-item"
                                    data-active={selectedId === p.id || undefined}
                                    onClick={() => setSelectedId(p.id)}
                                    data-testid={`project-item-${p.id}`}
                                >
                                    <div>
                                        <div className="cf-projects-item__name">{p.name}</div>
                                        <div className="cf-projects-item__meta">
                                            {projectTypeLabel(p.type)} · actualizado {formatProjectDate(p.updatedAt)}
                                        </div>
                                        {p.note && (
                                            <div className="cf-projects-item__meta" style={{ marginTop: "0.25rem" }}>
                                                {p.note}
                                            </div>
                                        )}
                                    </div>
                                    <button
                                        type="button"
                                        className="cf-projects-item__delete"
                                        onClick={e => handleDelete(p.id, e)}
                                        aria-label={`Eliminar ${p.name}`}
                                        data-testid={`project-delete-${p.id}`}
                                    >
                                        <Trash2 size={14} />
                                    </button>
                                </button>
                            ))}
                        </div>
                    )}

                    {selected && (
                        <div style={{ marginTop: "1rem" }} data-testid="project-detail">
                            <h3 className="cf-projects-panel__title">Editar — {selected.name}</h3>
                            <form
                                onSubmit={e => {
                                    e.preventDefault();
                                    updateProject(selected.id, { name: editName, type: editType, note: editNote });
                                    refresh();
                                }}
                            >
                                <div className="cf-projects-field">
                                    <label>Nombre</label>
                                    <input value={editName} onChange={e => setEditName(e.target.value)} data-testid="project-edit-name" />
                                </div>
                                <div className="cf-projects-field">
                                    <label>Tipo</label>
                                    <select value={editType} onChange={e => setEditType(e.target.value)}>
                                        {PROJECT_TYPES.map(t => (
                                            <option key={t.id} value={t.id}>{t.label}</option>
                                        ))}
                                    </select>
                                </div>
                                <div className="cf-projects-field">
                                    <label>Brief / nota</label>
                                    <textarea value={editNote} onChange={e => setEditNote(e.target.value)} rows={3} />
                                </div>
                                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                                    <button type="submit" className="cf-projects-btn-primary">Guardar cambios</button>
                                    <button
                                        type="button"
                                        className="cf-projects-link"
                                        onClick={() => {
                                            setActiveProjectId(selected.id);
                                            refresh();
                                        }}
                                        data-testid="project-set-active"
                                    >
                                        Usar como proyecto activo
                                    </button>
                                </div>
                            </form>
                            <h3 className="cf-projects-panel__title" style={{ marginTop: "1rem" }}>Accesos — {selected.name}</h3>
                            <div className="cf-projects-links">
                                {TOOL_LINKS.map(link => {
                                    const Icon = link.icon;
                                    return (
                                        <button
                                            key={link.id}
                                            type="button"
                                            className="cf-projects-link"
                                            onClick={() => onNavigate?.(link.viewId)}
                                            data-testid={`project-link-${link.id}`}
                                        >
                                            <Icon size={12} /> {link.label} <ArrowUpRight size={10} />
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    )}
                </div>
            </div>

            <p className="text-xs" style={{ color: "hsl(var(--lov-muted))", opacity: 0.85 }}>
                <FolderOpen size={11} className="inline mr-1" aria-hidden="true" />
                Colaboración, sync cloud y adjuntar jobs reales — fase futura.
            </p>
        </div>
    );
}
