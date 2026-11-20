/** Polling unificado de jobs Génesis (GET /api/jobs/:id). */
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";

const DEFAULT_TERMINAL = new Set(["completed", "failed", "cancelled"]);

/**
 * @param {string|null|undefined} jobId
 * @param {{
 *   enabled?: boolean,
 *   intervalMs?: number,
 *   maxErrors?: number,
 *   terminalStatuses?: Set<string>|string[],
 *   onUpdate?: (job: object) => void,
 *   onTerminal?: (job: object) => void,
 *   onError?: (err: unknown) => void,
 * }} options
 */
export function useJobPoll(jobId, options = {}) {
    const {
        enabled = true,
        intervalMs = 1500,
        maxErrors = 6,
        terminalStatuses = DEFAULT_TERMINAL,
        onUpdate,
        onTerminal,
        onError,
    } = options;

    const terminal = useRef(
        terminalStatuses instanceof Set ? terminalStatuses : new Set(terminalStatuses),
    ).current;

    const [job, setJob] = useState(null);
    const [polling, setPolling] = useState(false);
    const timerRef = useRef(null);
    const errCountRef = useRef(0);
    const callbacksRef = useRef({ onUpdate, onTerminal, onError });
    callbacksRef.current = { onUpdate, onTerminal, onError };

    const stop = useCallback(() => {
        if (timerRef.current) {
            clearInterval(timerRef.current);
            timerRef.current = null;
        }
        setPolling(false);
    }, []);

    const pollOnce = useCallback(async (id) => {
        const r = await api.get(`/jobs/${id}`);
        const data = r.data;
        setJob(data);
        callbacksRef.current.onUpdate?.(data);
        if (terminal.has(data.status)) {
            stop();
            callbacksRef.current.onTerminal?.(data);
        }
        return data;
    }, [stop, terminal]);

    useEffect(() => {
        if (!jobId || !enabled) {
            stop();
            return undefined;
        }
        if (job?.id === jobId && terminal.has(job.status)) {
            return undefined;
        }

        errCountRef.current = 0;
        setPolling(true);

        const tick = async () => {
            try {
                await pollOnce(jobId);
                errCountRef.current = 0;
            } catch (err) {
                errCountRef.current += 1;
                if (errCountRef.current >= maxErrors) {
                    stop();
                    callbacksRef.current.onError?.(err);
                }
            }
        };

        tick();
        timerRef.current = setInterval(tick, intervalMs);
        return stop;
    }, [jobId, enabled, intervalMs, maxErrors, pollOnce, stop]); // eslint-disable-line react-hooks/exhaustive-deps

    return { job, polling, stop, pollOnce };
}
