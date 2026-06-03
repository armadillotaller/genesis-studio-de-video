import { Moon, SlidersHorizontal, Sun } from "lucide-react";
import "./projects-lovable.css";

const PREVIEW_ITEMS = [
    { id: "glow", label: "Intensidad glow UI", status: "Preview" },
    { id: "radius", label: "Radio de paneles", status: "Preview" },
    { id: "font", label: "Tipografía editorial", status: "Preview" },
    { id: "accent", label: "Acento dorado / cobre", status: "Preview" },
];

export default function AppearanceHubPanel({ theme, onToggleTheme }) {
    const isLight = theme === "light";

    return (
        <div className="cf-projects-lov" data-testid="page-appearance-hub">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Sistema · Apariencia</p>
                <h1 className="cf-projects-hero__title">Tema y shell visual</h1>
                <p className="cf-projects-hero__sub">
                    El interruptor claro/oscuro ya funciona en la barra superior.
                    El resto de controles de apariencia avanzada llegará en una fase posterior.
                </p>
            </section>

            <div className="cf-projects-panel">
                <h3 className="cf-projects-panel__title">
                    <SlidersHorizontal size={12} style={{ display: "inline", marginRight: 4 }} />
                    Tema activo
                </h3>
                <p className="cf-projects-hero__sub" style={{ marginBottom: "0.75rem" }}>
                    Modo actual: <strong>{isLight ? "Claro (ivory)" : "Oscuro (graphite)"}</strong>.
                    La elección se guarda en este navegador y aplica a toda la app (barra, paneles y asistente).
                </p>
                <button type="button" className="cf-projects-btn-primary" onClick={onToggleTheme}>
                    {isLight ? <Moon size={14} /> : <Sun size={14} />}
                    Cambiar a modo {isLight ? "oscuro" : "claro"}
                </button>
            </div>

            <div className="cf-projects-panel">
                <h3 className="cf-projects-panel__title">Próximamente (Preview)</h3>
                <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                    {PREVIEW_ITEMS.map(item => (
                        <li key={item.id} className="cf-projects-item" style={{ opacity: 0.7, pointerEvents: "none" }}>
                            <span>{item.label}</span>
                            <span className="text-xs" style={{ color: "hsl(var(--lov-muted))" }}>{item.status}</span>
                        </li>
                    ))}
                </ul>
            </div>
        </div>
    );
}
