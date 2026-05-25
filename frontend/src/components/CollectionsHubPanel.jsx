import { ArrowUpRight, Landmark, Palette } from "lucide-react";
import { COLLECTION_CARDS } from "../lib/curatorHubCatalog";
import "./referentes-curator-lovable.css";

function CollectionCard({ card, onOpenArtists }) {
    return (
        <button
            type="button"
            className="cf-ref-curator-card"
            onClick={() => onOpenArtists?.()}
            data-testid={`collections-card-${card.id}`}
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

export default function CollectionsHubPanel({ onOpenArtists }) {
    return (
        <div className="cf-ref-curator-lov" data-testid="page-ref-collections">
            <section className="cf-ref-curator-hero">
                <p className="cf-ref-curator-hero__eyebrow">Referentes · Colecciones</p>
                <h1 className="cf-ref-curator-hero__title">Colecciones curatoriales iniciales</h1>
                <p className="cf-ref-curator-hero__sub">
                    Agrupaciones visuales por lenguaje, material y atmósfera — tinta azul, óleo europeo,
                    folk nórdico y más. Sirven como brújula antes de generar en Artistas.
                </p>
                <p className="cf-ref-curator-hero__note">
                    Guía curatorial estática: no filtra ni genera por sí sola. La generación real ocurre
                    en Colecciones de Artista.
                </p>
                <button type="button" className="cf-ref-curator-cta" onClick={() => onOpenArtists?.()}>
                    <Palette size={15} aria-hidden />
                    Explorar en Artistas
                    <ArrowUpRight size={14} aria-hidden />
                </button>
            </section>

            <section>
                <h2 className="cf-ref-curator-section__title">Colecciones visuales</h2>
                <div className="cf-ref-curator-grid">
                    {COLLECTION_CARDS.map(card => (
                        <CollectionCard key={card.id} card={card} onOpenArtists={onOpenArtists} />
                    ))}
                </div>
            </section>

            <p className="text-xs" style={{ color: "hsl(var(--lov-muted))", opacity: 0.85 }}>
                <Landmark size={11} className="inline mr-1" aria-hidden="true" />
                Curaduría ampliada, filtros por época y enlaces a jobs llegarán en fases posteriores.
            </p>
        </div>
    );
}
