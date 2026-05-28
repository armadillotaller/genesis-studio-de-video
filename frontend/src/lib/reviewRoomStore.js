/** Sala de revisión — estados locales sobre jobs conocidos. */
export const REVIEW_ROOM_KEY = "genesis_review_room_v1";

export const REVIEW_STATES = [
    { id: "draft", label: "Borrador" },
    { id: "proposal", label: "Propuesta" },
    { id: "approved", label: "Aprobado" },
    { id: "delivered", label: "Entregado" },
];

function loadAll() {
    try {
        const raw = localStorage.getItem(REVIEW_ROOM_KEY);
        return raw ? JSON.parse(raw) : { items: {}, notes: {} };
    } catch {
        return { items: {}, notes: {} };
    }
}

function saveAll(data) {
    localStorage.setItem(REVIEW_ROOM_KEY, JSON.stringify(data));
}

export function getReviewMeta(jobId) {
    const d = loadAll();
    return {
        state: d.items?.[jobId]?.state || "draft",
        note: d.notes?.[jobId] || "",
    };
}

export function setReviewState(jobId, state) {
    const d = loadAll();
    if (!d.items) d.items = {};
    d.items[jobId] = { state, updatedAt: new Date().toISOString() };
    saveAll(d);
}

export function setReviewNote(jobId, note) {
    const d = loadAll();
    if (!d.notes) d.notes = {};
    d.notes[jobId] = String(note || "");
    saveAll(d);
}

export function getComparePair() {
    try {
        const raw = localStorage.getItem(`${REVIEW_ROOM_KEY}_ab`);
        return raw ? JSON.parse(raw) : { a: "", b: "" };
    } catch {
        return { a: "", b: "" };
    }
}

export function setComparePair(a, b) {
    localStorage.setItem(`${REVIEW_ROOM_KEY}_ab`, JSON.stringify({ a: a || "", b: b || "" }));
}
