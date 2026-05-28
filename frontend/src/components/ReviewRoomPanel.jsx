import { useMemo, useState } from "react";
import { CheckCircle2, ExternalLink, Layers, PenLine } from "lucide-react";
import { absUrl } from "../lib/api";
import { displayJobTitle } from "../lib/jobDisplay";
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

export default function ReviewRoomPanel({ jobs = [], onNavigate }) {
    const [filter, setFilter] = useState("all");
    const [compare, setCompare] = useState(() => getComparePair());
    const [, tick] = useState(0);
    const bump = () => tick(n => n + 1);

    const candidates = useMemo(
        () => (Array.isArray(jobs) ? jobs.filter(isExportableJob).slice(0, 24) : []),
        [jobs],
    );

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
