/**
 * BatchSeriesPanel — Génesis Studio
 * Panel de configuración y resultados para generación de series de imágenes.
 *
 * Modos:
 *   variations       → mismo concepto, variaciones de pose/encuadre
 *   narrative        → secuencia de escenas con progresión narrativa
 *   shot_list        → lista de planos (general→detalle)
 */
import { useEffect, useState } from "react";
import {
    ArrowUpToLine, CheckCircle2, ChevronDown, ChevronUp,
    Download, ExternalLink, Film, Layers, Loader2,
    Play, RefreshCw, Zap, Plus, Trash2,
} from "lucide-react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { detectAdultLocalIntent } from "../lib/visualProfiles";
import { useResourcePoll } from "../lib/useResourcePoll";

/* ── Constantes ─────────────────────────────────────────────── */
const MODES = [
    {
        id: "variations",
        label: "Variaciones",
        icon: Layers,
        desc: "Misma escena, distintas poses y encuadres",
        color: "#6366f1",
    },
    {
        id: "narrative",
        label: "Secuencia narrativa",
        icon: Film,
        desc: "Escenas que avanzan la historia",
        color: "#f59e0b",
    },
    {
        id: "shot_list",
        label: "Lista de planos",
        icon: Play,
        desc: "General → medio → primer plano → detalle",
        color: "#10b981",
    },
    {
        id: "pose_gallery",
        label: "Álbum de escenas",
        icon: Zap,
        desc: "Una imagen tuya por cada foto de «Escenas a imitar»",
        color: "#ec4899",
    },
];

export const SERIES_COUNT_OPTIONS = [2, 4, 6, 8, 10, 12, 16, 20, 24, 30];

const DEFAULT_SHOT_NOTES = [
    "Plano general — escena completa, todo el entorno visible",
    "Plano americano — figura de pies a cintura",
    "Plano medio — busto y hombros",
    "Primer plano — rostro en cuadro",
    "Plano detalle — manos, objeto o elemento clave",
];

/* ── Slider ─────────────────────────────────────────────────── */
function Slider({ label, value, onChange, min = 0, max = 1, step = 0.05, leftLabel, rightLabel }) {
    return (
        <div>
            <div className="flex items-center justify-between mb-1">
                <label className="label text-[11px]">{label}</label>
                <span className="text-[11px] font-mono" style={{ color: "var(--accent)" }}>
                    {Math.round(value * 100)}%
                </span>
            </div>
            <input
                type="range"
                min={min} max={max} step={step}
                value={value}
                onChange={e => onChange(parseFloat(e.target.value))}
                className="w-full accent-[var(--accent)]"
            />
            {(leftLabel || rightLabel) && (
                <div className="flex justify-between text-[10px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                    <span>{leftLabel}</span>
                    <span>{rightLabel}</span>
                </div>
            )}
        </div>
    );
}

/* ── Frame list editable ─────────────────────────────────────── */
function FrameList({ frames, onChange, mode, count }) {
    function setNote(i, val) {
        const next = [...frames];
        next[i] = val;
        onChange(next);
    }
    function addFrame() {
        onChange([...frames, ""]);
    }
    function removeFrame(i) {
        onChange(frames.filter((_, idx) => idx !== i));
    }

    // Auto-fill desde shot list por defecto
    const placeholder = (i) => {
        if (mode === "per_frame_prompts") return `Foto ${i + 1}: describe esta imagen…`;
        if (mode === "shot_list") return DEFAULT_SHOT_NOTES[i % DEFAULT_SHOT_NOTES.length];
        if (mode === "narrative") return `Escena ${i + 1}: describe qué pasa en este momento...`;
        if (mode === "pose_gallery") return `Pose ref ${i + 1}: opcional — detalle de acción o encuadre`;
        return `Variación ${i + 1}: describe la pose, encuadre o detalle...`;
    };

    return (
        <div className="space-y-2">
            <div className="flex items-center justify-between">
                <label className="label text-[11px]">
                    {mode === "per_frame_prompts" ? "Prompt de cada foto" : "Notas por foto"}
                    {mode !== "per_frame_prompts" && (
                        <span style={{ color: "var(--text-muted)" }}> (opcional)</span>
                    )}
                </label>
                <button
                    type="button"
                    onClick={addFrame}
                    className="flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-lg transition-colors"
                    style={{ color: "var(--accent)", border: "1px solid var(--accent)", background: "transparent" }}
                >
                    <Plus size={10} /> Frame
                </button>
            </div>
            <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
                {Array.from({ length: Math.max(count, frames.length) }).map((_, i) => (
                    <div key={i} className="flex items-center gap-2">
                        <span
                            className="text-[10px] font-mono shrink-0 w-7 text-right"
                            style={{ color: "var(--text-muted)" }}
                        >
                            #{i + 1}
                        </span>
                        <input
                            type="text"
                            value={frames[i] || ""}
                            onChange={e => setNote(i, e.target.value)}
                            placeholder={placeholder(i)}
                            className="flex-1 text-[11px] rounded-lg px-2 py-1.5"
                            style={{
                                background: "var(--surface-3, var(--surface-2))",
                                border: "1px solid var(--border)",
                                color: "var(--text)",
                            }}
                        />
                        {i >= count && (
                            <button type="button" onClick={() => removeFrame(i)} style={{ color: "var(--err)" }}>
                                <Trash2 size={11} />
                            </button>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}

const SERIES_TERMINAL = new Set(["done", "completed", "error", "cancelled"]);

/* ── Resultados de serie ─────────────────────────────────────── */
export function SeriesResults({ seriesId, title, totalCount, onClose, onCancel, onOpenImage }) {
    const [results, setResults] = useState(null);
    const [rerunning, setRerunning] = useState(null);
    const [downloading, setDownloading] = useState(false);
    const [pollReset, setPollReset] = useState(0);

    useResourcePoll(seriesId ? `/photo-series/${seriesId}/results` : null, {
        enabled: Boolean(seriesId),
        intervalMs: 1500,
        resetKey: pollReset,
        isTerminal: (data) => SERIES_TERMINAL.has(data.status),
        onUpdate: (data) => setResults(data),
    });

    async function rerunFrame(frameIndex) {
        setRerunning(frameIndex);
        try {
            await api.post(`/photo-series/${seriesId}/rerun-frame/${frameIndex}`);
            setPollReset((n) => n + 1);
        } catch (e) {
            console.error("Re-run error", e);
        } finally {
            setRerunning(null);
        }
    }

    async function downloadAll() {
        const urls = Object.entries(results?.frame_results || {})
            .sort(([a], [b]) => Number(a) - Number(b))
            .map(([i, fr]) => [Number(i), fr?.image_url])
            .filter(([, u]) => u);
        const base = (title || "serie").replace(/[^\w-]+/g, "_").slice(0, 40) || "serie";
        setDownloading(true);
        try {
            for (const [i, u] of urls) {
                const blob = await (await fetch(absUrl(u))).blob();
                const ext = (u.split("?")[0].match(/\.(\w+)$/) || [, "png"])[1];
                const a = document.createElement("a");
                a.href = URL.createObjectURL(blob);
                a.download = `${base}_${String(i + 1).padStart(2, "0")}.${ext}`;
                a.click();
                URL.revokeObjectURL(a.href);
                await new Promise((r) => setTimeout(r, 250));
            }
        } catch (e) {
            console.error("Download all error", e);
        } finally {
            setDownloading(false);
        }
    }

    const frames = results?.frame_results || {};
    const doneCount = results?.done_count || 0;
    const total = results?.total_count || totalCount || 0;
    const seriesStatus = results?.status || "generating";
    const runningIdx = Number.isInteger(results?.current_index) ? results.current_index : -1;
    const runningPct = Math.max(0, Math.min(100, Number(results?.current_progress) || 0));
    const pct = total
        ? Math.round(((doneCount + (runningIdx >= 0 ? runningPct / 100 : 0)) / total) * 100)
        : 0;
    const latestDone = Object.entries(frames)
        .filter(([, fr]) => (fr?.status === "done" || fr?.status === "completed") && fr?.image_url)
        .sort(([a], [b]) => Number(a) - Number(b))
        .at(-1);
    const failedCount = Object.values(frames).filter(
        fr => fr?.status === "failed" || fr?.status === "error"
    ).length;
    const firstError = Object.values(frames).find(fr => fr?.error)?.error || "";
    const stopped = seriesStatus === "cancelled";
    const liveLine = stopped
        ? "Parada. Lo que ya había salido se queda."
        : (runningIdx >= 0
            ? `Foto ${runningIdx + 1} de ${total} · ${results?.current_message || "Generando…"} · ${runningPct}%`
            : (doneCount > 0 && doneCount < total
                ? `${doneCount} de ${total} listas. La siguiente entra ahora.`
                : `${doneCount}/${total} fotos`));

    return (
        <div className="space-y-4">
            {/* Cabecera */}
            <div className="flex items-center justify-between">
                <div>
                    <h3 className="font-semibold text-sm" style={{ color: "var(--text)" }}>{title}</h3>
                    <p className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                        {liveLine}
                    </p>
                    <p className="text-[10px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                        Una por una. Cada foto aparece aquí en cuanto sale; no hace falta esperar a toda la sesión.
                    </p>
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    {onCancel && !SERIES_TERMINAL.has(seriesStatus) && (
                        <button type="button" onClick={onCancel} data-testid="series-stop" style={{ color: "var(--err)", fontWeight: 700, fontSize: 13 }}>
                            Parar
                        </button>
                    )}
                    {onClose && SERIES_TERMINAL.has(seriesStatus) && (
                        <button type="button" onClick={onClose} style={{ color: "var(--text-muted)", fontSize: 12 }}>
                            Ocultar
                        </button>
                    )}
                </div>
            </div>

            {/* Barra de progreso */}
            {!SERIES_TERMINAL.has(seriesStatus) && (
                <div className="rounded-full overflow-hidden h-1.5" style={{ background: "var(--border)" }}>
                    <div
                        className="h-full transition-all"
                        style={{ width: `${pct}%`, background: "var(--accent)" }}
                    />
                </div>
            )}
            {seriesStatus === "error" && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px]"
                    style={{
                        background: "color-mix(in srgb, var(--err) 12%, var(--surface-2))",
                        color: "var(--err)",
                        border: "1px solid color-mix(in srgb, var(--err) 30%, transparent)",
                    }}
                >
                    {failedCount === total
                        ? "La serie no pudo generarse. Si cloud falló, arranca ComfyUI y reintenta — ahora el backend bascula a local automáticamente."
                        : "Algunos frames fallaron."}
                    {firstError && (
                        <div className="mt-1 opacity-90" style={{ wordBreak: "break-word" }}>
                            {String(firstError).slice(0, 220)}
                        </div>
                    )}
                </div>
            )}
            {results?.director_aviso && (
                <p className="text-[12px]" style={{ color: "var(--text)", lineHeight: 1.45 }}>
                    {results.director_aviso}
                </p>
            )}
            {results?.director_resumen && (
                <p className="text-[12px]" style={{ color: "var(--text)", lineHeight: 1.45 }}>
                    <strong>La IA entendió: </strong>{results.director_resumen}
                    {results.director_modelo ? ` · ${results.director_modelo}` : ""}
                </p>
            )}
            {results?.director_orden && (
                <p className="text-[12px]" style={{ color: "var(--text-muted)", lineHeight: 1.45 }}>
                    Orden: {results.director_orden}
                </p>
            )}
            {["done", "completed"].includes(seriesStatus) && (
                <div className="flex items-center gap-1.5 text-[11px]" style={{ color: "var(--ok)" }}>
                    <CheckCircle2 size={12} /> Sesión lista · {doneCount} fotos
                </div>
            )}

            {latestDone && (
                <button
                    type="button"
                    onClick={() => onOpenImage?.(latestDone[1].image_url)}
                    className="w-full rounded-xl overflow-hidden"
                    style={{ border: "1px solid color-mix(in srgb, var(--ok) 40%, var(--border))", cursor: "zoom-in" }}
                    title="Última foto lista"
                >
                    <img
                        src={absUrl(latestDone[1].image_url)}
                        alt={`Foto ${Number(latestDone[0]) + 1} lista`}
                        style={{ display: "block", width: "100%", maxHeight: 420, objectFit: "contain", background: "var(--surface-2)" }}
                    />
                    <div className="text-[11px] px-2 py-1.5 text-left" style={{ color: "var(--ok)" }}>
                        Foto {Number(latestDone[0]) + 1} lista
                        {runningIdx >= 0 ? ` · generando la ${runningIdx + 1}` : ""}
                    </div>
                </button>
            )}

            {/* Grid de frames */}
            <div
                className="grid gap-3"
                style={{ gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))" }}
            >
                {Array.from({ length: total }).map((_, i) => {
                    const fr = frames[String(i)] || {};
                    const status = fr.status || "waiting";
                    const done = status === "done" || status === "completed";
                    const isRunning = status === "running" || i === runningIdx;
                    const imgUrl = done ? (fr.image_url || "") : "";
                    const cellBorder = done
                        ? "var(--ok)"
                        : (status === "error" || status === "failed")
                            ? "var(--err)"
                            : isRunning
                                ? "var(--accent)"
                                : "var(--border)";

                    return (
                        <div
                            key={i}
                            className="relative rounded-xl overflow-hidden group"
                            style={{ border: `1px solid ${cellBorder}` }}
                        >
                            {/* Número de frame */}
                            <div
                                className="absolute top-1.5 left-1.5 z-10 rounded-full w-5 h-5 flex items-center justify-center text-[10px] font-bold"
                                style={{ background: "rgba(0,0,0,0.6)", color: "#fff" }}
                            >
                                {i + 1}
                            </div>

                            {imgUrl ? (
                                <>
                                    <button
                                        type="button"
                                        className="w-full block"
                                        onClick={() => onOpenImage?.(imgUrl)}
                                        title="Ver en grande"
                                        style={{ cursor: "zoom-in" }}
                                    >
                                        <img
                                            src={absUrl(imgUrl)}
                                            alt={`Frame ${i + 1}`}
                                            className="w-full object-cover"
                                            style={{ aspectRatio: "1/1" }}
                                        />
                                    </button>
                                    {/* Acciones */}
                                    <div
                                        className="absolute inset-0 flex items-end justify-center gap-1 p-1.5 opacity-0 group-hover:opacity-100 transition-opacity"
                                        style={{ background: "linear-gradient(to top, rgba(0,0,0,0.75) 0%, transparent 50%)" }}
                                    >
                                        <a
                                            href={absUrl(imgUrl)}
                                            download
                                            className="flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-medium"
                                            style={{ background: "rgba(255,255,255,0.15)", color: "#fff" }}
                                        >
                                            <Download size={9} />
                                        </a>
                                        <a
                                            href={absUrl(imgUrl)}
                                            target="_blank"
                                            rel="noreferrer"
                                            className="flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-medium"
                                            style={{ background: "rgba(255,255,255,0.15)", color: "#fff" }}
                                        >
                                            <ExternalLink size={9} />
                                        </a>
                                        <button
                                            type="button"
                                            onClick={() => rerunFrame(i)}
                                            disabled={rerunning === i}
                                            className="flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-medium"
                                            style={{ background: "rgba(99,102,241,0.7)", color: "#fff" }}
                                        >
                                            {rerunning === i ? <Loader2 size={9} className="animate-spin" /> : <RefreshCw size={9} />}
                                        </button>
                                    </div>
                                </>
                            ) : (
                                <div
                                    className="flex flex-col items-center justify-center gap-2"
                                    style={{ aspectRatio: "1/1", background: "var(--surface-2)" }}
                                >
                                    {(status === "error" || status === "failed") ? (
                                        <>
                                            <span className="text-[10px] px-2 text-center" style={{ color: "var(--err)" }}>
                                                Error
                                            </span>
                                            {fr.error && (
                                                <span className="text-[9px] px-2 text-center line-clamp-3" style={{ color: "var(--text-muted)" }}>
                                                    {String(fr.error).slice(0, 80)}
                                                </span>
                                            )}
                                            <button
                                                type="button"
                                                onClick={() => rerunFrame(i)}
                                                className="text-[10px] px-2 py-0.5 rounded-lg"
                                                style={{ background: "var(--accent)", color: "#fff" }}
                                            >
                                                Reintentar
                                            </button>
                                        </>
                                    ) : isRunning || status === "running" ? (
                                        <>
                                            <Loader2 size={16} className="animate-spin" style={{ color: "var(--accent)" }} />
                                            <span className="text-[10px] px-2 text-center" style={{ color: "var(--text)" }}>
                                                {fr.message || (status === "running" ? "Generando…" : "Siguiente")}
                                            </span>
                                            {runningPct > 0 && i === runningIdx && (
                                                <span className="text-[10px] font-semibold" style={{ color: "var(--accent)" }}>
                                                    {runningPct}%
                                                </span>
                                            )}
                                        </>
                                    ) : (
                                        <span className="text-[10px] px-2 text-center" style={{ color: "var(--text-muted)" }}>
                                            Espera
                                        </span>
                                    )}
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>

            {/* Descargar todo */}
            {doneCount > 0 && (
                <button
                    type="button"
                    onClick={downloadAll}
                    disabled={downloading}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-medium self-start"
                    style={{ background: "var(--surface-2)", border: "1px solid var(--border)", color: "var(--text)" }}
                    data-testid="batch-download-all"
                >
                    {downloading ? <Loader2 size={12} className="animate-spin" /> : <Download size={12} />}
                    Descargar todas ({doneCount})
                </button>
            )}
        </div>
    );
}

/* ── Panel principal Batch Series ────────────────────────────── */
export default function BatchSeriesPanel({
    // Props compartidas con el panel padre
    subjectRefs = [],
    poseRefs = [],
    locationRefs = [],
    styleRefs = [],
    totalRefs = 0,
    comfyuiReachable = false,
    stylePreset = "",
    paintingStylePrompt = "",
    paintingNegativePrompt = "",
    colorMode = "color",
    aspectRatio = "1:1",
    loraName = "",
    loraStrength = 1.0,
    qualityMode = "quality",
    checkpoint = "",
    visualProfile = "auto",
    allowAutoPrivadoRouting = false,
    characterId = "",
    imageIntent = "persona",
    defaultPoseGallery = false,
    onError,
    onOpenImage,
}) {
    const [seriesTitle, setSeriesTitle] = useState("");
    const [masterBrief, setMasterBrief] = useState("");
    const [mode, setMode] = useState(defaultPoseGallery && poseRefs.length >= 2 ? "pose_gallery" : "variations");
    const [outputCount, setOutputCount] = useState(
        defaultPoseGallery && poseRefs.length >= 2 ? poseRefs.length : 4,
    );
    const [continuityStrength, setContinuityStrength] = useState(0.8);
    const [variationStrength, setVariationStrength] = useState(0.5);
    const [frameNotes, setFrameNotes] = useState([]);
    const [promptMode, setPromptMode] = useState("shared");
    const [generating, setGenerating] = useState(false);
    const [activeSeries, setActiveSeries] = useState(null); // {seriesId, title, count}

    useEffect(() => {
        if (mode === "pose_gallery" && poseRefs.length > 0) {
            setOutputCount(poseRefs.length);
        }
    }, [mode, poseRefs.length]);

    async function handleGenerate() {
        const hasNotes = frameNotes.some((n) => (n || "").trim());
        if (promptMode === "per_frame" && !hasNotes && !masterBrief.trim() && !loraName) {
            onError?.("Escribe un prompt por foto, o marca un LoRA arriba.");
            return;
        }
        if (promptMode !== "per_frame" && !masterBrief.trim() && !loraName) {
            onError?.("Escribe el prompt de la sesión, o marca un LoRA. Con fotos y LoRA el recuadro puede ir vacío.");
            return;
        }
        if (mode === "pose_gallery" && poseRefs.length === 0) {
            onError?.("Álbum de escenas: sube al menos una foto en «Escenas a imitar».");
            return;
        }
        const profileToSend =
            visualProfile === "referencias" && totalRefs === 0 ? "auto" : visualProfile;
        const needsPrivadoLocal =
            profileToSend === "privado_local"
            || (allowAutoPrivadoRouting && profileToSend === "auto" && detectAdultLocalIntent(masterBrief));
        if (visualProfile === "personaje_lora" && !loraName) {
            onError?.("El perfil Personaje/LoRA requiere seleccionar un LoRA.");
            return;
        }
        if (
            (needsPrivadoLocal || profileToSend === "personaje_lora" || profileToSend === "referencias")
            && !comfyuiReachable
        ) {
            onError?.(
                needsPrivadoLocal
                    ? "Privado local requiere ComfyUI activo. Abre Abrir-Génesis.bat y espera «ComfyUI OK»."
                    : profileToSend === "personaje_lora"
                        ? "Personaje/LoRA requiere ComfyUI local. No se envía a cloud."
                        : "ComfyUI no responde en :8188. Reinicia Abrir-Génesis.bat y espera «ComfyUI OK»."
            );
            return;
        }
        if (totalRefs > 0 && !comfyuiReachable) {
            onError?.(
                "Las referencias visuales reales requieren ComfyUI local activo. "
                + "Arranca ComfyUI desde el launcher de Génesis o reinicia la aplicación con ComfyUI habilitado."
            );
            return;
        }
        setGenerating(true);
        setActiveSeries(null);
        try {
            const r = await api.post("/generate/photo-series", {
                title: seriesTitle.trim() || "Serie sin título",
                master_brief: masterBrief.trim(),
                mode,
                prompt_mode: promptMode,
                output_count: outputCount,
                continuity_strength: continuityStrength,
                variation_strength: variationStrength,
                frames: frameNotes.map(n => ({ note: n })),
                subject_refs: subjectRefs,
                pose_refs: poseRefs,
                location_refs: locationRefs,
                style_refs: styleRefs,
                style_preset: stylePreset,
                painting_style_prompt: paintingStylePrompt,
                painting_negative_prompt: paintingNegativePrompt,
                color_mode: colorMode,
                aspect_ratio: aspectRatio,
                lora_name: loraName || "",
                lora_strength: loraStrength,
                quality_mode: qualityMode,
                checkpoint: checkpoint || "",
                visual_profile: profileToSend,
                allow_auto_privado_routing: allowAutoPrivadoRouting,
                character_id: characterId || null,
                image_intent: ["persona", "entorno", "x"].includes(imageIntent) ? imageIntent : "persona",
            });
            setActiveSeries({
                seriesId: r.data.series_id,
                title: r.data.title,
                count: r.data.frame_count,
            });
        } catch (e) {
            const detail422 = e?.response?.data?.detail;
            const msg = (detail422 && typeof detail422 === "object" && detail422.message)
                ? detail422.message
                : (formatAxiosDetail(e) || "Error lanzando la serie.");
            onError?.(msg);
        } finally {
            setGenerating(false);
        }
    }

    const modeObj = MODES.find(m => m.id === mode) || MODES[0];

    const seriesRefsNote = totalRefs > 0
        ? (comfyuiReachable
            ? `${totalRefs} imagen${totalRefs > 1 ? "es" : ""} de referencia · Se aplicarán a toda la serie con ComfyUI/IP-Adapter.`
            : `${totalRefs} imagen${totalRefs > 1 ? "es" : ""} de referencia · Se aplicarán a toda la serie. Para usarlas visualmente necesitas ComfyUI local activo.`)
        : "";

    return (
        <div className="space-y-5">

            {seriesRefsNote && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px]"
                    style={{
                        background: comfyuiReachable
                            ? "color-mix(in srgb, var(--accent) 8%, var(--surface-2))"
                            : "color-mix(in srgb, var(--err) 10%, var(--surface-2))",
                        color: comfyuiReachable ? "var(--text-muted)" : "var(--err)",
                        border: `1px solid ${comfyuiReachable ? "color-mix(in srgb, var(--accent) 25%, var(--border))" : "color-mix(in srgb, var(--err) 30%, transparent)"}`,
                    }}
                >
                    {seriesRefsNote}
                    {subjectRefs.length > 0 && (
                        <div>
                            Cada foto de la serie parte de la imagen que subiste. Cambia la pose, no la persona.
                            Si marcas un LoRA arriba, entra en todas.
                        </div>
                    )}
                </div>
            )}

            {/* Título de serie */}
            <div>
                <label className="label mb-1 block text-xs">Título de la serie</label>
                <input
                    type="text"
                    value={seriesTitle}
                    onChange={e => setSeriesTitle(e.target.value)}
                    placeholder="Ej. Sesión editorial B&N / Cómic capítulo 1 / Storyboard intro"
                    className="input w-full text-sm"
                />
            </div>

            {/* Brief maestro */}
            <div>
                <label className="label mb-1 block text-xs">
                    {promptMode === "per_frame" ? "Texto común (si una foto va vacía)" : "Prompt de la sesión"}
                </label>
                <textarea
                    value={masterBrief}
                    onChange={e => setMasterBrief(e.target.value)}
                    rows={4}
                    placeholder={promptMode === "per_frame"
                        ? "Opcional. El LoRA hace el acto. Si escribes, ese texto rectifica cada foto."
                        : "Opcional. El LoRA hace el acto. Si escribes, rectifica la sesión (boca, sitio, luz, encuadre)."}
                    className="input w-full text-sm resize-y"
                    style={{ minHeight: "90px" }}
                    data-testid="batch-master-brief"
                />
                <p className="text-[10px] mt-1" style={{ color: "var(--text-muted)" }}>
                    Hasta 6 fotos tuyas arriba anclan cara y cuerpo. Aquí va lo que cambia: pose, ropa, sitio.
                </p>
            </div>

            <div>
                <label className="label mb-2 block text-xs">Prompts</label>
                <div className="flex gap-2">
                    {[
                        { id: "shared", label: "Un texto para todas" },
                        { id: "per_frame", label: "Un texto por foto" },
                    ].map((opt) => (
                        <button
                            key={opt.id}
                            type="button"
                            data-testid={`batch-prompt-mode-${opt.id}`}
                            onClick={() => setPromptMode(opt.id)}
                            className="flex-1 py-2 rounded-xl text-[11px] font-semibold"
                            style={{
                                border: `1px solid ${promptMode === opt.id ? "var(--accent)" : "var(--border)"}`,
                                background: promptMode === opt.id
                                    ? "color-mix(in srgb, var(--accent) 12%, var(--surface-2))"
                                    : "var(--surface-2)",
                                color: promptMode === opt.id ? "var(--accent)" : "var(--text)",
                            }}
                        >
                            {opt.label}
                        </button>
                    ))}
                </div>
            </div>

            {/* Modo de serie */}
            <div>
                <label className="label mb-2 block text-xs">Modo de serie</label>
                <div className="grid grid-cols-3 gap-2">
                    {MODES.map(m => {
                        const Icon = m.icon;
                        const active = mode === m.id;
                        return (
                            <button
                                key={m.id}
                                type="button"
                                onClick={() => setMode(m.id)}
                                className="flex flex-col items-center gap-1.5 px-2 py-3 rounded-xl text-center transition-all"
                                style={{
                                    border: `2px solid ${active ? m.color : "var(--border)"}`,
                                    background: active ? `color-mix(in srgb, ${m.color} 12%, var(--surface-2))` : "var(--surface-2)",
                                }}
                            >
                                <Icon size={16} style={{ color: active ? m.color : "var(--text-muted)" }} />
                                <span className="text-[10px] font-semibold leading-tight" style={{ color: active ? m.color : "var(--text)" }}>
                                    {m.label}
                                </span>
                                <span className="text-[9px] leading-tight" style={{ color: "var(--text-muted)" }}>
                                    {m.desc}
                                </span>
                            </button>
                        );
                    })}
                </div>
            </div>

            {/* Controles numéricos */}
            <div className="grid grid-cols-2 gap-4">
                <div>
                    <label className="label mb-1 block text-xs">Número de fotos</label>
                    <div className="flex flex-wrap gap-1">
                        {SERIES_COUNT_OPTIONS.map(n => (
                            <button
                                key={n}
                                type="button"
                                onClick={() => setOutputCount(n)}
                                className="w-9 py-1 rounded text-xs font-mono transition-all"
                                style={{
                                    border: `1px solid ${outputCount === n ? modeObj.color : "var(--border)"}`,
                                    background: outputCount === n ? `color-mix(in srgb, ${modeObj.color} 15%, var(--surface-2))` : "var(--surface-2)",
                                    color: outputCount === n ? modeObj.color : "var(--text-muted)",
                                }}
                            >
                                {n}
                            </button>
                        ))}
                    </div>
                </div>

                <div className="space-y-3">
                    <Slider
                        label="Continuidad"
                        value={continuityStrength}
                        onChange={setContinuityStrength}
                        leftLabel="Libre"
                        rightLabel="Idéntica"
                    />
                    <Slider
                        label="Variación"
                        value={variationStrength}
                        onChange={setVariationStrength}
                        leftLabel="Sutil"
                        rightLabel="Marcada"
                    />
                </div>
            </div>

            {/* Notas por frame */}
            <FrameList
                frames={frameNotes}
                onChange={setFrameNotes}
                mode={promptMode === "per_frame" ? "per_frame_prompts" : mode}
                count={outputCount}
            />

            <p className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                Foto tras foto: ves cada una en cuanto sale. No hace falta esperar a las {outputCount}.
            </p>

            <div className="cf-foto-generate-bar cf-foto-generate-bar--inflow">
                <span className="cf-foto-generate-bar__hint">
                    {generating
                        ? "Lanzando la serie. Cada foto sale aquí, no hace falta bajar."
                        : "El botón de la sesión queda a la vista."}
                </span>
                <button
                    type="button"
                    className="w-full py-3 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 transition-all"
                    style={{
                        background: generating ? "var(--surface-3, var(--surface-2))" : modeObj.color,
                        color: generating ? "var(--text-muted)" : "#fff",
                        opacity: generating ? 0.75 : 1,
                    }}
                    onClick={handleGenerate}
                    disabled={generating}
                    data-testid="batch-generate"
                >
                    {generating
                        ? <><Loader2 size={15} className="animate-spin" /> Lanzando serie…</>
                        : <><Zap size={15} /> Generar sesión · {outputCount} fotos</>
                    }
                </button>
            </div>

            {/* Resultados */}
            {activeSeries && (
                <div
                    className="rounded-xl border p-4"
                    style={{ borderColor: modeObj.color, background: "var(--surface-2)" }}
                >
                    <SeriesResults
                        seriesId={activeSeries.seriesId}
                        title={activeSeries.title}
                        totalCount={activeSeries.count}
                        onClose={() => setActiveSeries(null)}
                        onCancel={() => api.post(`/photo-series/${activeSeries.seriesId}/cancel`).catch((e) => console.error(e))}
                        onOpenImage={onOpenImage}
                    />
                </div>
            )}
        </div>
    );
}
