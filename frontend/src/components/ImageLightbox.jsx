import { useEffect, useCallback } from "react";
import { createPortal } from "react-dom";
import { Download, ExternalLink, X } from "lucide-react";
import { absUrl } from "../lib/api";

/**
 * Modal ligero para ver imágenes generadas en grande.
 * Portal en document.body para evitar quedar atrapado por overflow/z-index del layout.
 */
export default function ImageLightbox({ url, alt = "Imagen", onClose }) {
    const fullUrl = url ? absUrl(url) : "";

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

    if (!fullUrl) return null;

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
            {/* Barra superior fija — siempre visible */}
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
                    Vista ampliada · Esc o Cerrar para volver
                </span>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <a
                        href={fullUrl}
                        download
                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium"
                        style={{ background: "rgba(255,255,255,0.12)", color: "#fff" }}
                    >
                        <Download size={13} /> Descargar
                    </a>
                    <a
                        href={fullUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium"
                        style={{ background: "rgba(255,255,255,0.12)", color: "#fff" }}
                    >
                        <ExternalLink size={13} /> Abrir
                    </a>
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

            {/* Imagen — clic en el fondo oscuro (fuera) cierra; clic en imagen no */}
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
