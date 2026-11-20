const IMAGE_EXT = /\.(jpe?g|png|webp|gif|bmp|avif|heic|heif|tif|tiff)$/i;
const VIDEO_EXT = /\.(mp4|m4v|mov|webm|mkv|avi)$/i;
const ZIP_EXT = /\.zip$/i;

export function filesFromInput(input) {
    if (!input) return [];
    if (Array.isArray(input)) return input.filter(Boolean);
    if (typeof FileList !== "undefined" && input instanceof FileList) return [...input];
    if (input.target?.files) return [...input.target.files];
    return [];
}

export function clearFileInput(input) {
    if (input?.target && "value" in input.target) input.target.value = "";
}

export function isImageFile(file) {
    if (!file) return false;
    const type = String(file.type || "").toLowerCase();
    if (type.startsWith("image/")) return true;
    return IMAGE_EXT.test(file.name || "");
}

export function isVideoFile(file) {
    if (!file) return false;
    const type = String(file.type || "").toLowerCase();
    if (type.startsWith("video/")) return true;
    return VIDEO_EXT.test(file.name || "");
}

export function isZipFile(file) {
    if (!file) return false;
    const type = String(file.type || "").toLowerCase();
    if (type === "application/zip" || type === "application/x-zip-compressed") return true;
    return ZIP_EXT.test(file.name || "");
}

export function filterDroppedFiles(fileList, kind = "image") {
    const files = [...(fileList || [])];
    if (kind === "any") return files;
    if (kind === "video") return files.filter(isVideoFile);
    if (kind === "image-or-zip") return files.filter((file) => isImageFile(file) || isZipFile(file));
    return files.filter(isImageFile);
}

function dragHasFiles(event) {
    const types = event.dataTransfer?.types;
    if (!types) return false;
    return Array.from(types).includes("Files");
}

/**
 * Props for a photo (or video) hole: drop files onto it, or keep the existing
 * "elegir archivos" button. Innermost zone wins when zones are nested.
 */
export function photoDropProps({
    onFiles,
    onReject,
    disabled = false,
    kind = "image",
} = {}) {
    function allow(event) {
        if (!dragHasFiles(event)) return false;
        event.preventDefault();
        event.stopPropagation();
        if (event.dataTransfer) event.dataTransfer.dropEffect = disabled ? "none" : "copy";
        return !disabled;
    }

    return {
        onDragEnter(event) {
            if (!allow(event)) return;
            event.currentTarget.classList.add("gs-filedrop--over");
        },
        onDragOver(event) {
            if (!allow(event)) return;
            event.currentTarget.classList.add("gs-filedrop--over");
        },
        onDragLeave(event) {
            if (!dragHasFiles(event)) return;
            event.preventDefault();
            const next = event.relatedTarget;
            if (next && event.currentTarget.contains(next)) return;
            event.currentTarget.classList.remove("gs-filedrop--over");
        },
        onDrop(event) {
            if (!dragHasFiles(event)) return;
            event.preventDefault();
            event.currentTarget.classList.remove("gs-filedrop--over");
            const native = event.nativeEvent || event;
            if (native.gsFileDropHandled) return;
            native.gsFileDropHandled = true;
            if (disabled) return;
            const raw = [...(event.dataTransfer?.files || [])];
            const files = filterDroppedFiles(raw, kind);
            if (files.length) onFiles?.(files);
            else if (raw.length) onReject?.();
        },
    };
}
