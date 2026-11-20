import { absUrl, isPlayableVideoUrl } from "./api";

const IMAGE_EXT = /\.(png|jpe?g|webp|gif|bmp|svg)(\?|&|$|#)/i;
const VIDEO_EXT = /\.(mp4|webm|mov|mkv|avi|m4v)(\?|&|$|#)/i;

/** True si la URL apunta a una imagen (incl. ComfyUI /view?filename=foo.png). */
export function isImageMediaUrl(url) {
    const s = String(url || "").trim();
    if (!s) return false;
    if (s.startsWith("/static/uploads/")) return true;
    if (IMAGE_EXT.test(s)) return true;
    if (s.includes("/view?filename=") && IMAGE_EXT.test(s.split("filename=", 2)[1] || "")) return true;
    return false;
}

/** True si la URL apunta claramente a un vídeo reproducible. */
export function isVideoMediaUrl(url) {
    const s = String(url || "").trim().toLowerCase();
    if (!s) return false;
    if (s.startsWith("/static/videos/")) return true;
    if (VIDEO_EXT.test(s)) return true;
    return false;
}

/** URL de imagen principal (preferir image_url sobre miniatura). */
export function getJobImageUrl(job) {
    if (!job) return "";
    const u = job.image_url || job.thumbnail_url;
    if (u) return absUrl(u);
    if (isImageMediaUrl(job.video_url)) return absUrl(job.video_url);
    return "";
}

/** URL de vídeo reproducible en el navegador (excluye PNG/JPG en video_url). */
export function getJobVideoUrl(job) {
    if (!job?.video_url) return "";
    const u = String(job.video_url).trim();
    if (!u || isImageMediaUrl(u)) return "";
    if (isVideoMediaUrl(u) && isPlayableVideoUrl(u)) return absUrl(u);
    // URLs http(s) de demo sin extensión (p. ej. sample mp4 remoto)
    if (isPlayableVideoUrl(u) && !u.includes("/view?filename=")) return absUrl(u);
    return "";
}

/** Miniatura para listas y cuadrículas — siempre prioriza imagen. */
export function getJobPreviewThumb(job) {
    const img = getJobImageUrl(job);
    if (img) return img;
    return getJobVideoUrl(job);
}

/** Los jobs de vídeo guardan la foto de entrada en thumbnail_url: el vídeo manda salvo que haya image_url propia. */
export function isJobVideoPreview(job) {
    if (job?.image_url) return false;
    return Boolean(getJobVideoUrl(job));
}

export function isJobImagePreview(job) {
    if (isJobVideoPreview(job)) return false;
    return Boolean(getJobImageUrl(job));
}

export function canPreviewJob(job) {
    return isJobImagePreview(job) || isJobVideoPreview(job);
}

/** Job cuyo resultado principal es una imagen (para filtros de galería). */
export function isImageOutputJob(job) {
    return isJobImagePreview(job);
}

/** Para el tag <img> vs <video> según la URL de preview. */
export function previewSrcIsImage(previewSrc, job) {
    if (isJobImagePreview(job)) return true;
    if (isImageMediaUrl(previewSrc)) return true;
    return !isVideoMediaUrl(previewSrc);
}
