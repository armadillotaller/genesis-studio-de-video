import { useEffect, useState } from "react";
import { api } from "../lib/api";
import DirectorEngineSelector from "./DirectorEngineSelector";
import ExternalProvidersPanel from "./ExternalProvidersPanel";
import { X, Cpu, Cloud, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";

const MODES = [
    {
        id: "mock",
        label: "Motor demo (mock)",
        icon: Sparkles,
        color: "var(--proc)",
        desc: "Devuelve videos placeholder. Útil para diseñar la UI sin coste.",
    },
    {
        id: "hf_space",
        label: "HF Space — Omni-Video-Factory",
        icon: Cloud,
        color: "var(--hf)",
        desc: "Llama al Space por gradio_client. ZeroGPU puede tardar minutos; si no hay vídeo, fija «Ruta API Gradio» copiándola de la pestaña API del Space.",
    },
    {
        id: "local_comfyui",
        label: "ComfyUI Local",
        icon: Cpu,
        color: "var(--local)",
        desc: "Tu ComfyUI en esta máquina o en LAN: tú eliges modelos y nodos. Expón el puerto vía ngrok / Cloudflare Tunnel si hace falta.",
    },
];

export default function EngineDialog({ open, onClose, onSaved }) {
    const [cfg, setCfg] = useState({
        mode: "mock",
        hf_token: "",
        comfyui_url: "",
        hf_space_id: "FrameAI4687/Omni-Video-Factory",
        hf_api_name: "",
    });
    const [status, setStatus] = useState(null);
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        if (!open) return;
        api.get("/engine/config").then((r) => {
            setCfg({
                mode: r.data.mode,
                hf_token: "",
                comfyui_url: r.data.comfyui_url || "",
                hf_space_id: r.data.hf_space_id,
                hf_api_name: r.data.hf_api_name || "",
            });
        });
        api.get("/engine/status").then((r) => setStatus(r.data));
    }, [open]);

    if (!open) return null;

    async function save() {
        setBusy(true);
        try {
            const payload = {
                mode: cfg.mode,
                comfyui_url: cfg.comfyui_url,
                hf_space_id: cfg.hf_space_id,
                hf_api_name: (cfg.hf_api_name || "").trim(),
            };
            if (cfg.hf_token) payload.hf_token = cfg.hf_token;
            await api.post("/engine/config", payload);
            const s = await api.get("/engine/status");
            setStatus(s.data);
            onSaved?.(s.data);
        } finally {
            setBusy(false);
        }
    }

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            style={{ background: "rgba(0,0,0,0.7)", backdropFilter: "blur(6px)" }}
            onClick={onClose}
            data-testid="engine-dialog-backdrop"
        >
            <div
                className="surface border-app fade-up"
                style={{ border: "1px solid var(--border)", borderRadius: 16, maxWidth: 700, width: "100%" }}
                onClick={(e) => e.stopPropagation()}
            >
                <div className="flex items-center justify-between p-6 border-b border-app" style={{ borderBottom: "1px solid var(--border)" }}>
                    <div>
                        <div className="label">Configuración</div>
                        <h2 className="font-heading text-2xl font-semibold mt-1">Motor de generación</h2>
                    </div>
                    <button className="btn btn-ghost" onClick={onClose} data-testid="engine-dialog-close" style={{ padding: "0.5rem" }}>
                        <X size={20} />
                    </button>
                </div>

                <div className="p-6 space-y-5 max-h-[70vh] scroll-y">
                    <div
                        className="p-5 rounded-xl text-sm leading-relaxed space-y-3"
                        style={{ background: "var(--surface-2)", border: "1px solid var(--border)", color: "var(--text-muted)" }}
                    >
                        <div>
                            <strong style={{ color: "var(--text)" }}>Mapa del sistema (uso particular)</strong>
                            <ul className="mt-2 ml-4 list-disc space-y-2">
                                <li>
                                    <strong style={{ color: "var(--text)" }}>Vídeo</strong> (imagen→vídeo, texto→vídeo, extender): solo pasa por el{" "}
                                    <strong style={{ color: "var(--text)" }}>motor que eliges abajo</strong> — demo de pruebas,{" "}
                                    <strong style={{ color: "var(--text)" }}>Hugging Face Space</strong> o{" "}
                                    <strong style={{ color: "var(--text)" }}>ComfyUI en tu PC/red</strong>.
                                </li>
                                <li>
                                    <strong style={{ color: "var(--text)" }}>Gemini</strong> (u otro chat): aquí entra como{" "}
                                    <strong style={{ color: "var(--text)" }}>ayuda externa</strong> — redactas prompts o imágenes simples allí y{" "}
                                    <strong style={{ color: "var(--text)" }}>pegas el resultado en Génesis</strong>. No sustituye al motor de vídeo.
                                </li>
                                <li>
                                    <strong style={{ color: "var(--text)" }}>¿Te lo van a cortar?</strong> Con{" "}
                                    <strong style={{ color: "var(--text)" }}>HF</strong>: puede haber límites de cuota, caídas o políticas del servicio.
                                    Con <strong style={{ color: "var(--text)" }}>ComfyUI local</strong>: no es Hugging Face quien “corta”; depende de tu máquina, modelos y nodos.
                                </li>
                                <li>
                                    <strong style={{ color: "var(--text)" }}>Galerías</strong>: hoy tienes historial y vista Galería;{" "}
                                    <strong style={{ color: "var(--text)" }}>colecciones con nombre</strong> (varias galerías, no solo vídeos sueltos) lo podemos añadir como siguiente mejora.
                                </li>
                            </ul>
                        </div>
                        <p className="mb-0 pt-2" style={{ borderTop: "1px solid var(--border)" }}>
                            Esta instalación en tu PC <strong style={{ color: "var(--text)" }}>no analiza</strong> tus archivos para censurarlos.
                            Quien aplica reglas de un servicio en línea es ese <strong style={{ color: "var(--text)" }}>proveedor</strong> (p. ej. HF) cuando lo usas.
                        </p>
                    </div>
                    {MODES.map((m) => {
                        const Icon = m.icon;
                        const active = cfg.mode === m.id;
                        return (
                            <button
                                key={m.id}
                                onClick={() => setCfg({ ...cfg, mode: m.id })}
                                data-testid={`engine-mode-${m.id}`}
                                className="w-full text-left p-5 rounded-xl transition-all"
                                style={{
                                    border: `1px solid ${active ? m.color : "var(--border)"}`,
                                    background: active ? "var(--surface-2)" : "transparent",
                                }}
                            >
                                <div className="flex items-start gap-3">
                                    <Icon size={22} style={{ color: m.color, marginTop: 2 }} />
                                    <div className="flex-1">
                                        <div className="flex items-center justify-between gap-2">
                                            <div className="font-semibold text-base">{m.label}</div>
                                            {active && <span className="label" style={{ color: m.color }}>ACTIVO</span>}
                                        </div>
                                        <div className="text-sm mt-1.5 leading-snug" style={{ color: "var(--text-muted)" }}>{m.desc}</div>
                                    </div>
                                </div>
                            </button>
                        );
                    })}

                    {cfg.mode === "hf_space" && (
                        <div className="space-y-2 fade-up">
                            <div className="label">HF Space ID</div>
                            <input
                                className="input"
                                value={cfg.hf_space_id}
                                onChange={(e) => setCfg({ ...cfg, hf_space_id: e.target.value })}
                                data-testid="engine-hf-space-id"
                            />
                            <div className="label mt-3">HF Token (opcional, para tu cuota)</div>
                            <input
                                className="input"
                                type="password"
                                placeholder="hf_..."
                                value={cfg.hf_token}
                                onChange={(e) => setCfg({ ...cfg, hf_token: e.target.value })}
                                data-testid="engine-hf-token"
                            />
                            <div className="label mt-3">Ruta API Gradio (opcional)</div>
                            <input
                                className="input"
                                placeholder="ej. /generate_video o el nombre exacto del endpoint"
                                value={cfg.hf_api_name}
                                onChange={(e) => setCfg({ ...cfg, hf_api_name: e.target.value })}
                                data-testid="engine-hf-api-name"
                            />
                            <p className="text-sm mt-1 leading-snug" style={{ color: "var(--text-muted)" }}>
                                En el Space, abre la pestaña <strong>API</strong> de Gradio y copia el nombre del endpoint de imagen→vídeo. Si lo dejas vacío, Génesis intenta adivinarlo (a veces falla).
                            </p>
                        </div>
                    )}

                    {cfg.mode === "local_comfyui" && (
                        <div className="space-y-2 fade-up">
                            <div className="label">URL de tu ComfyUI</div>
                            <input
                                className="input"
                                placeholder="https://abc.ngrok.io"
                                value={cfg.comfyui_url}
                                onChange={(e) => setCfg({ ...cfg, comfyui_url: e.target.value })}
                                data-testid="engine-comfyui-url"
                            />
                            <p className="text-sm leading-snug" style={{ color: "var(--text-muted)" }}>
                                Coloca tus workflows JSON con LoRAs en <span className="font-mono">backend/workflows/i2v.json</span>,
                                <span className="font-mono"> t2v.json</span>, <span className="font-mono">extend.json</span>.
                            </p>
                        </div>
                    )}

                    <div
                        className="p-4 rounded-xl"
                        style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
                        data-testid="engine-dialog-director"
                    >
                        <div className="label mb-2">Motor Director (texto / prompts)</div>
                        <DirectorEngineSelector compact />
                    </div>

                    <div
                        className="p-4 rounded-xl"
                        style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
                        data-testid="engine-dialog-external-providers"
                    >
                        <ExternalProvidersPanel compact />
                    </div>

                    {status && (
                        <div
                            className="mt-2 p-4 rounded-lg flex items-start gap-3"
                            style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
                            data-testid="engine-status-block"
                        >
                            {status.connected ? (
                                <CheckCircle2 size={20} style={{ color: "var(--local)" }} />
                            ) : (
                                <AlertCircle size={20} style={{ color: "var(--err)" }} />
                            )}
                            <div className="text-sm flex-1 leading-snug">
                                <div className="font-mono uppercase tracking-wider text-xs" style={{ color: "var(--text-muted)" }}>
                                    Estado · {status.mode}
                                </div>
                                <div>{status.detail}</div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="flex items-center justify-end gap-3 p-6 border-t" style={{ borderTop: "1px solid var(--border)" }}>
                    <button className="btn btn-ghost" onClick={onClose} data-testid="engine-cancel">
                        Cancelar
                    </button>
                    <button className="btn btn-primary" onClick={save} disabled={busy} data-testid="engine-save">
                        {busy ? "Guardando..." : "Guardar y probar"}
                    </button>
                </div>
            </div>
        </div>
    );
}
