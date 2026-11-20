/** Abre Upscale / Efectos con una imagen ya generada (sessionStorage, una sola lectura). */
const KEY = "genesis_image_lab_prefill";

export function saveImageLabPrefill({ imageUrl, tab = "upscale", effectId = null }) {
    if (!imageUrl) return;
    try {
        sessionStorage.setItem(
            KEY,
            JSON.stringify({
                imageUrl,
                tab,
                effectId,
                nonce: Date.now(),
            }),
        );
    } catch {
        /* quota / private mode */
    }
}

export function loadImageLabPrefill() {
    try {
        const raw = sessionStorage.getItem(KEY);
        if (!raw) return null;
        const data = JSON.parse(raw);
        return data?.imageUrl ? data : null;
    } catch {
        return null;
    }
}

export function clearImageLabPrefill() {
    try {
        sessionStorage.removeItem(KEY);
    } catch {
        /* ignore */
    }
}

/** Convierte URL absoluta o relativa a ruta /static/... para APIs del backend. */
export function toRelativeStaticUrl(url) {
    const s = (url || "").trim();
    if (!s) return "";
    if (s.startsWith("/static/")) return s;
    try {
        const u = new URL(s, window.location.origin);
        if (u.pathname.startsWith("/static/")) return u.pathname;
    } catch {
        /* not a full URL */
    }
    return s;
}

export function openImageLabWithImage(onNavigate, { imageUrl, tab = "upscale", effectId = null }) {
    const rel = toRelativeStaticUrl(imageUrl);
    if (!rel) return;
    saveImageLabPrefill({ imageUrl: rel, tab, effectId });
    onNavigate?.(tab === "effects" ? "effects" : "upscale");
}
