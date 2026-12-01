import { useEffect, useRef, useState } from "react";
import { Bell, Cloud, Cpu, Moon, Plus, RefreshCw, Search, Settings2, SlidersHorizontal, Sparkles, Sun } from "lucide-react";
import { api } from "../../lib/api";
import BrandLogo from "./BrandLogo";
import "./genesis-topbar.css";

const SEEN_UPDATES_KEY = "genesis_model_updates_seen";

function readSeenUpdates() {
    try {
        const raw = JSON.parse(localStorage.getItem(SEEN_UPDATES_KEY) || "[]");
        return Array.isArray(raw) ? raw : [];
    } catch {
        return [];
    }
}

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
    onComfyUiAction,
    comfyUiBusy = false,
}) {
    const isLight = theme === "light";
    const comfyReachable = engineStatus?.comfyui_reachable === true;
    const [notices, setNotices] = useState([]);
    const [seenIds, setSeenIds] = useState(readSeenUpdates);
    const [noticesOpen, setNoticesOpen] = useState(false);
    const [carril, setCarril] = useState("local");
    const [carrilAviso, setCarrilAviso] = useState("");
    const noticesRef = useRef(null);
    const unseen = notices.filter((item) => !seenIds.includes(item.id));

    useEffect(() => {
        let alive = true;
        api.get("/director-ia")
            .then((r) => {
                if (!alive) return;
                setCarril(r.data?.elegida?.lugar === "local" ? "local" : "online");
            })
            .catch(() => {});
        api.get("/model-updates")
            .then((r) => {
                if (alive) setNotices(Array.isArray(r.data?.items) ? r.data.items : []);
            })
            .catch(() => {
                if (alive) setNotices([]);
            });
        return () => {
            alive = false;
        };
    }, []);

    useEffect(() => {
        if (!noticesOpen) return undefined;
        function onPointer(e) {
            if (noticesRef.current && !noticesRef.current.contains(e.target)) setNoticesOpen(false);
        }
        document.addEventListener("pointerdown", onPointer);
        return () => document.removeEventListener("pointerdown", onPointer);
    }, [noticesOpen]);

    async function elegirCarril(siguiente) {
        try {
            const r = await api.get("/director-ia");
            const elegida = r.data?.elegida || {};
            const online = r.data?.online || [];
            if (siguiente === "local") {
                await api.put("/director-ia", {
                    lugar: "local",
                    modelo: elegida.modelo_local || elegida.modelo,
                });
                setCarril("local");
                setCarrilAviso("");
                return;
            }
            const nube = elegida.nube || "gemini";
            await api.put("/director-ia", {
                lugar: nube,
                modelo: elegida.modelo_nube || "gemini-3.8-flash",
            });
            setCarril("online");
            const fila = online.find((o) => o.lugar === nube);
            setCarrilAviso(
                fila?.lista
                    ? "La frase va a la nube. La imagen se hace en este ordenador."
                    : "Falta la clave. La imagen sigue con tu frase y no se cambia de modo.",
            );
        } catch {
            setCarrilAviso("No pude cambiar el modo.");
        }
    }

    function markNoticesRead() {
        const ids = notices.map((item) => item.id);
        const next = [...new Set([...seenIds, ...ids])];
        setSeenIds(next);
        try {
            localStorage.setItem(SEEN_UPDATES_KEY, JSON.stringify(next));
        } catch {
            /* private mode */
        }
        setNoticesOpen(false);
    }
    const comfyUrl = engineStatus?.comfyui_url || "http://127.0.0.1:8188";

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
                <div className="lov-topbar__carril" data-testid="carril-ia" title={carrilAviso || "Dónde se lee la frase. La imagen sigue en este ordenador."}>
                    <button type="button" data-active={carril === "local" || undefined} onClick={() => elegirCarril("local")}>
                        <Cpu size={12} /> Local
                    </button>
                    <button type="button" data-active={carril === "online" || undefined} onClick={() => elegirCarril("online")}>
                        <Cloud size={12} /> Online
                    </button>
                </div>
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
                    <div className="lov-topbar__comfy-group" data-testid="comfyui-badge">
                        <span
                            className="lov-topbar__engine lov-topbar__engine--status"
                            style={{
                                borderColor: comfyReachable ? "var(--local)" : "var(--err)",
                            }}
                            title={comfyReachable ? comfyUrl : `${comfyUrl} — sin respuesta`}
                        >
                            <span
                                className={`lov-topbar__engine-dot${comfyReachable ? " lov-topbar__engine-dot--live" : ""}`}
                                style={{ background: comfyReachable ? "var(--local)" : "var(--err)" }}
                            />
                            <Cpu size={12} />
                            <span style={{ color: comfyReachable ? "var(--local)" : "var(--err)" }}>
                                ComfyUI {comfyReachable ? "OK" : "OFF"}
                            </span>
                        </span>
                        <button
                            type="button"
                            className="lov-topbar__comfy-action"
                            onClick={() => onComfyUiAction?.(comfyReachable)}
                            disabled={comfyUiBusy || !onComfyUiAction}
                            title={
                                comfyUiBusy
                                    ? "Esperando ComfyUI…"
                                    : comfyReachable
                                      ? "Reiniciar ComfyUI (libera VRAM y vuelve a arrancar)"
                                      : "Arrancar ComfyUI en esta PC"
                            }
                            data-testid="comfyui-action"
                        >
                            {comfyUiBusy ? (
                                "Esperando…"
                            ) : comfyReachable ? (
                                <>
                                    <RefreshCw size={11} /> Reiniciar
                                </>
                            ) : (
                                "Arrancar"
                            )}
                        </button>
                    </div>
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

                <div className="lov-topbar__notices" ref={noticesRef}>
                    <button
                        type="button"
                        className="lov-topbar__icon-btn lov-topbar__icon-btn--bell"
                        aria-label="Avisos de modelos"
                        aria-expanded={noticesOpen}
                        title={unseen.length ? `${unseen.length} aviso de modelos` : "Avisos de modelos"}
                        data-testid="model-updates"
                        onClick={() => setNoticesOpen((open) => !open)}
                    >
                        <Bell size={15} strokeWidth={1.5} />
                        {unseen.length > 0 && <span className="lov-topbar__bell-dot" />}
                    </button>
                    {noticesOpen && (
                        <div className="lov-topbar__notices-panel" role="dialog" aria-label="Avisos de modelos">
                            <strong>Modelos</strong>
                            {notices.length === 0 ? (
                                <p>No hay avisos. Wan 2.2 sigue siendo el modelo local.</p>
                            ) : notices.map((item) => (
                                <article key={item.id}>
                                    <span>{item.date}</span>
                                    <b>{item.title}</b>
                                    <p>{item.body}</p>
                                </article>
                            ))}
                            {notices.length > 0 && (
                                <button type="button" onClick={markNoticesRead}>Entendido</button>
                            )}
                        </div>
                    )}
                </div>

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
