import { useMemo, useState } from "react";
import { CheckCircle2, Download, ExternalLink, FolderOpen, Layers, PenLine } from "lucide-react";
import { absUrl } from "../lib/api";
import { displayJobTitle } from "../lib/jobDisplay";
import { getActiveProject } from "../lib/projectsStore";
import { loadJobProjectMap } from "../lib/jobProjectStore";
import { getJobAssetUrl, isExportableJob } from "./ExportStudioPanel";
import {
    REVIEW_STATES,
    getComparePair,
    getReviewMeta,
    setComparePair,
    setReviewNote,
    setReviewState,
} from "../lib/reviewRoomStore";
import "./projects-lovable.css";

function buildReviewHtml(project, items) {
    const date = new Date().toLocaleString();
    const rows = items.map(({ job, meta }) => {
        const asset = getJobAssetUrl(job);
        const absAsset = asset ? absUrl(asset) : "";
        const thumb = absAsset
            ? `<img src="${absAsset}" alt="" style="width:72px;height:72px;object-fit:cover;border-radius:6px;">`
            : "<span style='color:#666'>—</span>";
        return `
        <tr>
          <td style="padding:8px">${thumb}</td>
          <td style="padding:8px"><strong>${displayJobTitle(job)}</strong><br><small>${job.type} · ${job.created_at?.slice(0,10) || ""}</small></td>
          <td style="padding:8px">${meta.state}</td>
          <td style="padding:8px;max-width:260px;word-wrap:break-word">${meta.note || "—"}</td>
          <td style="padding:8px">${absAsset ? `<a href="${absAsset}" target="_blank">abrir</a>` : "—"}</td>
        </tr>`;
    }).join("");

    return `<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><title>Informe revisión — ${project?.name || "Génesis"}</title>
<style>
  body{font-family:system-ui,sans-serif;background:#0d0d0d;color:#e0e0e0;padding:2rem}
  h1{font-size:1.4rem;margin-bottom:0.25rem}
  p.meta{color:#888;font-size:0.8rem;margin-bottom:1.5rem}
  table{border-collapse:collapse;width:100%}
  th{text-align:left;padding:8px;background:#1a1a1a;font-size:0.75rem;color:#aaa;text-transform:uppercase}
  tr:nth-child(even) td{background:#111}
  a{color:#60a5fa}
</style>
</head>
<body>
<h1>Informe de revisión · ${project?.name || "Génesis Studio"}</h1>
<p class="meta">Generado: ${date} · ${items.length} entregable${items.length === 1 ? "" : "s"} · Sin datos de clientes</p>
<table>
  <thead><tr>
    <th>Thumb</th><th>Trabajo</th><th>Estado</th><th>Notas</th><th>Archivo</th>
  </tr></thead>
  <tbody>${rows}</tbody>
</table>
</body></html>`;
}

function downloadReviewPack(project, jobs) {
    const items = jobs
        .filter(isExportableJob)
        .map(job => ({ job, meta: getReviewMeta(job.id) }))
        .slice(0, 50);
    const html = buildReviewHtml(project, items);
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `genesis-revision-${(project?.name || "pack").replace(/[^a-z0-9]/gi, "_").toLowerCase()}-${new Date().toISOString().slice(0, 10)}.html`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export default function ReviewRoomPanel({ jobs = [], onNavigate }) {
    const [filter, setFilter] = useState("all");
    const [compare, setCompare] = useState(() => getComparePair());
    const [projectFilter, setProjectFilter] = useState(false);
    const [, tick] = useState(0);
    const bump = () => tick(n => n + 1);

    const activeProject = getActiveProject();
    const jobMap = useMemo(() => loadJobProjectMap(), []);

    const candidates = useMemo(() => {
        const base = Array.isArray(jobs) ? jobs.filter(isExportableJob).slice(0, 24) : [];
        if (!projectFilter || !activeProject) return base;
        const ids = Object.entries(jobMap)
            .filter(([, pid]) => pid === activeProject.id)
            .map(([jid]) => jid);
        return base.filter(j => ids.includes(String(j.id)));
    }, [jobs, projectFilter, activeProject, jobMap]);

    const filtered = useMemo(() => {
        if (filter === "all") return candidates;
        return candidates.filter(j => getReviewMeta(j.id).state === filter);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- tick fuerza re-filter tras cambio de estado local
    }, [candidates, filter, tick]);

    const jobA = candidates.find(j => j.id === compare.a);
    const jobB = candidates.find(j => j.id === compare.b);

    return (
        <div className="cf-projects-lov" data-testid="page-review-room">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Proyectos · Sala de revisión</p>
                <h1 className="cf-projects-hero__title">Revisión local de entregables</h1>
                <p className="cf-projects-hero__sub">
                    Marca estados (borrador → entregado) y anota sobre trabajos del historial.
                    Sin login de cliente ni compartir externo — solo este navegador.
                </p>
                <div style={{ marginTop: "0.6rem", display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
                    {activeProject && (
                        <>
                            <span className="text-xs" style={{ color: "hsl(142 55% 62%)" }}>
                                <FolderOpen size={11} className="inline mr-1" aria-hidden />
                                <strong>{activeProject.name}</strong>
                            </span>
                            <button
                                type="button"
                                className="cf-projects-link"
                                data-active={projectFilter ? true : undefined}
                                onClick={() => setProjectFilter(f => !f)}
                            >
                                {projectFilter ? "Ver todos" : "Solo este proyecto"}
                            </button>
                        </>
                    )}
                    <button
                        type="button"
                        className="cf-projects-link"
                        onClick={() => downloadReviewPack(activeProject, Array.isArray(jobs) ? jobs : [])}
                        data-testid="review-export-html"
                        disabled={candidates.length === 0}
                        title={candidates.length === 0 ? "No hay trabajos completados para incluir en el informe" : "Exportar informe HTML con estados y notas"}
                        style={candidates.length === 0 ? { opacity: 0.4, cursor: "not-allowed" } : undefined}
                    >
                        <Download size={11} /> Exportar informe HTML
                        {candidates.length === 0 && <span style={{ marginLeft: "0.3rem", fontSize: 10 }}>(vacío)</span>}
                    </button>
                </div>
            </section>

            <div className="cf-projects-panel" style={{ marginBottom: "1rem" }}>
                <h3 className="cf-projects-panel__title">Comparador A/B</h3>
                <p className="cf-projects-hero__sub" style={{ marginBottom: "0.75rem" }}>
                    Elige dos trabajos completados para comparar lado a lado.
                </p>
                <div className="cf-projects-layout" style={{ gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
                    <select
                        className="cf-projects-field input"
                        value={compare.a}
                        onChange={e => {
                            setComparePair(e.target.value, compare.b);
                            setCompare(getComparePair());
                        }}
                    >
                        <option value="">— Variante A —</option>
                        {candidates.map(j => (
                            <option key={j.id} value={j.id}>{displayJobTitle(j)}</option>
                        ))}
                    </select>
                    <select
                        value={compare.b}
                        onChange={e => {
                            setComparePair(compare.a, e.target.value);
                            setCompare(getComparePair());
                        }}
                    >
                        <option value="">— Variante B —</option>
                        {candidates.map(j => (
                            <option key={j.id} value={j.id}>{displayJobTitle(j)}</option>
                        ))}
                    </select>
                </div>
                {(jobA || jobB) && (
                    <div className="cf-projects-layout" style={{ gridTemplateColumns: "1fr 1fr", marginTop: "0.75rem" }}>
                        {[jobA, jobB].map((job, i) => (
                            <div key={job?.id || i} className="cf-projects-panel">
                                {job ? (
                                    <>
                                        <p className="cf-projects-item__name">{displayJobTitle(job)}</p>
                                        {getJobAssetUrl(job) && (
                                            <img src={absUrl(getJobAssetUrl(job))} alt="" style={{ width: "100%", borderRadius: 8, marginTop: 8 }} />
                                        )}
                                    </>
                                ) : (
                                    <p className="cf-projects-empty">Sin selección</p>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>

            <div className="cf-projects-links" style={{ marginBottom: "0.75rem" }}>
                {REVIEW_STATES.map(s => (
                    <button
                        key={s.id}
                        type="button"
                        className="cf-projects-link"
                        data-active={filter === s.id ? true : undefined}
                        onClick={() => setFilter(f => (f === s.id ? "all" : s.id))}
                    >
                        {s.label}
                    </button>
                ))}
            </div>

            {filtered.length === 0 ? (
                <p className="cf-projects-empty" data-testid="review-empty">
                    No hay trabajos completados para revisar. Genera en Foto/FLUX/Vídeo y vuelve aquí.
                </p>
            ) : (
                filtered.map(job => {
                    const meta = getReviewMeta(job.id);
                    const asset = getJobAssetUrl(job);
                    return (
                        <article key={job.id} className="cf-projects-item" style={{ flexDirection: "column", alignItems: "stretch" }}>
                            <div style={{ display: "flex", gap: "0.75rem", width: "100%" }}>
                                {asset && (
                                    <img src={absUrl(asset)} alt="" style={{ width: 72, height: 72, objectFit: "cover", borderRadius: 8 }} />
                                )}
                                <div style={{ flex: 1 }}>
                                    <div className="cf-projects-item__name">{displayJobTitle(job)}</div>
                                    <select
                                        value={meta.state}
                                        onChange={e => { setReviewState(job.id, e.target.value); bump(); }}
                                        style={{ marginTop: "0.35rem", fontSize: 12 }}
                                    >
                                        {REVIEW_STATES.map(s => (
                                            <option key={s.id} value={s.id}>{s.label}</option>
                                        ))}
                                    </select>
                                    <textarea
                                        placeholder="Notas de revisión…"
                                        value={meta.note}
                                        onChange={e => { setReviewNote(job.id, e.target.value); bump(); }}
                                        rows={2}
                                        style={{ width: "100%", marginTop: "0.35rem", fontSize: 12 }}
                                    />
                                </div>
                                {asset && (
                                    <a href={absUrl(asset)} target="_blank" rel="noreferrer" className="cf-projects-link">
                                        <ExternalLink size={12} />
                                    </a>
                                )}
                            </div>
                        </article>
                    );
                })
            )}

            <div className="cf-projects-links">
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("gallery")}>
                    <CheckCircle2 size={12} /> Historial completo
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("export_studio")}>
                    <Layers size={12} /> Export Studio
                </button>
                <button type="button" className="cf-projects-link" onClick={() => onNavigate?.("narrative_prompt")}>
                    <PenLine size={12} /> Director
                </button>
            </div>
        </div>
    );
}
