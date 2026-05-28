import { useMemo, useState } from "react";
import {
    Archive, Copy, Download, ExternalLink, FileImage, Layers, Package, ScrollText, Sparkles,
} from "lucide-react";
import { absUrl, isPlayableVideoUrl, shouldShowJobInHistory } from "../lib/api";
import {
    buildContinuityExportPayload,
    displayJobTitle,
    hasJobContinuity,
    jobContinuitySuffix,
} from "../lib/jobDisplay";
import "./export-lovable.css";

const PRO_ACTIONS = [
    { id: "json", label: "JSON metadatos", icon: ScrollText, real: true, hint: "Copiar JSON por job (botón Metadatos)" },
    { id: "paths", label: "Rutas de archivo", icon: ExternalLink, real: true, hint: "Abrir / descargar asset" },
    { id: "zip", label: "ZIP selección", icon: Archive, real: false },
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

export default function ExportStudioPanel({ jobs = [], onCopyPrompt }) {
    const [selected, setSelected] = useState(() => new Set());

    const exportable = useMemo(
        () => (Array.isArray(jobs) ? jobs.filter(isExportableJob) : []),
        [jobs],
    );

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
                    Paquetes profesionales (ZIP, PSD, LUT, entrega a cliente) próximamente — no son exportadores reales aún.
                </p>
            </section>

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
