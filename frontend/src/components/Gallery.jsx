import { absUrl } from "../lib/api";
import { Download, Trash2, Copy, Play } from "lucide-react";

export default function Gallery({ jobs, onDelete, onSelect, onCopyPrompt, selectedId, variant = "strip" }) {
    const grid = variant === "grid";
    const handleSelect = typeof onSelect === "function" ? onSelect : () => {};
    const handleCopy = typeof onCopyPrompt === "function" ? onCopyPrompt : () => {};

    if (!jobs.length) {
        return (
            <div className="px-5 py-3 text-xs" style={{ color: "var(--text-faint)" }} data-testid="gallery-empty">
                Los vídeos e imágenes (FLUX) aparecerán aquí.
            </div>
        );
    }

    return (
        <div
            className={grid ? "gallery-grid-wrap" : "flex gap-3 px-5 py-4 overflow-x-auto"}
            data-testid={grid ? "gallery-grid" : "gallery-strip"}
        >
            {jobs.map((j) => {
                const url = absUrl(j.video_url);
                const thumb = absUrl(j.thumbnail_url);
                const isFlux = j.type === "flux_image";
                const previewSrc = isFlux && thumb ? thumb : url || thumb;
                const isActive = j.id === selectedId;
                return (
                    <div
                        key={j.id}
                        className={`relative group overflow-hidden transition-all ${grid ? "" : "flex-shrink-0 rounded-lg"}`}
                        style={{
                            width: grid ? "100%" : 180,
                            height: grid ? 200 : 110,
                            minHeight: grid ? 200 : undefined,
                            background: "var(--surface-2)",
                            border: `1px solid ${isActive ? "var(--text)" : "var(--border)"}`,
                            borderRadius: grid ? 14 : 8,
                            cursor: "pointer",
                        }}
                        onClick={() => handleSelect(j)}
                        data-testid={`gallery-item-${j.id}`}
                    >
                        {previewSrc ? (
                            isFlux ? (
                                <img src={previewSrc} alt="" className="w-full h-full min-h-[120px] object-cover" />
                            ) : (
                                <video src={previewSrc} muted preload="metadata" playsInline className="w-full h-full min-h-[120px] object-cover" />
                            )
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-xs" style={{ color: "var(--text-faint)" }}>
                                {j.status === "running" ? `${j.progress}%` : j.status}
                            </div>
                        )}

                        <div
                            className="absolute inset-0 flex items-center justify-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                            style={{ background: "rgba(0,0,0,0.65)" }}
                        >
                            {previewSrc && (
                                <>
                                    <button
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        onClick={(e) => { e.stopPropagation(); handleSelect(j); }}
                                        data-testid={`gallery-play-${j.id}`}
                                        title="Ver"
                                    >
                                        <Play size={13} />
                                    </button>
                                    <a
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        href={previewSrc}
                                        download
                                        onClick={(e) => e.stopPropagation()}
                                        data-testid={`gallery-download-${j.id}`}
                                        title="Descargar"
                                    >
                                        <Download size={13} />
                                    </a>
                                </>
                            )}
                            {j.prompt && (
                                <button
                                    className="btn btn-ghost"
                                    style={{ padding: "0.35rem" }}
                                        onClick={(e) => { e.stopPropagation(); handleCopy(j); }}
                                    data-testid={`gallery-copy-${j.id}`}
                                    title="Copiar prompt"
                                >
                                    <Copy size={13} />
                                </button>
                            )}
                            <button
                                className="btn btn-ghost"
                                style={{ padding: "0.35rem", color: "var(--err)" }}
                                onClick={(e) => { e.stopPropagation(); onDelete(j.id); }}
                                data-testid={`gallery-delete-${j.id}`}
                                title="Eliminar"
                            >
                                <Trash2 size={13} />
                            </button>
                        </div>

                        <div
                            className="absolute top-1 left-1 px-1.5 py-0.5 rounded text-[9px] font-mono uppercase tracking-wider"
                            style={{
                                background: "rgba(0,0,0,0.65)",
                                color: j.status === "completed" ? "var(--local)" : j.status === "failed" ? "var(--err)" : "var(--proc)",
                            }}
                        >
                            {j.type} · {j.status}
                        </div>
                    </div>
                );
            })}
        </div>
    );
}
