import { Loader2 } from "lucide-react";

/** Barra de progreso para jobs largos (I2V/T2V/Extend) — usa campos reales del backend. */
export default function GeneratorJobProgress({ job }) {
    if (!job?.id) return null;
    const status = job.status || "";
    if (status === "completed" || status === "failed") return null;

    const pct = typeof job.progress === "number" ? Math.min(100, Math.max(0, job.progress)) : null;
    const stage = String(job.stage || "").trim();
    const message = String(job.message || "").trim();

    return (
        <div
            className="cf-gen-progress"
            role="status"
            aria-live="polite"
            data-testid="generator-job-progress"
        >
            <div className="cf-gen-progress__head">
                <Loader2 size={14} className="animate-spin" aria-hidden />
                <span>
                    {stage ? stage.replace(/_/g, " ") : "Generando"}
                    {pct != null ? ` · ${pct}%` : ""}
                </span>
            </div>
            {message ? <p className="cf-gen-progress__msg">{message}</p> : null}
            {pct != null && (
                <div className="cf-gen-progress__bar" aria-hidden>
                    <div className="cf-gen-progress__fill" style={{ width: `${pct}%` }} />
                </div>
            )}
        </div>
    );
}
