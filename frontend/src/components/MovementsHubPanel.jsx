import { ArrowUpRight, Layers, Palette } from "lucide-react";
import { MOVEMENT_CARDS } from "../lib/curatorHubCatalog";
import "./referentes-curator-lovable.css";

function MovementCard({ card, onOpenArtists }) {
    return (
        <button
            type="button"
            className="cf-ref-curator-card"
            onClick={() => onOpenArtists?.()}
            data-testid={`movements-card-${card.id}`}
        >
            <img
                className="cf-ref-curator-card__thumb"
                src={card.thumb}
                alt=""
                loading="lazy"
            />
            <div className="cf-ref-curator-card__body">
                <span className="cf-ref-curator-card__title">{card.title}</span>
                <span className="cf-ref-curator-card__desc">{card.desc}</span>
                <span className="cf-ref-curator-card__tags">
                    {card.tags.map(tag => (
                        <span key={tag} className="cf-ref-curator-card__tag">{tag}</span>
                    ))}
                </span>
                <span className="cf-ref-curator-card__link">
                    Ver en Artistas <ArrowUpRight size={11} />
                </span>
            </div>
        </button>
    );
}

export default function MovementsHubPanel({ onOpenArtists }) {
    return (
        <div className="cf-ref-curator-lov" data-testid="page-ref-movements">
            <section className="cf-ref-curator-hero">
                <p className="cf-ref-curator-hero__eyebrow">Referentes · Movimientos</p>
                <h1 className="cf-ref-curator-hero__title">Movimientos y escuelas visuales</h1>
                <p className="cf-ref-curator-hero__sub">
                    Barroco, impresionismo, romanticismo, folk nórdico y más — como mapa de referencias
                    antes de elegir estilo en Artistas.
                </p>
                <p className="cf-ref-curator-hero__note">
                    Guía curatorial, no motor independiente. No genera imágenes; abre la herramienta
                    de Colecciones de Artista para trabajar con prompts y estilos reales.
                </p>
                <button type="button" className="cf-ref-curator-cta" onClick={() => onOpenArtists?.()}>
                    <Palette size={15} aria-hidden />
                    Abrir Artistas
                    <ArrowUpRight size={14} aria-hidden />
                </button>
            </section>

            <section>
                <h2 className="cf-ref-curator-section__title">Movimientos y referencias</h2>
                <div className="cf-ref-curator-grid">
                    {MOVEMENT_CARDS.map(card => (
                        <MovementCard key={card.id} card={card} onOpenArtists={onOpenArtists} />
                    ))}
                </div>
            </section>

            <p className="text-xs" style={{ color: "hsl(var(--lov-muted))", opacity: 0.85 }}>
                <Layers size={11} className="inline mr-1" aria-hidden="true" />
                Líneas temporales interactivas y comparativas side-by-side — fase futura.
            </p>
        </div>
    );
}
