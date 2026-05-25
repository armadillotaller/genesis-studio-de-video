import { ArrowUpRight, Cloud, Moon, Sparkles, TreePine, UserRound } from "lucide-react";
import { ONEIRIC_PRESETS } from "../lib/oneiricPresets";
import "./oneiric-lovable.css";

const PRESET_ICONS = {
    sueno_brumoso: Cloud,
    simbolismo_oscuro: Moon,
    jardin_imposible: TreePine,
    retrato_espectral: UserRound,
};

export default function OneiricHubPanel({ onOpenFlux }) {
    function openPreset(preset) {
        onOpenFlux?.({ styleId: preset.styleId, prompt: preset.prompt });
    }

    function openFluxGuide() {
        onOpenFlux?.({});
    }

    return (
        <div className="cf-oneiric-lov" data-testid="page-oneiric">
            <section className="cf-oneiric-hero">
                <p className="cf-oneiric-hero__eyebrow">Crear · Ruta onírica</p>
                <h1 className="cf-oneiric-hero__title">Ruta onírica</h1>
                <p className="cf-oneiric-hero__sub">
                    Preset creativo sobre Generar imagen: atmósferas poéticas, simbolismo visual y
                    escenas de ensueño usando FLUX en el laboratorio de imagen.
                </p>
                <p className="cf-oneiric-hero__note">
                    No es un módulo IA independiente. Motor onírico dedicado pendiente — hoy abres
                    FLUX con guías de estilo y prompt listas para iterar.
                </p>
                <button type="button" className="cf-oneiric-cta" onClick={openFluxGuide}>
                    <Sparkles size={15} aria-hidden />
                    Abrir FLUX con guía onírica
                    <ArrowUpRight size={14} aria-hidden />
                </button>
            </section>

            <section>
                <h2 className="cf-oneiric-section__title">Presets oníricos</h2>
                <div className="cf-oneiric-grid">
                    {ONEIRIC_PRESETS.map((preset) => {
                        const Icon = PRESET_ICONS[preset.id] || Sparkles;
                        return (
                            <button
                                key={preset.id}
                                type="button"
                                className="cf-oneiric-card"
                                onClick={() => openPreset(preset)}
                            >
                                <Icon size={18} aria-hidden style={{ color: "hsl(var(--lov-accent))" }} />
                                <p className="cf-oneiric-card__title">{preset.title}</p>
                                <p className="cf-oneiric-card__desc">{preset.desc}</p>
                                <span className="cf-oneiric-card__action">
                                    Abrir en FLUX
                                    <ArrowUpRight size={12} aria-hidden />
                                </span>
                            </button>
                        );
                    })}
                </div>
            </section>
        </div>
    );
}
