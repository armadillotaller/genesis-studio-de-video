import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { Mic, MicOff, Volume2, VolumeX, Brain, X, Settings as SettingsIcon, Send, Sparkles } from "lucide-react";
import { createMockEngine, type AssistantMessage } from "./assistantBridge";
import { getScreenInfo } from "./screenMap";

/**
 * Asistente IA canónico — botón triple global.
 * Adaptado al canon Halia/Génesis (dark + cobre/sepia).
 * Solo UI/mock. El motor real lo conectará 02_VOICE_ENGINE desde Cursor
 * sustituyendo createMockEngine en assistantBridge.
 */

const STORAGE_KEY = "genesis.assistant.v1";

interface Persisted {
  tone: number;
  character: number;
  rhythm: number;
  voiceEnabled: boolean;
}

function loadPersisted(): Persisted {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true, ...JSON.parse(raw) };
  } catch { /* noop */ }
  return { tone: 50, character: 50, rhythm: 50, voiceEnabled: true };
}

export function AssistantTripleMenu() {
  const { pathname } = useLocation();
  const screenInfo = useMemo(() => getScreenInfo(pathname), [pathname]);
  const engine = useMemo(() => createMockEngine(), []);

  const [persisted, setPersisted] = useState<Persisted>(() => loadPersisted());
  const { tone, character, rhythm, voiceEnabled } = persisted;
  const setPart = (p: Partial<Persisted>) => setPersisted(s => ({ ...s, ...p }));

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(persisted)); } catch { /* noop */ }
  }, [persisted]);

  const [isListening, setIsListening] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [isConfigOpen, setIsConfigOpen] = useState(false);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);

  const recognitionRef = useRef<any>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return;
    const rec = new SR();
    rec.continuous = false;
    rec.interimResults = false;
    rec.lang = "es-ES";
    rec.onresult = (e: any) => {
      const t = e.results?.[0]?.[0]?.transcript ?? "";
      if (t) setInput(prev => (prev ? prev + " " : "") + t);
      setIsListening(false);
    };
    rec.onerror = () => setIsListening(false);
    rec.onend = () => setIsListening(false);
    recognitionRef.current = rec;
  }, []);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, pending]);

  const speak = (text: string) => {
    if (!voiceEnabled || typeof window === "undefined" || !("speechSynthesis" in window)) return;
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "es-ES";
    window.speechSynthesis.speak(u);
  };

  const toggleListening = () => {
    const rec = recognitionRef.current;
    if (!rec) { setIsListening(v => !v); return; } // toggle visual si no hay API
    if (isListening) { try { rec.stop(); } catch {/*noop*/} setIsListening(false); }
    else { try { rec.start(); setIsListening(true); } catch {/*noop*/} }
  };

  const send = async (text: string, mode: "conversar" | "comandos" = "conversar") => {
    const t = text.trim();
    if (!t || pending) return;
    setInput("");
    setMessages(m => [...m, { role: "user", content: t, createdAt: new Date().toISOString() }]);
    setPending(true);
    try {
      const reply = await engine.sendMessage(t, {
        screen: screenInfo.screen,
        route: pathname,
        outputTarget: screenInfo.outputTarget,
        mode,
      });
      setMessages(m => [...m, reply]);
      speak(reply.content);
    } finally {
      setPending(false);
    }
  };

  const runCommand = async (label: string) => {
    if (pending) return;
    setMessages(m => [...m, { role: "user", content: label, createdAt: new Date().toISOString() }]);
    setPending(true);
    try {
      const reply = await engine.runCommand(label, {
        screen: screenInfo.screen,
        route: pathname,
        outputTarget: screenInfo.outputTarget,
        mode: "comandos",
      });
      setMessages(m => [...m, reply]);
    } finally { setPending(false); }
  };

  return (
    <>
      {/* BOTÓN TRIPLE FLOTANTE */}
      <div
        className="fixed z-[60] bottom-5 right-5 inline-flex items-center rounded-pill overflow-hidden border border-accent/40 bg-panel/85 backdrop-blur-md shadow-glow"
        role="toolbar"
        aria-label="Asistente IA"
      >
        {/* 1 · Micrófono */}
        <button
          onClick={toggleListening}
          title="Dictar por voz"
          aria-label="Activar dictado por voz"
          className={
            "h-10 px-3.5 flex items-center justify-center transition-colors " +
            (isListening
              ? "bg-accent/20 text-accent ring-1 ring-inset ring-accent/50"
              : "text-muted hover:text-accent hover:bg-elev/60")
          }
        >
          {isListening
            ? <Mic size={15} className="animate-pulse text-danger" />
            : <MicOff size={15} />}
        </button>

        <div className="w-px h-6 bg-border/70" />

        {/* 2 · Voz / TTS */}
        <button
          onClick={() => setPart({ voiceEnabled: !voiceEnabled })}
          title={voiceEnabled ? "Voz activada" : "Voz silenciada"}
          aria-label="Alternar voz del asistente"
          className={
            "h-10 px-3.5 flex items-center justify-center transition-colors " +
            (voiceEnabled
              ? "text-accent hover:bg-elev/60"
              : "text-muted hover:text-accent hover:bg-elev/60")
          }
        >
          {voiceEnabled ? <Volume2 size={15} /> : <VolumeX size={15} />}
        </button>

        <div className="w-px h-6 bg-border/70" />

        {/* 3 · IA / Panel */}
        <button
          onClick={() => setIsOpen(v => !v)}
          title="Abrir panel del Asistente IA"
          aria-label="Abrir asistente"
          className={
            "h-10 pl-3 pr-4 flex items-center gap-1.5 text-[12.5px] font-medium tracking-wide transition-colors " +
            (isOpen
              ? "bg-accent text-bg"
              : "text-accent hover:bg-accent/15")
          }
        >
          <Brain size={15} />
          <span className="font-mono uppercase text-[10.5px]">IA</span>
        </button>
      </div>

      {/* PANEL LATERAL */}
      {isOpen && (
        <div
          className="fixed top-12 right-0 bottom-0 z-[55] w-full max-w-[400px] bg-panel border-l border-border/60 shadow-soft flex flex-col animate-slide-in-right"
          role="dialog"
          aria-label="Panel del Asistente IA"
        >
          {/* Header */}
          <div className="flex items-center gap-3 px-5 py-4 border-b border-border/40 bg-elev/40">
            <div className="w-9 h-9 rounded-md bg-accent/15 border border-accent/40 flex items-center justify-center text-accent">
              <Brain size={16} />
            </div>
            <div className="flex-1 min-w-0">
              <div className="eyebrow">Asistente · Génesis</div>
              <div className="text-[12px] text-muted font-mono truncate">{screenInfo.label}</div>
            </div>
            <button
              onClick={() => setIsConfigOpen(v => !v)}
              className="w-8 h-8 rounded-md border border-border/60 hover:border-accent/40 flex items-center justify-center text-muted hover:text-accent transition-colors"
              title="Configuración"
              aria-label="Configuración"
            >
              <SettingsIcon size={14} />
            </button>
            <button
              onClick={() => setIsOpen(false)}
              className="w-8 h-8 rounded-md border border-border/60 hover:border-accent/40 flex items-center justify-center text-muted hover:text-accent transition-colors"
              title="Cerrar"
              aria-label="Cerrar"
            >
              <X size={14} />
            </button>
          </div>

          {isConfigOpen ? (
            <div className="flex-1 overflow-auto p-5 space-y-7">
              <div>
                <div className="eyebrow mb-2">Personalidad del asistente</div>
                <p className="text-[11.5px] text-muted leading-relaxed">
                  Ajustes locales · se guardan en este navegador. El motor real los aplicará cuando Cursor conecte 02_VOICE_ENGINE.
                </p>
              </div>
              <Slider label="Tono"     value={tone}      onChange={v => setPart({ tone: v })}      left="Profesional" right="Entusiasta"/>
              <Slider label="Carácter" value={character} onChange={v => setPart({ character: v })} left="Formal"      right="Informal"/>
              <Slider label="Ritmo"    value={rhythm}    onChange={v => setPart({ rhythm: v })}    left="Pausado"     right="Dinámico"/>
              <button
                onClick={() => setIsConfigOpen(false)}
                className="btn-primary w-full !py-2.5 text-[12.5px]"
              >
                Guardar ajustes
              </button>
            </div>
          ) : (
            <>
              {/* Chips contextuales */}
              <div className="px-5 py-3 border-b border-border/40 flex items-center gap-1.5 flex-wrap">
                <Sparkles size={11} className="text-accent" />
                <span className="eyebrow !mb-0 mr-1">Contexto</span>
                {screenInfo.chips.map(c => (
                  <span key={c} className="chip font-mono !text-[10.5px]">{c}</span>
                ))}
              </div>

              {/* Conversación */}
              <div className="flex-1 overflow-auto p-5 space-y-3 bg-bg/30">
                {messages.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-center text-muted/70 px-6">
                    <Brain size={28} className="mb-3 opacity-40" />
                    <p className="text-[12.5px] leading-relaxed">
                      Conversa, dicta o lanza un comando rápido.<br/>
                      Pantalla activa: <span className="text-accent">{screenInfo.label}</span>.
                    </p>
                  </div>
                ) : (
                  messages.map((m, i) => (
                    <div key={i} className={"flex " + (m.role === "user" ? "justify-end" : "")}>
                      <div className={
                        "max-w-[85%] px-3.5 py-2.5 rounded-md text-[12.5px] leading-relaxed whitespace-pre-line border " +
                        (m.role === "user"
                          ? "bg-accent/10 border-accent/25"
                          : "bg-elev/60 border-border/60")
                      }>
                        {m.content}
                        {m.actions && m.actions.length > 0 && (
                          <div className="mt-2 pt-2 border-t border-border/40 flex flex-wrap gap-1.5">
                            {m.actions.map(a => (
                              <button
                                key={a.id}
                                title="Mock · pendiente de motor"
                                className="chip !text-[10.5px] hover:border-accent/40"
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
                  <div className="flex">
                    <div className="px-3.5 py-2.5 rounded-md text-[12px] text-muted bg-elev/60 border border-border/60 font-mono">
                      pensando…
                    </div>
                  </div>
                )}
                <div ref={endRef} />
              </div>

              {/* Comandos rápidos */}
              <div className="px-4 py-2.5 border-t border-border/40 flex items-center gap-1.5 flex-wrap">
                {["Generar escena", "Continuar historia", "Revisar diálogo"].map(c => (
                  <button
                    key={c}
                    onClick={() => runCommand(c)}
                    className="chip !text-[10.5px] hover:border-accent/40"
                  >
                    {c}
                  </button>
                ))}
              </div>

              {/* Input */}
              <div className="p-3 border-t border-border/40 bg-elev/30">
                <div className="flex items-center gap-2">
                  <input
                    className="input flex-1"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => { if (e.key === "Enter") send(input); }}
                    placeholder={`Escribe a Génesis · ${screenInfo.label}…`}
                  />
                  <button
                    onClick={() => send(input)}
                    disabled={!input.trim() || pending}
                    className="btn-primary !p-2.5 disabled:opacity-50"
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
    </>
  );
}

function Slider({ label, value, onChange, left, right }: {
  label: string; value: number; onChange: (v: number) => void; left: string; right: string;
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="eyebrow !mb-0">{label}</label>
        <span className="font-mono text-[10.5px] text-muted">{value}%</span>
      </div>
      <input
        type="range" min={0} max={100} value={value}
        onChange={(e) => onChange(parseInt(e.target.value))}
        className="w-full h-1.5 bg-border/70 rounded-pill appearance-none cursor-pointer"
        style={{ accentColor: "hsl(var(--accent))" }}
      />
      <div className="flex justify-between text-[10.5px] font-mono text-muted">
        <span>{left}</span><span>{right}</span>
      </div>
    </div>
  );
}

export default AssistantTripleMenu;
