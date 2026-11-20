/** Polling de jobs con resultado imagen/vídeo (escultor, identidad, etc.). */
import { useCallback, useState } from "react";
import { absUrl, formatAxiosDetail } from "./api";
import { formatJobFailure } from "./apiErrors";
import { useJobPoll } from "./useJobPoll";

/**
 * @param {{
 *   onError?: (msg: string|null) => void,
 *   setSubmitting?: (v: boolean) => void,
 * }} options
 */
export function useImageJobPoll({ onError, setSubmitting } = {}) {
    const [jobId, setJobId] = useState(null);
    const [jobStatus, setJobStatus] = useState(null);
    const [resultUrl, setResultUrl] = useState(null);

    const resetJob = useCallback(() => {
        setJobId(null);
        setJobStatus(null);
    }, []);

    const { polling, stop } = useJobPoll(jobId, {
        enabled: Boolean(jobId),
        intervalMs: 1500,
        onUpdate: (data) => setJobStatus(data),
        onTerminal: (data) => {
            setSubmitting?.(false);
            const out = data.image_url || data.thumbnail_url || data.video_url;
            if (data.status === "completed") {
                if (out) {
                    setResultUrl(absUrl(out));
                    onError?.(null);
                } else {
                    setResultUrl(null);
                    onError?.("El trabajo terminó pero no hay URL de resultado (revisa el backend).");
                }
            } else if (data.status === "failed") {
                setResultUrl(null);
                onError?.(formatJobFailure(data));
            }
        },
        onError: (err) => {
            setSubmitting?.(false);
            onError?.(formatAxiosDetail(err) || "No se pudo leer el estado del trabajo.");
        },
    });

    const beginJob = useCallback((job) => {
        stop();
        setResultUrl(null);
        setJobStatus(job || null);
        setJobId(job?.id || null);
    }, [stop]);

    const clearJob = useCallback(() => {
        stop();
        resetJob();
    }, [stop, resetJob]);

    return {
        jobId,
        jobStatus,
        resultUrl,
        setResultUrl,
        beginJob,
        clearJob,
        polling,
    };
}
