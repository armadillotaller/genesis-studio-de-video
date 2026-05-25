/** Perfiles de continuidad visual — solo localStorage, sin backend. */
export const CONTINUITY_STORAGE_KEY = "genesis_continuity_profiles_v1";
export const SELECTED_CONTINUITY_KEY = "genesis_continuity_selected_v1";

function newId() {
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
        return crypto.randomUUID();
    }
    return `cont_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

function normalizeProfile(raw) {
    if (!raw || typeof raw.id !== "string") return null;
    const name = String(raw.name || "").trim();
    if (!name) return null;
    return {
        id: raw.id,
        name,
        projectId: raw.projectId ? String(raw.projectId) : "",
        characterName: String(raw.characterName || "").trim(),
        seed: String(raw.seed || "").trim(),
        stylePrompt: String(raw.stylePrompt || "").trim(),
        paletteNotes: String(raw.paletteNotes || "").trim(),
        referenceImageUrl: String(raw.referenceImageUrl || "").trim(),
        negativeNotes: String(raw.negativeNotes || "").trim(),
        createdAt: raw.createdAt || new Date().toISOString(),
        updatedAt: raw.updatedAt || raw.createdAt || new Date().toISOString(),
    };
}

function readAll() {
    try {
        const raw = localStorage.getItem(CONTINUITY_STORAGE_KEY);
        if (!raw) return [];
        const list = JSON.parse(raw);
        if (!Array.isArray(list)) return [];
        return list.map(normalizeProfile).filter(Boolean);
    } catch {
        return [];
    }
}

function writeAll(profiles) {
    localStorage.setItem(CONTINUITY_STORAGE_KEY, JSON.stringify(profiles));
}

export function listContinuityProfiles() {
    return readAll().sort((a, b) => (b.updatedAt || "").localeCompare(a.updatedAt || ""));
}

export function getContinuityProfile(id) {
    if (!id) return null;
    return readAll().find((p) => p.id === id) || null;
}

export function createContinuityProfile(data) {
    const now = new Date().toISOString();
    const profile = normalizeProfile({
        id: newId(),
        ...data,
        createdAt: now,
        updatedAt: now,
    });
    if (!profile) return null;
    writeAll([profile, ...readAll()]);
    return profile;
}

export function updateContinuityProfile(id, patch) {
    const list = readAll();
    const idx = list.findIndex((p) => p.id === id);
    if (idx < 0) return null;
    const merged = normalizeProfile({
        ...list[idx],
        ...patch,
        id: list[idx].id,
        createdAt: list[idx].createdAt,
        updatedAt: new Date().toISOString(),
    });
    if (!merged) return null;
    list[idx] = merged;
    writeAll(list);
    return merged;
}

export function deleteContinuityProfile(id) {
    const next = readAll().filter((p) => p.id !== id);
    writeAll(next);
    if (getSelectedContinuityProfileId() === id) {
        setSelectedContinuityProfileId("");
    }
    return next;
}

export function getSelectedContinuityProfileId() {
    try {
        return localStorage.getItem(SELECTED_CONTINUITY_KEY) || "";
    } catch {
        return "";
    }
}

export function setSelectedContinuityProfileId(id) {
    try {
        if (id) localStorage.setItem(SELECTED_CONTINUITY_KEY, id);
        else localStorage.removeItem(SELECTED_CONTINUITY_KEY);
    } catch {
        /* ignore */
    }
}

export function getSelectedContinuityProfile() {
    return getContinuityProfile(getSelectedContinuityProfileId());
}

/** Texto guía para copiar o prefill visual en motores existentes. */
export function buildContinuityGuideText(profile) {
    if (!profile) return "";
    const parts = [];
    if (profile.characterName) parts.push(`Personaje: ${profile.characterName}`);
    if (profile.seed) parts.push(`Seed: ${profile.seed}`);
    if (profile.stylePrompt) parts.push(`Estilo: ${profile.stylePrompt}`);
    if (profile.paletteNotes) parts.push(`Paleta: ${profile.paletteNotes}`);
    if (profile.referenceImageUrl) parts.push(`Referencia: ${profile.referenceImageUrl}`);
    if (profile.negativeNotes) parts.push(`Evitar: ${profile.negativeNotes}`);
    return parts.join(". ");
}

export function continuityLockStatus(profile) {
    return {
        character: Boolean(profile?.characterName),
        seed: Boolean(profile?.seed),
        reference: Boolean(profile?.referenceImageUrl),
        style: Boolean(profile?.stylePrompt || profile?.paletteNotes),
    };
}

/** Relato/prompt para Crear Fotografía — sin cambiar payloads del backend. */
export function buildContinuityFotoNarrative(profile) {
    if (!profile) return "";
    const parts = [];
    if (profile.characterName) parts.push(profile.characterName);
    if (profile.stylePrompt) parts.push(profile.stylePrompt);
    if (profile.paletteNotes) parts.push(profile.paletteNotes);
    if (profile.seed) parts.push(`seed ${profile.seed}`);
    if (profile.negativeNotes) parts.push(`Evitar: ${profile.negativeNotes}`);
    return parts.filter(Boolean).join(". ");
}

/** Briefing para Director — instruction + goal de continuidad. */
export function buildContinuityDirectorPrefill(profile) {
    if (!profile) return { instruction: "", goal: "" };
    const goalParts = [];
    if (profile.characterName) goalParts.push(`Personaje fijo: ${profile.characterName}`);
    if (profile.seed) goalParts.push(`Seed: ${profile.seed}`);
    if (profile.paletteNotes) goalParts.push(`Paleta: ${profile.paletteNotes}`);
    if (profile.referenceImageUrl) goalParts.push(`Referencia: ${profile.referenceImageUrl}`);
    if (profile.negativeNotes) goalParts.push(`Evitar: ${profile.negativeNotes}`);
    const instruction = profile.stylePrompt || buildContinuityGuideText(profile);
    const goal = goalParts.length ? goalParts.join(". ") : profile.name;
    return { instruction, goal };
}
