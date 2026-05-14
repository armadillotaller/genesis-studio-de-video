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
    if (d && typeof d === "object") return JSON.stringify(d);
    return e?.message || "Error de red o API no disponible.";
}
