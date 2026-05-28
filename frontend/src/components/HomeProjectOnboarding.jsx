import { ArrowUpRight, CheckCircle2, FolderOpen, Layers, PenLine, Sparkles } from "lucide-react";
import { getActiveProject } from "../lib/projectsStore";
import "./home-onboarding.css";

const STEPS = [
    { n: 1, title: "Crea un proyecto", desc: "Agrupa producción, brief y entregables en Proyectos." },
    { n: 2, title: "Genera en Foto / FLUX / Vídeo", desc: "Los jobs completados se asignan al proyecto activo." },
    { n: 3, title: "Revisa y exporta", desc: "Review Room + Export Studio (JSON/ZIP del proyecto)." },
];

export default function HomeProjectOnboarding({ onNavigate, jobCount = 0, onFirstImage }) {
    const active = getActiveProject();
    const showFirstJob = jobCount === 0 || !active;

    if (showFirstJob) {
        return (
            <section className="cf-home-onboard cf-home-onboard--first-job" data-testid="home-first-job">
                <p className="cf-home-onboard__eyebrow">Primer paso</p>
                <h2 className="cf-home-onboard__title">Empieza tu primer trabajo</h2>
                <p className="cf-home-onboard__sub">
                    Crea una imagen en Foto o abre un proyecto para agrupar entregas, revisión y exportación.
                </p>
                <div className="cf-home-onboard__actions">
                    <button
                        type="button"
                        className="cf-hub-btn-primary"
                        onClick={() => (onFirstImage ? onFirstImage() : onNavigate?.("foto"))}
                        data-testid="home-cta-first-image"
                    >
                        <Sparkles size={13} /> Crear primera imagen
                    </button>
                    <button
                        type="button"
                        className="cf-hub-btn-ghost"
                        onClick={() => onNavigate?.("projects")}
                        data-testid="home-cta-create-project"
                    >
                        <FolderOpen size={13} /> Crear proyecto
                    </button>
                </div>
            </section>
        );
    }

    if (active) {
        return (
            <section className="cf-home-onboard cf-home-onboard--active" data-testid="home-active-project">
                <p className="cf-home-onboard__eyebrow">
                    <CheckCircle2 size={12} aria-hidden />
                    Proyecto activo
                </p>
                <p className="cf-home-onboard__title">
                    <FolderOpen size={14} className="inline mr-1" aria-hidden />
                    <strong>{active.name}</strong>
                </p>
                <p className="cf-home-onboard__sub">
                    Genera, revisa y exporta dentro de este proyecto. Cambia el activo en Proyectos.
                </p>
                <div className="cf-home-onboard__actions">
                    <button type="button" className="cf-hub-btn-primary" onClick={() => onNavigate?.("foto")}>
                        <Sparkles size={13} /> Ir a Foto
                    </button>
                    <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("review_room")}>
                        <PenLine size={13} /> Review Room
                    </button>
                    <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("export_studio")}>
                        <Layers size={13} /> Export Studio
                    </button>
                    <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("gallery")}>
                        Historial <ArrowUpRight size={10} />
                    </button>
                </div>
            </section>
        );
    }

    return (
        <section className="cf-home-onboard" data-testid="home-onboarding">
            <p className="cf-home-onboard__eyebrow">Flujo profesional mínimo</p>
            <h2 className="cf-home-onboard__title">Empieza con un proyecto</h2>
            <ol className="cf-home-onboard__steps">
                {STEPS.map(s => (
                    <li key={s.n}>
                        <span className="cf-home-onboard__step-n">{s.n}</span>
                        <div>
                            <strong>{s.title}</strong>
                            <p>{s.desc}</p>
                        </div>
                    </li>
                ))}
            </ol>
            <div className="cf-home-onboard__actions">
                <button type="button" className="cf-hub-btn-primary" onClick={() => onNavigate?.("projects")} data-testid="home-cta-projects">
                    <FolderOpen size={13} /> Crear proyecto
                </button>
                <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("foto")} data-testid="home-cta-foto">
                    <Sparkles size={13} /> Ir a Foto
                </button>
                <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("review_room")} data-testid="home-cta-review">
                    <PenLine size={13} /> Abrir Review Room
                </button>
            </div>
        </section>
    );
}
