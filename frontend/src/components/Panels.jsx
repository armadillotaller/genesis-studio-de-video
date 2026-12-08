import { useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosError, formatAxiosDetail } from "../lib/api";
import { filesFromInput, photoDropProps } from "../lib/photoDrop";
import { loadLoraPack, saveLoraPack } from "../lib/genesisLoraPack";
import {
    Upload, X, Plus, Image as ImageIcon, Wand2, Film,
    Sparkles, Cpu, UserCircle, ChevronDown, Settings2,
    Loader2, RotateCw, Type, ChevronRight,
} from "lucide-react";
import ModelPicker from "./ModelPicker";
import NudeMenu from "./NudeMenu";
import { GuideScript, GuideTip } from "./MenuGuide";
import {
    EXTEND_GUIDES, EXTEND_SCRIPT, I2V_GUIDES, I2V_SCRIPT, T2V_GUIDES, T2V_SCRIPT,
    MOTION_GUIDES, MOTION_SCRIPT,
} from "../lib/videoGuides";
import GeneratorJobProgress from "./GeneratorJobProgress";
import {
    MAGI2_ENGINE_ID, MAGI2_ENGINE_CARD, MAGI2_SECONDS, MAGI2_MAX_IMAGES,
    MAGI2_PRIVACY_HINT, useMagi2Status,
} from "../lib/magi2";
import "./i2v-lovable.css";
import "./t2v-lovable.css";
import "./extend-lovable.css";

const I2V_HERO_ART = "/assets/characters/characters/10e676c4652d4776b870df769795d92d.jpeg";
const T2V_HERO_ART = "/assets/video/video/paint_oil_romanticism.jpg";
const EXTEND_HERO_ART = "/assets/video/video/449b204200074f31b79b501bb6bd7552.jpeg";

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

const VIDEO_ENGINES = [
    { id: "wan5b",  name: "Rápido",  tag: "Wan 2.2 5B · 4 pasos", meta: "LoRA Turbo y CFG 1, solos" },
    { id: "wan14b", name: "Calidad", tag: "Wan 2.2 14B · instalado", meta: "Lightx2v, 6 pasos. Acepta los LoRA Wan 14B. Tarda en 8 GB" },
    MAGI2_ENGINE_CARD,
];
const LOCAL_VIDEO_ENGINE_LABEL = "Wan 2.2 5B · local";

const ASPECT_RATIOS = [
    { id: "auto", label: "Auto" },
    { id: "1:1",  label: "1:1" },
    { id: "16:9", label: "16:9" },
    { id: "9:16", label: "9:16" },
    { id: "4:3",  label: "4:3" },
];

const RESOLUTIONS  = [384, 512, 720];
const HF_SAFE_SECONDS = [3, 5];
const CHAIN_CLIP_OPTIONS = [1, 2, 3, 4, 5, 6, 8, 10];
const MAX_CHAIN_CLIPS = 10;
const I2V_MAX_IMAGES = MAX_CHAIN_CLIPS;

function loadMediaImage(src) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.onload = () => resolve(img);
        img.onerror = () => reject(new Error("No se pudo leer la imagen."));
        img.src = src;
    });
}

function canvasToBlob(canvas, type = "image/jpeg") {
    return new Promise((resolve) => canvas.toBlob(resolve, type, 0.95));
}

async function uploadBlob(blob, name) {
    const fd = new FormData();
    fd.append("file", blob, name);
    const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
    return r.data.url;
}

async function rotateImageClockwise(url) {
    const img = await loadMediaImage(absUrl(url));
    const canvas = document.createElement("canvas");
    canvas.width = img.naturalHeight;
    canvas.height = img.naturalWidth;
    const ctx = canvas.getContext("2d");
    ctx.translate(canvas.width, 0);
    ctx.rotate(Math.PI / 2);
    ctx.drawImage(img, 0, 0);
    return uploadBlob(await canvasToBlob(canvas), "rotada.jpg");
}

async function captureLastFrame(videoUrl) {
    const video = document.createElement("video");
    video.crossOrigin = "anonymous";
    video.muted = true;
    video.preload = "auto";
    video.src = absUrl(videoUrl);
    await new Promise((resolve, reject) => {
        video.onloadedmetadata = resolve;
        video.onerror = () => reject(new Error("No se pudo leer el vídeo."));
    });
    await new Promise((resolve) => {
        video.onseeked = resolve;
        video.currentTime = Math.max(0, video.duration - 0.05);
    });
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    return canvasToBlob(canvas, "image/png");
}

function splitIntoScenes(text, max = 4) {
    return (text || "")
        .split(/\n+|(?<=[.!?;])\s+/)
        .map(s => s.trim())
        .filter(Boolean)
        .slice(0, max);
}

function formatClipDuration(totalSeconds) {
    if (totalSeconds < 60) return `${totalSeconds} s`;
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return s ? `${m} min ${s} s` : `${m} min`;
}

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

function isDistilledVideoLora(name) {
    return /turbo|lightx2v|4step|lightning/i.test(String(name || ""));
}

/* ══════════════════════════════════════════════════════════════════
   IMAGEN → VÍDEO
   ══════════════════════════════════════════════════════════════════ */
export function Img2VidPanel({ onSubmit, submitting, activeJob = null, onUploadError, initialPrompt = "", initialPromptNonce = 0 }) {
    const [images,          setImages]          = useState([]);
    const [uploading,       setUploading]       = useState(false);
    const [prompt,          setPrompt]          = useState("");
    const [autoPrompt,      setAutoPrompt]      = useState(false);
    const [resolution,      setResolution]      = useState(512);
    const [seconds,         setSeconds]         = useState(3);
    const [scenes,          setScenes]          = useState(1);
    const [perClipPrompts,  setPerClipPrompts]  = useState(false);
    const [clipPrompts,     setClipPrompts]     = useState([]);
    const [aspect,          setAspect]          = useState("auto");
    const [videoEngine,     setVideoEngine]     = useState("wan5b");
    const [sceneIntent,     setSceneIntent]     = useState("move");
    const [loraName,        setLoraName]        = useState("");
    const [loraStrength,    setLoraStrength]    = useState(1.0);
    const [ageLoraName,     setAgeLoraName]     = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);
    const [unetHigh,        setUnetHigh]        = useState("");
    const [unetLow,         setUnetLow]         = useState("");
    const [nudeModelId,     setNudeModelId]     = useState("");
    const [showAdv,         setShowAdv]         = useState(false);
    const fileRef = useRef();
    const is14b = videoEngine === "wan14b";
    const isMagi = videoEngine === MAGI2_ENGINE_ID;
    const magiHasKey = useMagi2Status();

    function chooseEngine(id) {
        if (id === videoEngine) return;
        setVideoEngine(id);
        if (id === MAGI2_ENGINE_ID) {
            setScenes(1);
            setPerClipPrompts(false);
            if (seconds < 4) setSeconds(5);
        } else if (videoEngine === MAGI2_ENGINE_ID && !HF_SAFE_SECONDS.includes(seconds)) {
            setSeconds(5);
        }
        if (id === "wan14b" && seconds < 5) setSeconds(5);
        setNudeModelId("");
        setUnetHigh("");
        setUnetLow("");
        setLoraName("");
        setAgeLoraName("");
        saveLoraPack({ loraName: "", ageLoraName: "" });
        if (id === "wan14b" && resolution > 512) setResolution(512);
    }

    function chooseIntent(id) {
        setSceneIntent(id);
        if (id !== "add") return;
        setVideoEngine("wan14b");
        setSeconds(5);
        if (resolution > 512) setResolution(512);
    }
    const maxImages = isMagi ? MAGI2_MAX_IMAGES : Math.max(3, scenes);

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

    async function handleFile(input) {
        const selected = filesFromInput(input);
        if (!selected.length) return;
        const remaining = Math.max(0, maxImages - images.length);
        const files = selected.slice(0, remaining);
        if (!files.length) {
            onUploadError?.(`Máximo ${maxImages} imágenes: una por clip. Sube más clips en «Vídeo largo» para añadir más fotos.`);
            return;
        }
        setUploading(true);
        try {
            const uploaded = await Promise.all(files.map(async (f) => {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                return { url: r.data.url, name: f.name };
            }));
            setImages(prev => [...prev, ...uploaded].slice(0, I2V_MAX_IMAGES));
            onUploadError?.(null);
        } catch (e) {
            console.error(e);
            onUploadError?.(formatAxiosDetail(e));
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    async function rotatePrimary() {
        if (!images.length) return;
        setUploading(true);
        try {
            const url = await rotateImageClockwise(images[0].url);
            setImages(prev => [{ ...prev[0], url }, ...prev.slice(1)]);
            onUploadError?.(null);
        } catch (e) {
            console.error(e);
            onUploadError?.(e?.message || formatAxiosDetail(e));
        } finally {
            setUploading(false);
        }
    }

    function submit() {
        if (images.length < 1) { onUploadError?.("Sube al menos una imagen antes de pulsar Generar video."); return; }
        const segmentPrompts = perClipPrompts && scenes > 1
            ? Array.from({ length: scenes }, (_, i) => (clipPrompts[i] || "").trim())
            : [];
        const hasAnyClipPrompt = segmentPrompts.some(Boolean);
        if (!autoPrompt && !prompt.trim() && !hasAnyClipPrompt) {
            onUploadError?.("Escribe el prompt en el cuadro «Prompt del vídeo»: el movimiento o lo que debe pasar. También puedes pulsar un atajo (Push-in, Giro…).");
            return;
        }
        if (perClipPrompts && scenes > 1 && !prompt.trim() && segmentPrompts.some(p => !p)) {
            onUploadError?.("Hay clips sin texto. Rellena todos los clips o escribe un prompt general arriba; se usa en los clips vacíos.");
            return;
        }
        if (isMagi && sceneIntent === "move") {
            if (!prompt.trim()) {
                onUploadError?.("MAGI-2 necesita un prompt de texto: describe el movimiento o la escena.");
                return;
            }
            onSubmit({
                image_url:         images[0].url,
                image_urls:        images.slice(0, MAGI2_MAX_IMAGES).map(img => img.url),
                prompt:            prompt.trim(),
                seconds_per_scene: seconds,
                scene_count:       1,
                aspect_ratio:      aspect,
                video_engine:      MAGI2_ENGINE_ID,
            });
            return;
        }
        saveLoraPack({ identityStrength: loraStrength, ageLoraName, ageLoraStrength, loraName });
        onSubmit({
            image_url:        images[0].url,
            image_urls:       images.slice(0, Math.max(scenes, 3)).map(img => img.url),
            prompt:           prompt.trim() || segmentPrompts.find(Boolean) || "",
            segment_prompts:  segmentPrompts,
            auto_prompt:      autoPrompt,
            resolution:       sceneIntent === "add" ? Math.min(resolution, 512) : resolution,
            seconds_per_scene: sceneIntent === "add" ? 5 : seconds,
            scene_count:      scenes,
            aspect_ratio:     aspect,
            scene_intent:     sceneIntent === "add" ? "add" : "move",
            video_engine:     sceneIntent === "add" ? "wan14b" : videoEngine,
            lora_name:        loraName    || undefined,
            lora_strength:    loraStrength,
            age_lora_name:    (!is14b && ageLoraName) || undefined,
            age_lora_strength: ageLoraStrength,
            unet_high:        unetHigh    || undefined,
            unet_low:         unetLow     || undefined,
        });
    }

    const primaryImage = images[0] || null;
    const activeMotion = I2V_MOTION_CHIPS.find(m => m.prompt === prompt)?.label;

    return (
        <div className="cf-i2v-lov gs-panel" data-testid="i2v-panel">
            {activeJob ? <GeneratorJobProgress job={activeJob} /> : null}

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
                                disabled={uploading || images.length >= maxImages}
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
                <div
                    className="cf-i2v-surface"
                    title="Arrastra fotos aquí o elige archivos"
                    {...photoDropProps({
                        disabled: uploading || images.length >= maxImages,
                        onFiles: handleFile,
                        onReject: () => onUploadError?.("Suelta fotografías (JPG, PNG o WebP)."),
                    })}
                >
                    <div className="cf-i2v-surface__head">
                        <div className="cf-i2v-eyebrow cf-guide-label">Imagen origen<GuideTip guide={I2V_GUIDES.image} /></div>
                        <div className="cf-i2v-chip-row">
                            <button
                                type="button"
                                className="cf-i2v-chip"
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading || images.length >= maxImages}
                            >
                                <Upload size={11} /> {images.length > 0 ? "Cambiar" : "Subir"}
                            </button>
                            <button
                                type="button"
                                className="cf-i2v-chip"
                                onClick={rotatePrimary}
                                disabled={uploading || !images.length}
                                title="Gira la primera foto 90° a la derecha"
                                data-testid="i2v-rotate"
                            >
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
                                {isMagi ? "1080p" : `${resolution}p`} · {aspect} · {images.length}/{maxImages}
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
                            <span>JPG, PNG, WEBP · hasta {maxImages} fotos {isMagi ? "(referencias)" : "(una por clip)"}</span>
                        </button>
                    )}

                    {images.length > 0 && (
                        <div className="cf-i2v-thumbs gs-thumbs" data-testid="i2v-thumbs">
                            {images.map((img, i) => (
                                <div className="gs-thumb" key={`${img.url}-${i}`} style={{ position: "relative" }}>
                                    <img src={absUrl(img.url)} alt={img.name} />
                                    {scenes > 1 && (
                                        <span className="cf-i2v-thumb-clip" title={i < scenes ? `Arranca el clip ${i + 1}` : "Sobra: hay más fotos que clips"}>
                                            {i < scenes ? `Clip ${i + 1}` : "—"}
                                        </span>
                                    )}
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
                            {images.length < maxImages && (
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
                    <GuideScript script={I2V_SCRIPT} testid="i2v-script" />
                    <div className="cf-i2v-glow">
                        <div className="cf-i2v-glow__head">
                            <div className="cf-i2v-eyebrow cf-guide-label">Prompt del vídeo<GuideTip guide={I2V_GUIDES.prompt} /></div>
                            <button
                                type="button"
                                className={`cf-i2v-chip${autoPrompt ? " gs-badge-btn--on" : ""}`}
                                onClick={() => setAutoPrompt(!autoPrompt)}
                                data-testid="i2v-auto-prompt"
                            >
                                <Wand2 size={11} /> Auto
                            </button>
                        </div>
                        <p className="cf-i2v-prompt-hint">
                            {sceneIntent === "add"
                                ? "Una sola acción. La persona de la foto conserva cara, ropa y sitio. El gesto concreto el modelo lo inventa y suele salir torpe."
                                : autoPrompt
                                ? "Auto está activo: el motor describe la foto. Desactívalo para escribir tú."
                                : "Escribe aquí. La foto ya está puesta; este texto dice el movimiento."}
                        </p>
                        <textarea
                            className="cf-i2v-textarea"
                            rows={4}
                            placeholder={autoPrompt ? "El motor describirá la imagen automáticamente" : "Ej. se gira hacia la cámara, el pelo se mueve con el viento, plano corto…"}
                            value={prompt}
                            onChange={e => setPrompt(e.target.value)}
                            disabled={autoPrompt}
                            data-testid="i2v-prompt"
                        />
                        {sceneIntent === "move" && <div className="cf-i2v-chip-row" style={{ marginTop: "0.75rem" }}>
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
                        </div>}
                    </div>

                    <div className="cf-i2v-surface">
                        <div className="cf-i2v-param-block__label cf-guide-label">Qué quieres hacer</div>
                        <div className="cf-i2v-chip-row">
                            <button
                                type="button"
                                className="cf-i2v-chip"
                                data-active={sceneIntent === "move" || undefined}
                                onClick={() => chooseIntent("move")}
                                data-testid="i2v-intent-move"
                            >
                                Mover la foto
                            </button>
                            <button
                                type="button"
                                className="cf-i2v-chip"
                                data-active={sceneIntent === "add" || undefined}
                                onClick={() => chooseIntent("add")}
                                data-testid="i2v-intent-add"
                            >
                                Meter a alguien
                            </button>
                        </div>
                        <p className="cf-i2v-prompt-hint" data-testid="i2v-can">
                            {sceneIntent === "add"
                                ? "Sí: motor Calidad, 5 s por clip, y un LoRA Wan 14B si quieres un acto. Cada clip tarda cerca de una hora. Mientras sigue, no es un error."
                                : isMagi
                                    ? "Sí: animar tu foto (o varias como referencia) con MAGI-2 en la nube, 4 a 30 s en 1080p. El tiempo depende de la cola de Sand AI."
                                : is14b
                                    ? "Sí: mover a quien ya está en la foto, con el motor Calidad y sus LoRA. Un clip puede tardar cerca de una hora."
                                    : "Sí: mover a quien ya está, 3 o 5 s, varios clips si subes una foto por clip, motor Rápido (unos minutos)."}
                        </p>
                        <p className="cf-i2v-prompt-hint" data-testid="i2v-cannot">
                            {sceneIntent === "add"
                                ? "No: motor Rápido ni 720p. El gesto lo inventa el modelo y suele salir torpe. Cinco clips son cinco veces ese tiempo."
                                : isMagi
                                    ? "No: 4K, extender un vídeo, editarlo ni fijar primer/último fotograma. Los LoRA locales no se aplican."
                                : is14b
                                    ? "No: meter a otra persona con este modo. Para eso elige Meter a alguien. 720p en 8 GB se queda sin memoria."
                                    : "No: inventar a otra persona ni usar los LoRA de sexo. Esos LoRA son del modelo Calidad. Si el texto pide a alguien nuevo, sale un borrón."}
                        </p>
                        <p className="cf-i2v-prompt-hint" data-testid="i2v-intent-hint">
                            {sceneIntent === "add"
                                ? "Calidad, 5 segundos, 512p. La persona de la foto conserva ropa y sitio."
                                : isMagi
                                    ? "MAGI-2 es de pago (Sand AI) y el prompt y las fotos salen de tu equipo."
                                : is14b
                                    ? "Calidad mueve la foto y acepta los LoRA Wan 14B."
                                    : "Rápido mueve la foto en unos minutos."}
                        </p>

                        {sceneIntent === "move" && (
                        <div className="cf-i2v-surface__head">
                            <div className="cf-i2v-eyebrow cf-guide-label">Duración<GuideTip guide={I2V_GUIDES.duration} /></div>
                            <div className="cf-i2v-chip-row">
                                {(isMagi ? MAGI2_SECONDS : HF_SAFE_SECONDS).map(s => (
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
                        )}

                        {!isMagi && <div className="cf-i2v-chain" data-testid="i2v-chain">
                            <div className="cf-i2v-chain__head">
                                <div className="cf-i2v-eyebrow cf-guide-label">Vídeo largo · clips seguidos<GuideTip guide={I2V_GUIDES.chain} /></div>
                                <span className="cf-i2v-chain__total" data-testid="i2v-chain-total">
                                    {scenes} × {seconds} s ≈ {formatClipDuration(scenes * seconds)}
                                </span>
                            </div>
                            <div className="cf-i2v-chip-row">
                                {CHAIN_CLIP_OPTIONS.map(n => (
                                    <button
                                        key={n}
                                        type="button"
                                        className="cf-i2v-chip"
                                        data-active={scenes === n || undefined}
                                        onClick={() => setScenes(n)}
                                        data-testid={`i2v-clips-${n}`}
                                    >
                                        {n === 1 ? "1 clip" : `${n} clips`}
                                    </button>
                                ))}
                            </div>
                            {scenes > 1 && (
                                <>
                                    <p className="cf-i2v-prompt-hint" style={{ marginTop: "0.6rem" }}>
                                        {images.length > 1
                                            ? `Fotos 1–${Math.min(images.length, scenes)} arrancan sus clips; el resto sigue desde el último fotograma. Cada clip tarda lo mismo que un vídeo normal.`
                                            : "Con una sola foto, cada clip sigue el último fotograma del anterior. A partir del tercero el cuerpo puede irse deformando."}
                                    </p>
                                    <label className="cf-i2v-chain__toggle">
                                        <input
                                            type="checkbox"
                                            checked={perClipPrompts}
                                            onChange={e => setPerClipPrompts(e.target.checked)}
                                            data-testid="i2v-per-clip-prompts"
                                        />
                                        Escribir qué pasa en cada clip (si no, todos usan el prompt de arriba)
                                    </label>
                                    {perClipPrompts && (
                                        <div className="cf-i2v-chain__clips">
                                            {Array.from({ length: scenes }, (_, i) => (
                                                <label key={i} className="cf-i2v-chain__clip">
                                                    <span>Clip {i + 1}</span>
                                                    <textarea
                                                        className="cf-i2v-textarea"
                                                        rows={2}
                                                        placeholder={prompt.trim() ? `Vacío = «${prompt.trim().slice(0, 40)}…»` : "Qué pasa en este clip"}
                                                        value={clipPrompts[i] || ""}
                                                        onChange={e => {
                                                            const v = e.target.value;
                                                            setClipPrompts(prev => {
                                                                const next = [...prev];
                                                                next[i] = v;
                                                                return next;
                                                            });
                                                        }}
                                                        data-testid={`i2v-clip-prompt-${i + 1}`}
                                                    />
                                                </label>
                                            ))}
                                        </div>
                                    )}
                                </>
                            )}
                        </div>}

                        {sceneIntent === "move" && (
                        <>
                        <div className="cf-i2v-param-block__label cf-guide-label" style={{ marginTop: "0.9rem" }}>Motor<GuideTip guide={I2V_GUIDES.engine} /></div>
                        <div className="cf-i2v-engines">
                            {VIDEO_ENGINES.map(eng => {
                                const active = videoEngine === eng.id;
                                return (
                                    <button
                                        key={eng.id}
                                        type="button"
                                        className="cf-i2v-engine"
                                        data-active={active || undefined}
                                        onClick={() => chooseEngine(eng.id)}
                                    >
                                        <div className="cf-i2v-engine__name">
                                            <span>{eng.name}</span>
                                            {active && <span className="cf-i2v-engine__dot" />}
                                        </div>
                                        <div className="cf-i2v-engine__tag">{eng.tag}</div>
                                        <div className="cf-i2v-engine__meta">{eng.meta}</div>
                                    </button>
                                );
                            })}
                        </div>
                        {videoEngine === "wan14b" && resolution > 512 && (
                            <p className="cf-i2v-prompt-hint" data-testid="i2v-14b-res-hint">
                                Con Calidad usa 512p. A 720p en 8 GB tarda mucho más o se queda sin memoria.
                            </p>
                        )}
                        {isMagi && (
                            <div data-testid="i2v-magi2-hint">
                                <p className="cf-i2v-prompt-hint">
                                    MAGI-2 · 1080p, {MAGI2_SECONDS[0]}–{MAGI2_SECONDS[MAGI2_SECONDS.length - 1]} s en un solo clip.
                                    Una imagen = Imagen → Vídeo; varias (hasta {MAGI2_MAX_IMAGES}) = Referencia → Vídeo.
                                    No hay 4K, ni extender/editar, ni primer y último fotograma.
                                </p>
                                <p className="cf-i2v-prompt-hint">{MAGI2_PRIVACY_HINT}</p>
                                {magiHasKey === false && (
                                    <p className="cf-i2v-prompt-hint" data-testid="i2v-magi2-nokey" style={{ color: "var(--err)" }}>
                                        Falta la clave de Sand AI: Ajustes → Motores y proveedores → MAGI-2.
                                    </p>
                                )}
                            </div>
                        )}
                        </>
                        )}

                        <div className="cf-i2v-param-block">
                            <div className="cf-i2v-param-block__label cf-guide-label">Aspecto<GuideTip guide={I2V_GUIDES.aspect} /></div>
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
                            <div className="cf-i2v-param-block__label cf-guide-label">Resolución<GuideTip guide={I2V_GUIDES.resolution} /></div>
                            <div className="cf-i2v-chip-row">
                                {isMagi ? (
                                    <span className="cf-i2v-chip" data-active="true" style={{ cursor: "default" }}>1080p</span>
                                ) : (sceneIntent === "add" ? [512] : RESOLUTIONS.filter((r) => r >= 512)).map(r => (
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

                    {(sceneIntent === "add" || is14b) && (
                    <NudeMenu
                        medium="video"
                        videoEngines={["wan14b"]}
                        listLoras
                        modelId={nudeModelId}
                        loraName={loraName}
                        loraStrength={loraStrength}
                        onModel={(picked) => {
                            const engine = picked?.video_engine === "wan14b" ? "wan14b" : "wan5b";
                            if (sceneIntent === "add" && engine !== "wan14b") return;
                            if (engine !== videoEngine) chooseEngine(engine);
                            setNudeModelId(picked?.id || "");
                            setUnetHigh(engine === "wan14b" ? "" : (picked?.filename || ""));
                            setUnetLow("");
                            setLoraName("");
                            saveLoraPack({ loraName: "" });
                        }}
                        onLora={(name) => { setLoraName(name); saveLoraPack({ loraName: name }); }}
                        onStrength={(v) => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }}
                    />
                    )}
                    {isDistilledVideoLora(loraName) && (
                        <p className="cf-i2v-prompt-hint">
                            Esta LoRA es de 4 pasos. Génesis pone CFG 1 al generar, para que la foto no se deforme.
                        </p>
                    )}

                    {sceneIntent === "move" && !isMagi && <div className="gs-adv">
                        <button
                            type="button"
                            className="gs-adv__toggle"
                            onClick={() => setShowAdv(v => !v)}
                        >
                            <Settings2 size={14} />
                            Opciones avanzadas · LoRA de vídeo, edad, UNet
                            <ChevronDown size={14} className={showAdv ? "gs-adv__chevron--open" : "gs-adv__chevron"} />
                        </button>

                        {showAdv && (
                            <div className="gs-adv__body">
                                <p className="cf-i2v-prompt-hint cf-guide-label" style={{ margin: 0 }}>
                                    {is14b
                                        ? "Solo aparecen LoRA de Wan 14B (motor Calidad). Los LoRA de foto o de Wan 5B no hacen efecto aquí."
                                        : "Solo aparecen LoRA que encajan con tu modelo de vídeo (Wan 2.2 5B). Los LoRA de foto o de Wan 14B no hacen efecto aquí."}
                                    <GuideTip guide={I2V_GUIDES.advanced} />
                                </p>

                                <div className="gs-field">
                                    <SLabel>LoRA de vídeo (opcional)</SLabel>
                                    <ModelPicker
                                        key={videoEngine}
                                        kind={is14b ? "video_loras_14b" : "video_loras"} label="LoRA de vídeo" icon={Sparkles}
                                        value={loraName} strength={loraStrength}
                                        onChange={v => { setLoraName(v); saveLoraPack({ loraName: v }); }}
                                        onStrengthChange={v => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }}
                                        emptyText={is14b ? "No hay LoRA de vídeo para Wan 14B instalados." : "No hay LoRA de vídeo para Wan 5B instalados."}
                                        testid="i2v-lora"
                                    />
                                </div>

                                {!is14b && <div className="gs-field">
                                    <SLabel>LoRA edad (opcional)</SLabel>
                                    <ModelPicker
                                        kind="video_age_loras" label="LoRA edad" icon={UserCircle}
                                        value={ageLoraName}
                                        onChange={v => { setAgeLoraName(v); saveLoraPack({ ageLoraName: v }); }}
                                        emptyText="No hay ningún LoRA de edad para vídeo Wan 5B. El age_slider que tienes es de foto (SDXL): úsalo en Crear Fotografía o en Evolución de personaje. En vídeo se ignora."
                                        testid="i2v-age-lora"
                                    />
                                    {ageLoraName && (
                                        <div className="gs-range-row">
                                            <SLabel>Fuerza edad: {ageLoraStrength}</SLabel>
                                            <input type="range" min={-5} max={5} step={0.5} value={ageLoraStrength} onChange={e => { const v = parseFloat(e.target.value); setAgeLoraStrength(v); saveLoraPack({ ageLoraStrength: v }); }} data-testid="i2v-age-strength" className="gs-range" />
                                        </div>
                                    )}
                                </div>}

                                {!is14b && <div className="gs-field">
                                    <SLabel>UNet manual (avanzado)</SLabel>
                                    <ModelPicker kind="diffusion_models" label="UNet HIGH" icon={Cpu} value={unetHigh} onChange={setUnetHigh} testid="i2v-unet-high" />
                                    <ModelPicker kind="diffusion_models" label="UNet LOW" icon={Cpu} value={unetLow} onChange={setUnetLow} testid="i2v-unet-low" />
                                </div>}
                            </div>
                        )}
                    </div>}

                    <button
                        type="button"
                        className="cf-i2v-btn-primary"
                        disabled={images.length < 1 || submitting}
                        onClick={submit}
                        data-testid="i2v-generate"
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Generando vídeo…</>
                            : sceneIntent === "add"
                                ? <><Film size={16} /> Generar 1 clip · cerca de 1 hora</>
                            : isMagi
                                ? <><Film size={16} /> Generar con MAGI-2 · {seconds} s · 1080p</>
                            : scenes > 1
                                ? <><Film size={16} /> Generar vídeo largo · {scenes} clips ≈ {formatClipDuration(scenes * seconds)}</>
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
export function Text2VidPanel({ onSubmit, submitting, activeJob = null, initialPrompt = "", initialPromptNonce = 0 }) {
    const [prompts,         setPrompts]         = useState([""]);
    const [resolution,      setResolution]      = useState(512);
    const [seconds,         setSeconds]         = useState(3);
    const [aspect,          setAspect]          = useState("16:9");
    const [t2vEngine,       setT2vEngine]       = useState("wan5b");
    const isMagi = t2vEngine === MAGI2_ENGINE_ID;
    const magiHasKey = useMagi2Status();
    const model = isMagi ? "MAGI-2 · Sand AI" : LOCAL_VIDEO_ENGINE_LABEL;
    const [loraName,        setLoraName]        = useState("");
    const [loraStrength,    setLoraStrength]    = useState(1.0);
    const [ageLoraName,     setAgeLoraName]     = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);
    const [unetHigh,        setUnetHigh]        = useState("");
    const [unetLow,         setUnetLow]         = useState("");
    const [nudeModelId,     setNudeModelId]     = useState("");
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
    function addScene()      { if (!isMagi && prompts.length < 4) setPrompts([...prompts, ""]); }

    function chooseT2vEngine(id) {
        if (id === t2vEngine) return;
        setT2vEngine(id);
        if (id === MAGI2_ENGINE_ID) {
            setPrompts(prev => [prev.find(p => p.trim()) || prev[0] || ""]);
            if (seconds < 4) setSeconds(5);
        } else if (!HF_SAFE_SECONDS.includes(seconds)) {
            setSeconds(5);
        }
    }
    function removeScene(i)  { setPrompts(prompts.filter((_, k) => k !== i)); }

    function submitT2v() {
        if (isMagi) {
            onSubmit({
                prompts:           prompts.filter(p => p.trim()).slice(0, 1),
                seconds_per_scene: seconds,
                scene_count:       1,
                aspect_ratio:      aspect,
                video_engine:      MAGI2_ENGINE_ID,
            });
            return;
        }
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
    const engineMeta = { meta: isMagi ? "MAGI-2 · 1080p" : "Wan 2.2 5B" };

    const directionBlocks = [
        { label: "Encuadre", value: aspect },
        { label: "Resolución", value: isMagi ? "1080p" : `${resolution}p` },
        { label: "Duración", value: `${seconds}s · ${prompts.length} escena${prompts.length > 1 ? "s" : ""}` },
        { label: "Motor", value: model },
        { label: "Escena", value: promptPreview },
        { label: "Color", value: formatLabel },
    ];

    return (
        <div className="cf-t2v-lov gs-panel" data-testid="t2v-panel">
            {activeJob ? <GeneratorJobProgress job={activeJob} /> : null}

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
                                disabled={isMagi || prompts.length >= 4}
                                title={isMagi ? "MAGI-2 genera un solo clip por petición" : undefined}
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
                    <GuideScript script={T2V_SCRIPT} testid="t2v-script" />
                    <div className="cf-t2v-glow">
                        <div className="cf-t2v-glow__head">
                            <Type size={13} style={{ color: "hsl(var(--lov-accent))" }} />
                            <span className="cf-t2v-eyebrow cf-t2v-eyebrow--accent cf-guide-label">Escena · {prompts.length}/4<GuideTip guide={T2V_GUIDES.scenes} /></span>
                            <span className="cf-t2v-glow__head-spacer" />
                            <button
                                type="button"
                                className="cf-t2v-chip"
                                onClick={() => setPrompts(splitIntoScenes(prompts.join("\n")))}
                                disabled={splitIntoScenes(prompts.join("\n")).length <= prompts.filter(p => p.trim()).length}
                                title="Parte el texto en escenas: una por frase o por línea (máximo 4)"
                                data-testid="t2v-structure"
                            >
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
                            {(isMagi ? MAGI2_SECONDS : HF_SAFE_SECONDS).map(s => (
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
                        <div className="cf-t2v-eyebrow cf-guide-label" style={{ marginBottom: "0.65rem" }}>Motor<GuideTip guide={T2V_GUIDES.engine} /></div>
                        <div className="cf-t2v-motors">
                            <button
                                type="button"
                                className="cf-t2v-motor"
                                data-active={!isMagi || undefined}
                                onClick={() => chooseT2vEngine("wan5b")}
                                data-testid="t2v-engine"
                            >
                                <span className="cf-t2v-motor__name">{LOCAL_VIDEO_ENGINE_LABEL}</span>
                                <span className="cf-t2v-motor__tag">Local · gratis</span>
                            </button>
                            <button
                                type="button"
                                className="cf-t2v-motor"
                                data-active={isMagi || undefined}
                                onClick={() => chooseT2vEngine(MAGI2_ENGINE_ID)}
                                data-testid="t2v-engine-magi2"
                            >
                                <span className="cf-t2v-motor__name">{MAGI2_ENGINE_CARD.name}</span>
                                <span className="cf-t2v-motor__tag">{MAGI2_ENGINE_CARD.tag}</span>
                            </button>
                        </div>
                        {isMagi && (
                            <div data-testid="t2v-magi2-hint">
                                <p className="cf-t2v-prompt-hint">
                                    Un solo clip de 4 a 30 s en 1080p. Sin 4K, sin extender/editar ni primer y último fotograma.
                                </p>
                                <p className="cf-t2v-prompt-hint">{MAGI2_PRIVACY_HINT}</p>
                                {magiHasKey === false && (
                                    <p className="cf-t2v-prompt-hint" data-testid="t2v-magi2-nokey" style={{ color: "var(--err)" }}>
                                        Falta la clave de Sand AI: Ajustes → Motores y proveedores → MAGI-2.
                                    </p>
                                )}
                            </div>
                        )}
                    </div>

                    <div className="cf-t2v-surface">
                        <div className="cf-t2v-param-block">
                            <div className="cf-t2v-param-block__label cf-guide-label">Resolución<GuideTip guide={T2V_GUIDES.resolution} /></div>
                            <div className="cf-t2v-chip-row">
                                {isMagi ? (
                                    <span className="cf-t2v-chip" data-active="true" style={{ cursor: "default" }}>1080p</span>
                                ) : RESOLUTIONS.map(r => (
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
                            <div className="cf-t2v-param-block__label cf-guide-label">Duración / escena<GuideTip guide={T2V_GUIDES.duration} /></div>
                            <div className="cf-t2v-chip-row">
                                {(isMagi ? MAGI2_SECONDS : HF_SAFE_SECONDS).map(s => (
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

                    {!isMagi && <NudeMenu
                        medium="video"
                        modelId={nudeModelId}
                        loraName={loraName}
                        loraStrength={loraStrength}
                        videoEngines={["wan5b"]}
                        onModel={(picked) => {
                            setNudeModelId(picked?.id || "");
                            setUnetHigh(picked?.filename || "");
                            setUnetLow("");
                            setLoraName("");
                            saveLoraPack({ loraName: "" });
                        }}
                        onLora={(name) => { setLoraName(name); saveLoraPack({ loraName: name }); }}
                        onStrength={(v) => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }}
                    />}
                    {!isMagi && isDistilledVideoLora(loraName) && (
                        <p className="cf-t2v-prompt-hint">
                            Esta LoRA es de 4 pasos. Génesis pone CFG 1 al generar, para que la imagen no se deforme.
                        </p>
                    )}

                    {!isMagi && <div className="gs-adv">
                        <button type="button" className="gs-adv__toggle" onClick={() => setShowAdv(v => !v)}>
                            <Settings2 size={14} />
                            LoRA e identidad
                            <ChevronDown size={14} className={showAdv ? "gs-adv__chevron--open" : "gs-adv__chevron"} />
                        </button>
                        {showAdv && (
                            <div className="gs-adv__body">
                                <p className="cf-t2v-meta cf-guide-label" style={{ margin: 0 }}>
                                    Solo salen LoRA para Wan 2.2 5B. Si dudas, deja todo en Auto.
                                    <GuideTip guide={T2V_GUIDES.advanced} />
                                </p>
                                <ModelPicker kind="video_loras" label="LoRA de vídeo" icon={Sparkles} value={loraName} strength={loraStrength} onChange={v => { setLoraName(v); saveLoraPack({ loraName: v }); }} onStrengthChange={v => { setLoraStrength(v); saveLoraPack({ identityStrength: v }); }} emptyText="No hay LoRA de vídeo para Wan 5B instalados." testid="t2v-lora" />
                                <ModelPicker kind="video_age_loras" label="LoRA edad" icon={UserCircle} value={ageLoraName} onChange={v => { setAgeLoraName(v); saveLoraPack({ ageLoraName: v }); }} emptyText="No hay LoRA de edad para vídeo Wan 5B. El age_slider es de foto (SDXL) y en vídeo se ignora." testid="t2v-age-lora" />
                                {ageLoraName && (
                                    <div className="gs-range-row">
                                        <SLabel>Fuerza edad: {ageLoraStrength}</SLabel>
                                        <input type="range" min={-5} max={5} step={0.5} value={ageLoraStrength} onChange={e => { const v = parseFloat(e.target.value); setAgeLoraStrength(v); saveLoraPack({ ageLoraStrength: v }); }} data-testid="t2v-age-strength" className="gs-range" />
                                    </div>
                                )}
                                <ModelPicker kind="diffusion_models" label="UNet HIGH" icon={Cpu} value={unetHigh} onChange={setUnetHigh} testid="t2v-unet-high" />
                                <ModelPicker kind="diffusion_models" label="UNet LOW"  icon={Cpu} value={unetLow}  onChange={setUnetLow}  testid="t2v-unet-low" />
                            </div>
                        )}
                    </div>}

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
export function ExtendPanel({ onSubmit, submitting, activeJob = null, onUploadError, initialPrompt = "", initialPromptNonce = 0 }) {
    const [video,     setVideo]     = useState(null);
    const [uploading, setUploading] = useState(false);
    const [savingFrame, setSavingFrame] = useState(false);
    const [prompt,    setPrompt]    = useState("");
    const [seconds,   setSeconds]   = useState(3);
    const model = LOCAL_VIDEO_ENGINE_LABEL;
    const fileRef = useRef();

    useEffect(() => {
        if (initialPromptNonce && initialPrompt) setPrompt(initialPrompt);
    }, [initialPromptNonce, initialPrompt]);

    async function handleFile(input) {
        const f = filesFromInput(input)[0];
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
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    async function saveLastFrame() {
        if (!video) return;
        setSavingFrame(true);
        try {
            const blob = await captureLastFrame(video.url);
            const a = document.createElement("a");
            a.href = URL.createObjectURL(blob);
            a.download = `${(video.name || "clip").replace(/\.[^.]+$/, "")}_ultimo_fotograma.png`;
            a.click();
            URL.revokeObjectURL(a.href);
            onUploadError?.(null);
        } catch (e) {
            console.error(e);
            onUploadError?.(e?.message || formatAxiosDetail(e));
        } finally {
            setSavingFrame(false);
        }
    }

    function submitExtend() {
        if (!video) return;
        onSubmit({ video_url: video.url, prompt, seconds_per_scene: seconds });
    }

    const originSeconds = 8;
    const totalSeconds = originSeconds + seconds;
    const originPct = (originSeconds / totalSeconds) * 100;
    const extendPct = 100 - originPct;
    const fileLabel = video?.name || "Sin clip";
    const engineMeta = { meta: "Wan 2.2 5B" };
    const extendDrop = photoDropProps({
        kind: "video",
        disabled: uploading,
        onFiles: handleFile,
        onReject: () => onUploadError?.("Suelta un vídeo (MP4, MOV o WebM)."),
    });

    return (
        <div className="cf-extend-lov gs-panel" data-testid="extend-panel">
            {activeJob ? <GeneratorJobProgress job={activeJob} /> : null}

            <section className="cf-extend-hero">
                <div className="cf-extend-hero__inner">
                    <div className="cf-extend-hero__copy">
                        <span className="cf-extend-hero__eyebrow"><Sparkles size={11} /> Crear · Extender clip</span>
                        <h1 className="cf-extend-hero__title">Continúa el <em>movimiento</em>.</h1>
                        <p className="cf-extend-hero__sub">
                            Prolonga un clip existente manteniendo coherencia de cámara, color y atmósfera.
                            La continuación nace del último frame, no se nota el corte.
                        </p>
                        <div className="cf-extend-hero__actions">
                            <button
                                type="button"
                                className="cf-extend-btn-primary"
                                disabled={!video || submitting}
                                onClick={submitExtend}
                            >
                                {submitting
                                    ? <><Loader2 size={15} className="animate-spin" /> Extendiendo…</>
                                    : <><Wand2 size={15} /> Extender clip</>
                                }
                            </button>
                            <button
                                type="button"
                                className="cf-extend-btn-ghost"
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading}
                                data-testid="extend-upload-btn"
                            >
                                <Upload size={14} /> {video ? "Subir otro clip" : "Subir clip"}
                            </button>
                        </div>
                    </div>
                    <div className="cf-extend-hero__art" aria-hidden="true">
                        <img src={EXTEND_HERO_ART} alt="" />
                        <span className="cf-extend-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-extend-grid">
                <div className="cf-extend-surface">
                    <div className="cf-extend-surface__head">
                        <div className="cf-extend-eyebrow cf-guide-label">Clip origen<GuideTip guide={EXTEND_GUIDES.clip} /></div>
                        <div className="cf-extend-meta">{fileLabel}</div>
                    </div>

                    {video ? (
                        <div className="cf-extend-viewfinder" title="Arrastra otro vídeo para cambiarlo" {...extendDrop}>
                            <video src={absUrl(video.url)} className="cf-extend-viewfinder__vid" controls />
                            <span className="cf-extend-viewfinder__corner cf-extend-viewfinder__corner--tl" />
                            <span className="cf-extend-viewfinder__corner cf-extend-viewfinder__corner--tr" />
                            <span className="cf-extend-viewfinder__corner cf-extend-viewfinder__corner--bl" />
                            <span className="cf-extend-viewfinder__corner cf-extend-viewfinder__corner--br" />
                            <span className="cf-extend-viewfinder__badge">
                                <Film size={10} style={{ color: "hsl(var(--lov-accent))" }} />
                                00:{String(originSeconds).padStart(2, "0")} · ORIGEN
                            </span>
                            <button
                                type="button"
                                className="cf-extend-viewfinder__del"
                                onClick={() => setVideo(null)}
                                data-testid="extend-video-clear"
                                aria-label="Quitar vídeo"
                            >
                                <X size={14} />
                            </button>
                        </div>
                    ) : (
                        <button
                            type="button"
                            className="cf-extend-viewfinder--empty"
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading}
                            {...extendDrop}
                        >
                            <Film size={28} />
                            <strong>{uploading ? "Subiendo…" : "Sube el vídeo a extender"}</strong>
                            <span>MP4 · arrastra o selecciona</span>
                        </button>
                    )}

                    <input ref={fileRef} type="file" accept="video/*" className="hidden" onChange={handleFile} data-testid="extend-file-input" />

                    <div className="cf-extend-timeline">
                        <div className="cf-extend-timeline__labels">
                            <span>00:00</span>
                            <span>+ 00:{String(seconds).padStart(2, "0")} nuevos</span>
                            <span>00:{String(totalSeconds).padStart(2, "0")}</span>
                        </div>
                        <div className="cf-extend-timeline__track">
                            <div className="cf-extend-timeline__origin" style={{ width: `${originPct}%` }} />
                            <div className="cf-extend-timeline__extend" style={{ width: `${extendPct}%` }} />
                        </div>
                    </div>

                    <div className="cf-extend-actions">
                        <button
                            type="button"
                            className="cf-extend-btn-ghost"
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading}
                        >
                            <Upload size={13} /> Subir otro clip
                        </button>
                        <button
                            type="button"
                            className="cf-extend-btn-ghost"
                            onClick={saveLastFrame}
                            disabled={!video || savingFrame}
                            title="Descarga el último fotograma como imagen: súbela en Imagen → Vídeo o como referencia de foto"
                            data-testid="extend-last-frame"
                        >
                            {savingFrame ? <Loader2 size={13} className="animate-spin" /> : <Plus size={13} />} Guardar último fotograma
                        </button>
                    </div>
                </div>

                <aside className="cf-extend-aside">
                    <GuideScript script={EXTEND_SCRIPT} testid="extend-script" />
                    <div className="cf-extend-surface">
                        <div className="cf-extend-eyebrow cf-guide-label">Continuación<GuideTip guide={EXTEND_GUIDES.prompt} /></div>
                        <textarea
                            className="cf-extend-textarea"
                            rows={4}
                            placeholder="Describe la continuación: movimiento, atmósfera, transición…"
                            value={prompt}
                            onChange={e => setPrompt(e.target.value)}
                            data-testid="extend-prompt"
                        />
                        <div className="cf-extend-chip-row" style={{ marginTop: "0.75rem" }}>
                            {HF_SAFE_SECONDS.map(s => (
                                <button
                                    key={s}
                                    type="button"
                                    className="cf-extend-chip"
                                    data-active={seconds === s || undefined}
                                    onClick={() => setSeconds(s)}
                                >
                                    +{s}s
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="cf-extend-surface">
                        <div className="cf-extend-eyebrow cf-guide-label" style={{ marginBottom: "0.65rem" }}>Coherencia · motor<GuideTip guide={EXTEND_GUIDES.engine} /></div>
                        <div className="cf-extend-rows">
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Motion match</span>
                                <span className="cf-extend-row__value">Alto</span>
                            </div>
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Color match</span>
                                <span className="cf-extend-row__value">Auto</span>
                            </div>
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Extensión</span>
                                <span className="cf-extend-row__value">+{seconds}s</span>
                            </div>
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Modelo</span>
                                <span className="cf-extend-row__value">{model}</span>
                            </div>
                        </div>

                    </div>

                    <button
                        type="button"
                        className="cf-extend-btn-primary cf-extend-btn-primary--wide"
                        disabled={!video || submitting}
                        onClick={submitExtend}
                        data-testid="extend-generate"
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Extendiendo…</>
                            : <><Film size={16} /> Extender vídeo</>
                        }
                    </button>
                    <span className="cf-extend-meta" style={{ textAlign: "center" }}>{engineMeta.meta} · +{seconds}s</span>
                </aside>
            </div>
        </div>
    );
}

const MOTION_CONTROLS = [
    { id: "pose", label: "Pose", hint: "Copia el esqueleto: bailes, gestos, paseos" },
    { id: "canny", label: "Contornos", hint: "Copia las formas del vídeo entero" },
];
const MOTION_RESOLUTIONS = [384, 512];

export function MotionPanel({ onSubmit, submitting, activeJob = null, onUploadError, initialPrompt = "", initialPromptNonce = 0 }) {
    const [photo, setPhoto] = useState(null);
    const [video, setVideo] = useState(null);
    const [uploading, setUploading] = useState(null);
    const [prompt, setPrompt] = useState("");
    const [control, setControl] = useState("pose");
    const [seconds, setSeconds] = useState(3);
    const [resolution, setResolution] = useState(512);
    const photoRef = useRef();
    const videoRef = useRef();

    useEffect(() => {
        if (initialPromptNonce && initialPrompt) setPrompt(initialPrompt);
    }, [initialPromptNonce, initialPrompt]);

    async function handleFile(kind, input) {
        const f = filesFromInput(input)[0];
        if (!f) return;
        setUploading(kind);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            const item = { url: r.data.url, name: f.name };
            if (kind === "photo") setPhoto(item); else setVideo(item);
            onUploadError?.(null);
        } catch (err) {
            console.error(err);
            onUploadError?.(formatAxiosDetail(err));
        } finally {
            setUploading(null);
            const ref = kind === "photo" ? photoRef : videoRef;
            if (ref.current) ref.current.value = "";
        }
    }

    const ready = Boolean(photo && video) && !submitting;

    function submitMotion() {
        if (!photo || !video) return;
        onSubmit({
            image_url: photo.url,
            video_url: video.url,
            prompt,
            control_type: control,
            seconds_per_scene: seconds,
            resolution,
        });
    }

    function renderSlot(kind) {
        const item = kind === "photo" ? photo : video;
        const ref = kind === "photo" ? photoRef : videoRef;
        const clear = () => (kind === "photo" ? setPhoto(null) : setVideo(null));
        const drop = photoDropProps({
            kind: kind === "photo" ? "image" : "video",
            disabled: Boolean(uploading),
            onFiles: (files) => handleFile(kind, files),
            onReject: () => onUploadError?.(kind === "photo"
                ? "Suelta una fotografía (JPG, PNG o WebP)."
                : "Suelta un vídeo (MP4, MOV o WebM)."),
        });
        if (item) {
            return (
                <div className="cf-extend-viewfinder" title="Arrastra otro archivo para cambiarlo" {...drop}>
                    {kind === "photo"
                        ? <img src={absUrl(item.url)} alt="" className="cf-extend-viewfinder__vid" style={{ objectFit: "contain" }} />
                        : <video src={absUrl(item.url)} className="cf-extend-viewfinder__vid" controls muted loop />}
                    <button
                        type="button"
                        className="cf-extend-viewfinder__del"
                        onClick={clear}
                        data-testid={`motion-${kind}-clear`}
                        aria-label="Quitar"
                    >
                        <X size={14} />
                    </button>
                </div>
            );
        }
        return (
            <button
                type="button"
                className="cf-extend-viewfinder--empty"
                onClick={() => ref.current?.click()}
                disabled={Boolean(uploading)}
                data-testid={`motion-${kind}-upload`}
                {...drop}
            >
                {kind === "photo" ? <ImageIcon size={28} /> : <Film size={28} />}
                <strong>
                    {uploading === kind
                        ? "Subiendo…"
                        : kind === "photo" ? "Sube la foto del personaje" : "Sube el vídeo con el movimiento"}
                </strong>
                <span>{kind === "photo" ? "Arrastra aquí o elige · JPG, PNG, WEBP" : "Arrastra aquí o elige · MP4 corto"}</span>
            </button>
        );
    }

    return (
        <div className="cf-extend-lov gs-panel" data-testid="motion-panel">
            {activeJob ? <GeneratorJobProgress job={activeJob} /> : null}

            <section className="cf-extend-hero">
                <div className="cf-extend-hero__inner">
                    <div className="cf-extend-hero__copy">
                        <span className="cf-extend-hero__eyebrow"><Sparkles size={11} /> Crear · Control de movimiento</span>
                        <h1 className="cf-extend-hero__title">Tu foto, con <em>otro movimiento</em>.</h1>
                        <p className="cf-extend-hero__sub">
                            Sube una foto y un vídeo de referencia: la persona de la foto repite el movimiento del vídeo
                            manteniendo su cara, su ropa y su fondo.
                        </p>
                    </div>
                    <div className="cf-extend-hero__art" aria-hidden="true">
                        <img src={EXTEND_HERO_ART} alt="" />
                        <span className="cf-extend-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-extend-grid">
                <div className="cf-extend-surface">
                    <div className="cf-extend-surface__head">
                        <div className="cf-extend-eyebrow cf-guide-label">Foto del personaje<GuideTip guide={MOTION_GUIDES.photo} /></div>
                        <div className="cf-extend-meta">{photo?.name || "Sin foto"}</div>
                    </div>
                    {renderSlot("photo")}

                    <div className="cf-extend-surface__head" style={{ marginTop: "1rem" }}>
                        <div className="cf-extend-eyebrow cf-guide-label">Vídeo de movimiento<GuideTip guide={MOTION_GUIDES.video} /></div>
                        <div className="cf-extend-meta">{video?.name || "Sin vídeo"}</div>
                    </div>
                    {renderSlot("video")}

                    <input ref={photoRef} type="file" accept="image/*" className="hidden" onChange={e => handleFile("photo", e)} data-testid="motion-photo-input" />
                    <input ref={videoRef} type="file" accept="video/*" className="hidden" onChange={e => handleFile("video", e)} data-testid="motion-video-input" />
                </div>

                <aside className="cf-extend-aside">
                    <GuideScript script={MOTION_SCRIPT} testid="motion-script" />

                    <div className="cf-extend-surface">
                        <div className="cf-extend-eyebrow cf-guide-label">Qué se copia<GuideTip guide={MOTION_GUIDES.control} /></div>
                        <div className="cf-extend-chip-row" style={{ marginTop: "0.6rem" }}>
                            {MOTION_CONTROLS.map(c => (
                                <button
                                    key={c.id}
                                    type="button"
                                    className="cf-extend-chip"
                                    data-active={control === c.id || undefined}
                                    onClick={() => setControl(c.id)}
                                    title={c.hint}
                                    data-testid={`motion-control-${c.id}`}
                                >
                                    {c.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="cf-extend-surface">
                        <div className="cf-extend-eyebrow cf-guide-label">Descripción<GuideTip guide={MOTION_GUIDES.prompt} /></div>
                        <textarea
                            className="cf-extend-textarea"
                            rows={3}
                            placeholder="Escena, ropa y luz. El movimiento lo pone el vídeo."
                            value={prompt}
                            onChange={e => setPrompt(e.target.value)}
                            data-testid="motion-prompt"
                        />
                        <div className="cf-extend-chip-row" style={{ marginTop: "0.75rem" }}>
                            {HF_SAFE_SECONDS.map(s => (
                                <button
                                    key={s}
                                    type="button"
                                    className="cf-extend-chip"
                                    data-active={seconds === s || undefined}
                                    onClick={() => setSeconds(s)}
                                >
                                    {s}s
                                </button>
                            ))}
                            {MOTION_RESOLUTIONS.map(r => (
                                <button
                                    key={r}
                                    type="button"
                                    className="cf-extend-chip"
                                    data-active={resolution === r || undefined}
                                    onClick={() => setResolution(r)}
                                    data-testid={`motion-res-${r}`}
                                >
                                    {r}p
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="cf-extend-surface">
                        <div className="cf-extend-eyebrow cf-guide-label" style={{ marginBottom: "0.65rem" }}>Motor<GuideTip guide={MOTION_GUIDES.engine} /></div>
                        <div className="cf-extend-rows">
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Modelo</span>
                                <span className="cf-extend-row__value">Wan 2.2 Fun Control 5B</span>
                            </div>
                            <div className="cf-extend-row">
                                <span className="cf-extend-row__label">Control</span>
                                <span className="cf-extend-row__value">{MOTION_CONTROLS.find(c => c.id === control)?.label}</span>
                            </div>
                        </div>
                    </div>

                    <button
                        type="button"
                        className="cf-extend-btn-primary cf-extend-btn-primary--wide"
                        disabled={!ready}
                        onClick={submitMotion}
                        data-testid="motion-generate"
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Generando…</>
                            : <><Film size={16} /> Generar vídeo</>
                        }
                    </button>
                    <span className="cf-extend-meta" style={{ textAlign: "center" }}>
                        {!photo || !video ? "Faltan la foto y el vídeo" : `${seconds}s · ${resolution}p`}
                    </span>
                </aside>
            </div>
        </div>
    );
}
