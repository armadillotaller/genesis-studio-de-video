import { useEffect, useState } from "react";
import { Loader2, Mic, MicOff, Sparkles, X } from "lucide-react";
import { formatAxiosDetail } from "../lib/api";
import { useSpeechDictation } from "../lib/useSpeechDictation";
import { askKleinPrompt, matchSpokenOption, writeKleinPrompt } from "../lib/kleinPromptAssist";

export default function KleinPromptAssist({
    prompt, act, pairing, partner, disabled, onApply, onError, onDictate,
}) {
    const [open, setOpen] = useState(false);
    const [loading, setLoading] = useState(false);
    const [writing, setWriting] = useState(false);
    const [questions, setQuestions] = useState([]);
    const [picked, setPicked] = useState({});
    const [engine, setEngine] = useState("");
    const canStart = Boolean((prompt || "").trim() || (act && act !== "libre"));

    const { supported: micOk, listening, toggle: toggleMic } = useSpeechDictation({
        onResult: (text) => {
            if (open && questions.length) {
                const pending = questions.find((q) => !picked[q.id]);
                const hit = matchSpokenOption(text, pending?.options || []);
                if (hit && pending) {
                    setPicked((prev) => ({ ...prev, [pending.id]: hit.id }));
                    return;
                }
            }
            onDictate?.(text);
        },
    });

    async function start() {
        if (disabled || loading || !canStart) return;
        setLoading(true);
        onError?.(null);
        try {
            const data = await askKleinPrompt({ message: prompt, act, pairing, partner });
            setQuestions(Array.isArray(data.questions) ? data.questions : []);
            setPicked({});
            setEngine(data.engine || "");
            setOpen(true);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        if (!open || !questions[0] || typeof window === "undefined" || !window.speechSynthesis) return undefined;
        try {
            const raw = JSON.parse(localStorage.getItem("genesis.assistant.v1") || "{}");
            if (raw.voiceEnabled === false) return undefined;
        } catch { /* noop */ }
        const q = questions[0];
        const opts = (q.options || []).map((o) => o.label).join(". ");
        const u = new SpeechSynthesisUtterance(`${q.prompt}. ${opts}`);
        u.lang = "es-ES";
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(u);
        return () => {
            try { window.speechSynthesis.cancel(); } catch { /* noop */ }
        };
    }, [open, questions]);

    async function write() {
        if (writing) return;
        setWriting(true);
        onError?.(null);
        try {
            const answers = questions.map((q) => {
                const choiceId = picked[q.id];
                const opt = (q.options || []).find((row) => row.id === choiceId);
                return {
                    id: q.id,
                    prompt: q.prompt,
                    choice_id: choiceId || "",
                    label: opt?.label || "",
                };
            }).filter((row) => row.choice_id);
            const data = await writeKleinPrompt({
                message: prompt, act, pairing, partner, answers,
            });
            onApply?.({
                prompt: data.prompt || "",
                act: data.act,
                pairing: data.pairing,
                partner: data.partner,
                frames: data.frames || [],
                session: Boolean(data.session),
            });
            setOpen(false);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setWriting(false);
        }
    }

    return (
        <div className="cf-camera-assist-wrap">
            <div className="cf-camera-chip-row">
            <button
                type="button"
                className="cf-camera-chip"
                data-testid="klein-prompt-assist"
                disabled={disabled || loading || !canStart}
                title={canStart ? "Gemma te pregunta y escribe un prompt detallado" : "Escribe qué quieres o elige un acto"}
                onClick={start}
            >
                {loading ? <Loader2 size={12} className="animate-spin" /> : <Sparkles size={12} />}
                {loading ? "Pensando..." : "Ayúdame con el prompt"}
            </button>
            <button
                type="button"
                className="cf-camera-chip"
                data-testid="klein-prompt-mic"
                data-active={listening || undefined}
                disabled={disabled || !micOk}
                title={micOk ? (listening ? "Parar dictado" : "Habla: se escribe en el recuadro") : "Este navegador no dicta. Usa Chrome o Edge."}
                onClick={toggleMic}
            >
                {listening ? <Mic size={12} /> : <MicOff size={12} />}
                {listening ? "Te escucho..." : "Hablar"}
            </button>
            </div>
            {open && (
                <div className="cf-camera-assist" data-testid="klein-prompt-assist-box">
                    <div className="cf-camera-assist__head">
                        <strong>Gemma te pregunta</strong>
                        <span>
                            {engine === "ollama" ? "Modelo local" : "Preguntas del programa"}
                            . Elige y luego escribe el prompt.
                        </span>
                        <button type="button" className="cf-camera-chip" onClick={() => setOpen(false)} aria-label="Cerrar">
                            <X size={12} />
                        </button>
                    </div>
                    {questions.map((q) => (
                        <div key={q.id} className="cf-camera-assist__q">
                            <div className="cf-camera-assist__q-title">{q.prompt}</div>
                            <div className="cf-camera-chip-row">
                                {(q.options || []).map((opt) => (
                                    <button
                                        key={opt.id}
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={picked[q.id] === opt.id || undefined}
                                        onClick={() => setPicked((prev) => ({ ...prev, [q.id]: opt.id }))}
                                    >
                                        {opt.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    ))}
                    <div className="cf-camera-chip-row" style={{ marginTop: "0.35rem" }}>
                        <button
                            type="button"
                            className="cf-camera-chip"
                            data-testid="klein-prompt-assist-write"
                            data-active="true"
                            disabled={writing}
                            onClick={write}
                        >
                            {writing ? <Loader2 size={12} className="animate-spin" /> : <Sparkles size={12} />}
                            {writing ? "Escribiendo..." : "Escribir el prompt"}
                        </button>
                        <button type="button" className="cf-camera-chip" onClick={() => setOpen(false)}>
                            Cancelar
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
