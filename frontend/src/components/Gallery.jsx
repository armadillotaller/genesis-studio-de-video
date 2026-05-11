import { absUrl } from "../lib/api";
import { Download, Trash2, Copy, RefreshCw, Play } from "lucide-react";

export default function Gallery({ jobs, onDelete, onSelect, onCopyPrompt, selectedId }) {
    if (!jobs.length) {
        return (
            <div className="px-5 py-3 text-xs" style={{ color: "var(--text-faint)" }} data-testid="gallery-empty">
                Los videos generados aparecerán aquí.
            </div>
        );
    }

    return (
        <div className="flex gap-3 px-5 py-4 overflow-x-auto" data-testid="gallery-strip">
            {jobs.map((j) => {
                const url = absUrl(j.video_url);
                const isActive = j.id === selectedId;
                return (
                    <div
                        key={j.id}
                        className="relative group flex-shrink-0 rounded-lg overflow-hidden transition-all"
                        style={{
                            width: 180,
                            height: 110,
                            background: "var(--surface-2)",
                            border: `1px solid ${isActive ? "var(--text)" : "var(--border)"}`,
                            cursor: "pointer",
                        }}
                        onClick={() => onSelect(j)}
                        data-testid={`gallery-item-${j.id}`}
                    >
                        {url ? (
                            <video src={url} muted preload="metadata" playsInline className="w-full h-full object-cover" />
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-xs" style={{ color: "var(--text-faint)" }}>
                                {j.status === "running" ? `${j.progress}%` : j.status}
                            </div>
                        )}

                        <div
                            className="absolute inset-0 flex items-center justify-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                            style={{ background: "rgba(0,0,0,0.65)" }}
                        >
                            {url && (
                                <>
                                    <button
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        onClick={(e) => { e.stopPropagation(); onSelect(j); }}
                                        data-testid={`gallery-play-${j.id}`}
                                        title="Ver"
                                    >
                                        <Play size={13} />
                                    </button>
                                    <a
                                        className="btn btn-ghost"
                                        style={{ padding: "0.35rem" }}
                                        href={url}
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
                                    onClick={(e) => { e.stopPropagation(); onCopyPrompt(j); }}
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
