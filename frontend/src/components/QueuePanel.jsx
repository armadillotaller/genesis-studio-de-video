import { useCallback, useEffect, useMemo, useState } from "react";
import {
    Copy, Cpu, ExternalLink, FolderOpen, History, Layers, Loader2, Pause, RefreshCw,
    RotateCw, ScrollText, Tag, Trash2, X, Zap,
} from "lucide-react";
import { api } from "../lib/api";
import { formatJobFailure } from "../lib/apiErrors";
import { displayJobTitle, jobContinuitySuffix } from "../lib/jobDisplay";
import { formatDurationSec, formatVramLine, jobElapsedSec, vramTone } from "../lib/queueDashboard";
import { useResourcePoll } from "../lib/useResourcePoll";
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
    { id: "foto", label: "Foto", types: ["flux_image", "photo", "klein_edit"] },
    { id: "video", label: "Vídeo", types: ["i2v", "t2v", "extend", "motion"] },
    { id: "upscale", label: "Upscale", types: ["upscale"] },
    { id: "evolution", label: "Espejo edad", types: ["character_evolution", "character_evolution_video"] },
    { id: "sculptor", label: "Escultor", types: ["sculptor"] },
    { id: "training", label: "Training", types: ["lora", "training", "lora_train"] },
];

const FUTURE_ACTIONS = [
    { id: "pause", label: "Pausar cola", icon: Pause },
    { id: "retry", label: "Reintentar", icon: RotateCw },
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
    if (isRunningStatus(job.status)) {
        const elapsed = jobElapsedSec(job);
        return elapsed ? `${formatDurationSec(elapsed)} en curso` : "";
    }
    const start = job.created_at || job.started_at;
    const end = job.completed_at || job.updated_at;
    if (!start || !end) return "";
    try {
        const ms = new Date(end) - new Date(start);
        if (!Number.isFinite(ms) || ms < 0) return "";
        return formatDurationSec(Math.round(ms / 1000));
    } catch {
        return "";
    }
}

function statusLabel(status) {
    const s = normalizeStatus(status);
    if (isRunningStatus(status)) return s === "queued" ? "En cola" : "En curso";
    if (isCompletedStatus(status)) return "Completado";
    if (isFailedStatus(status)) return "Fallido";
    if (s === "cancelled") return "Cancelado";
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
        motion: "Movimiento",
        upscale: "Upscale",
        character_evolution: "Espejo edad",
        character_evolution_video: "Espejo vídeo",
        sculptor: "Escultor",
        klein_edit: "Tu foto + texto",
        lora: "LoRA",
        training: "Training",
    };
    return map[key] || key.replace(/_/g, " ");
}

export default function QueuePanel({ onNavigate, onOpenJob, onRefreshParent, onCopyPrompt }) {
    const [jobs, setJobs] = useState([]);
    const [dashboard, setDashboard] = useState(null);
    const [loading, setLoading] = useState(true);
    const [motorBusy, setMotorBusy] = useState("");
    const [cancelling, setCancelling] = useState("");
    const [statusFilter, setStatusFilter] = useState("all");
    const [typeFilter, setTypeFilter] = useState("all");
    const [projectFilter, setProjectFilter] = useState(false);
    const [, tick] = useState(0);
    const [, clock] = useState(0);
    const bumpProject = () => tick(n => n + 1);

    const activeProject = getActiveProject();

    const applyDashboard = useCallback((data) => {
        setDashboard(data);
        setJobs(Array.isArray(data?.jobs) ? data.jobs : []);
        onRefreshParent?.();
        setLoading(false);
    }, [onRefreshParent]);

    const [pollKey, setPollKey] = useState(0);

    useResourcePoll("/queue/dashboard?limit=40", {
        intervalMs: 4000,
        resetKey: pollKey,
        stopOnTerminal: false,
        isTerminal: () => false,
        onUpdate: applyDashboard,
        onError: () => setLoading(false),
    });

    useEffect(() => {
        const hasRunning = jobs.some((j) => isRunningStatus(j.status));
        if (!hasRunning) return undefined;
        const t = setInterval(() => clock((n) => n + 1), 1000);
        return () => clearInterval(t);
    }, [jobs, clock]);

    const refresh = useCallback(() => {
        setLoading(true);
        setPollKey((n) => n + 1);
    }, []);

    async function cancelJob(job) {
        if (!window.confirm(`¿Cancelar «${displayJobTitle(job)}»? Lo que lleve hecho se pierde.`)) return;
        setCancelling(job.id);
        try {
            await api.post(`/jobs/${job.id}/cancel`);
        } catch (e) {
            console.error("[QUEUE] cancel", job.id, e);
        } finally {
            setCancelling("");
            refresh();
        }
    }

    async function runMotorAction(action) {
        setMotorBusy(action);
        try {
            if (action === "free-vram") await api.post("/queue/free-vram");
            if (action === "interrupt") await api.post("/queue/interrupt-comfy");
            refresh();
        } catch (e) {
            console.error("[QUEUE] motor action", action, e);
        } finally {
            setMotorBusy("");
        }
    }

    const stats = useMemo(() => ({
        running: dashboard?.summary?.jobs_running ?? jobs.filter((j) => isRunningStatus(j.status)).length,
        completed: dashboard?.summary?.jobs_completed_recent ?? jobs.filter((j) => isCompletedStatus(j.status)).length,
        failed: dashboard?.summary?.jobs_failed_recent ?? jobs.filter((j) => isFailedStatus(j.status)).length,
        total: jobs.length,
        stale: dashboard?.summary?.stale_suspects ?? 0,
        avgDuration: dashboard?.summary?.avg_duration_sec,
    }), [jobs, dashboard]);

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
    }, [jobs, statusFilter, typeFilter, projectFilter, tick, clock]);

    const motor = dashboard?.comfyui;
    const genesisQ = dashboard?.genesis_queue;
    const worker = dashboard?.comfyui_worker;
    const vram = motor?.vram;
    const comfyQ = motor?.queue;
    const vramUsed = vram?.vram_used_pct;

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
                    <button type="button" className="cf-queue-btn" onClick={refresh} disabled={loading}>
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

            <section className="cf-queue-motor" data-testid="queue-motor-strip">
                <div className="cf-queue-motor__head">
                    <Cpu size={16} aria-hidden />
                    <span>Motor GPU · actualización cada 4 s</span>
                    {motor?.reachable ? (
                        <span className="cf-queue-motor__pill" data-tone="ok">ComfyUI conectado</span>
                    ) : (
                        <span className="cf-queue-motor__pill" data-tone="danger">ComfyUI apagado</span>
                    )}
                </div>
                <div className="cf-queue-motor__grid">
                    <div className="cf-queue-motor__cell">
                        <span className="cf-queue-motor__label">Cola Génesis</span>
                        <strong>
                            {genesisQ?.active_slots ?? 0}/{genesisQ?.max_concurrent ?? 1} activos
                            {(genesisQ?.waiting ?? 0) > 0 ? ` · ${genesisQ.waiting} esperando` : ""}
                        </strong>
                    </div>
                    <div className="cf-queue-motor__cell">
                        <span className="cf-queue-motor__label">Cola ComfyUI</span>
                        <strong>
                            {comfyQ?.running ?? 0} en curso · {comfyQ?.pending ?? 0} pendientes
                        </strong>
                    </div>
                    <div className="cf-queue-motor__cell">
                        <span className="cf-queue-motor__label">Worker ComfyUI</span>
                        <strong data-testid="queue-worker-status">
                            {!worker?.enabled
                                ? "Desactivado"
                                : worker?.busy
                                    ? `Ocupado · ${worker.current_job_type || "job"}`
                                    : `${worker?.queue_depth ?? 0} en cola · ${worker?.processed ?? 0} ok`}
                        </strong>
                        {(worker?.retried ?? 0) > 0 && (
                            <span className="text-[10px] opacity-80">{worker.retried} reintentos</span>
                        )}
                    </div>
                    <div className="cf-queue-motor__cell cf-queue-motor__cell--vram">
                        <span className="cf-queue-motor__label">VRAM</span>
                        <strong>{formatVramLine(vram)}</strong>
                        {vramUsed != null && (
                            <div className="cf-queue-vram-bar" data-tone={vramTone(vramUsed)}>
                                <div className="cf-queue-vram-bar__fill" style={{ width: `${vramUsed}%` }} />
                            </div>
                        )}
                    </div>
                    {stats.avgDuration != null && (
                        <div className="cf-queue-motor__cell">
                            <span className="cf-queue-motor__label">Media completados</span>
                            <strong>{formatDurationSec(stats.avgDuration)}</strong>
                        </div>
                    )}
                </div>
                {stats.stale > 0 && (
                    <p className="cf-queue-motor__warn" data-testid="queue-stale-warning">
                        <Zap size={13} aria-hidden />
                        {stats.stale} trabajo(s) llevan mucho sin actualizar — prueba «Interrumpir ComfyUI» o reinicia con Abrir-Génesis.bat.
                    </p>
                )}
                {(dashboard?.age_mirror_batches?.length ?? 0) > 0 && (
                    <div className="cf-queue-batches" data-testid="queue-age-mirror-batches">
                        <span className="cf-queue-motor__label">Series espejo de edad</span>
                        {dashboard.age_mirror_batches.map((b) => (
                            <button
                                key={b.id}
                                type="button"
                                className="cf-queue-chip"
                                onClick={() => onNavigate?.("character_evolution")}
                                title={b.title}
                            >
                                {b.title || b.id?.slice(0, 8)} — {b.done ?? 0}/{b.total ?? "?"} · {b.status}
                            </button>
                        ))}
                    </div>
                )}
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
                <span className="cf-queue-future__label">Control motor</span>
                <button
                    type="button"
                    className="cf-queue-chip"
                    disabled={!motor?.reachable || motorBusy === "interrupt"}
                    onClick={() => runMotorAction("interrupt")}
                    title="Detiene el workflow actual en ComfyUI"
                    data-testid="queue-interrupt-comfy"
                >
                    {motorBusy === "interrupt" ? <Loader2 size={11} className="cf-queue-spin" /> : <X size={11} />}
                    Interrumpir ComfyUI
                </button>
                <button
                    type="button"
                    className="cf-queue-chip"
                    disabled={!motor?.reachable || motorBusy === "free-vram"}
                    onClick={() => runMotorAction("free-vram")}
                    title="Descarga modelos y libera VRAM"
                    data-testid="queue-free-vram"
                >
                    {motorBusy === "free-vram" ? <Loader2 size={11} className="cf-queue-spin" /> : <Zap size={11} />}
                    Liberar VRAM
                </button>
                {FUTURE_ACTIONS.map(({ id, label, icon: Icon }) => (
                    <button
                        key={id}
                        type="button"
                        className="cf-queue-chip"
                        disabled
                        title="Próximamente — requiere API de cancelación por job"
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
                                            ? ` · ${(job.error || job.message || "").slice(0, 80)}`
                                            : ""}
                                        {jobContinuitySuffix(job) ? ` · ${jobContinuitySuffix(job)}` : ""}
                                    </p>
                                    {job.prompt && (
                                        <p className="cf-queue-row__prompt" title={job.prompt}>
                                            {job.prompt}
                                        </p>
                                    )}
                                    {isRunningStatus(job.status) && job.progress > 0 && (
                                        <div className="cf-queue-progress" data-testid={`queue-progress-${job.id}`}>
                                            <div
                                                className="cf-queue-progress__fill"
                                                style={{ width: `${Math.min(100, job.progress)}%` }}
                                            />
                                            <span className="cf-queue-progress__label">{job.progress}%</span>
                                        </div>
                                    )}
                                    {job.stage && isRunningStatus(job.status) && (
                                        <p className="cf-queue-row__stage">{job.stage}{job.message ? ` — ${job.message}` : ""}</p>
                                    )}
                                    {job.message && isFailedStatus(job.status) && (
                                        <p className="cf-queue-row__prompt" style={{ color: "hsl(0 70% 62%)" }}>
                                            {formatJobFailure(job)}
                                        </p>
                                    )}
                                </div>
                                <div className="cf-queue-row__actions">
                                    {isRunningStatus(job.status) && (
                                        <button
                                            type="button"
                                            className="cf-queue-btn"
                                            onClick={() => cancelJob(job)}
                                            disabled={cancelling === job.id}
                                            title="Para este trabajo y lo quita de la cola"
                                            data-testid={`queue-cancel-${job.id}`}
                                        >
                                            {cancelling === job.id ? <Loader2 size={12} className="cf-queue-spin" /> : <X size={12} aria-hidden />}
                                            Cancelar
                                        </button>
                                    )}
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
