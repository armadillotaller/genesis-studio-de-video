import { HoverCard, HoverCardContent, HoverCardTrigger } from "./ui/hover-card";
import "./menu-guide.css";

/**
 * Ventana corta al pasar el ratón por un menú o una pestaña.
 * El hijo debe ser un solo elemento (botón o título).
 */
export default function MenuGuide({ title, text, dos, donts, children, side = "bottom" }) {
    if (!text && !dos?.length && !donts?.length) return children;
    return (
        <HoverCard openDelay={220} closeDelay={120}>
            <HoverCardTrigger asChild>
                {children}
            </HoverCardTrigger>
            <HoverCardContent
                className="cf-menu-guide"
                side={side}
                align="start"
                sideOffset={8}
            >
                {title && <p className="cf-menu-guide__title">{title}</p>}
                {text && <p className="cf-menu-guide__body">{text}</p>}
                {dos?.length > 0 && (
                    <ul className="cf-menu-guide__list cf-menu-guide__list--do">
                        {dos.map(d => <li key={d}>{d}</li>)}
                    </ul>
                )}
                {donts?.length > 0 && (
                    <ul className="cf-menu-guide__list cf-menu-guide__list--dont">
                        {donts.map(d => <li key={d}>{d}</li>)}
                    </ul>
                )}
            </HoverCardContent>
        </HoverCard>
    );
}

/** Guion plegable: pasos, qué hacer y qué evitar. */
export function GuideScript({ script, defaultOpen = false, testid = "guide-script" }) {
    if (!script) return null;
    return (
        <details className="cf-video-script" open={defaultOpen} data-testid={testid}>
            <summary><span className="cf-guide-tip" aria-hidden="true" style={{ marginLeft: 0 }}>?</span>{script.title}</summary>
            <ol className="cf-video-script__steps">
                {script.steps.map(s => <li key={s}>{s}</li>)}
            </ol>
            <div className="cf-video-script__cols">
                <div>
                    <h4>Así sí</h4>
                    <ul className="cf-menu-guide__list cf-menu-guide__list--do">
                        {script.dos.map(d => <li key={d}>{d}</li>)}
                    </ul>
                </div>
                <div>
                    <h4>Así no</h4>
                    <ul className="cf-menu-guide__list cf-menu-guide__list--dont">
                        {script.donts.map(d => <li key={d}>{d}</li>)}
                    </ul>
                </div>
            </div>
        </details>
    );
}

/** Icono «?» que abre la guía al pasar el ratón. */
export function GuideTip({ guide, side = "bottom" }) {
    if (!guide) return null;
    return (
        <MenuGuide title={guide.title} text={guide.text} dos={guide.dos} donts={guide.donts} side={side}>
            <button
                type="button"
                className="cf-guide-tip"
                aria-label={`Ayuda: ${guide.title || "cómo usar este menú"}`}
                data-testid="guide-tip"
            >
                ?
            </button>
        </MenuGuide>
    );
}
