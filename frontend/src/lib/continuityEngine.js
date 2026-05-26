/**
 * Continuidad v2 — builder único de guías y prefills para motores existentes.
 * Frontend-only: no altera contratos de API; negativos se fusionan en painting_negative_prompt.
 */

export const CONTINUITY_LOCK_KEYS = Object.freeze([
    "character",
    "seed",
    "style",
    "palette",
    "reference",
    "negative",
]);

/** @typedef {import('./continuityStore').ContinuityProfile} ContinuityProfile */

function clean(profile) {
    if (!profile) return null;
    return profile;
}

function joinParts(parts, sep = ". ") {
    return parts.map((p) => String(p).trim()).filter(Boolean).join(sep);
}

/**
 * Locks normalizados (estilo y paleta separados).
 * @param {ContinuityProfile | null | undefined} profile
 */
export function continuityLockStatus(profile) {
    const p = clean(profile);
    return {
        character: Boolean(p?.characterName),
        seed: Boolean(p?.seed),
        style: Boolean(p?.stylePrompt),
        palette: Boolean(p?.paletteNotes),
        reference: Boolean(p?.referenceImageUrl),
        negative: Boolean(p?.negativeNotes),
    };
}

/**
 * Guía legible para banner / copiar — sin duplicar etiquetas si includeLabels=false.
 * @param {ContinuityProfile | null | undefined} profile
 * @param {{ includeLabels?: boolean }} [opts]
 */
export function buildContinuityGuide(profile, opts = {}) {
    const p = clean(profile);
    if (!p) return "";
    const { includeLabels = true } = opts;
    const label = (k, v) => (includeLabels ? `${k}: ${v}` : v);

    const parts = [];
    if (p.characterName) parts.push(label("Personaje", p.characterName));
    if (p.stylePrompt) parts.push(label("Estilo", p.stylePrompt));
    if (p.paletteNotes) parts.push(label("Paleta", p.paletteNotes));
    if (p.seed) parts.push(label("Seed", p.seed));
    if (p.referenceImageUrl) parts.push(label("Referencia", p.referenceImageUrl));
    if (p.negativeNotes) parts.push(label("Evitar", p.negativeNotes));
    return joinParts(parts);
}

/** Resumen corto para banner (locks activos). */
export function buildContinuitySummary(profile) {
    const locks = continuityLockStatus(profile);
    const tags = [];
    if (locks.character) tags.push("personaje");
    if (locks.style) tags.push("estilo");
    if (locks.palette) tags.push("paleta");
    if (locks.seed) tags.push("seed");
    if (locks.reference) tags.push("referencia");
    if (locks.negative) tags.push("negativo");
    return tags.length ? tags.join(" · ") : "sin locks";
}

/**
 * @param {ContinuityProfile | null | undefined} profile
 */
export function buildContinuityFotoApplication(profile) {
    const p = clean(profile);
    if (!p) {
        return {
            profileName: "",
            narrative: "",
            styleRef: "",
            negativeAppend: "",
            locks: continuityLockStatus(null),
            guideText: "",
        };
    }

    const narrativeParts = [];
    if (p.characterName) narrativeParts.push(p.characterName);
    if (p.stylePrompt) narrativeParts.push(p.stylePrompt);
    if (p.paletteNotes) narrativeParts.push(p.paletteNotes);
    if (p.seed) narrativeParts.push(`seed ${p.seed}`);

    const negativeParts = [];
    if (p.negativeNotes) negativeParts.push(p.negativeNotes);

    return {
        profileName: p.name,
        narrative: joinParts(narrativeParts),
        styleRef: p.referenceImageUrl || "",
        negativeAppend: joinParts(negativeParts, ", "),
        locks: continuityLockStatus(p),
        guideText: buildContinuityGuide(p),
    };
}

/**
 * Instruction = dirección estética; goal = restricciones de producción (sin duplicar estilo).
 * @param {ContinuityProfile | null | undefined} profile
 */
export function buildContinuityDirectorApplication(profile) {
    const p = clean(profile);
    if (!p) {
        return { profileName: "", instruction: "", goal: "", guideText: "", locks: continuityLockStatus(null) };
    }

    const instruction = joinParts(
        [p.stylePrompt, p.paletteNotes && `Paleta cromática: ${p.paletteNotes}`].filter(Boolean),
    );

    const goalParts = [];
    if (p.characterName) goalParts.push(`Personaje fijo: ${p.characterName}`);
    if (p.seed) goalParts.push(`Semilla reproducible: ${p.seed}`);
    if (p.referenceImageUrl) goalParts.push(`Imagen de referencia: ${p.referenceImageUrl}`);
    if (p.negativeNotes) goalParts.push(`Evitar en todos los prompts: ${p.negativeNotes}`);
    const goal = goalParts.length ? joinParts(goalParts) : `Continuidad del perfil «${p.name}»`;

    return {
        profileName: p.name,
        instruction,
        goal,
        guideText: buildContinuityGuide(p),
        locks: continuityLockStatus(p),
    };
}

/**
 * Prompt de movimiento para Extend (solo campo prompt en API).
 * @param {ContinuityProfile | null | undefined} profile
 */
export function buildContinuityExtendApplication(profile) {
    const p = clean(profile);
    if (!p) {
        return { profileName: "", prompt: "", guideText: "", locks: continuityLockStatus(null) };
    }

    const parts = [
        "Continuar el clip manteniendo coherencia visual con el perfil de continuidad",
        p.characterName && `mismo personaje: ${p.characterName}`,
        p.stylePrompt && `estilo: ${p.stylePrompt}`,
        p.paletteNotes && `paleta: ${p.paletteNotes}`,
        p.seed && `seed ${p.seed}`,
        "movimiento fluido y natural, sin saltos de identidad ni cambio de vestuario",
        p.negativeNotes && `evitar: ${p.negativeNotes}`,
    ];

    return {
        profileName: p.name,
        prompt: joinParts(parts),
        guideText: buildContinuityGuide(p),
        locks: continuityLockStatus(p),
    };
}

/**
 * Objeto `continuity` para POST /narrative-prompt/* (7D, opcional).
 * @param {ContinuityProfile | null | undefined} profile
 */
export function buildContinuityDirectorPayload(profile) {
    const p = clean(profile);
    if (!p) return undefined;
    const payload = {
        profile_id: p.id,
        profile_name: p.name,
        character_name: p.characterName || "",
        style_prompt: p.stylePrompt || "",
        palette_notes: p.paletteNotes || "",
        locks: continuityLockStatus(p),
        reference_url: p.referenceImageUrl || "",
        negative_notes: p.negativeNotes || "",
    };
    const seedRaw = String(p.seed || "").trim();
    if (seedRaw && /^\d+$/.test(seedRaw)) {
        payload.seed = parseInt(seedRaw, 10);
    }
    return payload;
}

/**
 * Campos opcionales para POST /generate/* (7B) — backward-compatible.
 * @param {ContinuityProfile | null | undefined} profile
 */
export function buildContinuityJobMetadata(profile) {
    const p = clean(profile);
    if (!p) return {};
    const meta = {
        continuity_profile_id: p.id,
        continuity_profile_name: p.name,
        continuity_locks: continuityLockStatus(p),
    };
    const seedRaw = String(p.seed || "").trim();
    if (seedRaw && /^\d+$/.test(seedRaw)) {
        meta.continuity_seed = parseInt(seedRaw, 10);
    }
    if (p.referenceImageUrl) meta.continuity_reference_url = p.referenceImageUrl;
    if (p.negativeNotes) meta.continuity_negative_notes = p.negativeNotes;
    return meta;
}

/** Metadata de continuidad guardada en job.params.continuity (servidor). */
export function getJobContinuityMeta(job) {
    const c = job?.params?.continuity;
    if (!c || typeof c !== "object") return null;
    return c;
}

/** Etiqueta corta para Gallery / Export. */
export function formatJobContinuityLabel(job) {
    const c = getJobContinuityMeta(job);
    if (!c) return "";
    return c.profile_name || c.profile_id || "";
}

/** Fusionar negative de continuidad con negative existente (Fooocus, etc.). */
export function mergeContinuityNegative(existing, continuityAppend) {
    const a = String(existing || "").trim();
    const b = String(continuityAppend || "").trim();
    if (!b) return a;
    if (!a) return b;
    if (a.toLowerCase().includes(b.toLowerCase())) return a;
    return `${a}, ${b}`;
}
