import { useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosError, formatAxiosDetail } from "../lib/api";
import { loadLoraPack, saveLoraPack } from "../lib/genesisLoraPack";
import {
    Upload, X, Plus, Image as ImageIcon, Wand2, Film,
    Sparkles, Cpu, UserCircle, ChevronDown, Settings2,
    Loader2, RotateCw, Type, ChevronRight,
} from "lucide-react";
import ModelPicker from "./ModelPicker";
import "./i2v-lovable.css";
import "./t2v-lovable.css";

const I2V_HERO_ART = "/assets/characters/characters/10e676c4652d4776b870df769795d92d.jpeg";
const T2V_HERO_ART = "/assets/video/video/paint_oil_romanticism.jpg";

const T2V_SCENE_SUGGESTIONS = [
    "Cámara aérea sobre bosque otoñal al amanecer",
    "Plano cenital de mesa de taller con cerámica giratoria",
    "Travelling lateral por callejón húmedo, neones reflejados",
    "Macro de gota de agua cayendo en cuenco de cobre",
];

const I2V_MOTION_CHIPS = [
    { label: "Giro suave", prompt: "Giro suave de cabeza, luz dorada lateral, cámara estática, parpadeo natural" },
    { label: "Push-in lento", prompt: "Push-in lento hacia el sujeto, profundidad de campo suave, luz natural" },
    { label: "Pan lateral", prompt: "Pan lateral suave, encuadre estable, atmósfera cinematográfica" },
    { label: "Crash zoom", prompt: "Crash zoom dramático hacia el sujeto, tensión visual, cámara dinámica" },
    { label: "Parallax", prompt: "Parallax sutil entre primer plano y fondo, sensación de profundidad" },
    { label: "Estático", prompt: "Cámara estática, micro-movimientos naturales, luz constante" },
];

const I2V_ENGINE_META = {
    OmniVideo:      { tag: "Calidad",         meta: "Multi-escena" },
    "WanX 2.2":     { tag: "Cinematográfico", meta: "Alta fidelidad" },
    "LTX-Video":    { tag: "Rápido",          meta: "Baja latencia" },
    "SVD-XT":       { tag: "Estable",         meta: "Img2Vid clásico" },
    "AnimateDiff v3": { tag: "Animación",     meta: "Motion LoRA" },
};

const ASPECT_RATIOS = [
    { id: "auto", label: "Auto" },
    { id: "1:1",  label: "1:1" },
    { id: "16:9", label: "16:9" },
    { id: "9:16", label: "9:16" },
    { id: "4:3",  label: "4:3" },
];

const RESOLUTIONS  = [384, 512, 720];
const HF_SAFE_SECONDS = [3, 5];
const MODELS = ["OmniVideo", "WanX 2.2", "LTX-Video", "SVD-XT", "AnimateDiff v3"];

/* ── Control bar chip — shared ─────────────────────────────────── */
function CtrlChip({ active, onClick, children }) {
    return (
        <button
            type="button"
            onClick={onClick}
            className={`gs-chip${active ? " gs-chip--on" : ""}`}
        >
            {children}
        </button>
    );
}

/* ── Section label ─────────────────────────────────────────────── */
function SLabel({ children }) {
    return <span className="gs-label">{children}</span>;
}

/* ══════════════════════════════════════════════════════════════════
   IMAGEN → VÍDEO
   ══════════════════════════════════════════════════════════════════ */
export function Img2VidPanel({ onSubmit, submitting, onUploadError, initialPrompt = "", initialPromptNonce = 0 }) {
    const [images,          setImages]          = useState([]);
    const [uploading,       setUploading]       = useState(false);
    const [prompt,          setPrompt]          = useState("");
    const [autoPrompt,      setAutoPrompt]      = useState(false);
    const [resolution,      setResolution]      = useState(512);
    const [seconds,         setSeconds]         = useState(3);
    const [scenes,          setScenes]          = useState(1);
    const [aspect,          setAspect]          = useState("auto");
    const [model,           setModel]           = useState("OmniVideo");
    const [loraName,        setLoraName]        = useState("");
    const [loraStrength,    setLoraStrength]    = useState(1.0);
    const [ageLoraName,     setAgeLoraName]     = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);
    const [unetHigh,        setUnetHigh]        = useState("");
    const [unetLow,         setUnetLow]         = useState("");
    const [showAdv,         setShowAdv]         = useState(false);
    const fileRef = useRef();

    useEffect(() => {
        const p = loadLoraPack();
        setLoraStrength(p.identityStrength);
        setAgeLoraName(p.ageLoraName);
        setAgeLoraStrength(p.ageLoraStrength);
        setLoraName(p.loraName || "");
    }, []);

    useEffect(() => {
        function onPack(e) {
            const d = e.detail || loadLoraPack();
            setLoraStrength(d.identityStrength);
            setAgeLoraName(d.ageLoraName);
            setAgeLoraStrength(d.ageLoraStrength);
            setLoraName(d.loraName || "");
        }
        window.addEventListener("genesis-lora-pack", onPack);
        return () => window.removeEventListener("genesis-lora-pack", onPack);
    }, []);

    useEffect(() => {
        if (initialPromptNonce && initialPrompt) setPrompt(initialPrompt);
    }, [initialPromptNonce, initialPrompt]);

    async function handleFile(e) {
        const selected = [...(e.target.files || [])];
        if (!selected.length) return;
        const remaining = Math.max(0, 3 - images.length);
        const files = selected.slice(0, remaining);
        if (!files.length) { onUploadError?.("Máximo 3 imágenes por generación."); return; }
        setUploading(true);
        try {
            const uploaded = await Promise.all(files.map(async (f) => {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                return { url: r.data.url, name: f.name };
            }));
            setImages(prev => [...prev, ...uploaded].slice(0, 3));
            onUploadError?.(null);
        } catch (e) {
            console.error(e);
            onUploadError?.(formatAxiosDetail(e));
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    function submit() {
        if (images.length < 1) { onUploadError?.("Sube al menos una imagen antes de pulsar Generar video."); return; }
        saveLoraPack({ identityStrength: loraStrength, ageLoraName, ageLoraStrength, loraName });
        onSubmit({
            image_url:        images[0].url,
            image_urls:       images.map(img => img.url),
            prompt,
            auto_prompt:      autoPrompt,
            resolution,
            seconds_per_scene: seconds,
            scene_count:      scenes,
            aspect_ratio:     aspect,
            model,
            lora_name:        loraName    || undefined,
            lora_strength:    loraStrength,
            age_lora_name:    ageLoraName || undefined,
            age_lora_strength: ageLoraStrength,
            unet_high:        unetHigh    || undefined,
            unet_low:         unetLow     || undefined,
        });
    }

    const primaryImage = images[0] || null;
    const activeMotion = I2V_MOTION_CHIPS.find(m => m.prompt === prompt)?.label;

    return (
        <div className="cf-i2v-lov gs-panel" data-testid="i2v-panel">

            <section className="cf-i2v-hero">
                <div className="cf-i2v-hero__inner">
                    <div className="cf-i2v-hero__copy">
                        <span className="cf-i2v-hero__eyebrow"><Sparkles size={11} /> Crear · Imagen → Vídeo</span>
                        <h1 className="cf-i2v-hero__title">Dale <em>aliento</em> a una imagen.</h1>
                        <p className="cf-i2v-hero__sub">
                            Sube una fotografía, describe el movimiento y elige el motor.
                            Génesis genera la secuencia respetando luz, encuadre y personaje.
                        </p>
                        <div className="cf-i2v-hero__actions">
                            <button
                                type="button"
                                className="cf-i2v-btn-primary"
                                style={{ width: "auto" }}
                                disabled={images.length < 1 || submitting}
                                onClick={submit}
                            >
                                {submitting
                                    ? <><Loader2 size={15} className="animate-spin" /> Generando…</>
                                    : <><Wand2 size={15} /> Animar imagen</>
                                }
                            </button>
                            <button
                                type="button"
                                className="cf-i2v-btn-ghost"
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading || images.length >= 3}
                                data-testid="i2v-upload-btn"
                            >
                                <Upload size={14} /> {images.length > 0 ? "Cambiar imagen" : "Subir imagen"}
                            </button>
                        </div>
                    </div>
                    <div className="cf-i2v-hero__art" aria-hidden="true">
                        <img src={I2V_HERO_ART} alt="" />
                        <span className="cf-i2v-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-i2v-grid">
                {/* ── Imagen origen + viewfinder ── */}
                <div className="cf-i2v-surface">
                    <div className="cf-i2v-surface__head">
                        <div className="cf-i2v-eyebrow">Imagen origen</div>
                        <div className="cf-i2v-chip-row">
                            <button
                                type="button"
                                className="cf-i2v-chip"
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading || images.length >= 3}
                            >
                                <Upload size={11} /> {images.length > 0 ? "Cambiar" : "Subir"}
                            </button>
                            <button type="button" className="cf-i2v-chip" disabled title="Próximamente">
                                <RotateCw size={11} /> Rotar
                            </button>
                        </div>
                    </div>

                    {primaryImage ? (
                        <div className="cf-i2v-viewfinder">
                            <img src={absUrl(primaryImage.url)} alt={primaryImage.name} />
                            <span className="cf-i2v-viewfinder__corner cf-i2v-viewfinder__corner--tl" />
                            <span className="cf-i2v-viewfinder__corner cf-i2v-viewfinder__corner--tr" />
                            <span className="cf-i2v-viewfinder__corner cf-i2v-viewfinder__corner--bl" />
                            <span className="cf-i2v-viewfinder__corner cf-i2v-viewfinder__corner--br" />
                            <span className="cf-i2v-viewfinder__meta">
                                {resolution}p · {aspect} · {images.length}/3
                            </span>
                        </div>
                    ) : (
                        <button
                            type="button"
                            className="cf-i2v-viewfinder cf-i2v-viewfinder--empty"
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading}
                        >
                            <ImageIcon size={28} />
                            <strong>{uploading ? "Subiendo…" : "Arrastra o selecciona imágenes"}</strong>
                            <span>JPG, PNG, WEBP · hasta 3 fotos</span>
                        </button>
                    )}

                    {images.length > 0 && (
                        <div className="cf-i2v-thumbs gs-thumbs" data-testid="i2v-thumbs">
                            {images.map((img, i) => (
                                <div className="gs-thumb" key={`${img.url}-${i}`}>
                                    <img src={absUrl(img.url)} alt={img.name} />
                                    <button
                                        type="button"
                                        className="gs-thumb__del"
                                        onClick={() => setImages(prev => prev.filter((_, k) => k !== i))}
                                        aria-label={`Quitar imagen ${i + 1}`}
                                    >
                                        <X size={12} />
                                    </button>
                                </div>
                            ))}
                            {images.length < 3 && (
                                <button
                                    type="button"
                                    className="cf-i2v-chip"
                                    onClick={() => fileRef.current?.click()}
                                    disabled={uploading}
                                >
                                    <Plus size={11} /> Añadir
                                </button>
                            )}
                            <button type="button" className="gs-clear" onClick={() => setImages([])}>
                                Limpiar todo
                            </button>
                        </div>
                    )}

                    <input ref={fileRef} type="file" accept="image/*" multiple className="hidden" onChange={handleFile} data-testid="i2v-file-input" />
                </div>

                {/* ── Columna derecha: movimiento + parámetros ── */}
                <div className="cf-i2v-sidebar">
                    <div className="cf-i2v-glow">
                        <div className="cf-i2v-glow__head">
                            <div className="cf-i2v-eyebrow">Movimiento</div>
                            <button
                                type="button"
                                className={`cf-i2v-chip${autoPrompt ? " gs-badge-btn--on" : ""}`}
                                onClick={() => setAutoPrompt(!autoPrompt)}
                                data-testid="i2v-auto-prompt"
                            >
                                <Wand2 size={11} /> Auto
                            </button>
                        </div>
                        <textarea
                            className="cf-i2v-textarea"
                            rows={4}
                            placeholder={autoPrompt ? "El motor describirá la imagen automáticamente" : "Describe el movimiento, la atmósfera, el encuadre de cámara…"}
                            value={prompt}
                            onChange={e => setPrompt(e.target.value)}
                            disabled={autoPrompt}
                            data-testid="i2v-prompt"
                        />
                        <div className="cf-i2v-chip-row" style={{ marginTop: "0.75rem" }}>
                            {I2V_MOTION_CHIPS.map(chip => (
                                <button
                                    key={chip.label}
                                    type="button"
                                    className="cf-i2v-chip"
                                    data-active={activeMotion === chip.label || undefined}
                                    disabled={autoPrompt}
                                    onClick={() => setPrompt(chip.prompt)}
                                >
                                    {chip.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="cf-i2v-surface">
                        <div className="cf-i2v-surface__head">
                            <div className="cf-i2v-eyebrow">Duración</div>
                            <div className="cf-i2v-chip-row">
                                {HF_SAFE_SECONDS.map(s => (
                                    <button
                                        key={s}
                                        type="button"
                                        className="cf-i2v-chip"
                                        data-active={seconds === s || undefined}
                                        onClick={() => setSeconds(s)}
                                    >
                                        {s}s
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="cf-i2v-engines">
                            {MODELS.map(m => {
                                const meta = I2V_ENGINE_META[m] || { tag: "Motor", meta: "Vídeo" };
                                const active = model === m;
                                return (
                                    <button
                                        key={m}
                                        type="button"
                                        className="cf-i2v-engine"
                                        data-active={active || undefined}
                                        onClick={() => setModel(m)}
                                    >
                                        <div className="cf-i2v-engine__name">
                                            <span>{m}</span>
                                            {active && <span className="cf-i2v-engine__dot" />}
                                        </div>
                                        <div className="cf-i2v-engine__tag">{meta.tag}</div>
                                        <div className="cf-i2v-engine__meta">{meta.meta}</div>
                                    </button>
                                );
                            })}
                        </div>

                        <select
                            className="gs-select hidden"
                            value={model}
                            onChange={e => setModel(e.target.value)}
                            data-testid="i2v-model"
                            aria-hidden="true"
                            tabIndex={-1}
                        >
                            {MODELS.map(m => <option key={m}>{m}</option>)}
                        </select>

                        <div className="cf-i2v-param-block">
                            <div className="cf-i2v-param-block__label">Aspecto</div>
                            <div className="cf-i2v-chip-row">
                                {ASPECT_RATIOS.map(o => (
                                    <button
                                        key={o.id}
                                        type="button"
                                        className="cf-i2v-chip"
                                        data-active={aspect === o.id || undefined}
                                        onClick={() => setAspect(o.id)}
                                    >
                                        {o.label}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="cf-i2v-param-block">
                            <div className="cf-i2v-param-block__label">Resolución</div>
                            <div className="cf-i2v-chip-row">
                                {RESOLUTIONS.map(r => (
                                    <button
                                        key={r}
                                        type="button"
                                        className="cf-i2v-chip"
                                        data-active={resolution === r || undefined}
                                        onClick={() => setResolution(r)}
                                    >
                                        {r}p
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>

                    <div className="gs-adv">
                        <button
                            type="button"
                            className="gs-adv__toggle"
                            onClick={() => setShowAdv(v => !v)}
                        >
                            <Settings2 size={14} />
                            Opciones avanzadas · LoRA, escenas, UNet
                            <ChevronDown size={14} className={showAdv ? "gs-adv__chevron--open" : "gs-adv__chevron"} />
                        </button>

                        {showAdv && (
                            <div className="gs-adv__body">
                                <div className="gs-field">
                                    <div className="gs-field__head">
                                        <SLabel>Escenas: {scenes}</SLabel>
                                    </div>
                                    <input type="range" min={1} max={4} value={scenes} onChange={e => setScenes(+e.target.value)} data-testid="i2v-scenes" className="gs-range" />
                                </div>

                                <div className="gs-ctrl-sep gs-ctrl-sep--h" />

                                <div className="gs-field">
                                    <SLabel>LoRA identidad (opcional)</SLabel>
                                    <ModelPicker
                                        kind="loras" label="LoRAs" icon={Sparkles}
                                        value={loraName} strength={loraStrength}
                                        onChange={v => { setLoraName(v); saveLoraPack({ loraName: v }); }}
                                        onStrengthChange={v => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }}
                                        testid="i2v-lora"
                                    />
                                </div>

                                <div className="gs-field">
                                    <SLabel>LoRA edad (opcional)</SLabel>
                                    <ModelPicker
                                        kind="loras" label="LoRA edad" icon={UserCircle}
                                        value={ageLoraName}
                                        onChange={v => { setAgeLoraName(v); saveLoraPack({ ageLoraName: v }); }}
                                        testid="i2v-age-lora"
                                    />
                                    <div className="gs-range-row">
                                        <SLabel>Fuerza edad: {ageLoraStrength}</SLabel>
                                        <input type="range" min={-5} max={5} step={0.5} value={ageLoraStrength} onChange={e => { const v = parseFloat(e.target.value); setAgeLoraStrength(v); saveLoraPack({ ageLoraStrength: v }); }} data-testid="i2v-age-strength" className="gs-range" />
                                    </div>
                                </div>

                                <div className="gs-field">
                                    <SLabel>UNet manual (avanzado)</SLabel>
                                    <ModelPicker kind="diffusion_models" label="UNet HIGH" icon={Cpu} value={unetHigh} onChange={setUnetHigh} testid="i2v-unet-high" />
                                    <ModelPicker kind="diffusion_models" label="UNet LOW" icon={Cpu} value={unetLow} onChange={setUnetLow} testid="i2v-unet-low" />
                                </div>
                            </div>
                        )}
                    </div>

                    <button
                        type="button"
                        className="cf-i2v-btn-primary"
                        disabled={images.length < 1 || submitting}
                        onClick={submit}
                        data-testid="i2v-generate"
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Generando vídeo…</>
                            : <><Film size={16} /> Generar vídeo</>
                        }
                    </button>
                </div>
            </div>
        </div>
    );
}

/* ══════════════════════════════════════════════════════════════════
   TEXTO → VÍDEO
   ══════════════════════════════════════════════════════════════════ */
export function Text2VidPanel({ onSubmit, submitting, initialPrompt = "", initialPromptNonce = 0 }) {
    const [prompts,         setPrompts]         = useState([""]);
    const [resolution,      setResolution]      = useState(512);
    const [seconds,         setSeconds]         = useState(3);
    const [aspect,          setAspect]          = useState("16:9");
    const [model,           setModel]           = useState("OmniVideo");
    const [loraName,        setLoraName]        = useState("");
    const [loraStrength,    setLoraStrength]    = useState(1.0);
    const [ageLoraName,     setAgeLoraName]     = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);
    const [unetHigh,        setUnetHigh]        = useState("");
    const [unetLow,         setUnetLow]         = useState("");
    const [showAdv,         setShowAdv]         = useState(false);

    useEffect(() => {
        const p = loadLoraPack();
        setLoraStrength(p.identityStrength);
        setAgeLoraName(p.ageLoraName);
        setAgeLoraStrength(p.ageLoraStrength);
        setLoraName(p.loraName || "");
    }, []);

    useEffect(() => {
        function onPack(e) {
            const d = e.detail || loadLoraPack();
            setLoraStrength(d.identityStrength);
            setAgeLoraName(d.ageLoraName);
            setAgeLoraStrength(d.ageLoraStrength);
            setLoraName(d.loraName || "");
        }
        window.addEventListener("genesis-lora-pack", onPack);
        return () => window.removeEventListener("genesis-lora-pack", onPack);
    }, []);

    useEffect(() => {
        if (initialPromptNonce && initialPrompt) {
            setPrompts(prev => { const n = [...prev]; n[0] = initialPrompt; return n; });
        }
    }, [initialPromptNonce, initialPrompt]);

    function update(i, v)    { const a = [...prompts]; a[i] = v; setPrompts(a); }
    function addScene()      { if (prompts.length < 4) setPrompts([...prompts, ""]); }
    function removeScene(i)  { setPrompts(prompts.filter((_, k) => k !== i)); }

    function submitT2v() {
        saveLoraPack({ identityStrength: loraStrength, ageLoraName, ageLoraStrength, loraName });
        onSubmit({
            prompts:           prompts.filter(p => p.trim()),
            resolution,
            seconds_per_scene: seconds,
            scene_count:       prompts.length,
            aspect_ratio:      aspect,
            model,
            lora_name:         loraName    || undefined,
            lora_strength:     loraStrength,
            age_lora_name:     ageLoraName || undefined,
            age_lora_strength: ageLoraStrength,
            unet_high:         unetHigh    || undefined,
            unet_low:          unetLow     || undefined,
        });
    }

    const canSubmit = prompts.some(p => p.trim());
    const primaryPrompt = prompts[0] || "";
    const promptPreview = primaryPrompt.trim().length > 52
        ? `${primaryPrompt.trim().slice(0, 52)}…`
        : primaryPrompt.trim() || "—";
    const formatLabel = aspect === "9:16" ? "Vertical" : aspect === "16:9" ? "Cinemascope" : aspect;
    const engineMeta = I2V_ENGINE_META[model] || { tag: "motor", meta: "Vídeo" };

    const directionBlocks = [
        { label: "Encuadre", value: aspect },
        { label: "Resolución", value: `${resolution}p` },
        { label: "Duración", value: `${seconds}s · ${prompts.length} escena${prompts.length > 1 ? "s" : ""}` },
        { label: "Motor", value: model },
        { label: "Escena", value: promptPreview },
        { label: "Color", value: formatLabel },
    ];

    return (
        <div className="cf-t2v-lov gs-panel" data-testid="t2v-panel">

            <section className="cf-t2v-hero">
                <div className="cf-t2v-hero__inner">
                    <div className="cf-t2v-hero__copy">
                        <span className="cf-t2v-hero__eyebrow"><Sparkles size={11} /> Crear · Texto → Vídeo</span>
                        <h1 className="cf-t2v-hero__title">Escribe una <em>escena</em>. Ruédala.</h1>
                        <p className="cf-t2v-hero__sub">
                            Sin imagen de partida. Describe encuadre, luz y movimiento;
                            Génesis estructura el prompt y lo entrega al motor.
                        </p>
                        <div className="cf-t2v-hero__actions">
                            <button
                                type="button"
                                className="cf-t2v-btn-primary"
                                disabled={!canSubmit || submitting}
                                onClick={submitT2v}
                            >
                                {submitting
                                    ? <><Loader2 size={15} className="animate-spin" /> Generando…</>
                                    : <><Wand2 size={15} /> Generar vídeo</>
                                }
                            </button>
                            <button
                                type="button"
                                className="cf-t2v-btn-ghost"
                                onClick={addScene}
                                disabled={prompts.length >= 4}
                                data-testid="t2v-add-scene"
                            >
                                <Plus size={14} /> Añadir escena
                            </button>
                        </div>
                    </div>
                    <div className="cf-t2v-hero__art" aria-hidden="true">
                        <img src={T2V_HERO_ART} alt="" />
                        <span className="cf-t2v-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-t2v-grid">
                <div className="cf-t2v-main">
                    <div className="cf-t2v-glow">
                        <div className="cf-t2v-glow__head">
                            <Type size={13} style={{ color: "hsl(var(--lov-accent))" }} />
                            <span className="cf-t2v-eyebrow cf-t2v-eyebrow--accent">Escena · {prompts.length}/4</span>
                            <span className="cf-t2v-glow__head-spacer" />
                            <button type="button" className="cf-t2v-chip" disabled title="Próximamente">
                                <Sparkles size={11} /> Estructurar
                            </button>
                        </div>

                        <div className="cf-t2v-scenes">
                            {prompts.map((p, i) => (
                                <div key={i} className="cf-t2v-scene">
                                    <div className="cf-t2v-scene__num">{String(i + 1).padStart(2, "0")}</div>
                                    <textarea
                                        className={`cf-t2v-textarea${i > 0 ? " cf-t2v-textarea--compact" : ""}`}
                                        rows={i === 0 ? 5 : 3}
                                        placeholder={`Escena ${i + 1}: describe la acción, la cámara, la luz…`}
                                        value={p}
                                        onChange={e => update(i, e.target.value)}
                                        data-testid={`t2v-prompt-${i}`}
                                    />
                                    {prompts.length > 1 && (
                                        <button
                                            type="button"
                                            className="cf-t2v-scene__del"
                                            onClick={() => removeScene(i)}
                                            data-testid={`t2v-remove-${i}`}
                                            aria-label={`Quitar escena ${i + 1}`}
                                        >
                                            <X size={13} />
                                        </button>
                                    )}
                                </div>
                            ))}
                        </div>

                        <div className="cf-t2v-chip-row" style={{ marginTop: "0.75rem" }}>
                            {HF_SAFE_SECONDS.map(s => (
                                <button
                                    key={s}
                                    type="button"
                                    className="cf-t2v-chip"
                                    data-active={seconds === s || undefined}
                                    onClick={() => setSeconds(s)}
                                >
                                    {s}s
                                </button>
                            ))}
                            {ASPECT_RATIOS.filter(a => a.id !== "auto").map(o => (
                                <button
                                    key={o.id}
                                    type="button"
                                    className="cf-t2v-chip"
                                    data-active={aspect === o.id || undefined}
                                    onClick={() => setAspect(o.id)}
                                >
                                    {o.label}
                                </button>
                            ))}
                            <span className="cf-t2v-chip" data-active="true" style={{ cursor: "default" }}>
                                {model}
                            </span>
                        </div>

                        <div className="cf-t2v-composer-foot">
                            <span className="cf-t2v-meta">{resolution}p · {engineMeta.meta}</span>
                            <button
                                type="button"
                                className="cf-t2v-btn-primary"
                                disabled={!canSubmit || submitting}
                                onClick={submitT2v}
                                data-testid="t2v-generate"
                            >
                                {submitting
                                    ? <><Loader2 size={14} className="animate-spin" /> Generando vídeo…</>
                                    : <><Wand2 size={14} /> Generar vídeo</>
                                }
                            </button>
                        </div>
                    </div>

                    <div className="cf-t2v-surface">
                        <div className="cf-t2v-surface__head">
                            <div className="cf-t2v-eyebrow">Bloques de dirección</div>
                            <span className="cf-t2v-meta">desde parámetros</span>
                        </div>
                        <div className="cf-t2v-blocks">
                            {directionBlocks.map(block => (
                                <div key={block.label} className="cf-t2v-block">
                                    <div className="cf-t2v-block__label">{block.label}</div>
                                    <div className="cf-t2v-block__value">{block.value}</div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="cf-t2v-surface">
                        <div className="cf-t2v-surface__head">
                            <div className="cf-t2v-eyebrow">Escenas sugeridas</div>
                        </div>
                        <div className="cf-t2v-suggest">
                            {T2V_SCENE_SUGGESTIONS.map((scene, i) => (
                                <button
                                    key={scene}
                                    type="button"
                                    className="cf-t2v-suggest__item"
                                    onClick={() => update(0, scene)}
                                >
                                    <span className="cf-t2v-suggest__num">{String(i + 1).padStart(2, "0")}</span>
                                    <span className="cf-t2v-suggest__text">{scene}</span>
                                    <ChevronRight size={14} className="cf-t2v-suggest__chev" />
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                <aside className="cf-t2v-aside">
                    <div className="cf-t2v-surface">
                        <div className="cf-t2v-eyebrow" style={{ marginBottom: "0.65rem" }}>Motor</div>
                        <div className="cf-t2v-motors">
                            {MODELS.map(m => {
                                const meta = I2V_ENGINE_META[m] || { tag: "motor", meta: "Vídeo" };
                                return (
                                    <button
                                        key={m}
                                        type="button"
                                        className="cf-t2v-motor"
                                        data-active={model === m || undefined}
                                        onClick={() => setModel(m)}
                                    >
                                        <span className="cf-t2v-motor__name">{m}</span>
                                        <span className="cf-t2v-motor__tag">{meta.tag}</span>
                                    </button>
                                );
                            })}
                        </div>
                        <select
                            className="gs-select hidden"
                            value={model}
                            onChange={e => setModel(e.target.value)}
                            data-testid="t2v-model"
                            aria-hidden="true"
                            tabIndex={-1}
                        >
                            {MODELS.map(m => <option key={m}>{m}</option>)}
                        </select>
                    </div>

                    <div className="cf-t2v-surface">
                        <div className="cf-t2v-param-block">
                            <div className="cf-t2v-param-block__label">Resolución</div>
                            <div className="cf-t2v-chip-row">
                                {RESOLUTIONS.map(r => (
                                    <button
                                        key={r}
                                        type="button"
                                        className="cf-t2v-chip"
                                        data-active={resolution === r || undefined}
                                        onClick={() => setResolution(r)}
                                    >
                                        {r}p
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div className="cf-t2v-param-block">
                            <div className="cf-t2v-param-block__label">Duración / escena</div>
                            <div className="cf-t2v-chip-row">
                                {HF_SAFE_SECONDS.map(s => (
                                    <button
                                        key={s}
                                        type="button"
                                        className="cf-t2v-chip"
                                        data-active={seconds === s || undefined}
                                        onClick={() => setSeconds(s)}
                                    >
                                        {s}s
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>

                    <div className="gs-adv">
                        <button type="button" className="gs-adv__toggle" onClick={() => setShowAdv(v => !v)}>
                            <Settings2 size={14} />
                            LoRA e identidad
                            <ChevronDown size={14} className={showAdv ? "gs-adv__chevron--open" : "gs-adv__chevron"} />
                        </button>
                        {showAdv && (
                            <div className="gs-adv__body">
                                <ModelPicker kind="loras" label="LoRAs" icon={Sparkles} value={loraName} strength={loraStrength} onChange={v => { setLoraName(v); saveLoraPack({ loraName: v }); }} onStrengthChange={v => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }} testid="t2v-lora" />
                                <ModelPicker kind="loras" label="LoRA edad" icon={UserCircle} value={ageLoraName} onChange={v => { setAgeLoraName(v); saveLoraPack({ ageLoraName: v }); }} testid="t2v-age-lora" />
                                <div className="gs-range-row">
                                    <SLabel>Fuerza edad: {ageLoraStrength}</SLabel>
                                    <input type="range" min={-5} max={5} step={0.5} value={ageLoraStrength} onChange={e => { const v = parseFloat(e.target.value); setAgeLoraStrength(v); saveLoraPack({ ageLoraStrength: v }); }} data-testid="t2v-age-strength" className="gs-range" />
                                </div>
                                <ModelPicker kind="diffusion_models" label="UNet HIGH" icon={Cpu} value={unetHigh} onChange={setUnetHigh} testid="t2v-unet-high" />
                                <ModelPicker kind="diffusion_models" label="UNet LOW"  icon={Cpu} value={unetLow}  onChange={setUnetLow}  testid="t2v-unet-low" />
                            </div>
                        )}
                    </div>

                    <button
                        type="button"
                        className="cf-t2v-btn-primary cf-t2v-btn-primary--wide"
                        disabled={!canSubmit || submitting}
                        onClick={submitT2v}
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Generando vídeo…</>
                            : <><Sparkles size={16} /> Generar vídeo</>
                        }
                    </button>
                </aside>
            </div>
        </div>
    );
}

/* ══════════════════════════════════════════════════════════════════
   EXTENDER CLIP
   ══════════════════════════════════════════════════════════════════ */
export function ExtendPanel({ onSubmit, submitting, onUploadError }) {
    const [video,     setVideo]     = useState(null);
    const [uploading, setUploading] = useState(false);
    const [prompt,    setPrompt]    = useState("");
    const [seconds,   setSeconds]   = useState(3);
    const [model,     setModel]     = useState("OmniVideo");
    const fileRef = useRef();

    async function handleFile(e) {
        const f = e.target.files?.[0];
        if (!f) return;
        setUploading(true);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setVideo({ url: r.data.url, name: f.name });
            onUploadError?.(null);
        } catch (e) {
            console.error(e);
            onUploadError?.(formatAxiosDetail(e));
        } finally { setUploading(false); }
    }

    return (
        <div className="gs-panel" data-testid="extend-panel">

            {/* ── Video upload ── */}
            <div className="gs-upload-area">
                {video ? (
                    <div className="gs-video-preview">
                        <video src={absUrl(video.url)} className="gs-video-preview__vid" controls />
                        <button type="button" className="gs-video-preview__del" onClick={() => setVideo(null)} data-testid="extend-video-clear">
                            <X size={14} />
                        </button>
                    </div>
                ) : (
                    <button
                        type="button"
                        onClick={() => fileRef.current?.click()}
                        className="gs-dropzone"
                        data-testid="extend-upload-btn"
                        disabled={uploading}
                    >
                        <div className="gs-dropzone__icon">
                            <Film size={32} />
                        </div>
                        <div className="gs-dropzone__copy">
                            <strong>{uploading ? "Subiendo…" : "Sube el vídeo a extender"}</strong>
                            <span>MP4 · arrastra o selecciona</span>
                        </div>
                    </button>
                )}
                <input ref={fileRef} type="file" accept="video/*" className="hidden" onChange={handleFile} data-testid="extend-file-input" />
            </div>

            {/* ── Prompt ── */}
            <div className="gs-field">
                <SLabel>¿Qué ocurre a continuación?</SLabel>
                <textarea
                    className="gs-textarea"
                    placeholder="Describe la continuación: movimiento, atmósfera, transición…"
                    value={prompt}
                    onChange={e => setPrompt(e.target.value)}
                    data-testid="extend-prompt"
                />
            </div>

            {/* ── Control bar ── */}
            <div className="gs-ctrl-bar">
                <div className="gs-ctrl-group">
                    <SLabel>Duración</SLabel>
                    <div className="gs-chips">
                        {HF_SAFE_SECONDS.map(s => (
                            <CtrlChip key={s} active={seconds === s} onClick={() => setSeconds(s)}>{s}s</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <SLabel>Modelo</SLabel>
                    <select className="gs-select" value={model} onChange={e => setModel(e.target.value)} data-testid="extend-model">
                        {MODELS.map(m => <option key={m}>{m}</option>)}
                    </select>
                </div>
            </div>

            {/* ── Generate ── */}
            <button
                type="button"
                className="gs-generate"
                disabled={!video || submitting}
                onClick={() => onSubmit({ video_url: video.url, prompt, seconds_per_scene: seconds, model })}
                data-testid="extend-generate"
            >
                <Film size={18} />
                {submitting ? "Extendiendo…" : "Extender vídeo"}
            </button>
        </div>
    );
}
