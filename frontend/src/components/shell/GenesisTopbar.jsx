import { Bell, Cloud, Cpu, Moon, Plus, Search, Settings2, SlidersHorizontal, Sparkles, Sun } from "lucide-react";
import BrandLogo from "./BrandLogo";
import "./genesis-topbar.css";

/**
 * Topbar Lovable — marca + búsqueda + motor/tema/ajustes.
 * Sin fila de módulos legacy (navegación vía rail izquierdo).
 */
export default function GenesisTopbar({
    view,
    onHome,
    onNewProject,
    onOpenSettings,
    onOpenAppearance,
    engineStatus,
    engineColor,
    engineLabel,
    EngineIcon,
    theme,
    onToggleTheme,
}) {
    const isLight = theme === "light";

    return (
        <header className="lov-topbar" data-testid="topbar">
            <button type="button" className="lov-topbar__brand" onClick={onHome} aria-label="Génesis — Inicio">
                <BrandLogo className="lov-topbar__logo" size={28} alt="" />
                <span className="lov-topbar__name">Génesis</span>
            </button>

            <div className="lov-topbar__search" title="Búsqueda global · próximamente">
                <Search size={14} strokeWidth={1.5} aria-hidden="true" />
                <input
                    type="search"
                    className="lov-topbar__search-input"
                    placeholder="Buscar en Génesis Studio…"
                    aria-label="Buscar (próximamente)"
                    readOnly
                    tabIndex={-1}
                />
            </div>

            <div className="lov-topbar__actions">
                {engineStatus && (
                    <button
                        type="button"
                        className="lov-topbar__engine"
                        onClick={onOpenSettings}
                        style={{ borderColor: engineColor }}
                        data-testid="engine-badge"
                        title={engineStatus.detail}
                    >
                        <span
                            className={`lov-topbar__engine-dot${engineStatus.connected ? " lov-topbar__engine-dot--live" : ""}`}
                            style={{ background: engineStatus.connected ? engineColor : "var(--err)" }}
                        />
                        <EngineIcon size={12} />
                        <span style={{ color: engineColor }}>{engineLabel}</span>
                    </button>
                )}
                {engineStatus && (
                    <span
                        className="lov-topbar__engine"
                        style={{
                            borderColor: engineStatus.comfyui_reachable ? "var(--local)" : "var(--err)",
                            cursor: "default",
                        }}
                        data-testid="comfyui-badge"
                        title={engineStatus.comfyui_url || "http://127.0.0.1:8188"}
                    >
                        <span
                            className="lov-topbar__engine-dot"
                            style={{ background: engineStatus.comfyui_reachable ? "var(--local)" : "var(--err)" }}
                        />
                        <Cpu size={12} />
                        <span style={{ color: engineStatus.comfyui_reachable ? "var(--local)" : "var(--err)" }}>
                            ComfyUI {engineStatus.comfyui_reachable ? "OK" : "OFF"}
                        </span>
                    </span>
                )}

                <button
                    type="button"
                    className="lov-topbar__icon-btn"
                    onClick={onToggleTheme}
                    aria-label={isLight ? "Modo oscuro" : "Modo claro"}
                    data-testid="theme-toggle"
                >
                    {isLight ? <Moon size={15} strokeWidth={1.5} /> : <Sun size={15} strokeWidth={1.5} />}
                </button>

                <button
                    type="button"
                    className="lov-topbar__icon-btn"
                    onClick={onOpenAppearance}
                    aria-label="Apariencia · preview UI"
                    title="Apariencia · preview UI (tema real: icono sol/luna)"
                >
                    <SlidersHorizontal size={15} strokeWidth={1.5} />
                </button>

                <button
                    type="button"
                    className="lov-topbar__icon-btn lov-topbar__icon-btn--bell"
                    aria-label="Notificaciones"
                    title="Próximamente"
                    disabled
                >
                    <Bell size={15} strokeWidth={1.5} />
                    <span className="lov-topbar__bell-dot" />
                </button>

                <button
                    type="button"
                    className="lov-topbar__cta"
                    onClick={onNewProject}
                    data-testid="top-new-project"
                >
                    <Plus size={13} /> Nuevo proyecto
                </button>

                <button
                    type="button"
                    className="lov-topbar__icon-btn"
                    onClick={onOpenSettings}
                    title="Ajustes y motor"
                    data-testid="topbar-settings"
                >
                    <Settings2 size={15} strokeWidth={1.5} />
                </button>
            </div>
        </header>
    );
}

export { Cloud, Cpu, Sparkles };
