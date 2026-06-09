import axios from "axios";

const BACKEND_URL =
    process.env.REACT_APP_BACKEND_URL || "http://127.0.0.1:8000";
export const API = `${BACKEND_URL}/api`;
export const STATIC_BASE = BACKEND_URL;

export const api = axios.create({ baseURL: API });

export function absUrl(maybe) {
    if (!maybe) return "";
    const s = String(maybe).trim();
    if (s.startsWith("http://") || s.startsWith("https://")) return s;
    if (s.startsWith("/")) return `${STATIC_BASE}${s}`;
    return s;
}

/** Rutas que el navegador no puede usar en <video src> (p. ej. C:\\… tras gradio_client). */
export function isUnserviceableLocalVideoPath(s) {
    if (!s || typeof s !== "string") return false;
    const t = s.trim();
    if (!t) return false;
    if (t.startsWith("/static/videos/")) return false;
    const low = t.toLowerCase();
    if ((low.startsWith("http://127.0.0.1/") || low.startsWith("http://localhost/")) && low.includes("/static/videos/")) {
        return false;
    }
    if (t.startsWith("https://")) return false;
    if (t.startsWith("file:")) return true;
    if (/^[a-zA-Z]:[\\/]/.test(t)) return true;
    if (t.startsWith("\\\\")) return true;
    if (low.includes("appdata") && low.includes("gradio")) return true;
    if (low.includes("temp\\gradio") || low.includes("temp/gradio")) return true;
    if (t.startsWith("/tmp/") || t.startsWith("/var/")) return true;
    if (low.includes("backend\\data\\") || (low.includes("backend/data/") && !t.startsWith("/static"))) return true;
    return false;
}

/** URL de vídeo que el navegador puede reproducir (static/videos o http(s)). */
export function isPlayableVideoUrl(url) {
    if (!url || typeof url !== "string") return false;
    const t = url.trim();
    if (!t || isUnserviceableLocalVideoPath(t)) return false;
    if (t.startsWith("/static/videos/")) return true;
    const low = t.toLowerCase();
    return low.startsWith("http://") || low.startsWith("https://");
}

/** Ocultar de Recientes/Galería jobs con video_url local, texto falso, etc. */
export function shouldShowJobInHistory(job) {
    if (!job) return false;
    const vu = String(job.video_url || "").trim();
    if (vu && !isPlayableVideoUrl(vu)) return false;
    return Boolean(vu || job.thumbnail_url || job.image_url);
}

/** URL absoluta para vista previa de LoRA (backend /api/loras/preview). */
export function loraPreviewUrl(rootIndex, rel) {
    if (rel == null || rel === "") return "";
    return `${STATIC_BASE}/api/loras/preview?root_index=${rootIndex}&rel=${encodeURIComponent(rel)}`;
}

/** Mensaje legible para errores FastAPI / Axios (subidas, generación, etc.) */
export function formatAxiosDetail(e) {
    const d = e?.response?.data?.detail;
    if (Array.isArray(d)) {
        return d.map((x) => (typeof x === "string" ? x : x.msg || JSON.stringify(x))).join(" · ");
    }
    if (typeof d === "string") return d;
    if (d && typeof d === "object") {
        if (typeof d.message === "string" && d.message.trim()) return d.message;
        if (typeof d.code === "string" && d.code.trim()) return d.code;
        return JSON.stringify(d);
    }
    return e?.message || "Error de red o API no disponible.";
}
