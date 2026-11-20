import { useCallback, useEffect, useRef, useState } from "react";

function SpeechCtor() {
    if (typeof window === "undefined") return null;
    return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function speechSupported() {
    return Boolean(SpeechCtor());
}

/** Dictado local (Chrome/Edge, es-ES). El de abajo a la derecha usa lo mismo. */
export function useSpeechDictation({ onResult } = {}) {
    const [listening, setListening] = useState(false);
    const recRef = useRef(null);
    const onResultRef = useRef(onResult);
    onResultRef.current = onResult;

    useEffect(() => {
        const Ctor = SpeechCtor();
        if (!Ctor) return undefined;
        const rec = new Ctor();
        rec.continuous = false;
        rec.interimResults = false;
        rec.lang = "es-ES";
        rec.onresult = (e) => {
            const t = e.results?.[0]?.[0]?.transcript || "";
            if (t) onResultRef.current?.(t.trim());
            setListening(false);
        };
        rec.onerror = () => setListening(false);
        rec.onend = () => setListening(false);
        recRef.current = rec;
        return () => {
            try { rec.stop(); } catch { /* noop */ }
            recRef.current = null;
        };
    }, []);

    const toggle = useCallback(() => {
        const rec = recRef.current;
        if (!rec) return false;
        if (listening) {
            try { rec.stop(); } catch { /* noop */ }
            setListening(false);
            return true;
        }
        try {
            rec.start();
            setListening(true);
            return true;
        } catch {
            setListening(false);
            return false;
        }
    }, [listening]);

    return { supported: Boolean(SpeechCtor()), listening, toggle };
}
