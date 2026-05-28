import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
import { BookOpen, Cpu, Loader2, Plug, Server } from "lucide-react";

const LS_ENGINE_KEY = "genesis_director_engine_pref";

function statusLabel(ok, yes, no) {
    return ok ? yes : no;
}

export default function DirectorEngineSelector({ compact = false, onEngineChanged }) {
    const [runtimes, setRuntimes] = useState(null);
    const [busy, setBusy] = useState(false);
    const [probeBusy, setProbeBusy] = useState(false);
    const [saveMsg, setSaveMsg] = useState("");

    const load = useCallback(() => {
        return api
            .get("/narrative-prompt/runtimes")
            .then((r) => setRuntimes(r.data))
            .catch(() => setRuntimes(null));
    }, []);

    useEffect(() => {
        load();
    }, [load]);

    const selected = runtimes?.selected_engine || "ollama";

    async function probe() {
        setProbeBusy(true);
        setSaveMsg("");
        try {
            await load();
            if (selected === "ollama") {
                await api.get("/narrative/ollama-health");
            } else {
                await api.get("/narrative-prompt/llama-health");
            }
            await load();
            setSaveMsg("Conexión comprobada.");
        } catch {
            setSaveMsg("No se pudo comprobar la conexión.");
        } finally {
            setProbeBusy(false);
        }
    }

    async function selectEngine(mode) {
        setBusy(true);
        setSaveMsg("");
        try {
            const r = await api.post("/narrative-prompt/engine", { engine_mode: mode });
            localStorage.setItem(LS_ENGINE_KEY, mode);
            await load();
            setSaveMsg(r.data?.message || `Motor: ${mode}`);
            onEngineChanged?.(mode);
        } catch (e) {
            setSaveMsg(e?.response?.data?.detail || "No se pudo cambiar el motor.");
        } finally {
            setBusy(false);
        }
    }

    const ollamaOn = Boolean(runtimes?.ollama_available);
    const llamaExe = Boolean(runtimes?.llama_server_exe_found);
    const llamaRun = Boolean(runtimes?.llama_server_running);
    const ggufOk = Boolean(runtimes?.gguf_model_found && runtimes?.mmproj_found);

    const llamaStatus = !llamaExe
        ? "no instalado"
        : !ggufOk
          ? "GGUF faltante"
          : llamaRun
            ? "conectado"
            : "apagado";

    const rootClass = compact ? "cf-director-engine cf-director-engine--compact" : "cf-director-engine";

    return (
        <section className={rootClass} data-testid="director-engine-selector">
            <div className="cf-director-engine__head">
                <Cpu size={14} />
                <span>Motor Director</span>
            </div>
            <p className="cf-director-engine__hint">
                <strong>Ollama</strong> descarga y gestiona modelos (recomendado).{" "}
                <strong>llama-server</strong> ejecuta GGUF locales; no descarga modelos.
            </p>

            <div className="cf-director-engine__grid">
                <button
                    type="button"
                    className={`cf-director-engine__card ${selected === "ollama" ? "cf-director-engine__card--active" : ""}`}
                    disabled={busy}
                    onClick={() => selectEngine("ollama")}
                    data-testid="director-engine-ollama"
                >
                    <div className="cf-director-engine__card-title">Ollama (recomendado)</div>
                    <div className={`cf-director-engine__pill ${ollamaOn ? "cf-director-engine__pill--ok" : "cf-director-engine__pill--warn"}`}>
                        {statusLabel(ollamaOn, "conectado", "apagado / no disponible")}
                    </div>
                </button>
                <button
                    type="button"
                    className={`cf-director-engine__card ${selected === "llama_server" ? "cf-director-engine__card--active" : ""}`}
                    disabled={busy}
                    onClick={() => selectEngine("llama_server")}
                    data-testid="director-engine-llama-server"
                >
                    <div className="cf-director-engine__card-title">llama-server GGUF (avanzado)</div>
                    <div
                        className={`cf-director-engine__pill ${
                            llamaRun && ggufOk ? "cf-director-engine__pill--ok" : "cf-director-engine__pill--warn"
                        }`}
                    >
                        {llamaStatus}
                    </div>
                    {llamaExe && (
                        <div className="cf-director-engine__path" title={runtimes.llama_server_exe_path}>
                            <Server size={11} /> {runtimes.llama_server_exe_path}
                        </div>
                    )}
                </button>
            </div>

            <ul className="cf-director-engine__checks">
                <li>
                    Ollama: {statusLabel(ollamaOn, "disponible", "no disponible")} · {runtimes?.ollama_url || "—"}
                </li>
                <li>
                    llama-server.exe: {statusLabel(llamaExe, "encontrado", "no instalado")}
                </li>
                <li>
                    Modelo GGUF: {statusLabel(runtimes?.gguf_model_found, "encontrado", "no encontrado")}
                </li>
                <li>mmproj: {statusLabel(runtimes?.mmproj_found, "encontrado", "no encontrado")}</li>
            </ul>

            <div className="cf-director-engine__actions">
                <button type="button" className="cf-director-btn-ghost" disabled={probeBusy || busy} onClick={probe}>
                    {probeBusy ? <Loader2 size={13} className="animate-spin" /> : <Plug size={13} />}
                    Probar conexión
                </button>
                <a
                    className="cf-director-btn-ghost cf-director-engine__doclink"
                    href={runtimes?.install_release_url || "https://github.com/ggml-org/llama.cpp/releases"}
                    target="_blank"
                    rel="noreferrer"
                    data-testid="director-engine-install-link"
                >
                    <BookOpen size={13} /> Instalar llama.cpp
                </a>
            </div>
            {selected === "llama_server" && llamaExe && !llamaRun && (
                <div className="cf-director-engine__doc" style={{ borderLeft: "3px solid hsl(38 90% 60%)", paddingLeft: "0.6rem", marginTop: "0.5rem" }}>
                    <strong>llama-server apagado.</strong> Arranca con:{" "}
                    <code>Iniciar-llama-server-Gemma-HauhauCS.cmd</code>
                    {runtimes?.docs_path && (
                        <> · Guía: <code>{runtimes.docs_path}</code></>
                    )}
                    <br />
                    <span style={{ fontSize: 11, color: "hsl(var(--lov-muted))" }}>
                        O cambia a Ollama (recomendado) para continuar sin configuración.
                    </span>
                </div>
            )}
            {selected === "llama_server" && !llamaExe && (
                <p className="cf-director-engine__doc" style={{ borderLeft: "3px solid hsl(38 90% 60%)", paddingLeft: "0.6rem", marginTop: "0.5rem" }}>
                    <strong>llama-server no instalado.</strong> Usa Ollama (recomendado) o instala llama.cpp desde el enlace de abajo.
                </p>
            )}
            {runtimes?.docs_path && selected !== "llama_server" && (
                <p className="cf-director-engine__doc">
                    Guía avanzada (llama-server): <code>{runtimes.docs_path}</code>
                </p>
            )}
            {runtimes?.message && <p className="cf-director-engine__msg">{runtimes.message}</p>}
            {saveMsg && <p className="cf-director-engine__msg cf-director-engine__msg--save">{saveMsg}</p>}
        </section>
    );
}
