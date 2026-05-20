import { useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosError, formatAxiosDetail } from "../lib/api";
import { loadLoraPack, saveLoraPack } from "../lib/genesisLoraPack";
import {
    Upload, X, Plus, Image as ImageIcon, Wand2, Film,
    Sparkles, Cpu, UserCircle, ChevronDown, Settings2
} from "lucide-react";
import ModelPicker from "./ModelPicker";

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

    return (
        <div className="gs-panel" data-testid="i2v-panel">

            {/* ── Upload zone ── */}
            <div className="gs-upload-area">
                <button
                    type="button"
                    onClick={() => fileRef.current?.click()}
                    className={`gs-dropzone${images.length > 0 ? " gs-dropzone--has-files" : ""}`}
                    data-testid="i2v-upload-btn"
                    disabled={uploading || images.length >= 3}
                >
                    <div className="gs-dropzone__icon">
                        <ImageIcon size={32} />
                    </div>
                    <div className="gs-dropzone__copy">
                        <strong>{uploading ? "Subiendo…" : images.length > 0 ? "Añadir más imágenes" : "Arrastra o selecciona imágenes"}</strong>
                        <span>JPG, PNG, WEBP · hasta 3 fotos</span>
                    </div>
                    <div className="gs-dropzone__badge">{images.length}/3</div>
                </button>

                {images.length > 0 && (
                    <div className="gs-thumbs" data-testid="i2v-thumbs">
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
                        <button type="button" className="gs-clear" onClick={() => setImages([])}>
                            Limpiar todo
                        </button>
                    </div>
                )}

                <input ref={fileRef} type="file" accept="image/*" multiple className="hidden" onChange={handleFile} data-testid="i2v-file-input" />
            </div>

            {/* ── Prompt ── */}
            <div className="gs-field">
                <div className="gs-field__head">
                    <SLabel>Descripción del movimiento</SLabel>
                    <button
                        type="button"
                        className={`gs-badge-btn${autoPrompt ? " gs-badge-btn--on" : ""}`}
                        onClick={() => setAutoPrompt(!autoPrompt)}
                        data-testid="i2v-auto-prompt"
                    >
                        <Wand2 size={12} /> Auto
                    </button>
                </div>
                <textarea
                    className="gs-textarea"
                    placeholder={autoPrompt ? "El motor describirá la imagen automáticamente" : "Describe el movimiento, la atmósfera, el encuadre de cámara…"}
                    value={prompt}
                    onChange={e => setPrompt(e.target.value)}
                    disabled={autoPrompt}
                    data-testid="i2v-prompt"
                />
            </div>

            {/* ── Control bar ── */}
            <div className="gs-ctrl-bar">
                <div className="gs-ctrl-group">
                    <SLabel>Aspecto</SLabel>
                    <div className="gs-chips">
                        {ASPECT_RATIOS.map(o => (
                            <CtrlChip key={o.id} active={aspect === o.id} onClick={() => setAspect(o.id)}>{o.label}</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <SLabel>Resolución</SLabel>
                    <div className="gs-chips">
                        {RESOLUTIONS.map(r => (
                            <CtrlChip key={r} active={resolution === r} onClick={() => setResolution(r)}>{r}p</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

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
                    <select className="gs-select" value={model} onChange={e => setModel(e.target.value)} data-testid="i2v-model">
                        {MODELS.map(m => <option key={m}>{m}</option>)}
                    </select>
                </div>
            </div>

            {/* ── Advanced (collapsed) ── */}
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

            {/* ── Generate ── */}
            <button
                type="button"
                className="gs-generate"
                disabled={images.length < 1 || submitting}
                onClick={submit}
                data-testid="i2v-generate"
            >
                <Film size={18} />
                {submitting ? "Generando vídeo…" : "Generar vídeo"}
            </button>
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

    return (
        <div className="gs-panel" data-testid="t2v-panel">

            {/* ── Scene prompts ── */}
            <div className="gs-field">
                <div className="gs-field__head">
                    <SLabel>Escenas · {prompts.length}/4</SLabel>
                    <button
                        type="button"
                        className="gs-badge-btn"
                        onClick={addScene}
                        disabled={prompts.length >= 4}
                        data-testid="t2v-add-scene"
                    >
                        <Plus size={12} /> Añadir escena
                    </button>
                </div>
                <div className="gs-scenes">
                    {prompts.map((p, i) => (
                        <div key={i} className="gs-scene">
                            <div className="gs-scene__num">{i + 1}</div>
                            <textarea
                                className="gs-textarea gs-textarea--scene"
                                placeholder={`Escena ${i + 1}: describe la acción, la cámara, la luz…`}
                                value={p}
                                onChange={e => update(i, e.target.value)}
                                data-testid={`t2v-prompt-${i}`}
                            />
                            {prompts.length > 1 && (
                                <button
                                    type="button"
                                    className="gs-scene__del"
                                    onClick={() => removeScene(i)}
                                    data-testid={`t2v-remove-${i}`}
                                >
                                    <X size={13} />
                                </button>
                            )}
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Control bar ── */}
            <div className="gs-ctrl-bar">
                <div className="gs-ctrl-group">
                    <SLabel>Aspecto</SLabel>
                    <div className="gs-chips">
                        {ASPECT_RATIOS.filter(a => a.id !== "auto").map(o => (
                            <CtrlChip key={o.id} active={aspect === o.id} onClick={() => setAspect(o.id)}>{o.label}</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <SLabel>Resolución</SLabel>
                    <div className="gs-chips">
                        {RESOLUTIONS.map(r => (
                            <CtrlChip key={r} active={resolution === r} onClick={() => setResolution(r)}>{r}p</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <SLabel>Duración/escena</SLabel>
                    <div className="gs-chips">
                        {HF_SAFE_SECONDS.map(s => (
                            <CtrlChip key={s} active={seconds === s} onClick={() => setSeconds(s)}>{s}s</CtrlChip>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <SLabel>Modelo</SLabel>
                    <select className="gs-select" value={model} onChange={e => setModel(e.target.value)} data-testid="t2v-model">
                        {MODELS.map(m => <option key={m}>{m}</option>)}
                    </select>
                </div>
            </div>

            {/* ── Advanced ── */}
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

            {/* ── Generate ── */}
            <button
                type="button"
                className="gs-generate"
                disabled={!prompts.some(p => p.trim()) || submitting}
                onClick={() => {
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
                }}
                data-testid="t2v-generate"
            >
                <Sparkles size={18} />
                {submitting ? "Generando vídeo…" : "Generar vídeo"}
            </button>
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
