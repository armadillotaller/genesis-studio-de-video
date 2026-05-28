/** Títulos editables por job (localStorage, solo UI). */
const KEY = "genesis_job_titles";

function readMap() {
    try {
        const raw = localStorage.getItem(KEY);
        const o = raw ? JSON.parse(raw) : {};
        return o && typeof o === "object" ? o : {};
    } catch {
        return {};
    }
}

function writeMap(map) {
    try {
        localStorage.setItem(KEY, JSON.stringify(map));
    } catch {
        /* quota */
    }
}

export function getJobCustomTitle(jobId) {
    if (!jobId) return "";
    return String(readMap()[String(jobId)] || "").trim();
}

export function setJobCustomTitle(jobId, title) {
    if (!jobId) return;
    const map = readMap();
    const t = String(title || "").trim();
    if (!t) {
        delete map[String(jobId)];
    } else {
        map[String(jobId)] = t.slice(0, 120);
    }
    writeMap(map);
}
