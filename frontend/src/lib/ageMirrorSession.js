/** Persiste la sesión del Espejo de edad al cambiar de menú o recargar la vista. */
const KEY = "genesis_age_mirror_session";
const LAST_BATCH_KEY = "genesis_age_mirror_last_batch_id";

export function loadAgeMirrorSession() {
    try {
        const raw = sessionStorage.getItem(KEY);
        if (!raw) return null;
        const data = JSON.parse(raw);
        return data && typeof data === "object" ? data : null;
    } catch {
        return null;
    }
}

export function saveAgeMirrorSession(patch) {
    try {
        const prev = loadAgeMirrorSession() || {};
        const next = {
            ...prev,
            ...patch,
            savedAt: Date.now(),
        };
        sessionStorage.setItem(KEY, JSON.stringify(next));
        if (next.batchId) {
            localStorage.setItem(LAST_BATCH_KEY, next.batchId);
        }
    } catch {
        /* quota / private mode */
    }
}

export function loadLastBatchId() {
    try {
        return localStorage.getItem(LAST_BATCH_KEY) || null;
    } catch {
        return null;
    }
}

export function clearAgeMirrorSession() {
    try {
        sessionStorage.removeItem(KEY);
        localStorage.removeItem(LAST_BATCH_KEY);
    } catch {
        /* ignore */
    }
}
