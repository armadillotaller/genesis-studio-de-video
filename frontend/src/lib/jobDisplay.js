import { getJobCustomTitle } from "./jobTitleStore";

const TYPE_LABELS = {
    flux_image: "Foto",
    upscale: "UPSCALE",
    i2v: "I2V",
    t2v: "T2V",
    extend: "EXTEND",
    motion: "MOVIMIENTO",
    sculptor: "SCULPTOR",
    photo: "FOTO",
    klein_edit: "TU FOTO + TEXTO",
};

function typeLabel(type) {
    const key = String(type || "job");
    if (TYPE_LABELS[key]) return TYPE_LABELS[key];
    return key.replace(/_/g, " ").toUpperCase();
}

function isTechnicalPrompt(prompt) {
    const p = String(prompt || "").trim();
    if (!p) return false;
    if (/^https?:\/\//i.test(p)) return true;
    if (p.startsWith("/static/") || p.startsWith("/uploads/")) return true;
    if (p.startsWith("/") && p.includes("/")) return true;
    return false;
}

function basenameFromPath(path) {
    const name = String(path || "").replace(/\\/g, "/").split("/").pop() || "";
    return name.replace(/\.[^.]+$/, "") || name;
}

/** Metadata de continuidad en job.params.continuity (servidor 7B+). */
export function getJobContinuityMeta(job) {
    const c = job?.params?.continuity;
    if (!c || typeof c !== "object") return null;
    return c;
}

/** True si el job guardó perfil o campos de continuidad. */
export function hasJobContinuity(job) {
    const c = getJobContinuityMeta(job);
    if (!c) return false;
    return Boolean(
        c.profile_id
        || c.profile_name
        || (c.seed != null && c.seed !== "")
        || c.reference_url
        || (c.locks && Object.keys(c.locks).length > 0)
        || c.negative_notes,
    );
}

/** Perfiles distintos presentes en una lista de jobs (para filtros Gallery). */
export function collectContinuityProfilesFromJobs(jobs) {
    const map = new Map();
    for (const job of jobs || []) {
        const c = getJobContinuityMeta(job);
        if (!c) continue;
        const id = (c.profile_id || c.profile_name || "").trim();
        if (!id) continue;
        if (!map.has(id)) {
            map.set(id, {
                id: c.profile_id || id,
                name: (c.profile_name || c.profile_id || id).trim(),
            });
        }
    }
    return Array.from(map.values()).sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" }));
}

export function matchesContinuityFilter(job, filterId) {
    if (!filterId || filterId === "all") return true;
    if (filterId === "with") return hasJobContinuity(job);
    if (filterId === "without") return !hasJobContinuity(job);
    const c = getJobContinuityMeta(job);
    if (!c) return false;
    const pid = (c.profile_id || "").trim();
    const pname = (c.profile_name || "").trim();
    return filterId === pid || filterId === pname;
}

function continuityRefLabel(c) {
    if (!c) return "";
    if (c.reference_applied) return "ref continuidad";
    if (!c.reference_url) return "";
    const mode = c.reference_mode || "";
    if (mode === "skipped_missing_dependency") return "ref pendiente motor";
    if (mode === "metadata_only") return "ref metadata";
    return "ref metadata";
}

function continuityVideoRefLabel(c) {
    if (!c.continuity_video_reference_available) return "";
    if (c.continuity_video_reference_applied) return "vid ref OK";
    const mode = c.continuity_video_reference_mode || "";
    if (mode === "secondary_ref") return "vid ref 2ª";
    if (mode === "skipped_no_slot") return "vid ref sin slot";
    if (mode === "skipped_missing_dependency") return "vid ref pendiente";
    if (mode === "metadata_only") return "vid ref metadata";
    return "";
}

/** Sufijo «continuidad: Nombre · seed N · ref…» para Gallery / Queue / Export. */
export function jobContinuitySuffix(job) {
    const c = getJobContinuityMeta(job);
    if (!c) return "";
    const parts = [];
    const name = c.profile_name || c.profile_id;
    if (name) parts.push(`continuidad: ${name}`);
    if (c.seed != null && c.seed !== "") parts.push(`seed ${c.seed}`);
    const ref = continuityRefLabel(c);
    if (ref) parts.push(ref);
    const vref = continuityVideoRefLabel(c);
    if (vref) parts.push(vref);
    return parts.join(" · ");
}

/** JSON exportable de continuidad para un job (Export Studio). */
export function buildContinuityExportPayload(job) {
    const c = getJobContinuityMeta(job);
    if (!c) return null;
    const fluxMeta = job?.params?.flux_meta || {};
    const payload = {
        job_id: job.id,
        job_type: job.type || "",
        profile_id: c.profile_id || "",
        profile_name: c.profile_name || "",
        locks: c.locks || {},
        seed: c.seed ?? null,
        reference_url: c.reference_url || "",
        negative_notes: c.negative_notes || "",
        reference_mode: c.reference_mode ?? null,
        reference_applied: c.reference_applied ?? null,
        continuity_reference_available: c.continuity_reference_available ?? null,
        reference_warning: c.reference_warning || "",
        continuity_video_reference_available: c.continuity_video_reference_available ?? null,
        continuity_video_reference_applied: c.continuity_video_reference_applied ?? null,
        continuity_video_reference_mode: c.continuity_video_reference_mode ?? null,
        continuity_video_reference_warning: c.continuity_video_reference_warning || "",
    };
    const seedApplied = fluxMeta.continuity_seed_applied;
    if (seedApplied != null && seedApplied !== "") {
        payload.continuity_seed_applied = seedApplied;
    }
    return payload;
}

function formatDateShort(iso) {
    if (!iso) return "";
    try {
        const d = new Date(iso);
        if (Number.isNaN(d.getTime())) return "";
        return d.toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" });
    } catch {
        return "";
    }
}

/** Título por defecto sin override local (Gallery fallback «Foto — fecha»). */
export function defaultJobTitle(job, maxLen = 48) {
    const p = String(job?.prompt || "").trim();
    const label = typeLabel(job?.type);
    const date = formatDateShort(job?.created_at);

    if (p && !isTechnicalPrompt(p)) {
        const t = p.length > maxLen ? `${p.slice(0, maxLen)}…` : p;
        return t;
    }
    if (p && isTechnicalPrompt(p)) {
        const base = basenameFromPath(p);
        const title = `${label} · ${base}`;
        return title.length > maxLen ? `${title.slice(0, maxLen)}…` : title;
    }
    const fallback = date ? `${label} — ${date}` : `${label} · ${String(job?.id || "").slice(0, 8)}`;
    return fallback.length > maxLen ? `${fallback.slice(0, maxLen)}…` : fallback;
}

/** Título legible para jobs en Gallery, Hub y preview rail (sin tocar backend). */
export function displayJobTitle(job, maxLen = 48) {
    const custom = getJobCustomTitle(job?.id);
    if (custom) {
        return custom.length > maxLen ? `${custom.slice(0, maxLen)}…` : custom;
    }
    return defaultJobTitle(job, maxLen);
}
