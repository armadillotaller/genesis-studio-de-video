import { useEffect, useState } from "react";
import { Cpu, Settings2, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import DirectorEngineSelector from "./DirectorEngineSelector";
import DirectorIaPanel from "./DirectorIaPanel";
import ExternalProvidersPanel from "./ExternalProvidersPanel";
import StudioRuntimeChecker from "./StudioRuntimeChecker";
import "./projects-lovable.css";

export default function SettingsHubPanel({ engineStatus, onOpenEngineSettings }) {
    const [runtimes, setRuntimes] = useState(null);
    const [narrativeStatus, setNarrativeStatus] = useState(null);

    useEffect(() => {
        api.get("/narrative-prompt/runtimes").then(r => setRuntimes(r.data)).catch(() => setRuntimes(null));
        api.get("/narrative-prompt/status").then(r => setNarrativeStatus(r.data)).catch(() => setNarrativeStatus(null));
    }, []);

    return (
        <div className="cf-projects-lov" data-testid="page-settings-hub">
            <section className="cf-projects-hero">
                <p className="cf-projects-hero__eyebrow">Sistema · Ajustes</p>
                <h1 className="cf-projects-hero__title">Preferencias del estudio</h1>
                <p className="cf-projects-hero__sub">
                    Motor local (ComfyUI/HF), Director (Ollama / llama-server), proveedores cloud del usuario (Preview)
                    y runtime checker. Sin cuentas SaaS ni pagos en esta pantalla.
                </p>
            </section>

            <DirectorIaPanel />

            <div className="cf-projects-panel">
                <h3 className="cf-projects-panel__title">
                    <Cpu size={12} style={{ display: "inline", marginRight: 4 }} />
                    Motor de generación (píxeles)
                </h3>
                {engineStatus ? (
                    <p className="cf-projects-hero__sub">
                        Modo: <strong>{engineStatus.mode}</strong> ·{" "}
                        {engineStatus.connected ? "conectado" : "sin conexión"} — {engineStatus.detail}
                    </p>
                ) : (
                    <p className="cf-projects-empty">Cargando estado del motor…</p>
                )}
                <button type="button" className="cf-projects-btn-primary" onClick={onOpenEngineSettings}>
                    <Settings2 size={12} /> Abrir diálogo de motor (ComfyUI / HF Space)
                </button>
            </div>

            <DirectorEngineSelector compact />

            <StudioRuntimeChecker
                engineStatus={engineStatus}
                runtimes={runtimes}
                narrativeStatus={narrativeStatus}
            />

            <ExternalProvidersPanel />

            {runtimes && (
                <div className="cf-projects-panel">
                    <h3 className="cf-projects-panel__title">Runtime Director</h3>
                    <ul className="text-xs" style={{ color: "hsl(var(--lov-muted))", lineHeight: 1.6 }}>
                        <li>Motor activo: {narrativeStatus?.engine_mode || runtimes.selected_engine}</li>
                        <li>Ollama: {runtimes.ollama_available ? "disponible" : "no disponible"} · {runtimes.ollama_url}</li>
                        <li>llama-server.exe: {runtimes.llama_server_exe_found ? runtimes.llama_server_exe_path : "no instalado"}</li>
                        <li>Servicio :8080: {runtimes.llama_server_running ? "en marcha" : "apagado"}</li>
                        <li>GGUF HauhauCS: {runtimes.gguf_model_found && runtimes.mmproj_found ? "completo" : "incompleto"}</li>
                        <li>Timeout narrativa: {narrativeStatus?.timeout_ms ? `${Math.round(narrativeStatus.timeout_ms / 1000)}s` : "—"}</li>
                    </ul>
                    <p className="text-xs mt-2" style={{ color: "hsl(var(--lov-muted))" }}>
                        Guía: <code>docs/GENESIS_DIRECTOR_LLAMA_LAUNCH.md</code>
                    </p>
                </div>
            )}

            <div className="cf-projects-panel">
                <h3 className="cf-projects-panel__title">
                    <Sparkles size={12} style={{ display: "inline", marginRight: 4 }} />
                    Accesos rápidos
                </h3>
                <p className="cf-projects-hero__sub">
                    Cola de motores, historial y exportación están en menús dedicados — no requieren login.
                </p>
            </div>
        </div>
    );
}
