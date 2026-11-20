import { useEffect, useCallback, useState } from "react";
import { createPortal } from "react-dom";
import { Download, ExternalLink, Loader2, X } from "lucide-react";
import { absUrl } from "../lib/api";

async function fetchImageBlob(fullUrl) {
    const r = await fetch(fullUrl, { credentials: "include" });
    if (!r.ok) throw new Error(`No se pudo cargar la imagen (${r.status})`);
    return r.blob();
}

function filenameFromUrl(url, fallback = "genesis-image.jpg") {
    try {
        const path = new URL(url, window.location.origin).pathname;
        const base = path.split("/").pop();
        if (base && /\.(jpe?g|png|webp|gif)$/i.test(base)) return base;
    } catch {
        /* ignore */
    }
    return fallback;
}

/**
 * Modal para ver imágenes en grande sin salir de la app.
 * Descarga / abrir usan blob — no navegan el documento principal (evita perder estado).
 */
export default function ImageLightbox({ url, alt = "Imagen", onClose }) {
    const fullUrl = url ? absUrl(url) : "";
    const [busy, setBusy] = useState(null);

    const handleClose = useCallback(() => {
        onClose?.();
    }, [onClose]);

    useEffect(() => {
        if (!fullUrl) return undefined;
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
    }, [fullUrl, handleClose]);

    async function handleDownload(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!fullUrl || busy) return;
        setBusy("download");
        try {
            const blob = await fetchImageBlob(fullUrl);
            const blobUrl = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = blobUrl;
            a.download = filenameFromUrl(fullUrl);
            a.rel = "noopener";
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
        } catch (err) {
            console.error("[lightbox] download", err);
            window.alert(err?.message || "No se pudo descargar la imagen.");
        } finally {
            setBusy(null);
        }
    }

    async function handleOpenTab(e) {
        e.preventDefault();
        e.stopPropagation();
        if (!fullUrl || busy) return;
        setBusy("open");
        try {
            const blob = await fetchImageBlob(fullUrl);
            const blobUrl = URL.createObjectURL(blob);
            const w = window.open(blobUrl, "_blank", "noopener,noreferrer");
            if (!w) {
                URL.revokeObjectURL(blobUrl);
                window.alert("Permite ventanas emergentes para abrir la imagen en otra pestaña.");
                return;
            }
            setTimeout(() => URL.revokeObjectURL(blobUrl), 60000);
        } catch (err) {
            console.error("[lightbox] open", err);
            window.alert(err?.message || "No se pudo abrir la imagen.");
        } finally {
            setBusy(null);
        }
    }

    if (!fullUrl) return null;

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
            aria-label="Vista ampliada"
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
                <span style={{ color: "rgba(255,255,255,0.75)", fontSize: "12px" }}>
                    Vista ampliada · Esc o Cerrar — sigues en la misma pantalla
                </span>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <button type="button" style={btnStyle} onClick={handleDownload} disabled={!!busy}>
                        {busy === "download" ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
                        Descargar
                    </button>
                    <button type="button" style={btnStyle} onClick={handleOpenTab} disabled={!!busy}>
                        {busy === "open" ? <Loader2 size={13} className="animate-spin" /> : <ExternalLink size={13} />}
                        Nueva pestaña
                    </button>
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
                        aria-label="Cerrar vista ampliada"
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
                <img
                    src={fullUrl}
                    alt={alt}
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
            </div>
        </div>,
        document.body,
    );
}
