const TYPE_LABELS = {
    flux_image: "FLUX",
    upscale: "UPSCALE",
    i2v: "I2V",
    t2v: "T2V",
    extend: "EXTEND",
    sculptor: "SCULPTOR",
    photo: "FOTO",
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

/** Título legible para jobs en Gallery, Hub y preview rail (sin tocar backend). */
export function displayJobTitle(job, maxLen = 48) {
    const p = String(job?.prompt || "").trim();
    const label = typeLabel(job?.type);

    if (p && !isTechnicalPrompt(p)) {
        return p.length > maxLen ? `${p.slice(0, maxLen)}…` : p;
    }
    if (p && isTechnicalPrompt(p)) {
        const base = basenameFromPath(p);
        const title = `${label} · ${base}`;
        return title.length > maxLen ? `${title.slice(0, maxLen)}…` : title;
    }
    return `${label} · ${String(job?.id || "").slice(0, 8)}`;
}

/** Sufijo opcional «continuidad: Nombre · seed N» para metadatos en historial/export. */
export function jobContinuitySuffix(job) {
    const c = job?.params?.continuity;
    if (!c || typeof c !== "object") return "";
    const parts = [];
    const name = c.profile_name || c.profile_id;
    if (name) parts.push(`continuidad: ${name}`);
    const seed = c.seed;
    if (seed != null && seed !== "") parts.push(`seed ${seed}`);
    if (c.reference_applied) {
        parts.push("ref continuidad");
    } else if (c.reference_url) {
        const mode = c.reference_mode || "";
        if (mode === "skipped_missing_dependency") parts.push("ref pendiente motor");
        else if (mode === "metadata_only") parts.push("ref metadata");
    }
    return parts.join(" · ");
}
