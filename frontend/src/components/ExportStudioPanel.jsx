import { useMemo, useState } from "react";
import {
    Archive, Copy, Download, ExternalLink, FileImage, FolderOpen, Layers, Package, ScrollText, Sparkles, Tag,
} from "lucide-react";
import { absUrl, isPlayableVideoUrl, shouldShowJobInHistory } from "../lib/api";
import {
    buildContinuityExportPayload,
    displayJobTitle,
    hasJobContinuity,
    jobContinuitySuffix,
} from "../lib/jobDisplay";
import { getActiveProject } from "../lib/projectsStore";
import { loadJobProjectMap } from "../lib/jobProjectStore";
import { downloadProjectZip } from "../lib/projectExportZip";
import "./export-lovable.css";

const PRO_ACTIONS = [
    { id: "json", label: "JSON metadatos", icon: ScrollText, real: true, hint: "Copiar JSON por job (botón Metadatos)" },
    { id: "paths", label: "Rutas de archivo", icon: ExternalLink, real: true, hint: "Abrir / descargar asset" },
    { id: "zip", label: "ZIP binario", icon: Archive, real: true, hint: "ZIP del proyecto activo (botón en cabecera)" },
    { id: "lightroom", label: "Lightroom", icon: FileImage, real: false },
    { id: "captureone", label: "Capture One", icon: FileImage, real: false },
    { id: "davinci", label: "DaVinci Resolve", icon: Layers, real: false },
    { id: "psd", label: "PSD capas", icon: FileImage, real: false },
    { id: "tiff16", label: "TIFF 16-bit", icon: FileImage, real: false },
    { id: "icc", label: "Perfil ICC", icon: Layers, real: false },
    { id: "fineart", label: "Fine Art Print", icon: Package, real: false },
];

function isCompletedJob(job) {
    const st = String(job?.status || "").toLowerCase();
    return st === "completed" || st === "done";
}

export function getJobAssetUrl(job) {
    if (!job) return "";
    const isFlux = job.type === "flux_image";
    const thumb = absUrl(job.thumbnail_url);
    const video = absUrl(job.video_url);
    const image = absUrl(job.image_url);
    if (isFlux && thumb) return thumb;
    if (video && isPlayableVideoUrl(job.video_url)) return video;
    if (image) return image;
    return thumb || video || image;
}

export function isExportableJob(job) {
    if (!shouldShowJobInHistory(job)) return false;
    if (!isCompletedJob(job)) return false;
    return Boolean(getJobAssetUrl(job));
}

function jobMetaLine(job) {
    const parts = [job.type, job.status];
    const cont = jobContinuitySuffix(job);
    if (cont) parts.push(cont);
    if (job.created_at) parts.push(String(job.created_at).slice(0, 10));
    return parts.filter(Boolean).join(" · ");
}

/** Genera y descarga paquete JSON del proyecto (no ZIP binario). */
function downloadProjectBundle(project, jobs, jobMap) {
    const projectIds = Object.entries(jobMap)
        .filter(([, pid]) => pid === project.id)
        .map(([jid]) => jid);
    const tagged = jobs.filter(j => projectIds.includes(String(j.id)));
    const untagged = jobs.filter(j => !jobMap[String(j.id)]);
    const allJobs = tagged.length > 0 ? tagged : jobs;
    const warnings = [];
    if (tagged.length === 0) {
        warnings.push("No hay jobs asignados a este proyecto. Se incluyen todos los jobs disponibles.");
    }
    const manifest = {
        generated_at: new Date().toISOString(),
        project: { id: project.id, name: project.name, type: project.type, note: project.note || "" },
        job_count: allJobs.length,
        warnings,
        jobs: allJobs.map(job => ({
            id: job.id,
            type: job.type,
            status: job.status,
            prompt: job.prompt || "",
            created_at: job.created_at || null,
            asset_url: getJobAssetUrl(job) || null,
            video_url: job.video_url || null,
            image_url: job.image_url || null,
            thumbnail_url: job.thumbnail_url || null,
            engine: job.engine || null,
        })),
    };
    const blob = new Blob([JSON.stringify(manifest, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `genesis-proyecto-${project.name.replace(/[^a-z0-9]/gi, "_").toLowerCase()}-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export default function ExportStudioPanel({ jobs = [], onCopyPrompt }) {
    const [selected, setSelected] = useState(() => new Set());
    const [projectFilter, setProjectFilter] = useState(false);
    const [bundleWarning, setBundleWarning] = useState(false);
    const [zipBusy, setZipBusy] = useState(false);
    const [zipMsg, setZipMsg] = useState("");
    const [zipProgress, setZipProgress] = useState(null);

    const activeProject = getActiveProject();
    const jobMap = useMemo(() => loadJobProjectMap(), []);

    const exportable = useMemo(() => {
        const base = Array.isArray(jobs) ? jobs.filter(isExportableJob) : [];
        if (!projectFilter || !activeProject) return base;
        const ids = Object.entries(jobMap)
            .filter(([, pid]) => pid === activeProject.id)
            .map(([jid]) => jid);
        return base.filter(j => ids.includes(String(j.id)));
    }, [jobs, projectFilter, activeProject, jobMap]);

    const allSelected = exportable.length > 0 && exportable.every(j => selected.has(j.id));

    function toggleOne(id) {
        setSelected(prev => {
            const next = new Set(prev);
            if (next.has(id)) next.delete(id);
            else next.add(id);
            return next;
        });
    }

    function toggleAll() {
        if (allSelected) {
            setSelected(new Set());
        } else {
            setSelected(new Set(exportable.map(j => j.id)));
        }
    }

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
            prompt: job.prompt || "",
            created_at: job.created_at || null,
            asset_url: getJobAssetUrl(job),
        };
        navigator.clipboard?.writeText(JSON.stringify(payload, null, 2));
    }

    function copyContinuityJson(job) {
        const payload = buildContinuityExportPayload(job);
        if (!payload) return;
        navigator.clipboard?.writeText(JSON.stringify(payload, null, 2));
    }

    return (
        <div className="cf-export-lov" data-testid="page-export-studio">
            <section className="cf-export-hero">
                <p className="cf-export-hero__eyebrow">Proyectos · Exportación ligera</p>
                <h1 className="cf-export-hero__title">Prepara y descarga resultados existentes</h1>
                <p className="cf-export-hero__sub">
                    Selecciona trabajos completados del estudio, abre el archivo o descárgalo individualmente.
                    Paquetes binarios (ZIP, PSD, LUT) = Preview. El paquete JSON del proyecto es real y descargable.
                </p>
                {activeProject && (
                    <div style={{ marginTop: "0.6rem", display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                        <span className="text-xs" style={{ color: "hsl(142 55% 62%)" }}>
                            <FolderOpen size={11} className="inline mr-1" aria-hidden />
                            Proyecto activo: <strong>{activeProject.name}</strong>
                        </span>
                        <button
                            type="button"
                            className="cf-export-action"
                            data-testid="export-project-filter-toggle"
                            onClick={() => setProjectFilter(f => !f)}
                        >
                            <Tag size={11} /> {projectFilter ? "Ver todos" : "Solo este proyecto"}
                        </button>
                        <button
                            type="button"
                            className="cf-export-action"
                            data-testid="export-project-bundle"
                            onClick={() => {
                                const tagged = Object.entries(jobMap).filter(([, pid]) => pid === activeProject.id).map(([jid]) => jid);
                                if (tagged.length === 0) {
                                    setBundleWarning(true);
                                } else {
                                    setBundleWarning(false);
                                    downloadProjectBundle(activeProject, Array.isArray(jobs) ? jobs.filter(isExportableJob) : [], jobMap);
                                }
                            }}
                        >
                            <Download size={11} /> Paquete JSON
                        </button>
                        <button
                            type="button"
                            className="cf-export-action"
                            data-testid="export-project-zip"
                            disabled={zipBusy}
                            onClick={async () => {
                                const tagged = Object.entries(jobMap).filter(([, pid]) => pid === activeProject.id).map(([jid]) => jid);
                                if (tagged.length === 0) {
                                    setBundleWarning(true);
                                    return;
                                }
                                setZipBusy(true);
                                setZipMsg("");
                                setZipProgress({ phase: "prepare", message: "Iniciando exportación…" });
                                try {
                                    const r = await downloadProjectZip(
                                        activeProject,
                                        Array.isArray(jobs) ? jobs.filter(isExportableJob) : [],
                                        jobMap,
                                        (info) => setZipProgress(info),
                                    );
                                    if (!r.ok) setZipMsg(r.error || "No se pudo generar el ZIP");
                                    else if (r.warnings?.length) setZipMsg(`ZIP generado con ${r.warnings.length} aviso(s) — ver manifest.json`);
                                    else setZipMsg("ZIP descargado correctamente");
                                } catch (e) {
                                    setZipMsg(e?.message || "Error al generar ZIP");
                                } finally {
                                    setZipBusy(false);
                                    setZipProgress(null);
                                }
                            }}
                        >
                            <Archive size={11} /> {zipBusy ? "Generando ZIP…" : "ZIP del proyecto"}
                        </button>
                        {zipBusy && zipProgress?.message && (
                            <span className="text-xs" style={{ color: "hsl(var(--lov-muted))" }} data-testid="export-zip-progress">
                                {zipProgress.message}
                            </span>
                        )}
                    </div>
                )}
                {zipMsg && (
                    <p className="text-xs mt-1" style={{ color: "hsl(var(--lov-muted))" }}>{zipMsg}</p>
                )}
            </section>
            {bundleWarning && activeProject && (
                <div style={{ margin: "0 0 0.75rem 0", padding: "0.6rem 0.85rem", borderRadius: 8, border: "1px solid hsl(38 80% 50%)", background: "hsl(38 80% 12%)", display: "flex", gap: "0.6rem", alignItems: "center", flexWrap: "wrap" }}>
                    <span className="text-xs" style={{ color: "hsl(38 90% 72%)", flex: 1 }}>
                        No hay jobs asignados a <strong>{activeProject.name}</strong> todavía. Asígnalos desde la Cola antes de exportar el paquete.
                    </span>
                    <button
                        type="button"
                        className="cf-export-action"
                        onClick={() => { setBundleWarning(false); downloadProjectBundle(activeProject, Array.isArray(jobs) ? jobs.filter(isExportableJob) : [], jobMap); }}
                    >
                        Exportar igual (todos los jobs)
                    </button>
                    <button type="button" className="cf-export-action" onClick={() => setBundleWarning(false)}>
                        Cancelar
                    </button>
                </div>
            )}

            <div className="cf-export-pro" data-testid="export-pro-presets">
                <span className="cf-export-pro__label">Presets de entrega</span>
                {PRO_ACTIONS.map(({ id, label, icon: Icon, real, hint }) => (
                    <button
                        key={id}
                        type="button"
                        className="cf-export-pro__btn"
                        disabled={!real}
                        title={hint || (real ? "Disponible en la lista inferior" : "Preview — no exporta a este formato aún")}
                    >
                        <Icon size={12} /> {label}
                        {!real && <span className="text-[9px] opacity-70"> · Preview</span>}
                    </button>
                ))}
            </div>

            <div className="cf-export-toolbar">
                <label className="flex items-center gap-2 text-xs cursor-pointer select-none">
                    <input
                        type="checkbox"
                        checked={allSelected}
                        onChange={toggleAll}
                        disabled={exportable.length === 0}
                        data-testid="export-select-all"
                    />
                    Seleccionar todo ({exportable.length})
                </label>
                {selected.size > 0 && (
                    <span className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>
                        {selected.size} seleccionado{selected.size === 1 ? "" : "s"}
                    </span>
                )}
            </div>

            {exportable.length === 0 ? (
                <div className="cf-export-empty" data-testid="export-empty">
                    <Sparkles size={22} style={{ marginBottom: "0.5rem", opacity: 0.45 }} />
                    <p>No hay resultados completados listos para exportar.</p>
                    <p className="text-xs mt-1 opacity-75">Genera en Foto, FLUX o Vídeo y vuelve aquí cuando el job esté completado.</p>
                </div>
            ) : (
                <div className="cf-export-list">
                    {exportable.map(job => {
                        const assetUrl = getJobAssetUrl(job);
                        const isFlux = job.type === "flux_image";
                        const isChecked = selected.has(job.id);
                        return (
                            <div key={job.id} className="cf-export-row" data-testid={`export-row-${job.id}`}>
                                <input
                                    type="checkbox"
                                    checked={isChecked}
                                    onChange={() => toggleOne(job.id)}
                                    aria-label={`Seleccionar ${displayJobTitle(job)}`}
                                />
                                <div className="cf-export-row__thumb">
                                    {isFlux ? (
                                        <img src={assetUrl} alt="" />
                                    ) : (
                                        <video src={assetUrl} muted preload="metadata" playsInline />
                                    )}
                                </div>
                                <div>
                                    <div className="cf-export-row__title">{displayJobTitle(job)}</div>
                                    <div className="cf-export-row__meta">{jobMetaLine(job)}</div>
                                </div>
                                <div className="cf-export-row__actions">
                                    <a
                                        href={assetUrl}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="cf-export-action"
                                        data-testid={`export-open-${job.id}`}
                                    >
                                        <ExternalLink size={12} /> Abrir
                                    </a>
                                    <a
                                        href={assetUrl}
                                        download
                                        className="cf-export-action"
                                        data-testid={`export-download-${job.id}`}
                                    >
                                        <Download size={12} /> Descargar
                                    </a>
                                    {job.prompt && (
                                        <button
                                            type="button"
                                            className="cf-export-action"
                                            onClick={() => copyPrompt(job)}
                                            data-testid={`export-copy-prompt-${job.id}`}
                                        >
                                            <Copy size={12} /> Prompt
                                        </button>
                                    )}
                                    <button
                                        type="button"
                                        className="cf-export-action"
                                        onClick={() => copyMetadata(job)}
                                        data-testid={`export-copy-meta-${job.id}`}
                                    >
                                        <Copy size={12} /> Metadatos
                                    </button>
                                    {hasJobContinuity(job) && (
                                        <button
                                            type="button"
                                            className="cf-export-action"
                                            onClick={() => copyContinuityJson(job)}
                                            data-testid={`export-copy-continuity-${job.id}`}
                                        >
                                            <Copy size={12} /> JSON continuidad
                                        </button>
                                    )}
                                </div>
                            </div>
                        );
                    })}
                </div>
            )}
        </div>
    );
}
