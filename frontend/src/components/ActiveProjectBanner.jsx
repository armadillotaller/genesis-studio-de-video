import { useEffect, useState } from "react";
import { FolderOpen } from "lucide-react";
import { ensureDefaultActiveProject, getActiveProject } from "../lib/projectsStore";
import "./active-project-banner.css";

/** Contexto de proyecto activo en motores — solo UI, sin tocar backend. */
export default function ActiveProjectBanner({ className = "" }) {
    const [active, setActive] = useState(() => getActiveProject() || ensureDefaultActiveProject());

    useEffect(() => {
        setActive(getActiveProject() || ensureDefaultActiveProject());
    }, []);

    if (!active) return null;

    return (
        <div
            className={`cf-active-project-banner cf-active-project-banner--ok ${className}`.trim()}
            data-testid="active-project-banner"
        >
            <FolderOpen size={13} aria-hidden />
            <span>
                Generando para: <strong>{active.name}</strong>
            </span>
        </div>
    );
}
