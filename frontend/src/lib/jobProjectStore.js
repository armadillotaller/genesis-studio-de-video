/** Mapeo job → proyecto — localStorage sin backend. */
const KEY = "genesis_job_project_v1";

export function loadJobProjectMap() {
    try {
        const raw = localStorage.getItem(KEY);
        if (!raw) return {};
        const d = JSON.parse(raw);
        return d && typeof d === "object" && !Array.isArray(d) ? d : {};
    } catch {
        return {};
    }
}

export function assignJobToProject(jobId, projectId) {
    const map = loadJobProjectMap();
    if (projectId) {
        map[String(jobId)] = String(projectId);
    } else {
        delete map[String(jobId)];
    }
    localStorage.setItem(KEY, JSON.stringify(map));
}

export function getJobProject(jobId) {
    return loadJobProjectMap()[String(jobId)] || null;
}

/** Devuelve todos los jobIds asignados a un projectId. */
export function getProjectJobIds(projectId) {
    const map = loadJobProjectMap();
    return Object.entries(map)
        .filter(([, pid]) => pid === String(projectId))
        .map(([jid]) => jid);
}

/** Asignar lista de jobIds al proyecto activo. */
export function assignJobsToProject(jobIds, projectId) {
    const map = loadJobProjectMap();
    for (const id of jobIds) {
        if (projectId) map[String(id)] = String(projectId);
        else delete map[String(id)];
    }
    localStorage.setItem(KEY, JSON.stringify(map));
}
