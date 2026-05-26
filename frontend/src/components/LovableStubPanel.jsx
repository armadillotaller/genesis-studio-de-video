import { ArrowLeft, Clock, ExternalLink, Moon, Settings2, Sparkles, Sun } from "lucide-react";
import { FUTURE_MODULE_NOTE, getStubConfig } from "../lib/lovableStubRegistry";
import { HOME_VIEW } from "../lib/navigation";
import "./stub-lovable.css";

const PLACEHOLDER_CARDS = [
    "/assets/ui-references/ui-references/illus_18c.jpg",
    "/assets/photo/photo/paint_watercolor_botanical.jpg",
    "/assets/ui-references/ui-references/illus_ballpoint_blue.jpg",
];

export default function LovableStubPanel({ stubId, onNavigate, onOpenEngineSettings, onToggleTheme, theme }) {
    const cfg = getStubConfig(stubId);
    if (!cfg) {
        return (
            <div className="cf-stub-lov" data-testid="lovable-stub-unknown">
                <p className="cf-stub-hero__sub">Pantalla no registrada en el inventario de navegación.</p>
                <p className="cf-stub-future-note">{FUTURE_MODULE_NOTE}</p>
                <button
                    type="button"
                    className="cf-stub-btn-primary cf-stub-btn-primary--link"
                    onClick={() => onNavigate?.(HOME_VIEW)}
                >
                    <ArrowLeft size={13} /> Volver al Hub
                </button>
            </div>
        );
    }

    const titleParts = cfg.titleEm
        ? cfg.title.split(cfg.titleEm)
        : [cfg.title, ""];

    return (
        <div className="cf-stub-lov" data-testid={`lovable-stub-${stubId}`}>
            <section className="cf-stub-hero">
                <div className="cf-stub-hero__inner">
                    <div className="cf-stub-hero__copy">
                        <span className="cf-stub-hero__eyebrow">{cfg.eyebrow}</span>
                        <h1 className="cf-stub-hero__title">
                            {cfg.titleEm ? (
                                <>
                                    {titleParts[0]}
                                    <em>{cfg.titleEm}</em>
                                    {titleParts[1] || ""}
                                </>
                            ) : (
                                cfg.title
                            )}
                        </h1>
                        <p className="cf-stub-hero__sub">{cfg.sub}</p>
                        <span className="cf-stub-badge">
                            <Clock size={12} /> UI preview · sin motor dedicado
                        </span>
                        <p className="cf-stub-future-note" data-testid="stub-future-module-note">
                            {FUTURE_MODULE_NOTE}
                        </p>
                        <div className="cf-stub-links">
                            {cfg.recommendedViewId ? (
                                <button
                                    type="button"
                                    className="cf-stub-btn-primary cf-stub-btn-primary--link"
                                    onClick={() => onNavigate?.(cfg.recommendedViewId)}
                                    data-testid="stub-open-recommended-view"
                                    data-redirect-to={cfg.recommendedViewId}
                                >
                                    <ExternalLink size={13} /> {cfg.recommendedViewLabel || "Abrir herramienta disponible"}
                                </button>
                            ) : (
                                <button type="button" className="cf-stub-btn-primary" disabled title="Motor pendiente">
                                    <Sparkles size={13} /> Generar
                                </button>
                            )}
                            <button
                                type="button"
                                className="cf-stub-btn-ghost"
                                onClick={() => onNavigate?.(HOME_VIEW)}
                                data-testid={cfg.futureModule ? "stub-back-hub" : undefined}
                            >
                                <ArrowLeft size={13} /> {cfg.futureModule ? "Volver al Hub" : "Volver al estudio"}
                            </button>
                            {stubId === "stub_settings" && typeof onOpenEngineSettings === "function" && (
                                <button
                                    type="button"
                                    className="cf-stub-btn-ghost"
                                    onClick={onOpenEngineSettings}
                                    data-testid="stub-open-engine-settings"
                                >
                                    <Settings2 size={13} /> Abrir configuración de motor
                                </button>
                            )}
                            {stubId === "stub_appearance" && typeof onToggleTheme === "function" && (
                                <button
                                    type="button"
                                    className="cf-stub-btn-ghost"
                                    onClick={onToggleTheme}
                                    data-testid="stub-toggle-theme"
                                    title="Tema claro/oscuro · pantalla completa de apariencia pendiente"
                                >
                                    {theme === "light" ? (
                                        <><Moon size={13} /> Cambiar a tema oscuro</>
                                    ) : (
                                        <><Sun size={13} /> Cambiar a tema claro</>
                                    )}
                                </button>
                            )}
                        </div>
                    </div>
                    <div className="cf-stub-hero__art" aria-hidden="true">
                        <img src={cfg.hero} alt="" />
                        <span className="cf-stub-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-stub-grid">
                {PLACEHOLDER_CARDS.map((src, i) => (
                    <div key={i} className="cf-stub-card">
                        <div className="cf-stub-card__img">
                            <img src={src} alt="" loading="lazy" />
                        </div>
                        <div className="cf-stub-card__body">Vista mock {i + 1}</div>
                    </div>
                ))}
            </div>
        </div>
    );
}
