import { api } from "./api";
import { formatJobFailure } from "./apiErrors";
import { toRelativeStaticUrl } from "./imageLabPrefill";

/**
 * Encola upscale ComfyUI y espera el resultado.
 * @param {string} imageUrl — relativa /static/... o absoluta
 * @param {{ scale?: number, onProgress?: (job: object) => void }} opts
 */
export async function runUpscaleAndWait(imageUrl, { scale = 4, onProgress } = {}) {
    const rel = toRelativeStaticUrl(imageUrl);
    if (!rel) throw new Error("URL de imagen no válida para upscale.");

    const r = await api.post("/upscale", { image_url: rel, scale });
    const jobId = r.data?.id;
    if (!jobId) throw new Error("No se recibió id de trabajo upscale.");

    for (let i = 0; i < 120; i += 1) {
        await new Promise((res) => setTimeout(res, 2000));
        const pr = await api.get(`/jobs/${jobId}`);
        const job = pr.data;
        onProgress?.(job);
        if (job.status === "completed") {
            const out = job.image_url || job.thumbnail_url;
            if (out) return out;
            throw new Error("Upscale completado sin imagen de salida.");
        }
        if (job.status === "failed") {
            throw new Error(formatJobFailure(job));
        }
    }
    throw new Error("Upscale tardó demasiado. Revisa la cola de ComfyUI.");
}
