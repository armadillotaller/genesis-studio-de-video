/** Polling genérico GET recurso (lotes age mirror, series foto, etc.). */
import { useEffect, useRef } from "react";
import { api } from "./api";

/**
 * @param {string|null} path — ruta relativa /api (sin prefijo)
 * @param {{
 *   enabled?: boolean,
 *   intervalMs?: number,
 *   resetKey?: string|number,
 *   stopOnTerminal?: boolean,
 *   isTerminal?: (data: object) => boolean,
 *   onUpdate?: (data: object) => void,
 *   onTerminal?: (data: object) => void,
 *   onError?: (err: unknown) => void,
 * }} options
 */
export function useResourcePoll(path, options = {}) {
    const {
        enabled = true,
        intervalMs = 3000,
        resetKey = 0,
        stopOnTerminal = true,
        isTerminal = () => false,
        onUpdate,
        onTerminal,
        onError,
    } = options;

    const callbacksRef = useRef({ onUpdate, onTerminal, onError, isTerminal, stopOnTerminal });
    callbacksRef.current = { onUpdate, onTerminal, onError, isTerminal, stopOnTerminal };

    useEffect(() => {
        if (!path || !enabled) return undefined;

        let cancelled = false;
        let timer = null;

        const tick = async () => {
            try {
                const r = await api.get(path);
                if (cancelled) return;
                const data = r.data;
                callbacksRef.current.onUpdate?.(data);
                if (callbacksRef.current.isTerminal(data)) {
                    callbacksRef.current.onTerminal?.(data);
                    if (callbacksRef.current.stopOnTerminal && timer) {
                        clearInterval(timer);
                        timer = null;
                    }
                }
            } catch (err) {
                if (!cancelled) callbacksRef.current.onError?.(err);
            }
        };

        tick();
        timer = setInterval(tick, intervalMs);
        return () => {
            cancelled = true;
            if (timer) clearInterval(timer);
        };
    }, [path, enabled, intervalMs, resetKey]);
}
