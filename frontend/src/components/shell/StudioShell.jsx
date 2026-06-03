import { lovThemeForAppTheme } from "../../lib/themeBootstrap";

/**
 * Layout visual Lovable — contenedor raíz (Paso 3A).
 * No contiene lógica de navegación ni routing.
 */
export default function StudioShell({ children, showAside = true, theme = "light" }) {
    const lovTheme = lovThemeForAppTheme(theme);
    return (
        <div
            className={`studio-shell${showAside ? "" : " studio-shell--no-aside"}`}
            data-lov-theme={lovTheme}
            data-testid="studio-shell"
        >
            {children}
        </div>
    );
}
