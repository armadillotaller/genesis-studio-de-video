import { useEffect, useState } from "react";
import { CheckCircle2, Circle, XCircle } from "lucide-react";
import { api } from "../lib/api";
import { getConfiguredProviderIds, loadExternalProviders } from "../lib/externalProvidersStore";

function Row({ label, status, detail }) {
    const Icon = status === "ok" ? CheckCircle2 : status === "fail" ? XCircle : Circle;
    const color = status === "ok" ? "hsl(142 55% 62%)" : status === "fail" ? "hsl(0 70% 55%)" : "hsl(var(--lov-muted))";
    return (
        <li className="flex items-start gap-2 text-xs" style={{ lineHeight: 1.5 }}>
            <Icon size={13} style={{ color, marginTop: 2, flexShrink: 0 }} />
            <span>
                <strong>{label}</strong>
                {detail ? ` — ${detail}` : ""}
            </span>
        </li>
    );
}

export default function StudioRuntimeChecker({ engineStatus, runtimes, narrativeStatus }) {
    const [providerTest, setProviderTest] = useState(null);
    const ext = loadExternalProviders();
    const configuredIds = getConfiguredProviderIds(ext);

    useEffect(() => {
        if (!configuredIds.length) {
            setProviderTest({ status: "idle", detail: "no configurada" });
            return;
        }
        const pid = configuredIds[0];
        const p = ext.providers[pid];
        api.post("/providers/test", {
            provider_id: pid,
            base_url: p?.baseUrl || "",
            model: p?.model || "",
            has_api_key: true,
        })
            .then(r => {
                setProviderTest({
                    status: r.data?.ok ? "ok" : "warn",
                    detail: r.data?.message || r.data?.status,
                });
            })
            .catch(() => setProviderTest({ status: "fail", detail: "test pendiente / error" }));
    }, [configuredIds.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

    const comfyOk = engineStatus?.mode === "local_comfyui" && engineStatus?.connected;
    const comfyKo = engineStatus?.mode === "local_comfyui" && !engineStatus?.connected;
    const ollamaOk = runtimes?.ollama_available;
    const llamaExe = runtimes?.llama_server_exe_found;
    const llamaRun = runtimes?.llama_server_running;

    return (
        <div className="cf-projects-panel" data-testid="studio-runtime-checker">
            <h3 className="cf-projects-panel__title">Runtime checker</h3>
            <ul className="space-y-1" style={{ listStyle: "none", padding: 0, margin: 0 }}>
                <Row
                    label="ComfyUI local"
                    status={engineStatus?.mode !== "local_comfyui" ? "idle" : comfyOk ? "ok" : comfyKo ? "fail" : "idle"}
                    detail={
                        engineStatus?.mode !== "local_comfyui"
                            ? `modo actual: ${engineStatus?.mode || "—"}`
                            : engineStatus?.detail
                    }
                />
                <Row
                    label="Ollama"
                    status={ollamaOk ? "ok" : runtimes ? "fail" : "idle"}
                    detail={runtimes ? (ollamaOk ? runtimes.ollama_url : "no disponible") : "—"}
                />
                <Row
                    label="llama-server"
                    status={llamaRun ? "ok" : llamaExe ? "idle" : runtimes ? "fail" : "idle"}
                    detail={
                        llamaRun
                            ? "en marcha :8080"
                            : llamaExe
                                ? "instalado, servicio apagado"
                                : "no instalado"
                    }
                />
                <Row
                    label="Director activo"
                    status={narrativeStatus?.ready ? "ok" : narrativeStatus ? "idle" : "idle"}
                    detail={narrativeStatus?.engine_mode || runtimes?.selected_engine || "—"}
                />
                <Row
                    label="API externa"
                    status={configuredIds.length ? "ok" : "idle"}
                    detail={configuredIds.length ? configuredIds.join(", ") : "no configurada"}
                />
                <Row
                    label="Test proveedor"
                    status={
                        providerTest?.status === "ok"
                            ? "ok"
                            : providerTest?.status === "fail"
                                ? "fail"
                                : "idle"
                    }
                    detail={providerTest?.detail || (configuredIds.length ? "pendiente" : "—")}
                />
            </ul>
            <p className="text-xs mt-2" style={{ color: "hsl(var(--lov-muted))" }}>
                Ver estrategia: <code>docs/GENESIS_HYBRID_ENGINE_STRATEGY_2026-05-28.md</code>
            </p>
        </div>
    );
}
