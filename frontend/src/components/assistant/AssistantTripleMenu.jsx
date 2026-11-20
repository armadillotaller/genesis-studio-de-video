import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
    Mic, MicOff, Volume2, VolumeX, Brain, X, Settings as SettingsIcon, Send, Sparkles,
    Cloud, Cpu, PlugZap, Loader2,
} from "lucide-react";
import { api } from "../../lib/api";
import { createRealEngine } from "./assistantBridge";
import {
    ASSISTANT_PROVIDERS,
    assistantProviderStatus,
    getAssistantProviderMeta,
    loadAssistantProvider,
    saveAssistantProvider,
    isCloudProviderConfigured,
} from "../../lib/assistantProviderStore";
import { lovThemeForAppTheme } from "../../lib/themeBootstrap";
import { getScreenInfo } from "./screenMap";
import "./assistant.css";

/** Asistente IA canónico — chat vía POST /api/assistant/chat (Ollama local por defecto). */

const STORAGE_KEY = "genesis.assistant.v1";

function loadPersisted() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true, ...JSON.parse(raw) };
    } catch { /* noop */ }
    return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true };
}

export default function AssistantTripleMenu({ view = "i2v", theme = "light", onOpenEngineSettings }) {
    const screenInfo = useMemo(() => getScreenInfo(view), [view]);
    const route = `/${view}`;
    const engine = useMemo(() => createRealEngine(), []);

    const [persisted, setPersisted] = useState(() => loadPersisted());
    const { tone, character, rhythm, voiceEnabled } = persisted;
    const setPart = (p) => setPersisted(s => ({ ...s, ...p }));

    useEffect(() => {
        try { localStorage.setItem(STORAGE_KEY, JSON.stringify(persisted)); } catch { /* noop */ }
    }, [persisted]);

    const [isListening, setIsListening] = useState(false);
    const [isOpen, setIsOpen] = useState(false);
    const [isConfigOpen, setIsConfigOpen] = useState(false);
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [pending, setPending] = useState(false);
    const [providerId, setProviderId] = useState(() => loadAssistantProvider());
    const [ollamaOk, setOllamaOk] = useState(null);
    const [probeBusy, setProbeBusy] = useState(false);

    const providerMeta = useMemo(() => getAssistantProviderMeta(providerId), [providerId]);
    const providerStatus = useMemo(
        () => assistantProviderStatus(providerId, { ollamaOk }),
        [providerId, ollamaOk],
    );

    const refreshOllama = useCallback(() => {
        if (providerId !== "ollama") return;
        api.get("/narrative/ollama-health")
            .then(() => setOllamaOk(true))
            .catch(() => setOllamaOk(false));
    }, [providerId]);

    useEffect(() => {
        const onProvider = (e) => {
            const id = e?.detail?.id;
            if (id) setProviderId(id);
        };
        window.addEventListener("genesis-assistant-provider", onProvider);
        return () => window.removeEventListener("genesis-assistant-provider", onProvider);
    }, []);

    useEffect(() => {
        if (isOpen) refreshOllama();
    }, [isOpen, refreshOllama]);

    const selectProvider = (id) => {
        saveAssistantProvider(id);
        setProviderId(id);
        if (id === "ollama") refreshOllama();
    };

    const probeProvider = async () => {
        setProbeBusy(true);
        try {
            if (providerId === "ollama") {
                await api.get("/narrative/ollama-health");
                setOllamaOk(true);
            } else {
                await api.post("/providers/test", {
                    provider_id: providerId === "mock" ? "qwen_dashscope" : providerId,
                    base_url: "",
                    model: "",
                    has_api_key: providerId !== "mock",
                });
            }
        } catch {
            if (providerId === "ollama") setOllamaOk(false);
        } finally {
            setProbeBusy(false);
        }
    };

    const recognitionRef = useRef(null);
    const endRef = useRef(null);
    const viewRef = useRef(view);
    viewRef.current = view;

    useEffect(() => {
        if (typeof window === "undefined") return;
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) return;
        const rec = new SR();
        rec.continuous = false;
        rec.interimResults = false;
        rec.lang = "es-ES";
        rec.onresult = (e) => {
            const t = e.results?.[0]?.[0]?.transcript ?? "";
            if (t) {
                setInput(prev => (prev ? prev + " " : "") + t);
                try {
                    window.dispatchEvent(new CustomEvent("genesis-dictate", {
                        detail: { transcript: t, view: viewRef.current },
                    }));
                } catch { /* noop */ }
            }
            setIsListening(false);
        };
        rec.onerror = () => setIsListening(false);
        rec.onend = () => setIsListening(false);
        recognitionRef.current = rec;
    }, []);

    useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, pending]);

    const speak = (text) => {
        if (!voiceEnabled || typeof window === "undefined" || !("speechSynthesis" in window)) return;
        const u = new SpeechSynthesisUtterance(text);
        u.lang = "es-ES";
        window.speechSynthesis.speak(u);
    };

    const toggleListening = () => {
        const rec = recognitionRef.current;
        if (!rec) { setIsListening(v => !v); return; }
        if (isListening) { try { rec.stop(); } catch { /* noop */ } setIsListening(false); }
        else { try { rec.start(); setIsListening(true); } catch { /* noop */ } }
    };

    const statusBanner = useMemo(() => {
        if (providerId === "ollama" && ollamaOk === false) {
            return "Ollama no disponible. Inicia «ollama serve» o cambia de proveedor.";
        }
        if (providerMeta.backend === "preview" && providerMeta.storeId && !isCloudProviderConfigured(providerId)) {
            return `${providerMeta.label}: Preview — configura API key en Configurar motores (sin llamada automática al chat).`;
        }
        if (providerId === "mock") {
            return "Modo demo: respuestas de ejemplo si el backend no responde.";
        }
        if (providerId === "ollama" && ollamaOk === true) {
            return "Conectado a Ollama local vía backend (POST /api/assistant/chat).";
        }
        return null;
    }, [providerId, ollamaOk, providerMeta]);

    const send = async (text, mode = "conversar") => {
        const t = text.trim();
        if (!t || pending) return;
        setInput("");
        setMessages(m => [...m, { role: "user", content: t, createdAt: new Date().toISOString() }]);
        setPending(true);
        try {
            const reply = await engine.sendMessage(t, {
                screen: screenInfo.screen,
                route,
                outputTarget: screenInfo.outputTarget,
                mode,
            });
            setMessages(m => [...m, reply]);
            speak(reply.content);
        } finally {
            setPending(false);
        }
    };

    const runCommand = async (label) => {
        if (pending) return;
        setMessages(m => [...m, { role: "user", content: label, createdAt: new Date().toISOString() }]);
        setPending(true);
        try {
            const reply = await engine.runCommand(label, {
                screen: screenInfo.screen,
                route,
                outputTarget: screenInfo.outputTarget,
                mode: "comandos",
            });
            setMessages(m => [...m, reply]);
        } finally { setPending(false); }
    };

    return (
        <div
            className="lov-assistant"
            data-lov-theme={lovThemeForAppTheme(theme)}
            data-testid="assistant-triple-menu"
        >
            <div className="lov-assist-toolbar" role="toolbar" aria-label="Asistente IA">
                <button
                    type="button"
                    onClick={toggleListening}
                    title="Dictar por voz"
                    aria-label="Activar dictado por voz"
                    className={"lov-assist-toolbar__btn" + (isListening ? " lov-assist-toolbar__btn--listening" : "")}
                    data-testid="assistant-mic-btn"
                >
                    {isListening ? <Mic size={15} /> : <MicOff size={15} />}
                </button>

                <div className="lov-assist-toolbar__sep" />

                <button
                    type="button"
                    onClick={() => setPart({ voiceEnabled: !voiceEnabled })}
                    title={voiceEnabled ? "Voz activada" : "Voz silenciada"}
                    aria-label="Alternar voz del asistente"
                    className={"lov-assist-toolbar__btn" + (voiceEnabled ? " lov-assist-toolbar__btn--voice-on" : "")}
                    data-testid="assistant-voice-btn"
                >
                    {voiceEnabled ? <Volume2 size={15} /> : <VolumeX size={15} />}
                </button>

                <div className="lov-assist-toolbar__sep" />

                <button
                    type="button"
                    onClick={() => setIsOpen(v => !v)}
                    title="Abrir panel del Asistente IA"
                    aria-label="Abrir asistente"
                    className={
                        "lov-assist-toolbar__btn lov-assist-toolbar__btn--ia" +
                        (isOpen ? " lov-assist-toolbar__btn--ia-open" : "")
                    }
                    data-testid="assistant-ia-btn"
                >
                    <Brain size={15} />
                    <span className="lov-assist-toolbar__ia-label">IA</span>
                </button>
            </div>

            {isOpen && (
                <div className="lov-assist-panel" role="dialog" aria-label="Panel del Asistente IA">
                    <div className="lov-assist-panel__header">
                        <div className="lov-assist-panel__icon">
                            <Brain size={16} />
                        </div>
                        <div className="lov-assist-panel__title-wrap">
                            <div className="lov-assist-eyebrow">Asistente · Génesis</div>
                            <div className="lov-assist-panel__screen">{screenInfo.label}</div>
                        </div>
                        <button
                            type="button"
                            onClick={() => setIsConfigOpen(v => !v)}
                            className="lov-assist-panel__icon-btn"
                            title="Configuración"
                            aria-label="Configuración"
                        >
                            <SettingsIcon size={14} />
                        </button>
                        <button
                            type="button"
                            onClick={() => setIsOpen(false)}
                            className="lov-assist-panel__icon-btn"
                            title="Cerrar"
                            aria-label="Cerrar"
                        >
                            <X size={14} />
                        </button>
                    </div>

                    <div className="lov-assist-provider" data-testid="assistant-provider-bar">
                        <div className="lov-assist-provider__label">
                            <span className="lov-assist-eyebrow">Proveedor IA</span>
                            <span className={`lov-assist-provider__status lov-assist-provider__status--${providerStatus.state}`}>
                                {providerStatus.label}
                            </span>
                        </div>
                        <div className="lov-assist-provider__chips" role="listbox" aria-label="Proveedor IA activo">
                            {ASSISTANT_PROVIDERS.map((p) => (
                                <button
                                    key={p.id}
                                    type="button"
                                    role="option"
                                    aria-selected={providerId === p.id}
                                    className={"lov-assist-chip lov-assist-provider__chip" + (providerId === p.id ? " lov-assist-provider__chip--on" : "")}
                                    onClick={() => selectProvider(p.id)}
                                    data-testid={`assistant-provider-${p.id}`}
                                    title={`${p.uses} · ${p.privacy === "local" ? "Local" : "Cloud"}`}
                                >
                                    {p.id === "ollama" ? <Cpu size={10} className="inline mr-0.5" /> : null}
                                    {p.storeId ? <Cloud size={10} className="inline mr-0.5" /> : null}
                                    {p.short}
                                </button>
                            ))}
                        </div>
                        <p className="lov-assist-provider__meta">
                            {providerMeta.uses}
                            {" · "}
                            {providerMeta.privacy === "local" ? "Local · " + providerMeta.cost : "Cloud · " + providerMeta.cost}
                            {providerMeta.backend === "preview" && providerId !== "ollama" && providerId !== "mock"
                                ? " · Preview (configura clave en Ajustes)"
                                : ""}
                        </p>
                        <div className="lov-assist-provider__actions">
                            <button
                                type="button"
                                className="lov-assist-chip"
                                disabled={probeBusy}
                                onClick={probeProvider}
                                data-testid="assistant-provider-probe"
                            >
                                {probeBusy ? <Loader2 size={11} className="animate-spin inline" /> : <PlugZap size={11} className="inline" />}
                                {" "}Probar
                            </button>
                            {onOpenEngineSettings && (
                                <button
                                    type="button"
                                    className="lov-assist-chip"
                                    onClick={onOpenEngineSettings}
                                    data-testid="assistant-open-settings"
                                >
                                    Configurar motores
                                </button>
                            )}
                        </div>
                    </div>

                    {isConfigOpen ? (
                        <div className="lov-assist-config">
                            <div>
                                <div className="lov-assist-eyebrow" style={{ marginBottom: "0.5rem" }}>Personalidad del asistente</div>
                                <p className="lov-assist-config__note">
                                    Ajustes locales · se guardan en este navegador. El tono del chat usa el proveedor seleccionado arriba (Ollama por defecto).
                                </p>
                            </div>
                            <Slider label="Tono" value={tone} onChange={v => setPart({ tone: v })} left="Profesional" right="Entusiasta" />
                            <Slider label="Carácter" value={character} onChange={v => setPart({ character: v })} left="Formal" right="Informal" />
                            <Slider label="Ritmo" value={rhythm} onChange={v => setPart({ rhythm: v })} left="Pausado" right="Dinámico" />
                            <button
                                type="button"
                                onClick={() => setIsConfigOpen(false)}
                                className="lov-assist-btn-primary lov-assist-btn-primary--wide"
                            >
                                Guardar ajustes
                            </button>
                        </div>
                    ) : (
                        <>
                            {statusBanner && (
                                <div
                                    className={`lov-assist-banner${providerId === "ollama" && ollamaOk === false ? " lov-assist-banner--warn" : ""}`}
                                    data-testid="assistant-status-banner"
                                    role="status"
                                >
                                    {statusBanner}
                                </div>
                            )}

                            <div className="lov-assist-context">
                                <Sparkles size={11} className="lov-assist-context__spark" />
                                <span className="lov-assist-eyebrow lov-assist-eyebrow--inline">Contexto</span>
                                {screenInfo.chips.map(c => (
                                    <button
                                        key={c}
                                        type="button"
                                        className="lov-assist-chip"
                                        title="Atajo: enviar sugerencia al asistente"
                                        onClick={() => send(c)}
                                        disabled={pending}
                                    >
                                        {c}
                                    </button>
                                ))}
                            </div>

                            <div className="lov-assist-chat">
                                {messages.length === 0 ? (
                                    <div className="lov-assist-chat__empty">
                                        <Brain size={28} style={{ marginBottom: "0.75rem", opacity: 0.4 }} />
                                        <p>
                                            Conversa con <strong>Ollama</strong> (local) o elige Gemini/Qwen (Preview).<br />
                                            Pantalla: <span className="lov-assist-chat__empty-accent">{screenInfo.label}</span>.
                                            {providerId === "ollama" && ollamaOk === false && (
                                                <>
                                                    <br />
                                                    <span style={{ color: "hsl(45 90% 55%)" }}>Ollama apagado — no habrá chat real hasta conectar.</span>
                                                </>
                                            )}
                                        </p>
                                    </div>
                                ) : (
                                    messages.map((m, i) => (
                                        <div key={i} className={"lov-assist-msg-row" + (m.role === "user" ? " lov-assist-msg-row--user" : "")}>
                                            <div className={"lov-assist-msg" + (m.role === "user" ? " lov-assist-msg--user" : " lov-assist-msg--assistant")}>
                                                {m.role === "assistant" && (m.engine || m.source) && (
                                                    <div className={"lov-assist-msg__engine" + (m.source === "fallback" ? " lov-assist-msg__engine--fallback" : "")}>
                                                        {m.engine || "—"}{m.model ? ` · ${m.model}` : ""}
                                                        {m.source === "fallback" ? " · aviso" : m.source === "backend" ? " · backend" : ""}
                                                    </div>
                                                )}
                                                {m.content}
                                                {m.actions && m.actions.length > 0 && (
                                                    <div className="lov-assist-msg__actions">
                                                        {m.actions.map(a => (
                                                            <button
                                                                key={a.id}
                                                                type="button"
                                                                title="Mock · pendiente de motor"
                                                                className="lov-assist-chip"
                                                            >
                                                                {a.label}
                                                            </button>
                                                        ))}
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    ))
                                )}
                                {pending && (
                                    <div className="lov-assist-msg-row">
                                        <div className="lov-assist-msg--pending">pensando…</div>
                                    </div>
                                )}
                                <div ref={endRef} />
                            </div>

                            <div className="lov-assist-commands">
                                {["Generar escena", "Continuar historia", "Revisar diálogo"].map(c => (
                                    <button key={c} type="button" onClick={() => runCommand(c)} className="lov-assist-chip">
                                        {c}
                                    </button>
                                ))}
                            </div>

                            <div className="lov-assist-input-row">
                                <div className="lov-assist-input-wrap">
                                    <input
                                        className="lov-assist-input"
                                        value={input}
                                        onChange={(e) => setInput(e.target.value)}
                                        onKeyDown={(e) => { if (e.key === "Enter") send(input); }}
                                        placeholder={`Escribe a Génesis · ${screenInfo.label}…`}
                                    />
                                    <button
                                        type="button"
                                        onClick={() => send(input)}
                                        disabled={!input.trim() || pending}
                                        className="lov-assist-btn-primary lov-assist-btn-primary--icon"
                                        aria-label="Enviar"
                                    >
                                        <Send size={14} />
                                    </button>
                                </div>
                            </div>
                        </>
                    )}
                </div>
            )}
        </div>
    );
}

function Slider({ label, value, onChange, left, right }) {
    return (
        <div className="lov-assist-slider">
            <div className="lov-assist-slider__head">
                <label className="lov-assist-eyebrow">{label}</label>
                <span className="lov-assist-slider__value">{value}%</span>
            </div>
            <input
                type="range"
                min={0}
                max={100}
                value={value}
                onChange={(e) => onChange(parseInt(e.target.value, 10))}
                className="lov-assist-slider__range"
            />
            <div className="lov-assist-slider__labels">
                <span>{left}</span>
                <span>{right}</span>
            </div>
        </div>
    );
}
