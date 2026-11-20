import { useCallback, useMemo, useRef, useState } from "react";
import {
    Sparkles, Upload, X, Loader2, Download, RefreshCw,
    ChevronDown, ChevronUp, Image as ImageIcon, Layers,
    ExternalLink, ArrowUpRight, Info,
} from "lucide-react";
import { ARTIST_STYLES } from "../stylePresetCatalog";
import { api, absUrl } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import "./artists-lovable.css";

const SERIES_COUNTS = [1, 2, 3, 4];
const ASPECT_OPTIONS = [
    { id: "2:3",  label: "2:3 retrato", w: 896,  h: 1344 },
    { id: "1:1",  label: "1:1 cuadrado", w: 1280, h: 1280 },
    { id: "3:2",  label: "3:2 paisaje",  w: 1344, h: 896 },
    { id: "9:16", label: "9:16 vertical", w: 768,  h: 1344 },
];

const ARTISTS_HERO_ART = "/assets/ui-references/ui-references/paint_oil_baroque.jpg";

function buildTagFilters() {
    const tags = new Set();
    ARTIST_STYLES.forEach(s => s.tags.slice(0, 2).forEach(t => tags.add(t)));
    return ["Todos", ...Array.from(tags)];
}

function StyleCard({ style, selected, onSelect }) {
    return (
        <button
            type="button"
            className={`cf-artists-card${selected ? " cf-artists-card--active" : ""}`}
            onClick={() => onSelect(style.id)}
            data-testid={`artist-style-${style.id}`}
        >
            <div className="cf-artists-card__thumb">
                <img src={style.thumb} alt={style.name} loading="lazy" />
                <div className="cf-artists-card__tags">
                    {style.tags.slice(0, 2).map(t => (
                        <span key={t} className="cf-artists-chip">{t}</span>
                    ))}
                </div>
                {selected && <div className="cf-artists-card__check">✓</div>}
            </div>
            <div className="cf-artists-card__body">
                <div className="cf-artists-card__name">{style.name}</div>
                <div className="cf-artists-card__origin">{style.origin}</div>
                <div className="cf-artists-card__tagline">{style.tagline}</div>
                <div className="cf-artists-card__foot">
                    <span className="cf-artists-btn-ghost" style={{ padding: "0.25rem 0.5rem", fontSize: "11px", pointerEvents: "none" }}>
                        Usar referente
                    </span>
                    <ArrowUpRight size={13} style={{ color: "hsl(var(--lov-muted))" }} />
                </div>
            </div>
        </button>
    );
}

function ResultGrid({ images }) {
    if (!images.length) return null;
    return (
        <div className="cf-artists-result-grid">
            {images.map((img, i) => (
                <div key={img.url || i} className="cf-artists-result-item">
                    <img src={img.url} alt={`resultado ${i + 1}`} loading="lazy" />
                    <div className="cf-artists-result-actions">
                        <a href={img.url} download target="_blank" rel="noopener noreferrer"
                            className="cf-artists-result-btn" title="Descargar">
                            <Download size={14} />
                        </a>
                        <a href={img.url} target="_blank" rel="noopener noreferrer"
                            className="cf-artists-result-btn" title="Abrir">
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
    const [tagFilter, setTagFilter] = useState("Todos");
    const [mode, setMode] = useState("prompt");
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

    const tagFilters = useMemo(() => buildTagFilters(), []);

    const style = ARTIST_STYLES.find(s => s.id === selectedId) || ARTIST_STYLES[0];

    const filteredStyles = useMemo(() => {
        if (tagFilter === "Todos") return ARTIST_STYLES;
        return ARTIST_STYLES.filter(s => s.tags.some(t => t === tagFilter));
    }, [tagFilter]);

    const miniThumbs = useMemo(
        () => ARTIST_STYLES.filter(s => s.id !== style.id).slice(0, 4).map(s => s.thumb),
        [style.id]
    );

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
        <div className="cf-artists-lov" data-testid="artist-styles-panel-lov">
            <section className="cf-artists-hero">
                <div className="cf-artists-hero__inner">
                    <div className="cf-artists-hero__copy">
                        <span className="cf-artists-hero__eyebrow">Referentes · Artistas</span>
                        <h1 className="cf-artists-hero__title">
                            Catálogo de <em>referentes</em> visuales
                        </h1>
                        <p className="cf-artists-hero__sub">
                            Pintores, ilustradores y lenguajes visuales para orientar tu obra. Génesis interpreta — no copia.
                        </p>
                    </div>
                    <div className="cf-artists-hero__art" aria-hidden="true">
                        <img src={ARTISTS_HERO_ART} alt="" />
                        <span className="cf-artists-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-artists-featured">
                <div className="cf-artists-featured__main">
                    <img src={style.thumb} alt={style.name} />
                    <div className="cf-artists-featured__shade" />
                    <div className="cf-artists-featured__body">
                        <div className="cf-artists-featured__chips">
                            <span className="cf-artists-chip">Referente en foco</span>
                            <span className="cf-artists-chip">{style.origin}</span>
                            {style.tags.slice(0, 2).map(t => (
                                <span key={t} className="cf-artists-chip">{t}</span>
                            ))}
                        </div>
                        <div>
                            <div className="cf-artists-hero__eyebrow">Lenguaje visual</div>
                            <h2 className="cf-artists-featured__name">{style.name}</h2>
                            <div className="cf-artists-featured__meta">{style.tagline}</div>
                            <p className="cf-artists-featured__desc">{style.desc}</p>
                            <div className="cf-artists-featured__actions">
                                <button
                                    type="button"
                                    className="cf-artists-btn-primary"
                                    onClick={generate}
                                    disabled={generating}
                                >
                                    <Sparkles size={14} />
                                    {mode === "prompt"
                                        ? `Generar · ${style.name}`
                                        : `Convertir foto · ${style.name}`}
                                </button>
                                <button
                                    type="button"
                                    className="cf-artists-btn-ghost"
                                    onClick={() => setShowGuide(v => !v)}
                                >
                                    {showGuide ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                                    {showGuide ? "Ocultar guía" : "Guía de serie"}
                                </button>
                            </div>
                            {showGuide && (
                                <div className="cf-artists-guide">
                                    <p className="cf-artists-guide-hint">{style.prompt_series_hint}</p>
                                    <ul className="cf-artists-guide-list">
                                        {style.series_examples.map((ex, i) => (
                                            <li key={i}>
                                                <button
                                                    type="button"
                                                    className="cf-artists-guide-ex"
                                                    onClick={() => setPrompt(ex)}
                                                >
                                                    {ex}
                                                </button>
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
                <div className="cf-artists-featured__grid">
                    {miniThumbs.map((src, i) => (
                        <div key={i} className="cf-artists-mini">
                            <img src={src} alt="" loading="lazy" />
                        </div>
                    ))}
                </div>
            </div>

            <div className="cf-artists-rule">
                <div className="cf-artists-rule__title">Artistas</div>
                <div className="cf-artists-rule__count">
                    {String(filteredStyles.length).padStart(2, "0")} REFERENTES
                </div>
                <div className="cf-artists-rule__line" />
            </div>

            <div className="cf-artists-filters">
                {tagFilters.map(f => (
                    <button
                        key={f}
                        type="button"
                        className={`cf-artists-filter${tagFilter === f ? " cf-artists-filter--active" : ""}`}
                        onClick={() => setTagFilter(f)}
                    >
                        {f}
                    </button>
                ))}
            </div>

            <div className="cf-artists-grid">
                {filteredStyles.map(s => (
                    <StyleCard
                        key={s.id}
                        style={s}
                        selected={s.id === selectedId}
                        onSelect={setSelectedId}
                    />
                ))}
            </div>

            <div className="cf-artists-workspace">
                <div className="cf-artists-workspace__head">
                    <h3 className="cf-artists-workspace__title">
                        <Layers size={15} /> Crear con {style.name}
                    </h3>
                    <div className="cf-artists-mode-tabs">
                        <button
                            type="button"
                            className={`cf-artists-mode-tab${mode === "prompt" ? " cf-artists-mode-tab--active" : ""}`}
                            onClick={() => setMode("prompt")}
                        >
                            <Sparkles size={14} /> Texto → Imagen
                        </button>
                        <button
                            type="button"
                            className={`cf-artists-mode-tab${mode === "img2style" ? " cf-artists-mode-tab--active" : ""}`}
                            onClick={() => setMode("img2style")}
                        >
                            <ImageIcon size={14} /> Foto → Estilo
                        </button>
                    </div>
                </div>

                {mode === "img2style" && (
                    <div>
                        <label className="cf-artists-label">
                            <Upload size={13} style={{ display: "inline", verticalAlign: "-2px", marginRight: 4 }} />
                            Imagen de referencia
                        </label>
                        {refImageUrl ? (
                            <div
                                className="cf-artists-ref"
                                title="Arrastra otra foto para cambiarla"
                                {...photoDropProps({
                                    disabled: uploading,
                                    onFiles: handleFileSelect,
                                })}
                            >
                                <img src={absUrl(refImageUrl)} alt="referencia" />
                                <button type="button" className="cf-artists-ref-clear" onClick={clearRef}>
                                    <X size={14} />
                                </button>
                            </div>
                        ) : (
                            <div
                                className="cf-artists-drop"
                                onClick={() => fileRef.current?.click()}
                                {...photoDropProps({
                                    disabled: uploading,
                                    onFiles: handleFileSelect,
                                })}
                            >
                                {uploading ? (
                                    <Loader2 size={22} className="animate-spin" />
                                ) : (
                                    <>
                                        <Upload size={22} />
                                        <span>Arrastra o haz clic para subir la foto</span>
                                        <span className="cf-artists-drop__hint">JPG, PNG · máx 10 MB</span>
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
                    </div>
                )}

                <div>
                    <label className="cf-artists-label">
                        Descripción de la imagen
                        <span className="cf-artists-label-hint">
                            {mode === "prompt"
                                ? "Qué quieres ver (el estilo se aplica automáticamente)"
                                : "Instrucciones adicionales para la transformación"}
                        </span>
                    </label>
                    <textarea
                        className="cf-artists-textarea"
                        rows={3}
                        placeholder={
                            mode === "prompt"
                                ? `Ej: "${style.series_examples[0]}"`
                                : "Ej: añade dramatismo, aumenta el contraste, hazlo más oscuro..."
                        }
                        value={prompt}
                        onChange={e => setPrompt(e.target.value)}
                    />
                    <details className="cf-artists-extra">
                        <summary>Ajuste fino / mezcla de estilos</summary>
                        <textarea
                            className="cf-artists-textarea"
                            rows={2}
                            placeholder="Ej: añade elementos de Rita Cabellut, más impasto, más dramático..."
                            value={extraPrompt}
                            onChange={e => setExtraPrompt(e.target.value)}
                        />
                    </details>
                </div>

                <div className="cf-artists-opt-row">
                    <div className="cf-artists-opt-group">
                        <label className="cf-artists-label">Aspecto</label>
                        <div className="cf-artists-opt-chips">
                            {ASPECT_OPTIONS.map(a => (
                                <button
                                    key={a.id}
                                    type="button"
                                    className={`cf-artists-opt-chip${aspect.id === a.id ? " cf-artists-opt-chip--active" : ""}`}
                                    onClick={() => setAspect(a)}
                                >
                                    {a.label}
                                </button>
                            ))}
                        </div>
                    </div>
                    <div className="cf-artists-opt-group">
                        <label className="cf-artists-label">Variaciones en serie</label>
                        <div className="cf-artists-opt-chips">
                            {SERIES_COUNTS.map(n => (
                                <button
                                    key={n}
                                    type="button"
                                    className={`cf-artists-opt-chip${count === n ? " cf-artists-opt-chip--active" : ""}`}
                                    onClick={() => setCount(n)}
                                >
                                    {n}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                <div className="cf-artists-generate-row">
                    <button
                        type="button"
                        className="cf-artists-btn-primary"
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
                            className="cf-artists-btn-ghost"
                            onClick={() => setResults([])}
                            title="Limpiar resultados"
                        >
                            <RefreshCw size={15} /> Nueva serie
                        </button>
                    )}
                </div>

                {results.length > 0 && (
                    <div>
                        <label className="cf-artists-label">Resultados · {style.name}</label>
                        <ResultGrid images={results} />
                    </div>
                )}
            </div>

            <div className="cf-artists-disclaimer">
                <Info size={14} style={{ color: "hsl(var(--lov-muted))", flexShrink: 0, marginTop: 2 }} />
                <p>
                    Las referencias sirven como orientación creativa y dirección artística. Génesis genera interpretaciones originales y no implica afiliación, autorización ni copia directa de artistas, estudios o fundaciones.
                </p>
            </div>
        </div>
    );
}
