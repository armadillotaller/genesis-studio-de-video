import { useEffect } from "react";
import { Download, ExternalLink, X } from "lucide-react";
import { absUrl } from "../lib/api";

/**
 * Modal ligero para ver imágenes generadas en grande.
 */
export default function ImageLightbox({ url, alt = "Imagen", onClose }) {
    const fullUrl = url ? absUrl(url) : "";

    useEffect(() => {
        if (!fullUrl) return undefined;
        function onKey(e) {
            if (e.key === "Escape") onClose?.();
        }
        document.addEventListener("keydown", onKey);
        return () => document.removeEventListener("keydown", onKey);
    }, [fullUrl, onClose]);

    if (!fullUrl) return null;

    return (
        <div
            className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
            style={{ background: "rgba(0,0,0,0.88)" }}
            onClick={onClose}
            role="dialog"
            aria-modal="true"
            aria-label="Vista ampliada"
        >
            <div
                className="relative max-w-[min(96vw,1400px)] max-h-[92vh] flex flex-col items-center gap-3"
                onClick={(e) => e.stopPropagation()}
            >
                <div className="flex items-center gap-2 self-end">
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
                        onClick={onClose}
                        className="flex items-center justify-center w-8 h-8 rounded-lg"
                        style={{ background: "rgba(255,255,255,0.12)", color: "#fff" }}
                        aria-label="Cerrar"
                    >
                        <X size={16} />
                    </button>
                </div>
                <img
                    src={fullUrl}
                    alt={alt}
                    className="max-w-full max-h-[calc(92vh-3rem)] object-contain rounded-lg"
                    style={{ background: "#111" }}
                />
            </div>
        </div>
    );
}
