import { useCallback, useRef, useState } from "react";
import {
    Sparkles, Upload, X, Loader2, Download, RefreshCw,
    ChevronDown, ChevronUp, Image as ImageIcon, Layers,
    ExternalLink,
} from "lucide-react";
import { ARTIST_STYLES } from "../stylePresetCatalog";
import { api, absUrl } from "../lib/api";

const SERIES_COUNTS = [1, 2, 3, 4];
const ASPECT_OPTIONS = [
    { id: "2:3",  label: "2:3 retrato", w: 682,  h: 1024 },
    { id: "1:1",  label: "1:1 cuadrado", w: 1024, h: 1024 },
    { id: "3:2",  label: "3:2 paisaje",  w: 1024, h: 682 },
    { id: "9:16", label: "9:16 vertical", w: 576,  h: 1024 },
];

function StyleCard({ style, selected, onSelect }) {
    return (
        <button
            type="button"
            className={`artist-style-card ${selected ? "artist-style-card--active" : ""}`}
            style={{ "--card-accent": style.accent, "--card-bg": style.bg }}
            onClick={() => onSelect(style.id)}
        >
            <div className="artist-style-card__thumb">
                <img src={style.thumb} alt={style.name} loading="lazy" />
                <div className="artist-style-card__overlay">
                    {style.tags.slice(0, 3).map(t => (
                        <span key={t} className="artist-style-card__tag">{t}</span>
                    ))}
                </div>
            </div>
            <div className="artist-style-card__body">
                <div className="artist-style-card__name">{style.name}</div>
                <div className="artist-style-card__origin">{style.origin}</div>
                <div className="artist-style-card__tagline">{style.tagline}</div>
            </div>
            {selected && <div className="artist-style-card__check">✓</div>}
        </button>
    );
}

function ResultGrid({ images, onDownload }) {
    if (!images.length) return null;
    return (
        <div className="artist-result-grid">
            {images.map((img, i) => (
                <div key={img.url || i} className="artist-result-item">
                    <img src={img.url} alt={`resultado ${i + 1}`} loading="lazy" />
                    <div className="artist-result-item__actions">
                        <a href={img.url} download target="_blank" rel="noopener noreferrer"
                            className="artist-result-btn" title="Descargar">
                            <Download size={14} />
                        </a>
                        <a href={img.url} target="_blank" rel="noopener noreferrer"
                            className="artist-result-btn" title="Abrir">
                            <ExternalLink size={14} />
                        </a>
                    </div>
                </div>
            ))}
        </div>
    );
}

export default function ArtistStylePanel({ onError, engineStatus }) {
    const [selectedId, setSelectedId] = useState(ARTIST_STYLES[0].id);
    const [mode, setMode] = useState("prompt"); // "prompt" | "img2style"
    const [prompt, setPrompt] = useState("");
    const [extraPrompt, setExtraPrompt] = useState("");
    const [aspect, setAspect] = useState(ASPECT_OPTIONS[0]);
    const [count, setCount] = useState(2);
    const [refImageUrl, setRefImageUrl] = useState(null);
    const [refImageFile, setRefImageFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [generating, setGenerating] = useState(false);
    const [progress, setProgress] = useState(0);
    const [results, setResults] = useState([]);
    const [showGuide, setShowGuide] = useState(false);
    const fileRef = useRef();

    const style = ARTIST_STYLES.find(s => s.id === selectedId) || ARTIST_STYLES[0];

    const handleFileSelect = useCallback(async (files) => {
        const file = files[0];
        if (!file) return;
        setUploading(true);
        try {
            const fd = new FormData();
            fd.append("file", file);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setRefImageUrl(r.data.url);
            setRefImageFile(file);
        } catch (e) {
            onError?.("Error subiendo imagen: " + (e.message || e));
        } finally {
            setUploading(false);
        }
    }, [onError]);

    const clearRef = useCallback(() => {
        setRefImageUrl(null);
        setRefImageFile(null);
        if (fileRef.current) fileRef.current.value = "";
    }, []);

    const buildPrompt = useCallback(() => {
        const base = mode === "img2style" ? style.prompt_img2style : style.prompt_base;
        const user = prompt.trim();
        const extra = extraPrompt.trim();
        const parts = [base];
        if (user) parts.push(user);
        if (extra) parts.push(extra);
        return parts.join(", ");
    }, [mode, style, prompt, extraPrompt]);

    const extractImageUrl = (job) => {
        const raw = job?.image_url || job?.thumbnail_url
            || job?.result?.image_url || job?.result?.video_url || "";
        return raw ? absUrl(raw) : "";
    };

    const pollJob = async (jobId) => {
        for (let p = 0; p < 90; p++) {
            await new Promise(res => setTimeout(res, 2500));
            const s = await api.get(`/jobs/${jobId}`);
            const j = s.data;
            if (j.status === "completed" || j.status === "done") return j;
            if (j.status === "failed" || j.status === "error") {
                throw new Error(j.error || j.message || "Generación fallida");
            }
        }
        throw new Error("Tiempo de espera agotado (comprueba que el backend y FLUX estén activos).");
    };

    const generate = useCallback(async () => {
        if (generating) return;
        if (mode === "img2style" && !refImageUrl) {
            onError?.("Sube una imagen de referencia para el modo Foto → Estilo.");
            return;
        }

        const stylePrompt = buildPrompt();
        const userText = prompt.trim() || (mode === "prompt" ? style.series_examples[0] : "");
        if (!userText && mode === "prompt") {
            onError?.("Escribe una descripción o elige un ejemplo de la guía.");
            return;
        }

        setGenerating(true);
        setProgress(5);
        setResults([]);

        const collected = [];

        try {
            for (let i = 0; i < count; i++) {
                setProgress(Math.round(10 + (i / count) * 80));
                const payload = {
                    prompt: userText,
                    narrative: userText,
                    painting_style_prompt: stylePrompt,
                    painting_negative_prompt: "",
                    style_preset: "",
                    color_mode: "color",
                    aspect_ratio: aspect.id,
                    output_count: 1,
                    width: aspect.w,
                    height: aspect.h,
                    steps: 0,
                    quality_mode: "quality",
                    flux_mode: "hf_api",
                    style_refs: refImageUrl ? [refImageUrl] : [],
                    subject_refs: mode === "img2style" && refImageUrl ? [refImageUrl] : [],
                };
                const r = await api.post("/generate/photo", payload);
                const jobId = r.data.id;
                if (!jobId) throw new Error("El backend no devolvió id de trabajo");

                const result = await pollJob(jobId);
                const url = extractImageUrl(result);
                if (url) collected.push({ url, jobId });
            }

            if (!collected.length) {
                throw new Error("El trabajo terminó pero no devolvió imagen.");
            }
            setResults(collected);
            setProgress(100);
        } catch (e) {
            onError?.(e.response?.data?.detail || e.message || String(e));
        } finally {
            setGenerating(false);
        }
    }, [generating, mode, refImageUrl, count, aspect, buildPrompt, prompt, style, onError]);

    return (
        <div className="artist-panel">
            {/* ── Selector de artista ── */}
            <section className="artist-panel__section">
                <h3 className="artist-panel__section-title">
                    <Layers size={15} /> Elige el estilo de artista
                </h3>
                <div className="artist-style-grid">
                    {ARTIST_STYLES.map(s => (
                        <StyleCard key={s.id} style={s} selected={s.id === selectedId} onSelect={setSelectedId} />
                    ))}
                </div>
            </section>

            {/* ── Descripción del artista seleccionado ── */}
            <section className="artist-panel__hero" style={{ borderLeftColor: style.accent }}>
                <div className="artist-panel__hero-info">
                    <span className="artist-panel__hero-name">{style.name}</span>
                    <span className="artist-panel__hero-origin">{style.origin} · {style.tagline}</span>
                    <p className="artist-panel__hero-desc">{style.desc}</p>
                </div>
                <button
                    type="button"
                    className="artist-panel__guide-btn"
                    onClick={() => setShowGuide(v => !v)}
                >
                    {showGuide ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    {showGuide ? "Ocultar guía" : "Guía de serie"}
                </button>

                {showGuide && (
                    <div className="artist-panel__guide">
                        <p className="artist-panel__guide-hint">{style.prompt_series_hint}</p>
                        <ul className="artist-panel__guide-list">
                            {style.series_examples.map((ex, i) => (
                                <li key={i}>
                                    <button
                                        type="button"
                                        className="artist-panel__guide-ex"
                                        onClick={() => setPrompt(ex)}
                                    >
                                        {ex}
                                    </button>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}
            </section>

            {/* ── Modo: Prompt vs Foto → Estilo ── */}
            <section className="artist-panel__section">
                <div className="artist-mode-tabs">
                    <button
                        type="button"
                        className={`artist-mode-tab ${mode === "prompt" ? "artist-mode-tab--active" : ""}`}
                        onClick={() => setMode("prompt")}
                    >
                        <Sparkles size={14} /> Texto → Imagen
                    </button>
                    <button
                        type="button"
                        className={`artist-mode-tab ${mode === "img2style" ? "artist-mode-tab--active" : ""}`}
                        onClick={() => setMode("img2style")}
                    >
                        <ImageIcon size={14} /> Foto → Estilo
                    </button>
                </div>
            </section>

            {/* ── Referencia de imagen (modo img2style) ── */}
            {mode === "img2style" && (
                <section className="artist-panel__section">
                    <h3 className="artist-panel__section-title">
                        <Upload size={15} /> Imagen de referencia
                    </h3>
                    {refImageUrl ? (
                        <div className="artist-ref-preview">
                            <img src={absUrl(refImageUrl)} alt="referencia" />
                            <button type="button" className="artist-ref-clear" onClick={clearRef}>
                                <X size={14} />
                            </button>
                        </div>
                    ) : (
                        <div
                            className="artist-drop-zone"
                            onClick={() => fileRef.current?.click()}
                            onDragOver={e => e.preventDefault()}
                            onDrop={e => { e.preventDefault(); handleFileSelect(e.dataTransfer.files); }}
                        >
                            {uploading ? (
                                <Loader2 size={22} className="animate-spin" />
                            ) : (
                                <>
                                    <Upload size={22} />
                                    <span>Arrastra o haz clic para subir la foto</span>
                                    <span className="artist-drop-zone__hint">JPG, PNG · máx 10 MB</span>
                                </>
                            )}
                        </div>
                    )}
                    <input
                        ref={fileRef}
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={e => handleFileSelect(e.target.files)}
                    />
                </section>
            )}

            {/* ── Prompt personalizado ── */}
            <section className="artist-panel__section">
                <h3 className="artist-panel__section-title">
                    <Sparkles size={15} /> Descripción de la imagen
                    <span className="artist-panel__section-hint">
                        {mode === "prompt" ? "Qué quieres ver (el estilo se aplica automáticamente)" : "Añade instrucciones adicionales para la transformación"}
                    </span>
                </h3>
                <textarea
                    className="artist-textarea"
                    rows={3}
                    placeholder={
                        mode === "prompt"
                            ? `Ej: "${style.series_examples[0]}"`
                            : "Ej: añade dramatismo, aumenta el contraste, hazlo más oscuro..."
                    }
                    value={prompt}
                    onChange={e => setPrompt(e.target.value)}
                />
                <details className="artist-extra-details">
                    <summary>Ajuste fino / mezcla de estilos</summary>
                    <textarea
                        className="artist-textarea"
                        rows={2}
                        placeholder="Ej: añade elementos de Rita Cabellut, más impasto, más dramático, rojo más oscuro..."
                        value={extraPrompt}
                        onChange={e => setExtraPrompt(e.target.value)}
                    />
                </details>
            </section>

            {/* ── Opciones ── */}
            <section className="artist-panel__options">
                <div className="artist-opt-group">
                    <label className="artist-opt-label">Aspecto</label>
                    <div className="artist-opt-chips">
                        {ASPECT_OPTIONS.map(a => (
                            <button
                                key={a.id}
                                type="button"
                                className={`artist-opt-chip ${aspect.id === a.id ? "artist-opt-chip--active" : ""}`}
                                onClick={() => setAspect(a)}
                            >
                                {a.label}
                            </button>
                        ))}
                    </div>
                </div>
                <div className="artist-opt-group">
                    <label className="artist-opt-label">Variaciones en serie</label>
                    <div className="artist-opt-chips">
                        {SERIES_COUNTS.map(n => (
                            <button
                                key={n}
                                type="button"
                                className={`artist-opt-chip ${count === n ? "artist-opt-chip--active" : ""}`}
                                onClick={() => setCount(n)}
                            >
                                {n}
                            </button>
                        ))}
                    </div>
                </div>
            </section>

            {/* ── Botón generar ── */}
            <div className="artist-panel__generate">
                <button
                    type="button"
                    className="artist-generate-btn"
                    style={{ "--btn-accent": style.accent }}
                    onClick={generate}
                    disabled={generating}
                >
                    {generating ? (
                        <>
                            <Loader2 size={18} className="animate-spin" />
                            Generando {count > 1 ? `serie de ${count}` : "imagen"}… {progress}%
                        </>
                    ) : (
                        <>
                            <Sparkles size={18} />
                            {mode === "prompt"
                                ? `Generar ${count > 1 ? `serie de ${count}` : "imagen"} · ${style.name}`
                                : `Convertir foto a estilo ${style.name}`}
                        </>
                    )}
                </button>
                {results.length > 0 && (
                    <button
                        type="button"
                        className="artist-refresh-btn"
                        onClick={() => setResults([])}
                        title="Limpiar resultados"
                    >
                        <RefreshCw size={15} /> Nueva serie
                    </button>
                )}
            </div>

            {/* ── Resultados ── */}
            {results.length > 0 && (
                <section className="artist-panel__section">
                    <h3 className="artist-panel__section-title">
                        Resultados · {style.name}
                    </h3>
                    <ResultGrid images={results} />
                </section>
            )}
        </div>
    );
}
