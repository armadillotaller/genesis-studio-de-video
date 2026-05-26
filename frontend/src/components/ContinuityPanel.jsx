import { useCallback, useEffect, useState } from "react";
import {
    ArrowUpRight, Clapperboard, Copy, Hash, Image as ImageIcon, Palette,
    PenLine, Sparkles, Trash2, User, Video,
} from "lucide-react";
import {
    buildContinuityGuideText,
    continuityLockStatus,
    createContinuityProfile,
    deleteContinuityProfile,
    getSelectedContinuityProfileId,
    listContinuityProfiles,
    setSelectedContinuityProfileId,
    updateContinuityProfile,
} from "../lib/continuityStore";
import { loadProjects } from "../lib/projectsStore";
import "./continuity-lovable.css";

const EMPTY_FORM = {
    name: "",
    projectId: "",
    characterName: "",
    seed: "",
    stylePrompt: "",
    paletteNotes: "",
    referenceImageUrl: "",
    negativeNotes: "",
};

const LOCKS = [
    { key: "character", title: "Personaje", desc: "Identidad y vestuario coherentes.", icon: User },
    { key: "seed", title: "Seed", desc: "Semilla reproducible del motor.", icon: Hash },
    { key: "style", title: "Estilo", desc: "Tono, luz y materia del prompt.", icon: Sparkles },
    { key: "palette", title: "Paleta", desc: "Notas cromáticas y ambiente.", icon: Palette },
    { key: "reference", title: "Referencia", desc: "URL o ruta de imagen guía.", icon: ImageIcon },
    { key: "negative", title: "Negativo", desc: "Qué evitar en todas las tomas.", icon: PenLine },
];

function formatDate(iso) {
    if (!iso) return "";
    try {
        return new Date(iso).toLocaleString(undefined, { dateStyle: "short", timeStyle: "short" });
    } catch {
        return iso;
    }
}

export default function ContinuityPanel({ onNavigate, onApplyToMotor }) {
    const [profiles, setProfiles] = useState([]);
    const [selectedId, setSelectedId] = useState("");
    const [editingId, setEditingId] = useState(null);
    const [form, setForm] = useState(EMPTY_FORM);
    const [formError, setFormError] = useState("");
    const [copyOk, setCopyOk] = useState(false);

    const projects = loadProjects();

    const refresh = useCallback(() => {
        const list = listContinuityProfiles();
        setProfiles(list);
        const stored = getSelectedContinuityProfileId();
        const id = stored && list.some((p) => p.id === stored) ? stored : list[0]?.id || "";
        setSelectedId(id);
    }, []);

    useEffect(() => {
        refresh();
    }, [refresh]);

    const selected = profiles.find((p) => p.id === selectedId) || null;
    const locks = continuityLockStatus(selected);
    const guideText = buildContinuityGuideText(selected);

    function selectProfile(id) {
        setSelectedId(id);
        setSelectedContinuityProfileId(id);
        setEditingId(null);
        setFormError("");
    }

    function startCreate() {
        setEditingId("new");
        setForm(EMPTY_FORM);
        setFormError("");
    }

    function startEdit() {
        if (!selected) return;
        setEditingId(selected.id);
        setForm({
            name: selected.name,
            projectId: selected.projectId || "",
            characterName: selected.characterName || "",
            seed: selected.seed || "",
            stylePrompt: selected.stylePrompt || "",
            paletteNotes: selected.paletteNotes || "",
            referenceImageUrl: selected.referenceImageUrl || "",
            negativeNotes: selected.negativeNotes || "",
        });
        setFormError("");
    }

    function cancelEdit() {
        setEditingId(null);
        setForm(EMPTY_FORM);
        setFormError("");
    }

    function handleField(key, value) {
        setForm((prev) => ({ ...prev, [key]: value }));
    }

    function handleSave(e) {
        e.preventDefault();
        const payload = {
            name: form.name,
            projectId: form.projectId || "",
            characterName: form.characterName,
            seed: form.seed,
            stylePrompt: form.stylePrompt,
            paletteNotes: form.paletteNotes,
            referenceImageUrl: form.referenceImageUrl,
            negativeNotes: form.negativeNotes,
        };
        if (editingId === "new") {
            const created = createContinuityProfile(payload);
            if (!created) {
                setFormError("Escribe un nombre para el perfil.");
                return;
            }
            setSelectedContinuityProfileId(created.id);
            setEditingId(null);
            refresh();
            setSelectedId(created.id);
            return;
        }
        if (!editingId) return;
        const updated = updateContinuityProfile(editingId, payload);
        if (!updated) {
            setFormError("Nombre obligatorio.");
            return;
        }
        setEditingId(null);
        refresh();
        setSelectedId(updated.id);
    }

    function handleDelete() {
        if (!selected) return;
        if (!window.confirm(`¿Borrar el perfil «${selected.name}»?`)) return;
        deleteContinuityProfile(selected.id);
        setEditingId(null);
        refresh();
    }

    async function copyGuide() {
        if (!guideText) return;
        try {
            await navigator.clipboard?.writeText(guideText);
            setCopyOk(true);
            setTimeout(() => setCopyOk(false), 2000);
        } catch {
            setCopyOk(false);
        }
    }

    function goMotor(viewId) {
        if (!selected) return;
        onApplyToMotor?.(viewId, selected);
    }

    return (
        <div className="cf-continuity-lov" data-testid="page-continuity">
            <section className="cf-continuity-hero">
                <p className="cf-continuity-hero__eyebrow">Personajes · Continuidad</p>
                <h1 className="cf-continuity-hero__title">Continuidad visual</h1>
                <p className="cf-continuity-hero__sub">
                    Perfil local de continuidad para mantener identidad, semilla, referencia y estilo
                    entre planos. Reutilizable como guía en motores que ya existen en el estudio.
                </p>
                <p className="cf-continuity-hero__note">
                    Perfil local de continuidad. No es motor dedicado todavía — guardado en este
                    navegador, sin sincronización ni inyección automática en payloads de generación.
                </p>
            </section>

            <div className="cf-continuity-layout">
                <aside className="cf-continuity-panel">
                    <h2 className="cf-continuity-panel__title">Perfiles</h2>
                    {profiles.length === 0 ? (
                        <p className="cf-continuity-empty">Sin perfiles todavía.</p>
                    ) : (
                        <div className="cf-continuity-list">
                            {profiles.map((p) => (
                                <button
                                    key={p.id}
                                    type="button"
                                    className="cf-continuity-list__item"
                                    data-selected={p.id === selectedId ? "true" : undefined}
                                    onClick={() => selectProfile(p.id)}
                                >
                                    <span>
                                        <span className="cf-continuity-list__name">{p.name}</span>
                                        <br />
                                        <span className="cf-continuity-list__meta">
                                            {formatDate(p.updatedAt)}
                                        </span>
                                    </span>
                                    <Clapperboard size={14} aria-hidden style={{ opacity: 0.5 }} />
                                </button>
                            ))}
                        </div>
                    )}
                    <div className="cf-continuity-actions">
                        <button type="button" className="cf-continuity-btn cf-continuity-btn--primary" onClick={startCreate}>
                            Nuevo perfil
                        </button>
                    </div>
                </aside>

                <div className="cf-continuity-panel">
                    {editingId ? (
                        <>
                            <h2 className="cf-continuity-panel__title">
                                {editingId === "new" ? "Crear perfil" : "Editar perfil"}
                            </h2>
                            <form onSubmit={handleSave}>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-name">Nombre *</label>
                                    <input
                                        id="cont-name"
                                        value={form.name}
                                        onChange={(e) => handleField("name", e.target.value)}
                                        placeholder="Ej. Campaña otoño · personaje A"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-project">Proyecto (opcional)</label>
                                    <select
                                        id="cont-project"
                                        value={form.projectId}
                                        onChange={(e) => handleField("projectId", e.target.value)}
                                    >
                                        <option value="">— Sin vincular —</option>
                                        {projects.map((proj) => (
                                            <option key={proj.id} value={proj.id}>{proj.name}</option>
                                        ))}
                                    </select>
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-char">Personaje</label>
                                    <input
                                        id="cont-char"
                                        value={form.characterName}
                                        onChange={(e) => handleField("characterName", e.target.value)}
                                        placeholder="Nombre o alias del personaje"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-seed">Seed</label>
                                    <input
                                        id="cont-seed"
                                        value={form.seed}
                                        onChange={(e) => handleField("seed", e.target.value)}
                                        placeholder="Ej. 428991"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-style">Estilo (prompt)</label>
                                    <textarea
                                        id="cont-style"
                                        value={form.stylePrompt}
                                        onChange={(e) => handleField("stylePrompt", e.target.value)}
                                        placeholder="Tono, luz, materia, atmósfera…"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-palette">Paleta / notas cromáticas</label>
                                    <textarea
                                        id="cont-palette"
                                        value={form.paletteNotes}
                                        onChange={(e) => handleField("paletteNotes", e.target.value)}
                                        placeholder="Grises cálidos, acento cobre, sombras azuladas…"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-ref">Referencia (URL)</label>
                                    <input
                                        id="cont-ref"
                                        value={form.referenceImageUrl}
                                        onChange={(e) => handleField("referenceImageUrl", e.target.value)}
                                        placeholder="https://… o /static/uploads/…"
                                    />
                                </div>
                                <div className="cf-continuity-field">
                                    <label htmlFor="cont-neg">Notas negativas</label>
                                    <textarea
                                        id="cont-neg"
                                        value={form.negativeNotes}
                                        onChange={(e) => handleField("negativeNotes", e.target.value)}
                                        placeholder="Qué evitar en generaciones…"
                                    />
                                </div>
                                {formError && (
                                    <p className="cf-continuity-empty" style={{ color: "hsl(0 70% 65%)" }}>{formError}</p>
                                )}
                                <div className="cf-continuity-actions">
                                    <button type="submit" className="cf-continuity-btn cf-continuity-btn--primary">
                                        Guardar
                                    </button>
                                    <button type="button" className="cf-continuity-btn" onClick={cancelEdit}>
                                        Cancelar
                                    </button>
                                </div>
                            </form>
                        </>
                    ) : selected ? (
                        <>
                            <h2 className="cf-continuity-panel__title">{selected.name}</h2>
                            <div className="cf-continuity-actions" style={{ marginBottom: "0.75rem" }}>
                                <button type="button" className="cf-continuity-btn" onClick={startEdit}>
                                    Editar
                                </button>
                                <button type="button" className="cf-continuity-btn cf-continuity-btn--danger" onClick={handleDelete}>
                                    <Trash2 size={13} aria-hidden />
                                    Borrar
                                </button>
                                <button type="button" className="cf-continuity-btn" onClick={copyGuide} disabled={!guideText}>
                                    <Copy size={13} aria-hidden />
                                    {copyOk ? "Copiado" : "Copiar guía"}
                                </button>
                            </div>

                            <h3 className="cf-continuity-panel__title">Locks visuales</h3>
                            <div className="cf-continuity-locks">
                                {LOCKS.map(({ key, title, desc, icon: Icon }) => (
                                    <article
                                        key={key}
                                        className="cf-continuity-lock"
                                        data-active={locks[key] ? "true" : undefined}
                                    >
                                        <Icon size={16} aria-hidden style={{ color: "hsl(var(--lov-accent))", marginBottom: "0.35rem" }} />
                                        <p className="cf-continuity-lock__title">{title}</p>
                                        <p className="cf-continuity-lock__desc">{desc}</p>
                                        <span className="cf-continuity-lock__badge">
                                            {locks[key] ? "activo" : "inactivo"}
                                        </span>
                                    </article>
                                ))}
                            </div>

                            {guideText && (
                                <div className="cf-continuity-guide">
                                    <strong>Guía de continuidad</strong>
                                    <p className="cf-continuity-guide__text">{guideText}</p>
                                </div>
                            )}

                            <h3 className="cf-continuity-panel__title" style={{ marginTop: "1rem" }}>Usar en motores</h3>
                            <div className="cf-continuity-exits">
                                <button
                                    type="button"
                                    className="cf-continuity-btn cf-continuity-btn--primary"
                                    onClick={() => goMotor("foto")}
                                >
                                    <Sparkles size={14} aria-hidden />
                                    Usar en Crear Fotografía
                                    <ArrowUpRight size={12} aria-hidden />
                                </button>
                                <button type="button" className="cf-continuity-btn" onClick={() => goMotor("extend")}>
                                    <Video size={14} aria-hidden />
                                    Usar en Extend
                                    <ArrowUpRight size={12} aria-hidden />
                                </button>
                                <button type="button" className="cf-continuity-btn" onClick={() => goMotor("narrative_prompt")}>
                                    <PenLine size={14} aria-hidden />
                                    Usar en Director
                                    <ArrowUpRight size={12} aria-hidden />
                                </button>
                                <button type="button" className="cf-continuity-btn" onClick={() => onNavigate?.("projects")}>
                                    Ver en Proyectos
                                    <ArrowUpRight size={12} aria-hidden />
                                </button>
                            </div>
                        </>
                    ) : (
                        <p className="cf-continuity-empty">
                            Crea un perfil para definir locks y reutilizar la guía en motores existentes.
                        </p>
                    )}
                </div>
            </div>
        </div>
    );
}
