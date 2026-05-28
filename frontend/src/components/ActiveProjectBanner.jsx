import { FolderOpen } from "lucide-react";
import { getActiveProject } from "../lib/projectsStore";
import "./active-project-banner.css";

/** Contexto de proyecto activo en motores — solo UI, sin tocar backend. */
export default function ActiveProjectBanner({ className = "" }) {
    const active = getActiveProject();
    return (
        <div
            className={`cf-active-project-banner${active ? " cf-active-project-banner--ok" : " cf-active-project-banner--warn"} ${className}`.trim()}
            data-testid="active-project-banner"
        >
            <FolderOpen size={13} aria-hidden />
            {active ? (
                <span>
                    Generando para: <strong>{active.name}</strong>
                </span>
            ) : (
                <span>
                    Sin proyecto activo — el resultado quedará sin asignar (asígnalo en Cola)
                </span>
            )}
        </div>
    );
}
