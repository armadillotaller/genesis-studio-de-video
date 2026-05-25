/** Proyectos locales del estudio — solo localStorage, sin backend. */
export const PROJECTS_STORAGE_KEY = "genesis_projects_v1";

export const PROJECT_TYPES = [
    { id: "foto", label: "Foto" },
    { id: "video", label: "Vídeo" },
    { id: "personaje", label: "Personaje" },
    { id: "libro", label: "Libro" },
    { id: "campana", label: "Campaña" },
];

function newId() {
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
        return crypto.randomUUID();
    }
    return `proj_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

export function loadProjects() {
    try {
        const raw = localStorage.getItem(PROJECTS_STORAGE_KEY);
        if (!raw) return [];
        const list = JSON.parse(raw);
        if (!Array.isArray(list)) return [];
        return list.filter(p => p && typeof p.id === "string" && typeof p.name === "string");
    } catch {
        return [];
    }
}

export function saveProjects(projects) {
    localStorage.setItem(PROJECTS_STORAGE_KEY, JSON.stringify(projects));
}

export function createProject({ name, type, note }) {
    const trimmed = String(name || "").trim();
    if (!trimmed) return null;
    const now = new Date().toISOString();
    const project = {
        id: newId(),
        name: trimmed,
        type: PROJECT_TYPES.some(t => t.id === type) ? type : "foto",
        note: String(note || "").trim(),
        createdAt: now,
        updatedAt: now,
    };
    const next = [project, ...loadProjects()];
    saveProjects(next);
    return project;
}

export function deleteProject(id) {
    const next = loadProjects().filter(p => p.id !== id);
    saveProjects(next);
    return next;
}

export function projectTypeLabel(typeId) {
    return PROJECT_TYPES.find(t => t.id === typeId)?.label || typeId;
}

export function formatProjectDate(iso) {
    if (!iso) return "";
    try {
        return new Date(iso).toLocaleString(undefined, {
            dateStyle: "short",
            timeStyle: "short",
        });
    } catch {
        return iso;
    }
}
