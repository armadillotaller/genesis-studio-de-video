/** Perfiles de continuidad visual — solo localStorage, sin backend. */
import {
    buildContinuityDirectorApplication,
    buildContinuityFotoApplication,
    buildContinuityGuide,
    continuityLockStatus as engineLockStatus,
} from "./continuityEngine";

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

/** @deprecated Use buildContinuityGuide from continuityEngine */
export function buildContinuityGuideText(profile) {
    return buildContinuityGuide(profile);
}

export function continuityLockStatus(profile) {
    return engineLockStatus(profile);
}

/** @deprecated Use buildContinuityFotoApplication */
export function buildContinuityFotoNarrative(profile) {
    return buildContinuityFotoApplication(profile).narrative;
}

/** @deprecated Use buildContinuityDirectorApplication */
export function buildContinuityDirectorPrefill(profile) {
    const app = buildContinuityDirectorApplication(profile);
    return { instruction: app.instruction, goal: app.goal };
}
