import {
    ArrowUpRight, BookOpen, GraduationCap, History, Layers, PenLine, Sparkles, Users,
} from "lucide-react";
import "./books-lovable.css";

const FLOW_CARDS = [
    {
        id: "director",
        title: "Director de prompts",
        desc: "Brief, planos y prompts para una secuencia ilustrada o álbum visual.",
        viewId: "narrative_prompt",
        icon: PenLine,
    },
    {
        id: "foto",
        title: "Crear fotografía",
        desc: "Genera ilustraciones y retratos coherentes con referencias y presets editoriales.",
        viewId: "foto",
        icon: Sparkles,
    },
    {
        id: "series",
        title: "Series fotográficas",
        desc: "En Crear Fotografía, activa «Batch Series» para variaciones o secuencia narrativa.",
        viewId: "foto",
        icon: Layers,
    },
    {
        id: "characters",
        title: "Personajes",
        desc: "Mantén identidad visual entre capítulos, spreads y planos recurrentes.",
        viewId: "characters",
        icon: Users,
    },
    {
        id: "gallery",
        title: "Historial",
        desc: "Revisa spreads generados, copia recetas y retoma cualquier frame.",
        viewId: "gallery",
        icon: History,
    },
    {
        id: "export",
        title: "Export Studio",
        desc: "Descarga resultados completados — exportación ligera, sin maquetación editorial aún.",
        viewId: "export_studio",
        icon: BookOpen,
    },
    {
        id: "academia",
        title: "Academia",
        desc: "Flujos recomendados y buenas prácticas del estudio.",
        viewId: "academia",
        icon: GraduationCap,
    },
];

const PRO_FUTURE = [
    { id: "pdf", label: "Maquetación PDF" },
    { id: "epub", label: "EPUB ilustrado" },
    { id: "spreads", label: "Spreads editoriales" },
    { id: "print", label: "Perfil imprenta" },
];

const WORKFLOW_STEPS = [
    "Planifica la historia en Director de prompts (brief + planos).",
    "Genera ilustraciones en Crear Fotografía; usa Batch Series para secuencias.",
    "Mantén personajes coherentes desde Personajes / LoRA.",
    "Revisa y selecciona en Historial; descarga con Export Studio.",
    "Maquetación PDF/EPUB y spreads — fase futura, no disponible aún.",
];

function BooksCard({ card, onNavigate }) {
    const Icon = card.icon;
    return (
        <button
            type="button"
            className="cf-books-card"
            onClick={() => onNavigate?.(card.viewId)}
            data-testid={`books-card-${card.id}`}
        >
            <span className="cf-books-card__icon"><Icon size={14} strokeWidth={1.5} /></span>
            <span className="cf-books-card__title">{card.title}</span>
            <span className="cf-books-card__desc">{card.desc}</span>
            <span className="cf-books-card__link">Abrir flujo <ArrowUpRight size={11} /></span>
        </button>
    );
}

export default function BooksHubPanel({ onNavigate }) {
    return (
        <div className="cf-books-lov" data-testid="page-books">
            <section className="cf-books-hero">
                <p className="cf-books-hero__eyebrow">Proyectos · Libros ilustrados</p>
                <h1 className="cf-books-hero__title">Laboratorio narrativo visual</h1>
                <p className="cf-books-hero__sub">
                    Orquesta álbumes y libros ilustrados con las herramientas reales del estudio:
                    Director, Foto, series, Personajes, Historial y Export.
                    La maquetación editorial avanzada (PDF, EPUB, spreads) llegará en una fase futura.
                </p>
            </section>

            <div className="cf-books-pro" data-testid="books-pro-disabled">
                <span className="cf-books-pro__label">Maquetación editorial · próximamente</span>
                {PRO_FUTURE.map(({ id, label }) => (
                    <button
                        key={id}
                        type="button"
                        className="cf-books-pro__btn"
                        disabled
                        title="Maquetación editorial avanzada — fase futura"
                    >
                        {label}
                    </button>
                ))}
            </div>

            <section>
                <h2 className="cf-books-section__title">Flujos conectados</h2>
                <div className="cf-books-grid">
                    {FLOW_CARDS.map(card => (
                        <BooksCard key={card.id} card={card} onNavigate={onNavigate} />
                    ))}
                </div>
            </section>

            <section className="cf-books-flow" data-testid="books-workflow">
                <h2 className="cf-books-section__title">Ruta sugerida</h2>
                <ol>
                    {WORKFLOW_STEPS.map((step, i) => (
                        <li key={i}>{step}</li>
                    ))}
                </ol>
            </section>
        </div>
    );
}
