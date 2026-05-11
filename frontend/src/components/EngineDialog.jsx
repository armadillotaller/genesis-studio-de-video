import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { X, Cpu, Cloud, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";

const MODES = [
    {
        id: "mock",
        label: "Demo Mock",
        icon: Sparkles,
        color: "var(--proc)",
        desc: "Devuelve videos placeholder. Útil para diseñar la UI sin coste.",
    },
    {
        id: "hf_space",
        label: "HF Space — Omni-Video-Factory",
        icon: Cloud,
        color: "var(--hf)",
        desc: "Llama al Space FrameAI4687/Omni-Video-Factory por gradio_client. Sujeto a tu cuota ZeroGPU y política HF.",
    },
    {
        id: "local_comfyui",
        label: "ComfyUI Local",
        icon: Cpu,
        color: "var(--local)",
        desc: "Apunta a tu propio ComfyUI (con tus LoRAs uncensored). Expón tu PC vía ngrok / cloudflare tunnel.",
    },
];

export default function EngineDialog({ open, onClose, onSaved }) {
    const [cfg, setCfg] = useState({
        mode: "mock",
        hf_token: "",
        comfyui_url: "",
        hf_space_id: "FrameAI4687/Omni-Video-Factory",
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
            });
        });
        api.get("/engine/status").then((r) => setStatus(r.data));
    }, [open]);

    if (!open) return null;

    async function save() {
        setBusy(true);
        try {
            const payload = { mode: cfg.mode, comfyui_url: cfg.comfyui_url, hf_space_id: cfg.hf_space_id };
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
                style={{ border: "1px solid var(--border)", borderRadius: 16, maxWidth: 640, width: "100%" }}
                onClick={(e) => e.stopPropagation()}
            >
                <div className="flex items-center justify-between p-5 border-b border-app" style={{ borderBottom: "1px solid var(--border)" }}>
                    <div>
                        <div className="label">Configuración</div>
                        <h2 className="font-heading text-xl font-semibold mt-1">Motor de generación</h2>
                    </div>
                    <button className="btn btn-ghost" onClick={onClose} data-testid="engine-dialog-close" style={{ padding: "0.4rem" }}>
                        <X size={16} />
                    </button>
                </div>

                <div className="p-5 space-y-4 max-h-[70vh] scroll-y">
                    {MODES.map((m) => {
                        const Icon = m.icon;
                        const active = cfg.mode === m.id;
                        return (
                            <button
                                key={m.id}
                                onClick={() => setCfg({ ...cfg, mode: m.id })}
                                data-testid={`engine-mode-${m.id}`}
                                className="w-full text-left p-4 rounded-xl transition-all"
                                style={{
                                    border: `1px solid ${active ? m.color : "var(--border)"}`,
                                    background: active ? "var(--surface-2)" : "transparent",
                                }}
                            >
                                <div className="flex items-start gap-3">
                                    <Icon size={20} style={{ color: m.color, marginTop: 2 }} />
                                    <div className="flex-1">
                                        <div className="flex items-center justify-between">
                                            <div className="font-medium">{m.label}</div>
                                            {active && <span className="label" style={{ color: m.color }}>ACTIVO</span>}
                                        </div>
                                        <div className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>{m.desc}</div>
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
                            <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                                Coloca tus workflows JSON con LoRAs en <span className="font-mono">backend/workflows/i2v.json</span>,
                                <span className="font-mono"> t2v.json</span>, <span className="font-mono">extend.json</span>.
                            </p>
                        </div>
                    )}

                    {status && (
                        <div
                            className="mt-2 p-3 rounded-lg flex items-start gap-2"
                            style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}
                            data-testid="engine-status-block"
                        >
                            {status.connected ? (
                                <CheckCircle2 size={16} style={{ color: "var(--local)" }} />
                            ) : (
                                <AlertCircle size={16} style={{ color: "var(--err)" }} />
                            )}
                            <div className="text-xs flex-1">
                                <div className="font-mono uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
                                    Estado · {status.mode}
                                </div>
                                <div>{status.detail}</div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="flex items-center justify-end gap-2 p-5 border-t" style={{ borderTop: "1px solid var(--border)" }}>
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
