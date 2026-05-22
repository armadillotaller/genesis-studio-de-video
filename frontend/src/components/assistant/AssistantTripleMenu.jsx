import { useEffect, useMemo, useRef, useState } from "react";
import { Mic, MicOff, Volume2, VolumeX, Brain, X, Settings as SettingsIcon, Send, Sparkles } from "lucide-react";
import { createMockEngine } from "./assistantBridge";
import { getScreenInfo } from "./screenMap";
import "./assistant.css";

/**
 * Asistente IA canónico — botón triple global.
 * Solo UI/mock. El motor real conectará 02_VOICE_ENGINE
 * sustituyendo createMockEngine en assistantBridge.
 */

const STORAGE_KEY = "genesis.assistant.v1";

function loadPersisted() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true, ...JSON.parse(raw) };
    } catch { /* noop */ }
    return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true };
}

export default function AssistantTripleMenu({ view = "i2v" }) {
    const screenInfo = useMemo(() => getScreenInfo(view), [view]);
    const route = `/${view}`;
    const engine = useMemo(() => createMockEngine(), []);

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

    const recognitionRef = useRef(null);
    const endRef = useRef(null);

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
            if (t) setInput(prev => (prev ? prev + " " : "") + t);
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
        <div className="lov-assistant" data-lov-theme="sepia" data-testid="assistant-triple-menu">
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

                    {isConfigOpen ? (
                        <div className="lov-assist-config">
                            <div>
                                <div className="lov-assist-eyebrow" style={{ marginBottom: "0.5rem" }}>Personalidad del asistente</div>
                                <p className="lov-assist-config__note">
                                    Ajustes locales · se guardan en este navegador. El motor real los aplicará cuando se conecte 02_VOICE_ENGINE.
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
                            <div className="lov-assist-context">
                                <Sparkles size={11} className="lov-assist-context__spark" />
                                <span className="lov-assist-eyebrow lov-assist-eyebrow--inline">Contexto</span>
                                {screenInfo.chips.map(c => (
                                    <span key={c} className="lov-assist-chip">{c}</span>
                                ))}
                            </div>

                            <div className="lov-assist-chat">
                                {messages.length === 0 ? (
                                    <div className="lov-assist-chat__empty">
                                        <Brain size={28} style={{ marginBottom: "0.75rem", opacity: 0.4 }} />
                                        <p>
                                            Conversa, dicta o lanza un comando rápido.<br />
                                            Pantalla activa: <span className="lov-assist-chat__empty-accent">{screenInfo.label}</span>.
                                        </p>
                                    </div>
                                ) : (
                                    messages.map((m, i) => (
                                        <div key={i} className={"lov-assist-msg-row" + (m.role === "user" ? " lov-assist-msg-row--user" : "")}>
                                            <div className={"lov-assist-msg" + (m.role === "user" ? " lov-assist-msg--user" : " lov-assist-msg--assistant")}>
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
