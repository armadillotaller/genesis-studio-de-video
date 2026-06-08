/** Proyectos locales del estudio — solo localStorage, sin backend. */
export const PROJECTS_STORAGE_KEY = "genesis_projects_v1";
export const ACTIVE_PROJECT_KEY = "genesis_active_project_id";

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
    if (getActiveProjectId() === id) {
        localStorage.removeItem(ACTIVE_PROJECT_KEY);
    }
    return next;
}

export function getActiveProjectId() {
    try {
        return localStorage.getItem(ACTIVE_PROJECT_KEY) || "";
    } catch {
        return "";
    }
}

export function getActiveProject() {
    const id = getActiveProjectId();
    if (!id) return null;
    return loadProjects().find(p => p.id === id) || null;
}

/** Garantiza un proyecto activo (p. ej. al abrir Crear Fotografía). */
export function ensureDefaultActiveProject() {
    const projects = loadProjects();
    const activeId = getActiveProjectId();
    if (activeId) {
        const found = projects.find(p => p.id === activeId);
        if (found) return found;
        try {
            localStorage.removeItem(ACTIVE_PROJECT_KEY);
        } catch {
            /* private mode */
        }
    }
    if (projects.length > 0) {
        setActiveProjectId(projects[0].id);
        return projects[0];
    }
    const created = createProject({
        name: "Mi producción",
        type: "foto",
        note: "Proyecto por defecto",
    });
    if (created) setActiveProjectId(created.id);
    return created;
}

export function setActiveProjectId(id) {
    if (!id) {
        localStorage.removeItem(ACTIVE_PROJECT_KEY);
        return;
    }
    const exists = loadProjects().some(p => p.id === id);
    if (exists) localStorage.setItem(ACTIVE_PROJECT_KEY, id);
}

export function updateProject(id, { name, type, note }) {
    const list = loadProjects();
    const idx = list.findIndex(p => p.id === id);
    if (idx < 0) return null;
    const trimmed = String(name ?? list[idx].name).trim();
    if (!trimmed) return null;
    const now = new Date().toISOString();
    list[idx] = {
        ...list[idx],
        name: trimmed,
        type: PROJECT_TYPES.some(t => t.id === type) ? type : list[idx].type,
        note: String(note ?? list[idx].note ?? "").trim(),
        updatedAt: now,
    };
    saveProjects(list);
    return list[idx];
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
