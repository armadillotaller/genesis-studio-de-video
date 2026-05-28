import {
    Aperture, ArrowUpRight, GraduationCap, History, Image as ImageIcon, Layers,
    PenLine, Sparkles, Store, Users, Video,
} from "lucide-react";
import { HOME_VIEW } from "../lib/navigation";
import "./academia-lovable.css";

const STARTER_CARDS = [
    {
        id: "home",
        title: "Primeros pasos",
        desc: "Recorre el Hub, conoce los bloques del rail y los accesos rápidos del estudio.",
        viewId: HOME_VIEW,
        icon: Sparkles,
    },
    {
        id: "gallery",
        title: "Historial y recetas",
        desc: "Revisa lo generado, copia prompts y vuelve a iterar desde cualquier resultado.",
        viewId: "gallery",
        icon: History,
    },
];

const FLOW_CARDS = [
    {
        id: "foto",
        title: "Crear fotografía",
        desc: "Referencias, presets editoriales, LoRA y batch para retrato y producto.",
        viewId: "foto",
        icon: Aperture,
    },
    {
        id: "i2v",
        title: "Imagen → Vídeo",
        desc: "Anima una imagen de referencia con control de movimiento y duración.",
        viewId: "i2v",
        icon: Video,
    },
    {
        id: "director",
        title: "Director de prompts",
        desc: "Brief narrativo, planos y prompts listos para foto o vídeo.",
        viewId: "narrative_prompt",
        icon: PenLine,
    },
    {
        id: "characters",
        title: "Personajes",
        desc: "Biblioteca de identidades, referencias y continuidad visual entre planos.",
        viewId: "characters",
        icon: Users,
    },
    {
        id: "training",
        title: "Entrenar LoRA",
        desc: "Prepara dataset y lanza entrenamiento Kohya desde el estudio.",
        viewId: "training",
        icon: GraduationCap,
    },
    {
        id: "export",
        title: "Exportar resultados",
        desc: "Descarga trabajos completados del historial — exportación ligera.",
        viewId: "export_studio",
        icon: Layers,
    },
    {
        id: "marketplace",
        title: "Marketplace LoRA",
        desc: "Busca adaptadores en CivitAI/HuggingFace e instálalos en ComfyUI.",
        viewId: "marketplace",
        icon: Store,
    },
];

const WORKFLOW_CASES = [
    {
        id: "editorial-foto",
        title: "Retrato editorial",
        steps: ["Director: brief + planos", "Crear Fotografía con referencias", "Upscale si hace falta", "Export Studio"],
        views: ["narrative_prompt", "foto", "upscale", "export_studio"],
    },
    {
        id: "spot-i2v",
        title: "Spot I2V corto",
        steps: ["FLUX o Foto para keyframe", "Imagen → Vídeo", "Extender si necesitas más duración", "Historial"],
        views: ["img_gen", "i2v", "extend", "gallery"],
    },
    {
        id: "personaje-lora",
        title: "Personaje + LoRA",
        steps: ["Personajes: ficha y refs", "Entrenar LoRA", "Marketplace si falta adaptador", "Foto con LoRA"],
        views: ["characters", "training", "marketplace", "foto"],
    },
];

const BEST_PRACTICES = [
    "Empieza con un prompt claro y una referencia visual antes de subir complejidad.",
    "Guarda prompts que funcionen desde el Historial — son tu receta reutilizable.",
    "Usa Director para planificar series; luego lleva los prompts a Foto o Imagen → Vídeo.",
    "Entrena LoRA solo con selección coherente; revisa el dataset antes de lanzar Kohya.",
    "Descarga resultados finales desde Export Studio; los paquetes pro (ZIP/PSD/LUT) llegarán más adelante.",
    "Configura motores reales desde el diálogo ⚙ — las pantallas preview no generan por sí solas.",
];

function AcademiaCard({ card, onNavigate }) {
    const Icon = card.icon;
    return (
        <button
            type="button"
            className="cf-academia-card"
            onClick={() => onNavigate?.(card.viewId)}
            data-testid={`academia-card-${card.id}`}
        >
            <span className="cf-academia-card__icon"><Icon size={14} strokeWidth={1.5} /></span>
            <span className="cf-academia-card__title">{card.title}</span>
            <span className="cf-academia-card__desc">{card.desc}</span>
            <span className="cf-academia-card__link">Abrir herramienta <ArrowUpRight size={11} /></span>
        </button>
    );
}

export default function AcademiaHubPanel({ onNavigate }) {
    return (
        <div className="cf-academia-lov" data-testid="page-academia">
            <section className="cf-academia-hero">
                <p className="cf-academia-hero__eyebrow">Sistema · Academia</p>
                <h1 className="cf-academia-hero__title">Centro de aprendizaje inicial</h1>
                <p className="cf-academia-hero__sub">
                    Guías y flujos recomendados del estudio Génesis. No es un LMS ni catálogo de cursos —
                    son atajos honestos hacia herramientas reales ya disponibles.
                </p>
            </section>

            <section>
                <h2 className="cf-academia-section__title">Empezar</h2>
                <div className="cf-academia-grid">
                    {STARTER_CARDS.map(card => (
                        <AcademiaCard key={card.id} card={card} onNavigate={onNavigate} />
                    ))}
                </div>
            </section>

            <section>
                <h2 className="cf-academia-section__title">Flujos recomendados</h2>
                <div className="cf-academia-grid">
                    {FLOW_CARDS.map(card => (
                        <AcademiaCard key={card.id} card={card} onNavigate={onNavigate} />
                    ))}
                </div>
            </section>

            <section data-testid="academia-workflow-cases">
                <h2 className="cf-academia-section__title">Casos resueltos (paso a paso)</h2>
                <div className="cf-academia-grid">
                    {WORKFLOW_CASES.map(wf => (
                        <div key={wf.id} className="cf-academia-card" style={{ cursor: "default", textAlign: "left" }}>
                            <span className="cf-academia-card__title">{wf.title}</span>
                            <ol className="text-xs mt-2" style={{ color: "hsl(var(--lov-muted))", paddingLeft: "1.1rem" }}>
                                {wf.steps.map((s, i) => (
                                    <li key={i}>{s}</li>
                                ))}
                            </ol>
                            <div className="flex flex-wrap gap-1 mt-2">
                                {wf.views.map(vid => (
                                    <button
                                        key={vid}
                                        type="button"
                                        className="text-[10px] px-2 py-0.5 rounded"
                                        style={{ border: "1px solid hsl(var(--lov-border) / 0.5)", color: "hsl(var(--lov-accent))" }}
                                        onClick={() => onNavigate?.(vid)}
                                    >
                                        Abrir {vid}
                                    </button>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>
            </section>

            <section className="cf-academia-tips" data-testid="academia-best-practices">
                <h2 className="cf-academia-section__title">Buenas prácticas</h2>
                <ul>
                    {BEST_PRACTICES.map((tip, i) => (
                        <li key={i}>{tip}</li>
                    ))}
                </ul>
            </section>

            <p className="text-xs" style={{ color: "hsl(var(--lov-muted))", opacity: 0.85 }}>
                <ImageIcon size={11} className="inline mr-1" aria-hidden="true" />
                Tutoriales en vídeo y rutas avanzadas llegarán en fases posteriores.
            </p>
        </div>
    );
}
