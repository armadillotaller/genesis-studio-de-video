import { useRef, useState } from "react";
import { api, absUrl } from "../lib/api";
import { Upload, X, Plus, Image as ImageIcon, Wand2, Film, Sparkles, Cpu } from "lucide-react";
import ModelPicker from "./ModelPicker";

const ASPECT_RATIOS = [
    { id: "auto", label: "Auto" },
    { id: "1:1", label: "1:1" },
    { id: "16:9", label: "16:9" },
    { id: "9:16", label: "9:16" },
    { id: "4:3", label: "4:3" },
];

const RESOLUTIONS = [384, 512, 720];
const MODELS = ["OmniVideo", "WanX 2.2", "LTX-Video", "SVD-XT", "AnimateDiff v3"];

function ChipGroup({ value, options, onChange, testid }) {
    return (
        <div className="flex flex-wrap gap-2" data-testid={testid}>
            {options.map((o) => (
                <button
                    key={o.id ?? o}
                    type="button"
                    className={`chip ${value === (o.id ?? o) ? "active" : ""}`}
                    onClick={() => onChange(o.id ?? o)}
                    data-testid={`${testid}-${o.id ?? o}`}
                >
                    {o.label ?? o}
                </button>
            ))}
        </div>
    );
}

export function Img2VidPanel({ onSubmit, submitting }) {
    const [image, setImage] = useState(null); // { url, name }
    const [uploading, setUploading] = useState(false);
    const [prompt, setPrompt] = useState("");
    const [autoPrompt, setAutoPrompt] = useState(false);
    const [resolution, setResolution] = useState(512);
    const [seconds, setSeconds] = useState(3);
    const [scenes, setScenes] = useState(1);
    const [aspect, setAspect] = useState("auto");
    const [model, setModel] = useState("OmniVideo");
    const [loraName, setLoraName] = useState("");
    const [loraStrength, setLoraStrength] = useState(1.0);
    const [unetHigh, setUnetHigh] = useState("");
    const [unetLow, setUnetLow] = useState("");
    const fileRef = useRef();

    async function handleFile(e) {
        const f = e.target.files?.[0];
        if (!f) return;
        setUploading(true);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setImage({ url: r.data.url, name: f.name });
        } finally {
            setUploading(false);
        }
    }

    function submit() {
        if (!image) return;
        onSubmit({
            image_url: image.url,
            prompt,
            auto_prompt: autoPrompt,
            resolution,
            seconds_per_scene: seconds,
            scene_count: scenes,
            aspect_ratio: aspect,
            model,
            lora_name: loraName || undefined,
            lora_strength: loraStrength,
            unet_high: unetHigh || undefined,
            unet_low: unetLow || undefined,
        });
    }

    return (
        <div className="space-y-5" data-testid="i2v-panel">
            <div>
                <div className="label mb-2">Imagen origen</div>
                {image ? (
                    <div className="relative rounded-xl overflow-hidden border-app" style={{ border: "1px solid var(--border)" }}>
                        <img src={absUrl(image.url)} alt="" className="w-full max-h-48 object-cover" />
                        <button
                            className="absolute top-2 right-2 btn btn-ghost"
                            onClick={() => setImage(null)}
                            data-testid="i2v-image-clear"
                            style={{ padding: "0.3rem", background: "rgba(0,0,0,0.6)" }}
                        >
                            <X size={14} />
                        </button>
                    </div>
                ) : (
                    <button
                        type="button"
                        onClick={() => fileRef.current?.click()}
                        className="w-full rounded-xl border-app flex flex-col items-center justify-center gap-2 py-10 transition-colors"
                        style={{ border: "1px dashed var(--border)", background: "var(--surface-2)" }}
                        data-testid="i2v-upload-btn"
                    >
                        <ImageIcon size={22} style={{ color: "var(--text-muted)" }} />
                        <div className="text-xs" style={{ color: "var(--text-muted)" }}>
                            {uploading ? "Subiendo..." : "Click o arrastra una imagen"}
                        </div>
                    </button>
                )}
                <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={handleFile} data-testid="i2v-file-input" />
            </div>

            <div>
                <div className="flex items-center justify-between mb-2">
                    <span className="label">Prompt</span>
                    <button
                        type="button"
                        className={`chip ${autoPrompt ? "active" : ""}`}
                        onClick={() => setAutoPrompt(!autoPrompt)}
                        data-testid="i2v-auto-prompt"
                    >
                        <Wand2 size={11} className="inline mr-1" /> Auto
                    </button>
                </div>
                <textarea
                    className="textarea"
                    placeholder={autoPrompt ? "El motor describirá la imagen automáticamente" : "Describe el movimiento, atmósfera, cámara..."}
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    disabled={autoPrompt}
                    data-testid="i2v-prompt"
                />
            </div>

            <div>
                <div className="label mb-2">Aspect ratio</div>
                <ChipGroup value={aspect} options={ASPECT_RATIOS} onChange={setAspect} testid="i2v-aspect" />
            </div>

            <div className="grid grid-cols-2 gap-4">
                <div>
                    <div className="label mb-2">Resolución</div>
                    <ChipGroup value={resolution} options={RESOLUTIONS.map((r) => ({ id: r, label: `${r}p` }))} onChange={setResolution} testid="i2v-resolution" />
                </div>
                <div>
                    <div className="label mb-2">Modelo</div>
                    <select className="select" value={model} onChange={(e) => setModel(e.target.value)} data-testid="i2v-model">
                        {MODELS.map((m) => <option key={m}>{m}</option>)}
                    </select>
                </div>
            </div>

            <div>
                <div className="flex justify-between mb-1">
                    <span className="label">Duración por escena</span>
                    <span className="font-mono text-xs">{seconds}s</span>
                </div>
                <input type="range" min={2} max={6} value={seconds} onChange={(e) => setSeconds(+e.target.value)} data-testid="i2v-seconds" />
            </div>
            <div>
                <div className="flex justify-between mb-1">
                    <span className="label">Nº de escenas</span>
                    <span className="font-mono text-xs">{scenes}</span>
                </div>
                <input type="range" min={1} max={4} value={scenes} onChange={(e) => setScenes(+e.target.value)} data-testid="i2v-scenes" />
            </div>

            <div>
                <div className="label mb-2">LoRA (opcional)</div>
                <ModelPicker
                    kind="loras"
                    label="LoRAs"
                    icon={Sparkles}
                    value={loraName}
                    strength={loraStrength}
                    onChange={setLoraName}
                    onStrengthChange={setLoraStrength}
                    testid="i2v-lora"
                />
            </div>

            <details className="space-y-2" data-testid="i2v-advanced">
                <summary className="label cursor-pointer select-none">Avanzado · UNet manual</summary>
                <div className="mt-2 space-y-3">
                    <div>
                        <div className="label mb-2">UNet HIGH noise</div>
                        <ModelPicker
                            kind="diffusion_models"
                            label="modelos"
                            icon={Cpu}
                            value={unetHigh}
                            onChange={setUnetHigh}
                            testid="i2v-unet-high"
                        />
                    </div>
                    <div>
                        <div className="label mb-2">UNet LOW noise</div>
                        <ModelPicker
                            kind="diffusion_models"
                            label="modelos"
                            icon={Cpu}
                            value={unetLow}
                            onChange={setUnetLow}
                            testid="i2v-unet-low"
                        />
                    </div>
                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                        Déjalo en Auto para que Génesis elija. Para tu Quadro RTX 4000 (8GB) considera <span className="font-mono">wan2.2_ti2v_5B_fp16</span> en ambos.
                    </p>
                </div>
            </details>

            <button
                className="btn btn-primary w-full"
                disabled={!image || submitting}
                onClick={submit}
                data-testid="i2v-generate"
            >
                {submitting ? "Generando..." : "Generar video"}
            </button>
        </div>
    );
}

export function Text2VidPanel({ onSubmit, submitting }) {
    const [prompts, setPrompts] = useState([""]);
    const [resolution, setResolution] = useState(512);
    const [seconds, setSeconds] = useState(3);
    const [aspect, setAspect] = useState("16:9");
    const [model, setModel] = useState("OmniVideo");
    const [loraName, setLoraName] = useState("");
    const [loraStrength, setLoraStrength] = useState(1.0);
    const [unetHigh, setUnetHigh] = useState("");
    const [unetLow, setUnetLow] = useState("");

    function update(i, v) { const a = [...prompts]; a[i] = v; setPrompts(a); }
    function addScene() { if (prompts.length < 4) setPrompts([...prompts, ""]); }
    function removeScene(i) { setPrompts(prompts.filter((_, k) => k !== i)); }

    return (
        <div className="space-y-5" data-testid="t2v-panel">
            <div>
                <div className="flex justify-between items-center mb-2">
                    <span className="label">Escenas ({prompts.length}/4)</span>
                    <button className="chip" onClick={addScene} disabled={prompts.length >= 4} data-testid="t2v-add-scene">
                        <Plus size={11} className="inline mr-1" /> escena
                    </button>
                </div>
                <div className="space-y-2">
                    {prompts.map((p, i) => (
                        <div key={i} className="relative">
                            <textarea
                                className="textarea"
                                placeholder={`Escena ${i + 1}: describe la acción...`}
                                value={p}
                                onChange={(e) => update(i, e.target.value)}
                                data-testid={`t2v-prompt-${i}`}
                            />
                            {prompts.length > 1 && (
                                <button
                                    className="absolute top-2 right-2 btn btn-ghost"
                                    onClick={() => removeScene(i)}
                                    style={{ padding: "0.25rem" }}
                                    data-testid={`t2v-remove-${i}`}
                                >
                                    <X size={12} />
                                </button>
                            )}
                        </div>
                    ))}
                </div>
            </div>

            <div>
                <div className="label mb-2">Aspect ratio</div>
                <ChipGroup value={aspect} options={ASPECT_RATIOS.filter((a) => a.id !== "auto")} onChange={setAspect} testid="t2v-aspect" />
            </div>

            <div className="grid grid-cols-2 gap-4">
                <div>
                    <div className="label mb-2">Resolución</div>
                    <ChipGroup value={resolution} options={RESOLUTIONS.map((r) => ({ id: r, label: `${r}p` }))} onChange={setResolution} testid="t2v-resolution" />
                </div>
                <div>
                    <div className="label mb-2">Modelo</div>
                    <select className="select" value={model} onChange={(e) => setModel(e.target.value)} data-testid="t2v-model">
                        {MODELS.map((m) => <option key={m}>{m}</option>)}
                    </select>
                </div>
            </div>

            <div>
                <div className="flex justify-between mb-1">
                    <span className="label">Segundos por escena</span>
                    <span className="font-mono text-xs">{seconds}s</span>
                </div>
                <input type="range" min={2} max={5} value={seconds} onChange={(e) => setSeconds(+e.target.value)} data-testid="t2v-seconds" />
            </div>

            <div>
                <div className="label mb-2">LoRA (opcional)</div>
                <ModelPicker
                    kind="loras"
                    label="LoRAs"
                    icon={Sparkles}
                    value={loraName}
                    strength={loraStrength}
                    onChange={setLoraName}
                    onStrengthChange={setLoraStrength}
                    testid="t2v-lora"
                />
            </div>

            <details className="space-y-2" data-testid="t2v-advanced">
                <summary className="label cursor-pointer select-none">Avanzado · UNet manual</summary>
                <div className="mt-2 space-y-3">
                    <div>
                        <div className="label mb-2">UNet HIGH noise</div>
                        <ModelPicker kind="diffusion_models" label="modelos" icon={Cpu} value={unetHigh} onChange={setUnetHigh} testid="t2v-unet-high" />
                    </div>
                    <div>
                        <div className="label mb-2">UNet LOW noise</div>
                        <ModelPicker kind="diffusion_models" label="modelos" icon={Cpu} value={unetLow} onChange={setUnetLow} testid="t2v-unet-low" />
                    </div>
                </div>
            </details>

            <button
                className="btn btn-primary w-full"
                disabled={!prompts.some((p) => p.trim()) || submitting}
                onClick={() => onSubmit({ prompts: prompts.filter((p) => p.trim()), resolution, seconds_per_scene: seconds, scene_count: prompts.length, aspect_ratio: aspect, model, lora_name: loraName || undefined, lora_strength: loraStrength, unet_high: unetHigh || undefined, unet_low: unetLow || undefined })}
                data-testid="t2v-generate"
            >
                {submitting ? "Generando..." : "Generar video"}
            </button>
        </div>
    );
}

export function ExtendPanel({ onSubmit, submitting }) {
    const [video, setVideo] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [prompt, setPrompt] = useState("");
    const [seconds, setSeconds] = useState(3);
    const [model, setModel] = useState("OmniVideo");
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
        } finally { setUploading(false); }
    }

    return (
        <div className="space-y-5" data-testid="extend-panel">
            <div>
                <div className="label mb-2">Video origen</div>
                {video ? (
                    <div className="relative rounded-xl overflow-hidden" style={{ border: "1px solid var(--border)" }}>
                        <video src={absUrl(video.url)} className="w-full max-h-48" controls />
                        <button className="absolute top-2 right-2 btn btn-ghost" onClick={() => setVideo(null)} data-testid="extend-video-clear" style={{ padding: "0.3rem", background: "rgba(0,0,0,0.6)" }}>
                            <X size={14} />
                        </button>
                    </div>
                ) : (
                    <button
                        type="button"
                        onClick={() => fileRef.current?.click()}
                        className="w-full rounded-xl flex flex-col items-center justify-center gap-2 py-10"
                        style={{ border: "1px dashed var(--border)", background: "var(--surface-2)" }}
                        data-testid="extend-upload-btn"
                    >
                        <Film size={22} style={{ color: "var(--text-muted)" }} />
                        <div className="text-xs" style={{ color: "var(--text-muted)" }}>
                            {uploading ? "Subiendo..." : "Sube un MP4 para continuar"}
                        </div>
                    </button>
                )}
                <input ref={fileRef} type="file" accept="video/*" className="hidden" onChange={handleFile} data-testid="extend-file-input" />
            </div>

            <div>
                <div className="label mb-2">Prompt de continuación</div>
                <textarea className="textarea" placeholder="¿Qué pasa después?" value={prompt} onChange={(e) => setPrompt(e.target.value)} data-testid="extend-prompt" />
            </div>

            <div>
                <div className="label mb-2">Modelo</div>
                <select className="select" value={model} onChange={(e) => setModel(e.target.value)} data-testid="extend-model">
                    {MODELS.map((m) => <option key={m}>{m}</option>)}
                </select>
            </div>

            <div>
                <div className="flex justify-between mb-1">
                    <span className="label">Segundos a extender</span>
                    <span className="font-mono text-xs">{seconds}s</span>
                </div>
                <input type="range" min={2} max={6} value={seconds} onChange={(e) => setSeconds(+e.target.value)} data-testid="extend-seconds" />
            </div>

            <button
                className="btn btn-primary w-full"
                disabled={!video || submitting}
                onClick={() => onSubmit({ video_url: video.url, prompt, seconds_per_scene: seconds, model })}
                data-testid="extend-generate"
            >
                {submitting ? "Generando..." : "Extender video"}
            </button>
        </div>
    );
}
