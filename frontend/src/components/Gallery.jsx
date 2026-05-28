import { useMemo, useState } from "react";
import { absUrl } from "../lib/api";
import {
    collectContinuityProfilesFromJobs,
    defaultJobTitle,
    displayJobTitle,
    hasJobContinuity,
    jobContinuitySuffix,
    matchesContinuityFilter,
} from "../lib/jobDisplay";
import { getJobCustomTitle, setJobCustomTitle } from "../lib/jobTitleStore";
import { Download, Trash2, Copy, Play, Search, Grid3x3, List, FolderOpen, Tag, Pencil } from "lucide-react";
import { getActiveProject } from "../lib/projectsStore";
import { loadJobProjectMap } from "../lib/jobProjectStore";
import "./gallery-lovable.css";

const GALLERY_HERO_ART = "/assets/photo/photo/paint_oil_impressionism.jpg";

const TYPE_FILTERS = [
    { id: "all", label: "Todos" },
    { id: "foto", label: "Foto" },
    { id: "video", label: "Vídeo" },
];

function jobKindLabel(type) {
    if (type === "flux_image") return "foto";
    return type || "job";
}

function GalleryJobTitle({ job, className, onTitleChange }) {
    const [editing, setEditing] = useState(false);
    const [draft, setDraft] = useState("");
    const [rev, setRev] = useState(0);
    const title = useMemo(() => displayJobTitle(job), [job, rev]); // eslint-disable-line react-hooks/exhaustive-deps

    function startEdit(e) {
        e?.stopPropagation?.();
        setDraft(getJobCustomTitle(job.id) || defaultJobTitle(job, 120));
        setEditing(true);
    }

    function commit(e) {
        e?.stopPropagation?.();
        setJobCustomTitle(job.id, draft);
        setEditing(false);
        setRev(r => r + 1);
        onTitleChange?.();
    }

    if (editing) {
        return (
            <input
                type="text"
                className={`cf-gallery-tile__title-edit ${className || ""}`}
                value={draft}
                onChange={ev => setDraft(ev.target.value)}
                onBlur={commit}
                onKeyDown={(ev) => {
                    if (ev.key === "Enter") commit(ev);
                    if (ev.key === "Escape") {
                        ev.stopPropagation();
                        setEditing(false);
                    }
                }}
                onClick={ev => ev.stopPropagation()}
                autoFocus
                data-testid={`gallery-title-edit-${job.id}`}
            />
        );
    }

    return (
        <div className={className} style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
            <span className="flex-1 min-w-0 truncate">{title}</span>
            <button
                type="button"
                className="cf-gallery-tile__overlay-btn"
                style={{ position: "static", width: 22, height: 22, flexShrink: 0 }}
                onClick={startEdit}
                title="Editar título"
                data-testid={`gallery-title-edit-btn-${job.id}`}
            >
                <Pencil size={11} />
            </button>
        </div>
    );
}

function statusDotClass(status) {
    if (status === "completed" || status === "done") return "cf-gallery-tile__status-dot--done";
    if (status === "failed" || status === "error") return "cf-gallery-tile__status-dot--failed";
    return "cf-gallery-tile__status-dot--running";
}

function GalleryTile({ job, isActive, previewSrc, isFlux, onSelect, onDelete, onCopyPrompt }) {
    const handleSelect = typeof onSelect === "function" ? onSelect : () => {};
    const handleCopy = typeof onCopyPrompt === "function" ? onCopyPrompt : () => {};

    const onTileKeyDown = (e) => {
        if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            handleSelect(job);
        }
    };

    return (
        <div
            role="button"
            tabIndex={0}
            className={`cf-gallery-tile${isActive ? " cf-gallery-tile--active" : ""}`}
            onClick={() => handleSelect(job)}
            onKeyDown={onTileKeyDown}
            data-testid={`gallery-item-${job.id}`}
        >
            <div className="cf-gallery-tile__media">
                {previewSrc ? (
                    isFlux ? (
                        <img src={previewSrc} alt="" />
                    ) : (
                        <video src={previewSrc} muted preload="metadata" playsInline />
                    )
                ) : (
                    <div className="cf-gallery-empty" style={{ padding: "2rem 1rem", border: 0, background: "transparent" }}>
                        {job.status === "running" ? `${job.progress || 0}%` : job.status}
                    </div>
                )}
            </div>
            <span className="cf-gallery-tile__kind">{jobKindLabel(job.type)}</span>
            <div className="cf-gallery-tile__overlay">
                {previewSrc && (
                    <>
                        <button
                            type="button"
                            className="cf-gallery-tile__overlay-btn"
                            onClick={(e) => { e.stopPropagation(); handleSelect(job); }}
                            data-testid={`gallery-play-${job.id}`}
                            title="Ver"
                        >
                            <Play size={13} />
                        </button>
                        <a
                            className="cf-gallery-tile__overlay-btn"
                            href={previewSrc}
                            download
                            onClick={(e) => e.stopPropagation()}
                            data-testid={`gallery-download-${job.id}`}
                            title="Descargar"
                        >
                            <Download size={13} />
                        </a>
                    </>
                )}
                {job.prompt && (
                    <button
                        type="button"
                        className="cf-gallery-tile__overlay-btn"
                        onClick={(e) => { e.stopPropagation(); handleCopy(job); }}
                        data-testid={`gallery-copy-${job.id}`}
                        title="Copiar prompt"
                    >
                        <Copy size={13} />
                    </button>
                )}
                <button
                    type="button"
                    className="cf-gallery-tile__overlay-btn cf-gallery-tile__overlay-btn--danger"
                    onClick={(e) => { e.stopPropagation(); onDelete(job.id); }}
                    data-testid={`gallery-delete-${job.id}`}
                    title="Eliminar"
                >
                    <Trash2 size={13} />
                </button>
            </div>
            <div className="cf-gallery-tile__body">
                <GalleryJobTitle job={job} className="cf-gallery-tile__title" />
                <div className="cf-gallery-tile__meta">
                    <span className={`cf-gallery-tile__status-dot ${statusDotClass(job.status)}`} />
                    {job.type} · {job.status}
                    {jobContinuitySuffix(job) ? ` · ${jobContinuitySuffix(job)}` : ""}
                </div>
            </div>
        </div>
    );
}

function GalleryRow({ job, isActive, previewSrc, onSelect }) {
    const handleSelect = typeof onSelect === "function" ? onSelect : () => {};

    return (
        <button
            type="button"
            className={`cf-gallery-row${isActive ? " cf-gallery-row--active" : ""}`}
            onClick={() => handleSelect(job)}
            data-testid={`gallery-item-${job.id}`}
        >
            <div className="cf-gallery-row__thumb">
                {previewSrc ? (
                    isFlux ? (
                        <img src={previewSrc} alt="" />
                    ) : (
                        <video src={previewSrc} muted preload="metadata" playsInline />
                    )
                ) : null}
            </div>
            <div className="cf-gallery-row__copy">
                <GalleryJobTitle job={job} className="cf-gallery-row__title" />
                <div className="cf-gallery-row__meta">
                    {job.type} · {job.status}
                    {jobContinuitySuffix(job) ? ` · ${jobContinuitySuffix(job)}` : ""}
                </div>
            </div>
            <span className={`cf-gallery-tile__status-dot ${statusDotClass(job.status)}`} />
        </button>
    );
}

const CONTINUITY_FILTERS = [
    { id: "all", label: "Todos" },
    { id: "with", label: "Con continuidad" },
    { id: "without", label: "Sin continuidad" },
];

function GalleryGridLovable({ jobs, onDelete, onSelect, onCopyPrompt, selectedId }) {
    const [search, setSearch] = useState("");
    const [typeFilter, setTypeFilter] = useState("all");
    const [continuityFilter, setContinuityFilter] = useState("all");
    const [projectFilter, setProjectFilter] = useState(false);
    const [layout, setLayout] = useState("grid");
    const activeProject = getActiveProject();

    const continuityProfiles = useMemo(
        () => collectContinuityProfilesFromJobs(jobs),
        [jobs],
    );
    const showContinuityFilters = useMemo(
        () => jobs.length > 0 && (jobs.some(hasJobContinuity) || continuityProfiles.length > 0),
        [jobs, continuityProfiles.length],
    );

    const filtered = useMemo(() => {
        const q = search.trim().toLowerCase();
        const jobMap = projectFilter && activeProject ? loadJobProjectMap() : null;
        const projectIds = jobMap
            ? Object.entries(jobMap).filter(([, pid]) => pid === activeProject.id).map(([jid]) => jid)
            : null;
        return jobs.filter(j => {
            if (typeFilter === "foto" && j.type !== "flux_image") return false;
            if (typeFilter === "video" && j.type === "flux_image") return false;
            if (!matchesContinuityFilter(j, continuityFilter)) return false;
            if (projectIds && !projectIds.includes(String(j.id))) return false;
            if (!q) return true;
            const c = j.params?.continuity;
            const contHay = c
                ? `${c.profile_name || ""} ${c.profile_id || ""}`.toLowerCase()
                : "";
            const hay = `${displayJobTitle(j)} ${j.prompt || ""} ${j.type || ""} ${j.status || ""} ${contHay}`.toLowerCase();
            return hay.includes(q);
        });
    }, [jobs, search, typeFilter, continuityFilter, projectFilter, activeProject]);

    return (
        <div className="cf-gallery-lov" data-testid="gallery-panel-lov">
            <section className="cf-gallery-hero">
                <div className="cf-gallery-hero__inner">
                    <div className="cf-gallery-hero__copy">
                        <span className="cf-gallery-hero__eyebrow">Biblioteca · Historial</span>
                        <h1 className="cf-gallery-hero__title">
                            Todo lo que has <em>creado</em>
                        </h1>
                        <p className="cf-gallery-hero__sub">
                            Cada generación queda guardada con su receta. Filtra por tipo, abre cualquier obra y vuelve a su creador para iterar.
                        </p>
                    </div>
                    <div className="cf-gallery-hero__art" aria-hidden="true">
                        <img src={GALLERY_HERO_ART} alt="" />
                        <span className="cf-gallery-hero__halo" />
                    </div>
                </div>
            </section>

            {activeProject && (
                <div className="cf-gallery-toolbar" style={{ marginBottom: "0.35rem", flexWrap: "wrap" }}>
                    <span className="text-xs" style={{ color: "hsl(142 55% 62%)", display: "flex", alignItems: "center", gap: "0.35rem" }}>
                        <FolderOpen size={12} aria-hidden />
                        Proyecto activo: <strong>{activeProject.name}</strong>
                    </span>
                    <button
                        type="button"
                        className={`cf-gallery-filter${projectFilter ? " cf-gallery-filter--active" : ""}`}
                        onClick={() => setProjectFilter(f => !f)}
                        data-testid="gallery-project-filter"
                    >
                        <Tag size={11} className="inline mr-1" />
                        {projectFilter ? "Ver todos" : "Solo este proyecto"}
                    </button>
                </div>
            )}

            <div className="cf-gallery-toolbar">
                <div className="cf-gallery-search">
                    <Search size={14} />
                    <input
                        type="search"
                        placeholder="Buscar en historial…"
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                        data-testid="gallery-search"
                    />
                </div>
                <div className="cf-gallery-filters">
                    {TYPE_FILTERS.map(f => (
                        <button
                            key={f.id}
                            type="button"
                            className={`cf-gallery-filter${typeFilter === f.id ? " cf-gallery-filter--active" : ""}`}
                            onClick={() => setTypeFilter(f.id)}
                        >
                            {f.label}
                        </button>
                    ))}
                </div>
                {showContinuityFilters && (
                    <div
                        className="cf-gallery-filters cf-gallery-filters--continuity"
                        data-testid="gallery-continuity-filters"
                    >
                        <span className="cf-gallery-filters__label">Continuidad</span>
                        {CONTINUITY_FILTERS.map(f => (
                            <button
                                key={f.id}
                                type="button"
                                className={`cf-gallery-filter${continuityFilter === f.id ? " cf-gallery-filter--active" : ""}`}
                                onClick={() => setContinuityFilter(f.id)}
                                data-testid={`gallery-continuity-${f.id}`}
                            >
                                {f.label}
                            </button>
                        ))}
                        {continuityProfiles.map(p => (
                            <button
                                key={p.id}
                                type="button"
                                className={`cf-gallery-filter cf-gallery-filter--profile${continuityFilter === p.id ? " cf-gallery-filter--active" : ""}`}
                                onClick={() => setContinuityFilter(p.id)}
                                data-testid={`gallery-continuity-profile-${p.id}`}
                                title={p.name}
                            >
                                {p.name.length > 22 ? `${p.name.slice(0, 22)}…` : p.name}
                            </button>
                        ))}
                    </div>
                )}
                <div className="cf-gallery-view-toggle">
                    <button
                        type="button"
                        className={`cf-gallery-view-btn${layout === "grid" ? " cf-gallery-view-btn--active" : ""}`}
                        onClick={() => setLayout("grid")}
                        title="Vista cuadrícula"
                    >
                        <Grid3x3 size={13} />
                    </button>
                    <button
                        type="button"
                        className={`cf-gallery-view-btn${layout === "list" ? " cf-gallery-view-btn--active" : ""}`}
                        onClick={() => setLayout("list")}
                        title="Vista lista"
                    >
                        <List size={13} />
                    </button>
                </div>
            </div>

            <div className="cf-gallery-rule">
                <div className="cf-gallery-rule__title">Tu historial</div>
                <div className="cf-gallery-rule__count">
                    {String(filtered.length).padStart(2, "0")} OBRAS
                </div>
                <div className="cf-gallery-rule__line" />
            </div>

            {!filtered.length ? (
                <div className="cf-gallery-empty" data-testid="gallery-empty">
                    {jobs.length
                        ? "Ningún resultado coincide con la búsqueda o el filtro."
                        : "Los vídeos e imágenes (FLUX) aparecerán aquí."}
                </div>
            ) : layout === "grid" ? (
                <div className="cf-gallery-grid" data-testid="gallery-grid">
                    {filtered.map(j => {
                        const url = absUrl(j.video_url);
                        const thumb = absUrl(j.thumbnail_url);
                        const isFlux = j.type === "flux_image";
                        const previewSrc = isFlux && thumb ? thumb : url || thumb;
                        return (
                            <GalleryTile
                                key={j.id}
                                job={j}
                                isActive={j.id === selectedId}
                                previewSrc={previewSrc}
                                isFlux={isFlux}
                                onSelect={onSelect}
                                onDelete={onDelete}
                                onCopyPrompt={onCopyPrompt}
                            />
                        );
                    })}
                </div>
            ) : (
                <div className="cf-gallery-list" data-testid="gallery-list">
                    {filtered.map(j => {
                        const url = absUrl(j.video_url);
                        const thumb = absUrl(j.thumbnail_url);
                        const isFlux = j.type === "flux_image";
                        const previewSrc = isFlux && thumb ? thumb : url || thumb;
                        return (
                            <GalleryRow
                                key={j.id}
                                job={j}
                                isActive={j.id === selectedId}
                                previewSrc={previewSrc}
                                isFlux={isFlux}
                                onSelect={onSelect}
                                onDelete={onDelete}
                                onCopyPrompt={onCopyPrompt}
                            />
                        );
                    })}
                </div>
            )}
        </div>
    );
}

export default function Gallery({ jobs, onDelete, onSelect, onCopyPrompt, selectedId, variant = "strip" }) {
    const grid = variant === "grid";

    if (grid) {
        return (
            <GalleryGridLovable
                jobs={jobs}
                onDelete={onDelete}
                onSelect={onSelect}
                onCopyPrompt={onCopyPrompt}
                selectedId={selectedId}
            />
        );
    }

    const handleSelect = typeof onSelect === "function" ? onSelect : () => {};
    const handleCopy = typeof onCopyPrompt === "function" ? onCopyPrompt : () => {};

    if (!jobs.length) {
        return (
            <div className="px-5 py-3 text-xs" style={{ color: "var(--text-faint)" }} data-testid="gallery-empty">
                Los vídeos e imágenes (FLUX) aparecerán aquí.
            </div>
        );
    }

    return (
        <div
            className="flex gap-3 px-5 py-4 overflow-x-auto"
            data-testid="gallery-strip"
        >
            {jobs.map((j) => {
                const url = absUrl(j.video_url);
                const thumb = absUrl(j.thumbnail_url);
                const isFlux = j.type === "flux_image";
                const previewSrc = isFlux && thumb ? thumb : url || thumb;
                const isActive = j.id === selectedId;
                return (
                    <div
                        key={j.id}
                        className="relative group overflow-hidden transition-all flex-shrink-0 rounded-lg"
                        style={{
                            width: 180,
                            height: 110,
                            background: "var(--surface-2)",
                            border: `1px solid ${isActive ? "var(--text)" : "var(--border)"}`,
                            cursor: "pointer",
                        }}
                        onClick={() => handleSelect(j)}
                        data-testid={`gallery-item-${j.id}`}
                    >
                        {previewSrc ? (
                            isFlux ? (
                                <img src={previewSrc} alt="" className="w-full h-full min-h-[120px] object-cover" />
                            ) : (
                                <video src={previewSrc} muted preload="metadata" playsInline className="w-full h-full min-h-[120px] object-cover" />
                            )
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-xs" style={{ color: "var(--text-faint)" }}>
                                {j.status === "running" ? `${j.progress}%` : j.status}
                            </div>
                        )}

                        <div
                            className="absolute inset-0 flex items-center justify-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                            style={{ background: "rgba(0,0,0,0.65)" }}
                        >
                            {previewSrc && (
                                <>
                                    <button
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        onClick={(e) => { e.stopPropagation(); handleSelect(j); }}
                                        data-testid={`gallery-play-${j.id}`}
                                        title="Ver"
                                    >
                                        <Play size={13} />
                                    </button>
                                    <a
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        href={previewSrc}
                                        download
                                        onClick={(e) => e.stopPropagation()}
                                        data-testid={`gallery-download-${j.id}`}
                                        title="Descargar"
                                    >
                                        <Download size={13} />
                                    </a>
                                </>
                            )}
                            {j.prompt && (
                                <button
                                    className="btn btn-ghost"
                                    style={{ padding: "0.35rem" }}
                                    onClick={(e) => { e.stopPropagation(); handleCopy(j); }}
                                    data-testid={`gallery-copy-${j.id}`}
                                    title="Copiar prompt"
                                >
                                    <Copy size={13} />
                                </button>
                            )}
                            <button
                                className="btn btn-ghost"
                                style={{ padding: "0.35rem", color: "var(--err)" }}
                                onClick={(e) => { e.stopPropagation(); onDelete(j.id); }}
                                data-testid={`gallery-delete-${j.id}`}
                                title="Eliminar"
                            >
                                <Trash2 size={13} />
                            </button>
                        </div>

                        <div
                            className="absolute top-1 left-1 px-1.5 py-0.5 rounded text-[9px] font-mono uppercase tracking-wider"
                            style={{
                                background: "rgba(0,0,0,0.65)",
                                color: j.status === "completed" ? "var(--local)" : j.status === "failed" ? "var(--err)" : "var(--proc)",
                            }}
                        >
                            {j.type} · {j.status}
                        </div>
                    </div>
                );
            })}
        </div>
    );
}
