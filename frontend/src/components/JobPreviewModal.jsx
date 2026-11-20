import { useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Download, ExternalLink, Loader2, Trash2, X } from "lucide-react";
import { displayJobTitle } from "../lib/jobDisplay";
import { getJobImageUrl, getJobVideoUrl, isJobImagePreview } from "../lib/jobMedia";

async function fetchMediaBlob(fullUrl) {
    const r = await fetch(fullUrl, { credentials: "include" });
    if (!r.ok) throw new Error(`No se pudo cargar el archivo (${r.status})`);
    return r.blob();
}

function filenameFromUrl(url, fallback = "genesis-media") {
    try {
        const path = new URL(url, window.location.origin).pathname;
        const base = path.split("/").pop();
        if (base && /\.\w{2,5}$/i.test(base)) return base;
    } catch {
        /* ignore */
    }
    return fallback;
}

/**
 * Visor modal de un job completado: imagen o vídeo, descargar, borrar.
 * No cambia de vista ni navega al generador.
 */
export default function JobPreviewModal({ job, onClose, onDelete }) {
    const isImage = job ? isJobImagePreview(job) : false;
    const mediaUrl = job ? (isImage ? getJobImageUrl(job) : getJobVideoUrl(job)) : "";
    const [busy, setBusy] = useState(null);

    const handleClose = useCallback(() => {
        onClose?.();
    }, [onClose]);

    useEffect(() => {
        if (!mediaUrl) return undefined;
        function onKey(e) {
            if (e.key === "Escape") {
                e.preventDefault();
                handleClose();
            }
        }
        const prevOverflow = document.body.style.overflow;
        document.body.style.overflow = "hidden";
        document.addEventListener("keydown", onKey);
        return () => {
            document.body.style.overflow = prevOverflow;
            document.removeEventListener("keydown", onKey);
        };
    }, [mediaUrl, handleClose]);

    async function handleDownload(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!mediaUrl || busy) return;
        setBusy("download");
        try {
            const blob = await fetchMediaBlob(mediaUrl);
            const blobUrl = URL.createObjectURL(blob);
            const ext = isImage ? "jpg" : "mp4";
            const a = document.createElement("a");
            a.href = blobUrl;
            a.download = filenameFromUrl(mediaUrl, `genesis-${job?.id || "media"}.${ext}`);
            a.rel = "noopener";
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
        } catch (err) {
            console.error("[JobPreviewModal] download", err);
            window.alert(err?.message || "No se pudo descargar.");
        } finally {
            setBusy(null);
        }
    }

    async function handleOpenTab(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!mediaUrl || busy || !isImage) return;
        setBusy("open");
        try {
            const blob = await fetchMediaBlob(mediaUrl);
            const blobUrl = URL.createObjectURL(blob);
            const w = window.open(blobUrl, "_blank", "noopener,noreferrer");
            if (!w) {
                URL.revokeObjectURL(blobUrl);
                window.alert("Permite ventanas emergentes para abrir en otra pestaña.");
                return;
            }
            setTimeout(() => URL.revokeObjectURL(blobUrl), 60000);
        } catch (err) {
            console.error("[JobPreviewModal] open", err);
            window.alert(err?.message || "No se pudo abrir.");
        } finally {
            setBusy(null);
        }
    }

    async function handleDelete(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!job?.id || busy || typeof onDelete !== "function") return;
        setBusy("delete");
        try {
            await onDelete(job.id);
            handleClose();
        } catch (err) {
            console.error("[JobPreviewModal] delete", err);
            window.alert(err?.message || "No se pudo eliminar.");
        } finally {
            setBusy(null);
        }
    }

    if (!job || !mediaUrl) return null;

    const btnStyle = {
        display: "inline-flex",
        alignItems: "center",
        gap: "0.35rem",
        padding: "0.4rem 0.75rem",
        borderRadius: "8px",
        fontSize: "12px",
        fontWeight: 500,
        background: "rgba(255,255,255,0.12)",
        color: "#fff",
        border: "none",
        cursor: busy ? "wait" : "pointer",
        opacity: busy ? 0.7 : 1,
    };

    const title = displayJobTitle(job, 80);

    return createPortal(
        <div
            className="genesis-lightbox"
            style={{
                position: "fixed",
                inset: 0,
                zIndex: 100000,
                display: "flex",
                flexDirection: "column",
                background: "rgba(0,0,0,0.92)",
            }}
            onClick={handleClose}
            role="dialog"
            aria-modal="true"
            aria-label={title}
            data-testid="job-preview-modal"
        >
            <div
                className="genesis-lightbox__bar"
                style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "0.75rem",
                    padding: "0.75rem 1rem",
                    flexShrink: 0,
                    borderBottom: "1px solid rgba(255,255,255,0.12)",
                    background: "rgba(0,0,0,0.55)",
                }}
                onClick={(e) => e.stopPropagation()}
            >
                <span style={{ color: "rgba(255,255,255,0.85)", fontSize: "13px", fontWeight: 500 }}>
                    {title}
                    <span style={{ color: "rgba(255,255,255,0.45)", fontWeight: 400, marginLeft: "0.5rem" }}>
                        {job.type} · {job.status}
                    </span>
                </span>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexShrink: 0 }}>
                    <button type="button" style={btnStyle} onClick={handleDownload} disabled={!!busy}>
                        {busy === "download" ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        Descargar
                    </button>
                    {isImage && (
                        <button type="button" style={btnStyle} onClick={handleOpenTab} disabled={!!busy}>
                            {busy === "open" ? <Loader2 size={13} className="animate-spin" /> : <ExternalLink size={13} />}
                            Nueva pestaña
                        </button>
                    )}
                    {typeof onDelete === "function" && (
                        <button
                            type="button"
                            style={{ ...btnStyle, background: "rgba(220,60,60,0.35)" }}
                            onClick={handleDelete}
                            disabled={!!busy}
                            data-testid="job-preview-delete"
                        >
                            {busy === "delete" ? <Loader2 size={13} className="animate-spin" /> : <Trash2 size={13} />}
                            Borrar
                        </button>
                    )}
                    <button
                        type="button"
                        onClick={handleClose}
                        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold"
                        style={{
                            background: "rgba(255,255,255,0.95)",
                            color: "#111",
                            border: "none",
                            cursor: "pointer",
                        }}
                        aria-label="Cerrar"
                    >
                        <X size={14} /> Cerrar
                    </button>
                </div>
            </div>

            <div
                style={{
                    flex: 1,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    padding: "1rem",
                    minHeight: 0,
                }}
                onClick={handleClose}
            >
                {isImage ? (
                    <img
                        src={mediaUrl}
                        alt={title}
                        onClick={(e) => e.stopPropagation()}
                        style={{
                            maxWidth: "min(96vw, 1400px)",
                            maxHeight: "calc(100vh - 4.5rem)",
                            objectFit: "contain",
                            borderRadius: "8px",
                            background: "#111",
                            boxShadow: "0 8px 40px rgba(0,0,0,0.5)",
                        }}
                    />
                ) : (
                    <video
                        src={mediaUrl}
                        controls
                        autoPlay
                        playsInline
                        onClick={(e) => e.stopPropagation()}
                        style={{
                            maxWidth: "min(96vw, 1400px)",
                            maxHeight: "calc(100vh - 4.5rem)",
                            borderRadius: "8px",
                            background: "#111",
                            boxShadow: "0 8px 40px rgba(0,0,0,0.5)",
                        }}
                    />
                )}
            </div>
        </div>,
        document.body,
    );
}
