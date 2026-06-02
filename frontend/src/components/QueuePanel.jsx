import { useCallback, useEffect, useMemo, useState } from "react";
import {
    Copy, ExternalLink, FolderOpen, History, Layers, Loader2, Pause, RefreshCw,
    RotateCw, ScrollText, Tag, Trash2, X,
} from "lucide-react";
import { api } from "../lib/api";
import { displayJobTitle, jobContinuitySuffix } from "../lib/jobDisplay";
import { getActiveProject } from "../lib/projectsStore";
import { assignJobsToProject, getJobProject, loadJobProjectMap } from "../lib/jobProjectStore";
import { getJobAssetUrl } from "./ExportStudioPanel";
import "./queue-lovable.css";

const STATUS_FILTERS = [
    { id: "all", label: "Todos" },
    { id: "running", label: "En curso" },
    { id: "completed", label: "Completados" },
    { id: "failed", label: "Fallidos" },
];

const TYPE_FILTERS = [
    { id: "all", label: "Todos tipos", types: null },
    { id: "foto", label: "Foto", types: ["flux_image", "photo"] },
    { id: "video", label: "Vídeo", types: ["i2v", "t2v", "extend"] },
    { id: "upscale", label: "Upscale", types: ["upscale"] },
    { id: "sculptor", label: "Escultor", types: ["sculptor"] },
    { id: "training", label: "Training", types: ["lora", "training", "lora_train"] },
];

const FUTURE_ACTIONS = [
    { id: "pause", label: "Pausar cola", icon: Pause },
    { id: "retry", label: "Reintentar", icon: RotateCw },
    { id: "cancel", label: "Cancelar", icon: X },
    { id: "clear", label: "Limpiar cola", icon: Trash2 },
];

function normalizeStatus(status) {
    const s = String(status || "").toLowerCase();
    return s === "done" ? "completed" : s;
}

function isRunningStatus(status) {
    const s = normalizeStatus(status);
    return s === "running" || s === "queued" || s === "starting";
}

function isCompletedStatus(status) {
    const s = normalizeStatus(status);
    return s === "completed";
}

function isFailedStatus(status) {
    return normalizeStatus(status) === "failed";
}

function formatJobDate(iso) {
    if (!iso) return "—";
    try {
        return new Date(iso).toLocaleString(undefined, {
            dateStyle: "short",
            timeStyle: "short",
        });
    } catch {
        return String(iso).slice(0, 16);
    }
}

function jobDurationLabel(job) {
    const start = job.created_at || job.started_at;
    const end = job.completed_at || job.updated_at;
    if (!start || !end) return "";
    try {
        const ms = new Date(end) - new Date(start);
        if (!Number.isFinite(ms) || ms < 0) return "";
        const sec = Math.round(ms / 1000);
        if (sec < 60) return `${sec}s`;
        const min = Math.floor(sec / 60);
        return `${min}m ${sec % 60}s`;
    } catch {
        return "";
    }
}

function statusLabel(status) {
    const s = normalizeStatus(status);
    if (isRunningStatus(status)) return s === "queued" ? "En cola" : "En curso";
    if (isCompletedStatus(status)) return "Completado";
    if (isFailedStatus(status)) return "Fallido";
    return s || "—";
}

function typeLabel(type) {
    const key = String(type || "job");
    const map = {
        flux_image: "Foto",
        photo: "Foto",
        i2v: "I2V",
        t2v: "T2V",
        extend: "Extend",
        upscale: "Upscale",
        sculptor: "Escultor",
        lora: "LoRA",
        training: "Training",
    };
    return map[key] || key.replace(/_/g, " ");
}

export default function QueuePanel({ onNavigate, onOpenJob, onRefreshParent, onCopyPrompt }) {
    const [jobs, setJobs] = useState([]);
    const [loading, setLoading] = useState(false);
    const [statusFilter, setStatusFilter] = useState("all");
    const [typeFilter, setTypeFilter] = useState("all");
    const [projectFilter, setProjectFilter] = useState(false);
    const [, tick] = useState(0);
    const bumpProject = () => tick(n => n + 1);

    const activeProject = getActiveProject();

    const loadJobs = useCallback(async () => {
        setLoading(true);
        try {
            const r = await api.get("/jobs?limit=40");
            setJobs(Array.isArray(r.data) ? r.data : []);
            onRefreshParent?.();
        } catch {
            setJobs([]);
        } finally {
            setLoading(false);
        }
    }, [onRefreshParent]);

    useEffect(() => {
        loadJobs();
    }, [loadJobs]);

    const stats = useMemo(() => ({
        running: jobs.filter((j) => isRunningStatus(j.status)).length,
        completed: jobs.filter((j) => isCompletedStatus(j.status)).length,
        failed: jobs.filter((j) => isFailedStatus(j.status)).length,
        total: jobs.length,
    }), [jobs]);

    const filtered = useMemo(() => {
        const typeDef = TYPE_FILTERS.find((f) => f.id === typeFilter);
        const map = projectFilter && activeProject ? loadJobProjectMap() : null;
        return jobs.filter((job) => {
            if (statusFilter === "running" && !isRunningStatus(job.status)) return false;
            if (statusFilter === "completed" && !isCompletedStatus(job.status)) return false;
            if (statusFilter === "failed" && !isFailedStatus(job.status)) return false;
            if (typeDef?.types && !typeDef.types.includes(job.type)) return false;
            if (map) {
                const pid = map[String(job.id)];
                if (pid !== activeProject.id) return false;
            }
            return true;
        });
    // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [jobs, statusFilter, typeFilter, projectFilter, tick]);

    function copyPrompt(job) {
        if (typeof onCopyPrompt === "function") {
            onCopyPrompt(job);
            return;
        }
        const text = job.prompt || "";
        if (text) navigator.clipboard?.writeText(text);
    }

    function copyMetadata(job) {
        const payload = {
            id: job.id,
            type: job.type,
            status: job.status,
            stage: job.stage || "",
            prompt: job.prompt || "",
            engine: job.engine || "",
            created_at: job.created_at || null,
            asset_url: getJobAssetUrl(job) || "",
        };
        navigator.clipboard?.writeText(JSON.stringify(payload, null, 2));
    }

    function openResult(job) {
        const asset = getJobAssetUrl(job);
        if (asset && isCompletedStatus(job.status)) {
            window.open(asset, "_blank", "noopener,noreferrer");
            return;
        }
        onOpenJob?.(job);
    }

    function assignVisibleToProject() {
        if (!activeProject) return;
        const ids = filtered.map(j => j.id);
        assignJobsToProject(ids, activeProject.id);
        bumpProject();
    }

    return (
        <div className="cf-queue-lov" data-testid="page-queue">
            <section className="cf-queue-hero">
                <p className="cf-queue-hero__eyebrow">Sistema · Cola de motores</p>
                <h1 className="cf-queue-hero__title">Monitor local de trabajos</h1>
                <p className="cf-queue-hero__sub">
                    Vista operativa sobre los jobs ya registrados en el estudio: estado, tipo,
                    fecha y acceso rápido a resultados, historial y exportación.
                </p>
                {activeProject ? (
                    <p className="text-xs mt-1" style={{ color: "hsl(142 55% 62%)" }} data-testid="queue-active-project">
                        <FolderOpen size={11} className="inline mr-1" aria-hidden />
                        Proyecto activo: <strong>{activeProject.name}</strong>
                        <button
                            type="button"
                            className="cf-queue-chip"
                            style={{ marginLeft: "0.5rem" }}
                            data-active={projectFilter ? "true" : undefined}
                            onClick={() => setProjectFilter(f => !f)}
                        >
                            {projectFilter ? "Todos los jobs" : "Solo este proyecto"}
                        </button>
                    </p>
                ) : (
                    <p className="text-xs mt-1" style={{ color: "hsl(var(--lov-muted))" }}>
                        Sin proyecto activo — ve a Proyectos para activar uno.
                    </p>
                )}
                <div className="cf-queue-links" style={{ marginTop: "0.85rem" }}>
                    <button type="button" className="cf-queue-btn" onClick={() => onNavigate?.("gallery")}>
                        <History size={13} aria-hidden />
                        Abrir Gallery
                    </button>
                    <button type="button" className="cf-queue-btn" onClick={() => onNavigate?.("export_studio")}>
                        <Layers size={13} aria-hidden />
                        Export Studio
                    </button>
                    <button type="button" className="cf-queue-btn" onClick={loadJobs} disabled={loading}>
                        {loading ? <Loader2 size={13} className="cf-queue-spin" aria-hidden /> : <RefreshCw size={13} aria-hidden />}
                        Refrescar
                    </button>
                    {activeProject && (
                        <button type="button" className="cf-queue-btn" onClick={assignVisibleToProject} title={`Asignar ${filtered.length} jobs visibles al proyecto activo`}>
                            <Tag size={13} aria-hidden />
                            Asignar visibles a «{activeProject.name}»
                        </button>
                    )}
                </div>
            </section>

            <div className="cf-queue-stats">
                <div className="cf-queue-stat" data-tone="accent">
                    <div className="cf-queue-stat__n">{stats.running}</div>
                    <div className="cf-queue-stat__l">En curso</div>
                </div>
                <div className="cf-queue-stat">
                    <div className="cf-queue-stat__n">{stats.completed}</div>
                    <div className="cf-queue-stat__l">Completados</div>
                </div>
                <div className="cf-queue-stat" data-tone="danger">
                    <div className="cf-queue-stat__n">{stats.failed}</div>
                    <div className="cf-queue-stat__l">Fallidos</div>
                </div>
                <div className="cf-queue-stat">
                    <div className="cf-queue-stat__n">{stats.total}</div>
                    <div className="cf-queue-stat__l">Total</div>
                </div>
            </div>

            <div className="cf-queue-future">
                <span className="cf-queue-future__label">Control remoto · no disponible (sin API de cancelación)</span>
                {FUTURE_ACTIONS.map(({ id, label, icon: Icon }) => (
                    <button
                        key={id}
                        type="button"
                        className="cf-queue-chip"
                        disabled
                        title="Requiere endpoint backend futuro — no implementado aún"
                    >
                        <Icon size={11} aria-hidden />
                        {label}
                    </button>
                ))}
            </div>

            <div className="cf-queue-toolbar">
                <span className="cf-queue-toolbar__label">Estado</span>
                {STATUS_FILTERS.map((f) => (
                    <button
                        key={f.id}
                        type="button"
                        className="cf-queue-chip"
                        data-active={statusFilter === f.id ? "true" : undefined}
                        onClick={() => setStatusFilter(f.id)}
                    >
                        {f.label}
                    </button>
                ))}
            </div>

            <div className="cf-queue-toolbar">
                <span className="cf-queue-toolbar__label">Tipo</span>
                {TYPE_FILTERS.map((f) => (
                    <button
                        key={f.id}
                        type="button"
                        className="cf-queue-chip"
                        data-active={typeFilter === f.id ? "true" : undefined}
                        onClick={() => setTypeFilter(f.id)}
                    >
                        {f.label}
                    </button>
                ))}
            </div>

            <div className="cf-queue-list">
                {filtered.length === 0 ? (
                    <p className="cf-queue-empty">
                        {loading ? "Cargando trabajos…" : "No hay trabajos para este filtro."}
                    </p>
                ) : (
                    filtered.map((job) => {
                        const st = normalizeStatus(job.status);
                        const asset = getJobAssetUrl(job);
                        const jobProjectId = getJobProject(job.id);
                        const isInActive = activeProject && jobProjectId === activeProject.id;
                        return (
                            <article key={job.id} className="cf-queue-row" data-testid={`queue-job-${job.id}`}>
                                <div className="cf-queue-row__main">
                                    <p className="cf-queue-row__title">
                                        {displayJobTitle(job)}
                                        {isInActive && (
                                            <span style={{ marginLeft: "0.4rem", fontSize: 10, color: "hsl(142 55% 62%)" }} title={`Proyecto: ${activeProject.name}`}>
                                                <FolderOpen size={10} className="inline" /> {activeProject.name}
                                            </span>
                                        )}
                                        {!jobProjectId && activeProject && (
                                            <button
                                                type="button"
                                                className="cf-queue-chip"
                                                style={{ marginLeft: "0.4rem", fontSize: 10, padding: "0 0.35rem" }}
                                                onClick={() => { assignJobsToProject([job.id], activeProject.id); bumpProject(); }}
                                                title={`Asignar a «${activeProject.name}»`}
                                            >
                                                <Tag size={9} className="inline" /> asignar
                                            </button>
                                        )}
                                    </p>
                                    <p className="cf-queue-row__meta">
                                        <span
                                            className="cf-queue-badge"
                                            data-status={isRunningStatus(job.status) ? "running" : st}
                                        >
                                            {statusLabel(job.status)}
                                        </span>
                                        {typeLabel(job.type)}
                                        {" · "}
                                        {formatJobDate(job.created_at)}
                                        {jobDurationLabel(job) ? ` · ${jobDurationLabel(job)}` : ""}
                                        {job.engine ? ` · ${job.engine}` : ""}
                                        {(job.error || job.message) && isFailedStatus(job.status)
                                            ? ` · ${(job.error || job.message).slice(0, 80)}`
                                            : ""}
                                        {jobContinuitySuffix(job) ? ` · ${jobContinuitySuffix(job)}` : ""}
                                    </p>
                                    {job.prompt && (
                                        <p className="cf-queue-row__prompt" title={job.prompt}>
                                            {job.prompt}
                                        </p>
                                    )}
                                    {job.message && isFailedStatus(job.status) && (
                                        <p className="cf-queue-row__prompt" style={{ color: "hsl(0 70% 62%)" }}>
                                            {job.message}
                                        </p>
                                    )}
                                </div>
                                <div className="cf-queue-row__actions">
                                    <button
                                        type="button"
                                        className="cf-queue-btn"
                                        onClick={() => openResult(job)}
                                        disabled={!asset && !onOpenJob}
                                        title={asset ? "Abrir resultado" : "Ver en Gallery"}
                                    >
                                        <ExternalLink size={12} aria-hidden />
                                        Ver
                                    </button>
                                    <button
                                        type="button"
                                        className="cf-queue-btn"
                                        onClick={() => onNavigate?.("export_studio")}
                                    >
                                        <Layers size={12} aria-hidden />
                                        Export
                                    </button>
                                    <button type="button" className="cf-queue-btn" onClick={() => copyPrompt(job)}>
                                        <Copy size={12} aria-hidden />
                                        Prompt
                                    </button>
                                    <button type="button" className="cf-queue-btn" onClick={() => copyMetadata(job)}>
                                        <ScrollText size={12} aria-hidden />
                                        Meta
                                    </button>
                                </div>
                            </article>
                        );
                    })
                )}
            </div>
        </div>
    );
}
