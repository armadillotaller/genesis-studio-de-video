/** Export ZIP de proyecto — manifest + assets vía fetch (browser). */
import JSZip from "jszip";
import { absUrl, isPlayableVideoUrl } from "./api";

function getJobAssetUrl(job) {
    if (!job) return "";
    const isFlux = job.type === "flux_image";
    const thumb = absUrl(job.thumbnail_url);
    const video = absUrl(job.video_url);
    const image = absUrl(job.image_url);
    if (isFlux && thumb) return thumb;
    if (video && isPlayableVideoUrl(job.video_url)) return video;
    if (image) return image;
    return thumb || video || image;
}

function safeName(name) {
    return String(name || "proyecto").replace(/[^a-z0-9._-]+/gi, "_").toLowerCase().slice(0, 48);
}

function extFromUrl(url, job) {
    const u = String(url || "").split("?")[0].toLowerCase();
    if (u.endsWith(".mp4") || u.endsWith(".webm")) return u.slice(u.lastIndexOf("."));
    if (u.endsWith(".png")) return ".png";
    if (u.endsWith(".jpg") || u.endsWith(".jpeg")) return ".jpg";
    if (u.endsWith(".webp")) return ".webp";
    if (job?.type === "flux_image") return ".png";
    return ".bin";
}

function jobsForProject(project, jobs, jobMap) {
    const projectIds = Object.entries(jobMap)
        .filter(([, pid]) => pid === project.id)
        .map(([jid]) => jid);
    const tagged = jobs.filter(j => projectIds.includes(String(j.id)));
    return { tagged, allJobs: tagged.length > 0 ? tagged : jobs, hadTagged: tagged.length > 0 };
}

/**
 * @returns {{ ok: boolean, error?: string, warnings?: string[] }}
 */
export async function downloadProjectZip(project, jobs, jobMap) {
    if (!project?.id) return { ok: false, error: "Sin proyecto activo" };

    const { tagged, allJobs, hadTagged } = jobsForProject(project, jobs, jobMap);
    const warnings = [];
    if (!hadTagged) {
        warnings.push("No hay jobs asignados a este proyecto. Se incluyen todos los jobs exportables disponibles.");
    }

    const zip = new JSZip();
    const assetsFolder = zip.folder("assets");
    const assetEntries = [];

    for (const job of allJobs) {
        const url = getJobAssetUrl(job);
        const entry = {
            id: job.id,
            type: job.type,
            status: job.status,
            prompt: job.prompt || "",
            created_at: job.created_at || null,
            asset_url: url || null,
            local_file: null,
            fetch_error: null,
        };
        if (!url) {
            entry.fetch_error = "Sin URL de asset";
            warnings.push(`Job ${job.id}: sin URL de asset`);
            assetEntries.push(entry);
            continue;
        }
        try {
            const res = await fetch(url, { mode: "cors" });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const blob = await res.blob();
            const ext = extFromUrl(url, job);
            const fileName = `${safeName(job.type)}_${String(job.id).slice(0, 12)}${ext}`;
            assetsFolder.file(fileName, blob);
            entry.local_file = `assets/${fileName}`;
        } catch (e) {
            entry.fetch_error = e?.message || "fetch failed";
            warnings.push(`Job ${job.id}: no se pudo descargar ${url}`);
        }
        assetEntries.push(entry);
    }

    const manifest = {
        generated_at: new Date().toISOString(),
        format: "genesis_project_zip_v1",
        project: { id: project.id, name: project.name, type: project.type, note: project.note || "" },
        job_count: allJobs.length,
        warnings,
        jobs: assetEntries,
    };
    zip.file("manifest.json", JSON.stringify(manifest, null, 2));

    const blob = await zip.generateAsync({ type: "blob" });
    const dlUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = dlUrl;
    a.download = `genesis-${safeName(project.name)}-${new Date().toISOString().slice(0, 10)}.zip`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(dlUrl), 3000);
    return { ok: true, warnings };
}
