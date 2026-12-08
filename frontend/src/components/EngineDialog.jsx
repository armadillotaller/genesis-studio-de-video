import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
import DirectorEngineSelector from "./DirectorEngineSelector";
import ExternalProvidersPanel from "./ExternalProvidersPanel";
import {
    X, Cpu, Cloud, Sparkles, CheckCircle2, AlertCircle,
    Video, Image, MessageSquare, ChevronDown, KeyRound,
} from "lucide-react";
import { MAGI2_MIN_SECONDS, MAGI2_MAX_SECONDS } from "../lib/magi2";
import "./engine-dialog.css";

const PIXEL_MODES = [
    {
        id: "mock",
        label: "Motor demo",
        icon: Sparkles,
        color: "var(--proc)",
        privacy: "local",
        cost: "0 €",
        uses: "Vídeo placeholder · probar UI",
        badge: "demo",
        desc: "Devuelve vídeos de ejemplo. Sin coste ni red.",
    },
    {
        id: "hf_space",
        label: "HF Space — Omni-Video-Factory",
        icon: Cloud,
        color: "var(--hf)",
        privacy: "cloud",
        cost: "Cuota HF",
        uses: "Imagen → vídeo · texto → vídeo · extender",
        badge: "beta",
        desc: "Space Hugging Face vía Gradio. ZeroGPU puede tardar varios minutos.",
    },
    {
        id: "local_comfyui",
        label: "ComfyUI local",
        icon: Cpu,
        color: "var(--local)",
        privacy: "local",
        cost: "0 €",
        uses: "Foto SDXL · vídeo WAN · upscale · escultor",
        badge: "real",
        desc: "Tu ComfyUI en PC o LAN. Tú eliges modelos y workflows.",
    },
];

const MODE_LABEL = {
    mock: "Demo",
    hf_space: "HF Space",
    local_comfyui: "ComfyUI",
};

function StatusPill({ label, state, detail }) {
    const cls =
        state === "ok" ? "engine-dialog__status-pill engine-dialog__status-pill--ok" :
        state === "warn" ? "engine-dialog__status-pill engine-dialog__status-pill--warn" :
        state === "demo" ? "engine-dialog__status-pill engine-dialog__status-pill--demo" :
        "engine-dialog__status-pill";
    return (
        <span className={cls} title={detail || ""}>
            {label}
        </span>
    );
}

export default function EngineDialog({ open, onClose, onSaved }) {
    const [cfg, setCfg] = useState({
        mode: "mock",
        hf_token: "",
        comfyui_url: "",
        hf_space_id: "FrameAI4687/Omni-Video-Factory",
        hf_api_name: "",
        magi2_api_key: "",
    });
    const [status, setStatus] = useState(null);
    const [busy, setBusy] = useState(false);

    const refresh = useCallback(() => {
        api.get("/engine/config").then((r) => {
            setCfg({
                mode: r.data.mode,
                hf_token: "",
                comfyui_url: r.data.comfyui_url || "",
                hf_space_id: r.data.hf_space_id,
                hf_api_name: r.data.hf_api_name || "",
                magi2_api_key: "",
            });
        });
        api.get("/engine/status").then((r) => setStatus(r.data));
    }, []);

    useEffect(() => {
        if (!open) return;
        refresh();
    }, [open, refresh]);

    useEffect(() => {
        if (!open) return;
        const onKey = (e) => {
            if (e.key === "Escape") onClose();
        };
        window.addEventListener("keydown", onKey);
        return () => window.removeEventListener("keydown", onKey);
    }, [open, onClose]);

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
            if ((cfg.magi2_api_key || "").trim()) payload.magi2_api_key = cfg.magi2_api_key.trim();
            await api.post("/engine/config", payload);
            const s = await api.get("/engine/status");
            setStatus(s.data);
            setCfg((c) => ({ ...c, magi2_api_key: "" }));
            window.dispatchEvent(new CustomEvent("genesis-engine-saved"));
            onSaved?.(s.data);
        } finally {
            setBusy(false);
        }
    }

    async function clearMagi2Key() {
        setBusy(true);
        try {
            await api.post("/engine/config", { magi2_api_key: "" });
            const s = await api.get("/engine/status");
            setStatus(s.data);
            setCfg((c) => ({ ...c, magi2_api_key: "" }));
            window.dispatchEvent(new CustomEvent("genesis-engine-saved"));
            onSaved?.(s.data);
        } finally {
            setBusy(false);
        }
    }

    const magi2KeyPresent = Boolean(status?.magi2?.api_key_present || status?.has_magi2_api_key);

    const pixelState =
        status?.mode === "local_comfyui"
            ? (status.connected ? "ok" : "warn")
            : status?.mode === "hf_space"
              ? (status.connected ? "ok" : "warn")
              : "demo";

    const fluxReady = Boolean(
        status?.flux_ready || status?.hf_token_present || status?.has_hf_token
    );

    // Motor real de IMAGEN: HF FLUX API si no es ComfyUI
    const imageMotorLabel =
        status?.mode === "local_comfyui"
            ? "ComfyUI — SDXL/FLUX local"
            : status?.mode === "hf_space"
              ? "HF FLUX API — FLUX Uncensored"
              : "—";
    const imageMotorState =
        status?.mode === "local_comfyui"
            ? pixelState
            : status?.mode === "hf_space" && status?.connected
              ? "ok"
              : undefined;

    return (
        <div
            className="engine-dialog__backdrop"
            onClick={onClose}
            data-testid="engine-dialog-backdrop"
            role="presentation"
        >
            <div
                className="engine-dialog__panel"
                onClick={(e) => e.stopPropagation()}
                role="dialog"
                aria-labelledby="engine-dialog-title"
                aria-modal="true"
            >
                <header className="engine-dialog__header">
                    <div>
                        <div className="engine-dialog__eyebrow">Configuración</div>
                        <h2 id="engine-dialog-title" className="engine-dialog__title">
                            Motores y proveedores IA
                        </h2>
                    </div>
                    <button
                        type="button"
                        className="engine-dialog__close"
                        onClick={onClose}
                        data-testid="engine-dialog-close"
                        aria-label="Cerrar"
                    >
                        <X size={20} />
                    </button>
                </header>

                <div className="engine-dialog__body">
                    <div className="engine-dialog__status-row">
                        <StatusPill
                            label={`Vídeo: ${MODE_LABEL[status?.mode] || cfg.mode}`}
                            state={pixelState}
                            detail={status?.detail}
                        />
                        <StatusPill
                            label={`Foto: ${imageMotorLabel}`}
                            state={imageMotorState}
                            detail={status?.mode === "hf_space" ? "HF Inference API — FLUX Uncensored" : undefined}
                        />
                        <StatusPill label="Director: Ollama / Gemma" state="ok" />
                        <StatusPill
                            label={status?.comfyui_reachable ? "ComfyUI local OK" : "ComfyUI local OFF"}
                            state={status?.comfyui_reachable ? "ok" : "warn"}
                            detail={status?.comfyui_reachable ? (status?.detail || ":8188") : "Privado local y LoRAs requieren ComfyUI"}
                        />
                        <StatusPill
                            label={fluxReady ? "FLUX Uncensored listo" : "FLUX: falta HF_TOKEN"}
                            state={fluxReady ? "ok" : "warn"}
                            detail={fluxReady
                                ? (status?.flux_model || "HF Inference · token en .env")
                                : "Añade HF_TOKEN en backend/.env"}
                        />
                        <StatusPill
                            label={(status?.cloud_available || fluxReady) ? "Hugging Face conectado" : "Hugging Face no disponible"}
                            state={(status?.cloud_available || fluxReady) ? "ok" : "warn"}
                            detail={(status?.cloud_available || fluxReady)
                                ? "Token válido · foto sin refs usa FLUX en la nube"
                                : "Sin HF_TOKEN o sin conexión"}
                        />
                    </div>

                    <details className="engine-dialog__help">
                        <summary>
                            Mapa del sistema <ChevronDown size={14} style={{ display: "inline", marginLeft: 6, opacity: 0.6 }} />
                        </summary>
                        <div className="engine-dialog__help-body">
                            <ul>
                                <li>
                                    <strong>Foto (Crear Fotografía)</strong>: usa <em>HF Inference API + FLUX Uncensored</em> cuando
                                    el motor es HF Space o demo. Usa <em>ComfyUI + workflow flux_image.json</em> cuando el motor es
                                    ComfyUI local. HF Space de vídeo y HF Inference API de foto son servicios separados.
                                </li>
                                <li>
                                    <strong>Vídeo</strong> (i2v, t2v, extender) usa el motor de vídeo activo:
                                    HF Space Omni-Video-Factory (Wan2.2 vía Gradio/ZeroGPU) o ComfyUI local + WAN.
                                </li>
                                <li>
                                    <strong>Director / prompts</strong>: Ollama o llama-server (Gemma local). No genera píxeles.
                                </li>
                                <li>
                                    <strong>Gemini y Qwen</strong>: claves en este navegador para ayuda creativa y texto.
                                    Preview — no generan imágenes.
                                </li>
                                <li>
                                    <strong>Privacidad foto</strong>: HF Space = prompt enviado a HuggingFace.
                                    ComfyUI local = 100% privado.
                                </li>
                            </ul>
                        </div>
                    </details>

                    <section className="engine-dialog__section" aria-labelledby="engine-pixel-title">
                        <h3 id="engine-pixel-title" className="engine-dialog__section-title">
                            <Video size={12} style={{ display: "inline", marginRight: 4, verticalAlign: -1 }} />
                            Motor de vídeo e imagen (píxeles)
                        </h3>
                        <p className="engine-dialog__section-desc">
                            Motor activo para vídeo (i2v, t2v, extender). Foto usa HF FLUX API si el motor es HF Space,
                            o ComfyUI workflows si el motor es local. HF Space ≠ HF Inference API.
                        </p>
                        <div className="engine-dialog__cards">
                            {PIXEL_MODES.map((m) => {
                                const Icon = m.icon;
                                const active = cfg.mode === m.id;
                                return (
                                    <button
                                        key={m.id}
                                        type="button"
                                        onClick={() => setCfg({ ...cfg, mode: m.id })}
                                        data-testid={`engine-mode-${m.id}`}
                                        className={`engine-dialog__card${active ? " engine-dialog__card--active" : ""}`}
                                    >
                                        <div className="engine-dialog__card-head">
                                            <Icon size={20} className="engine-dialog__card-icon" style={{ color: m.color }} />
                                            <div className="engine-dialog__card-meta">
                                                <div className="engine-dialog__card-title-row">
                                                    <span className="engine-dialog__card-title">{m.label}</span>
                                                    <div className="engine-dialog__card-badges">
                                                        {active && (
                                                            <span className="engine-dialog__badge engine-dialog__badge--active">ACTIVO</span>
                                                        )}
                                                        <span className={`engine-dialog__badge engine-dialog__badge--${m.badge}`}>
                                                            {m.badge === "real" ? "REAL" : m.badge === "beta" ? "BETA" : "DEMO"}
                                                        </span>
                                                        <span className={`engine-dialog__badge engine-dialog__badge--${m.privacy}`}>
                                                            {m.privacy === "local" ? "Local" : "Cloud"}
                                                        </span>
                                                    </div>
                                                </div>
                                                <div className="engine-dialog__card-desc">
                                                    <strong style={{ color: "hsl(var(--text))" }}>{m.uses}</strong>
                                                    {" · "}{m.cost}. {m.desc}
                                                </div>
                                            </div>
                                        </div>
                                    </button>
                                );
                            })}
                        </div>

                        {(cfg.mode === "hf_space" || cfg.mode === "local_comfyui") && (
                            <div className="engine-dialog__fields fade-up">
                                {cfg.mode === "hf_space" && (
                                    <>
                                        <div className="label">HF Space ID</div>
                                        <input
                                            className="input"
                                            value={cfg.hf_space_id}
                                            onChange={(e) => setCfg({ ...cfg, hf_space_id: e.target.value })}
                                            data-testid="engine-hf-space-id"
                                        />
                                    </>
                                )}
                                <div className="label">Hugging Face Token (FLUX + Spaces)</div>
                                <input
                                    className="input"
                                    type="password"
                                    placeholder={fluxReady ? "Token ya cargado desde backend/.env" : "hf_..."}
                                    value={cfg.hf_token}
                                    onChange={(e) => setCfg({ ...cfg, hf_token: e.target.value })}
                                    data-testid="engine-hf-token"
                                />
                                {cfg.mode === "hf_space" && (
                                    <>
                                        <div className="label">Ruta API Gradio (opcional)</div>
                                        <input
                                            className="input"
                                            placeholder="ej. /_submit_i2v"
                                            value={cfg.hf_api_name}
                                            onChange={(e) => setCfg({ ...cfg, hf_api_name: e.target.value })}
                                            data-testid="engine-hf-api-name"
                                        />
                                        <p className="text-sm" style={{ color: "var(--text-muted)", margin: 0 }}>
                                            Copia el endpoint desde la pestaña API del Space si la generación falla.
                                        </p>
                                    </>
                                )}
                                {cfg.mode === "local_comfyui" && (
                                    <p className="text-sm" style={{ color: "var(--text-muted)", margin: 0 }}>
                                        El token de <code>backend/.env</code> ya alimenta FLUX (foto sin referencias).
                                        Solo pega uno nuevo aquí si quieres sustituirlo en memoria.
                                    </p>
                                )}
                            </div>
                        )}

                        {cfg.mode === "local_comfyui" && (
                            <div className="engine-dialog__fields fade-up">
                                <div className="label">URL de ComfyUI</div>
                                <input
                                    className="input"
                                    placeholder="http://127.0.0.1:8188"
                                    value={cfg.comfyui_url}
                                    onChange={(e) => setCfg({ ...cfg, comfyui_url: e.target.value })}
                                    data-testid="engine-comfyui-url"
                                />
                                <p className="text-sm" style={{ color: "var(--text-muted)", margin: 0 }}>
                                    Workflows: <span className="font-mono">backend/workflows/</span> (i2v, t2v, extend, flux_image).
                                </p>
                            </div>
                        )}
                    </section>

                    <section className="engine-dialog__section" aria-labelledby="engine-magi2-title" data-testid="engine-dialog-magi2">
                        <h3 id="engine-magi2-title" className="engine-dialog__section-title">
                            <KeyRound size={12} style={{ display: "inline", marginRight: 4, verticalAlign: -1 }} />
                            MAGI-2 · vídeo por API (Sand AI)
                        </h3>
                        <p className="engine-dialog__section-desc">
                            Motor extra de pago, en la nube, para Texto → vídeo e Imagen → vídeo (hasta 10 imágenes de referencia).
                            No sustituye a ComfyUI/Wan: se elige por clip en <em>Crear · Imagen → Vídeo</em> o <em>Texto → Vídeo</em>.
                        </p>
                        <div className="engine-dialog__fields fade-up">
                            <div className="label">
                                Clave API de Sand AI{" "}
                                <StatusPill
                                    label={magi2KeyPresent ? "Clave guardada" : "Sin clave"}
                                    state={magi2KeyPresent ? "ok" : "warn"}
                                />
                            </div>
                            <input
                                className="input"
                                type="password"
                                autoComplete="off"
                                placeholder={magi2KeyPresent ? "Clave ya guardada · pega otra para sustituirla" : "Pega tu clave de platform.sand.ai"}
                                value={cfg.magi2_api_key}
                                onChange={(e) => setCfg({ ...cfg, magi2_api_key: e.target.value })}
                                data-testid="engine-magi2-key"
                            />
                            <p className="text-sm" style={{ color: "var(--text-muted)", margin: 0 }}>
                                La clave se guarda solo en el backend de este equipo (como el token de HF) y nunca se vuelve a mostrar.
                                También vale <code>MAGI2_API_KEY</code> en <code>backend/.env</code>. Se activa con «Guardar y probar».
                            </p>
                            {magi2KeyPresent && (
                                <button
                                    type="button"
                                    className="btn btn-ghost"
                                    onClick={clearMagi2Key}
                                    disabled={busy}
                                    data-testid="engine-magi2-clear"
                                    style={{ alignSelf: "flex-start" }}
                                >
                                    Quitar clave guardada
                                </button>
                            )}
                            <p className="text-sm" style={{ color: "var(--text-muted)", margin: 0 }}>
                                Límites: solo 1080p, clips de {MAGI2_MIN_SECONDS} a {MAGI2_MAX_SECONDS} s, un clip por petición.
                                Sin 4K, sin extender ni editar vídeo, sin primer/último fotograma. El prompt y las imágenes se envían a
                                Sand AI (cobra por uso y aplica su moderación).
                            </p>
                        </div>
                    </section>

                    <section className="engine-dialog__section" aria-labelledby="engine-director-title">
                        <h3 id="engine-director-title" className="engine-dialog__section-title">
                            <MessageSquare size={12} style={{ display: "inline", marginRight: 4, verticalAlign: -1 }} />
                            Director IA — texto y prompts (local)
                        </h3>
                        <p className="engine-dialog__section-desc">
                            Ollama (recomendado) o llama-server con Gemma GGUF. No sustituye el motor de vídeo.
                        </p>
                        <div className="engine-dialog__nested" data-testid="engine-dialog-director">
                            <DirectorEngineSelector compact />
                        </div>
                    </section>

                    <section className="engine-dialog__section" aria-labelledby="engine-cloud-title">
                        <h3 id="engine-cloud-title" className="engine-dialog__section-title">
                            <Image size={12} style={{ display: "inline", marginRight: 4, verticalAlign: -1 }} />
                            APIs cloud — ayuda creativa (Preview)
                        </h3>
                        <p className="engine-dialog__section-desc">
                            Claves solo en este navegador. Qwen: prompts y texto. Gemini: asistente interno (configurable abajo).
                        </p>
                        <div className="engine-dialog__nested" data-testid="engine-dialog-external-providers">
                            <ExternalProvidersPanel compact />
                        </div>
                    </section>

                    {status && (
                        <div
                            className="engine-dialog__fields"
                            style={{ flexDirection: "row", alignItems: "flex-start", gap: "0.75rem" }}
                            data-testid="engine-status-block"
                        >
                            {status.connected ? (
                                <CheckCircle2 size={20} style={{ color: "var(--ok)", flexShrink: 0 }} />
                            ) : (
                                <AlertCircle size={20} style={{ color: "var(--err)", flexShrink: 0 }} />
                            )}
                            <div className="text-sm" style={{ flex: 1 }}>
                                <div className="font-mono uppercase tracking-wider text-xs" style={{ color: "var(--text-muted)" }}>
                                    Última prueba · {status.mode}
                                </div>
                                <div>{status.detail}</div>
                            </div>
                        </div>
                    )}
                </div>

                <footer className="engine-dialog__footer">
                    <button type="button" className="btn btn-ghost" onClick={onClose} data-testid="engine-cancel">
                        Cancelar
                    </button>
                    <button type="button" className="btn btn-primary" onClick={save} disabled={busy} data-testid="engine-save">
                        {busy ? "Guardando…" : "Guardar y probar"}
                    </button>
                </footer>
            </div>
        </div>
    );
}
