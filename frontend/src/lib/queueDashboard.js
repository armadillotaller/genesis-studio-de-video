/** Formateo para dashboard de cola (/api/queue/dashboard). */

export function formatDurationSec(sec) {
    if (sec == null || !Number.isFinite(sec) || sec < 0) return "";
    const s = Math.round(sec);
    if (s < 60) return `${s}s`;
    const min = Math.floor(s / 60);
    if (min < 60) return `${min}m ${s % 60}s`;
    const h = Math.floor(min / 60);
    return `${h}h ${min % 60}m`;
}

export function jobElapsedSec(job) {
    if (!job?.created_at) return null;
    try {
        const start = new Date(job.created_at).getTime();
        const end = job.status === "completed" && job.updated_at
            ? new Date(job.updated_at).getTime()
            : Date.now();
        const sec = Math.round((end - start) / 1000);
        return sec >= 0 ? sec : null;
    } catch {
        return null;
    }
}

export function formatVramLine(vram) {
    if (!vram?.available) return "VRAM — ComfyUI apagado";
    const free = vram.vram_free_mb ?? "?";
    const total = vram.vram_total_mb;
    const gpu = vram.gpu_name ? ` · ${vram.gpu_name}` : "";
    const line = total ? `${free} / ${total} MB libres${gpu}` : `${free} MB libres${gpu}`;
    const ramTotal = vram.ram_total_mb;
    const ramFree = vram.ram_free_mb;
    const ram = ramTotal
        ? ` · RAM ${ramFree != null ? Math.round(ramFree / 1024) + " / " : ""}${Math.round(ramTotal / 1024)} GB`
        : "";
    const shown = `${line}${ram}`;
    return vram.warning ? `${shown}. ${vram.warning}` : shown;
}

export function vramTone(usedPct) {
    if (usedPct == null) return "muted";
    if (usedPct >= 92) return "danger";
    if (usedPct >= 75) return "warn";
    return "ok";
}
