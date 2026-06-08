import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import {
    AlertTriangle,
    Brush,
    Eraser,
    Image as ImageIcon,
    Loader2,
    RotateCcw,
    Shield,
    Sparkles,
    Upload,
    User,
} from "lucide-react";
import "./sculptor-lovable.css";

const ZONE_OPTIONS = [
    { id: "face", label: "Rostro", denoise: 0.45 },
    { id: "face_hair", label: "Rostro + pelo", denoise: 0.5 },
    { id: "torso", label: "Torso / cuerpo visible", denoise: 0.62 },
    { id: "full_body", label: "Cuerpo completo", denoise: 0.7 },
];

export default function IdentityEditPanel({ onError, engineStatus }) {
    const [baseImage, setBaseImage] = useState(null);
    const [subjectRef, setSubjectRef] = useState(null);
    const [bodyRef, setBodyRef] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [resultUrl, setResultUrl] = useState(null);
    const [jobStatus, setJobStatus] = useState(null);
    const [preview, setPreview] = useState(null);

    const [maskMode, setMaskMode] = useState("face");
    const [identityStrength, setIdentityStrength] = useState(0.85);
    const [denoise, setDenoise] = useState(0.45);
    const [brushSize, setBrushSize] = useState(28);
    const [brushMode, setBrushMode] = useState("paint");

    const overlayRef = useRef(null);
    const imgRef = useRef(null);
    const baseFileRef = useRef(null);
    const subjectFileRef = useRef(null);
    const bodyFileRef = useRef(null);
    const drawing = useRef(false);
    const pollRef = useRef(null);

    const canvasW = 640;
    const canvasH = 480;
    const comfyuiReachable = engineStatus?.comfyui_reachable === true;

    useEffect(() => {
        let alive = true;
        api.get("/engine/identity-edit-preview", { params: { mask_mode: maskMode } })
            .then((r) => { if (alive) setPreview(r.data); })
            .catch(() => { if (alive) setPreview(null); });
        return () => { alive = false; };
    }, [maskMode]);

    useEffect(() => {
        const z = ZONE_OPTIONS.find((o) => o.id === maskMode);
        if (z) setDenoise(z.denoise);
    }, [maskMode]);

    async function uploadFile(file, setter) {
        if (!file) return;
        setUploading(true);
        onError?.(null);
        try {
            const fd = new FormData();
            fd.append("file", file);
            const r = await api.post("/upload", fd);
            setter({ url: r.data.url, name: file.name });
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
        }
    }

    const drawOnCanvas = useCallback((clientX, clientY) => {
        const canvas = overlayRef.current;
        if (!canvas) return;
        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        const x = (clientX - rect.left) * scaleX;
        const y = (clientY - rect.top) * scaleY;
        const ctx = canvas.getContext("2d");
        ctx.globalCompositeOperation = brushMode === "erase" ? "destination-out" : "source-over";
        ctx.beginPath();
        ctx.arc(x, y, brushSize * scaleX, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255, 50, 50, 0.55)";
        ctx.fill();
    }, [brushSize, brushMode]);

    function clearMask() {
        const canvas = overlayRef.current;
        if (!canvas) return;
        canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
    }

    function maskHasPaintedArea() {
        const src = overlayRef.current;
        if (!src?.width) return false;
        const id = src.getContext("2d").getImageData(0, 0, src.width, src.height);
        let painted = 0;
        for (let i = 0; i < id.data.length; i += 4) {
            if (id.data[i + 3] < 12) continue;
            if (id.data[i] > 80 || id.data[i + 1] < 120) {
                painted += 1;
                if (painted >= 48) return true;
            }
        }
        return false;
    }

    function getMaskDataUrl() {
        const src = overlayRef.current;
        if (!src) return "";
        const tmp = document.createElement("canvas");
        tmp.width = src.width;
        tmp.height = src.height;
        const ctx = tmp.getContext("2d");
        ctx.fillStyle = "#000000";
        ctx.fillRect(0, 0, tmp.width, tmp.height);
        ctx.globalCompositeOperation = "destination-out";
        ctx.drawImage(src, 0, 0);
        ctx.globalCompositeOperation = "source-over";
        const id = ctx.getImageData(0, 0, tmp.width, tmp.height);
        for (let i = 0; i < id.data.length; i += 4) {
            const isBlack = id.data[i] === 0 && id.data[i + 1] === 0 && id.data[i + 2] === 0;
            if (isBlack) {
                id.data[i] = 0; id.data[i + 1] = 0; id.data[i + 2] = 0; id.data[i + 3] = 255;
            } else {
                id.data[i] = 255; id.data[i + 1] = 255; id.data[i + 2] = 255; id.data[i + 3] = 255;
            }
        }
        ctx.putImageData(id, 0, 0);
        return tmp.toDataURL("image/png");
    }

    async function handleGenerate() {
        if (!baseImage) {
            onError?.("Sube la imagen base (escena a conservar).");
            return;
        }
        if (!subjectRef && !bodyRef) {
            onError?.("Sube referencia de identidad o corporal (propia/consentida).");
            return;
        }
        if (!comfyuiReachable) {
            onError?.("ComfyUI no está activo. Abre Génesis y espera «ComfyUI OK».");
            return;
        }
        if (!preview?.workflow_ready) {
            onError?.("Falta workflow local identity_edit.json. No se enviará a cloud.");
            return;
        }
        if (!maskHasPaintedArea()) {
            onError?.("Pinta la máscara sobre la zona a sustituir (rostro, torso, etc.).");
            return;
        }

        setSubmitting(true);
        setResultUrl(null);
        setJobStatus(null);
        onError?.(null);

        const payload = {
            image_url: baseImage.url,
            mask_dataurl: getMaskDataUrl(),
            subject_ref_url: subjectRef?.url || "",
            body_ref_url: bodyRef?.url || "",
            mask_mode: maskMode,
            identity_strength: identityStrength,
            denoise_strength: denoise,
            preserve_pose: true,
            preserve_lighting: true,
            preserve_framing: true,
        };

        try {
            const r = await api.post("/generate/identity-edit", payload);
            const job = r.data;
            setJobStatus(job);
            pollRef.current = setInterval(async () => {
                try {
                    const pr = await api.get(`/jobs/${job.id}`);
                    setJobStatus(pr.data);
                    if (["completed", "failed"].includes(pr.data.status)) {
                        clearInterval(pollRef.current);
                        pollRef.current = null;
                        setSubmitting(false);
                        const outUrl = pr.data.image_url || pr.data.thumbnail_url || pr.data.video_url;
                        if (pr.data.status === "completed" && outUrl) {
                            setResultUrl(absUrl(outUrl));
                        } else if (pr.data.status === "failed") {
                            onError?.(pr.data.message || pr.data.error || "Generación fallida.");
                        }
                    }
                } catch (pollErr) {
                    console.error("[IDENTITY_EDIT] poll", pollErr);
                }
            }, 1500);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
            setSubmitting(false);
        }
    }

    useEffect(() => () => { if (pollRef.current) clearInterval(pollRef.current); }, []);

    return (
        <div className="cf-sculptor-lov sculptor" data-testid="identity-edit-panel">
            <header className="cf-sculptor-hero">
                <div>
                    <h1 className="cf-sculptor-hero__title">Cambiar rostro / cuerpo</h1>
                    <p className="cf-sculptor-hero__sub">
                        Edición controlada: conserva la imagen base y sustituye solo la zona enmascarada
                        con tu referencia. <strong>Solo local · ComfyUI</strong> — nunca cloud.
                    </p>
                </div>
            </header>

            <div
                className="rounded-lg px-3 py-2 text-[11px] mb-4 flex gap-2 items-start"
                style={{ background: "color-mix(in srgb, var(--local) 12%, var(--surface-2))", border: "1px solid var(--border)" }}
            >
                <Shield size={14} className="shrink-0 mt-0.5" style={{ color: "var(--local)" }} />
                <span>
                    Solo imágenes <strong>propias o consentidas</strong>. No usar con personas reales de internet
                    sin permiso. Uso privado local.
                </span>
            </div>

            {!comfyuiReachable && (
                <div className="cf-sculptor-alert mb-4" role="alert">
                    <AlertTriangle size={14} />
                    ComfyUI local no está activo. Privado local y LoRAs no disponibles. No se enviará a cloud.
                </div>
            )}

            <div className="grid gap-4 md:grid-cols-3 mb-4">
                <div className="cf-sculptor-card">
                    <div className="cf-sculptor-card__label"><ImageIcon size={14} /> Imagen base</div>
                    <button type="button" className="cf-sculptor-upload" onClick={() => baseFileRef.current?.click()}>
                        <Upload size={14} /> {baseImage ? "Cambiar base" : "Subir base"}
                    </button>
                    <input ref={baseFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setBaseImage)} />
                    {baseImage && <div className="text-[10px] opacity-70 truncate">{baseImage.name}</div>}
                </div>
                <div className="cf-sculptor-card">
                    <div className="cf-sculptor-card__label"><User size={14} /> Referencia identidad</div>
                    <button type="button" className="cf-sculptor-upload" onClick={() => subjectFileRef.current?.click()}>
                        <Upload size={14} /> {subjectRef ? "Cambiar ref" : "Subir rostro/identidad"}
                    </button>
                    <input ref={subjectFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setSubjectRef)} />
                </div>
                <div className="cf-sculptor-card">
                    <div className="cf-sculptor-card__label">Referencia corporal (opcional)</div>
                    <button type="button" className="cf-sculptor-upload" onClick={() => bodyFileRef.current?.click()}>
                        <Upload size={14} /> {bodyRef ? "Cambiar cuerpo" : "Subir cuerpo"}
                    </button>
                    <input ref={bodyFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setBodyRef)} />
                </div>
            </div>

            <div className="cf-sculptor-toolbar mb-3">
                <span className="text-[11px] opacity-80">Zona a cambiar:</span>
                {ZONE_OPTIONS.map((z) => (
                    <button
                        key={z.id}
                        type="button"
                        className={`cf-sculptor-chip ${maskMode === z.id ? "is-active" : ""}`}
                        onClick={() => setMaskMode(z.id)}
                    >
                        {z.label}
                    </button>
                ))}
            </div>

            <div className="cf-sculptor-stage mb-4">
                {baseImage ? (
                    <div className="cf-sculptor-canvas-wrap" style={{ width: canvasW, maxWidth: "100%" }}>
                        <img
                            ref={imgRef}
                            src={absUrl(baseImage.url)}
                            alt="Base"
                            className="cf-sculptor-canvas__img"
                            onLoad={() => {
                                const img = imgRef.current;
                                const canvas = overlayRef.current;
                                if (!img || !canvas) return;
                                canvas.width = img.naturalWidth || canvasW;
                                canvas.height = img.naturalHeight || canvasH;
                            }}
                        />
                        <canvas
                            ref={overlayRef}
                            className="cf-sculptor-canvas__overlay"
                            width={canvasW}
                            height={canvasH}
                            onPointerDown={(e) => { drawing.current = true; drawOnCanvas(e.clientX, e.clientY); }}
                            onPointerMove={(e) => { if (drawing.current) drawOnCanvas(e.clientX, e.clientY); }}
                            onPointerUp={() => { drawing.current = false; }}
                            onPointerLeave={() => { drawing.current = false; }}
                        />
                    </div>
                ) : (
                    <div className="cf-sculptor-empty">Sube imagen base y pinta la máscara roja sobre la zona a sustituir.</div>
                )}
            </div>

            <div className="cf-sculptor-toolbar mb-4">
                <button type="button" className={`cf-sculptor-chip ${brushMode === "paint" ? "is-active" : ""}`} onClick={() => setBrushMode("paint")}>
                    <Brush size={12} /> Pintar
                </button>
                <button type="button" className={`cf-sculptor-chip ${brushMode === "erase" ? "is-active" : ""}`} onClick={() => setBrushMode("erase")}>
                    <Eraser size={12} /> Borrar
                </button>
                <button type="button" className="cf-sculptor-chip" onClick={clearMask}><RotateCcw size={12} /> Limpiar máscara</button>
                <label className="text-[10px] flex items-center gap-2">
                    Pincel {brushSize}px
                    <input type="range" min={8} max={80} value={brushSize} onChange={(e) => setBrushSize(+e.target.value)} />
                </label>
            </div>

            <div className="grid gap-3 md:grid-cols-2 mb-4 text-[11px]">
                <label className="flex flex-col gap-1">
                    Intensidad identidad ({identityStrength.toFixed(2)})
                    <input type="range" min={0.3} max={1.2} step={0.05} value={identityStrength}
                        onChange={(e) => setIdentityStrength(+e.target.value)} />
                </label>
                <label className="flex flex-col gap-1">
                    Denoise inpaint ({denoise.toFixed(2)})
                    <input type="range" min={0.25} max={0.9} step={0.05} value={denoise}
                        onChange={(e) => setDenoise(+e.target.value)} />
                </label>
            </div>

            {preview && (
                <div className="cf-sculptor-meta mb-4 text-[11px] space-y-1" style={{ color: "var(--text-muted)" }}>
                    <div>Motor: <span style={{ color: "var(--local)" }}>ComfyUI local · sin cloud</span></div>
                    <div>Workflow: <span style={{ color: "var(--text)" }}>{preview.workflow_template || "—"}</span></div>
                    <div>Checkpoint: <span style={{ color: "var(--text)" }}>{(preview.checkpoint || "auto").replace(/\.safetensors$/i, "")}</span></div>
                    <div>LoRA: <span style={{ color: "var(--text)" }}>{preview.lora_note || preview.lora || "ninguna"}</span></div>
                    {preview.faceid_lora_available ? (
                        <div>FaceID LoRA: <span style={{ color: "var(--text)" }}>{preview.faceid_loras?.[0] || "disponible"}</span></div>
                    ) : (
                        <div
                            className="rounded-md px-2 py-1.5 mt-1"
                            style={{
                                background: "color-mix(in srgb, var(--proc) 10%, var(--surface-2))",
                                color: "var(--text-muted)",
                                border: "1px solid var(--border)",
                            }}
                        >
                            Identidad por IP-Adapter general. FaceID fuerte pendiente.
                        </div>
                    )}
                    {preview.warning && <div className="opacity-90">AVISO: {preview.warning}</div>}
                </div>
            )}

            <button
                type="button"
                className="cf-sculptor-generate"
                disabled={submitting || uploading || !comfyuiReachable}
                onClick={handleGenerate}
            >
                {submitting ? <><Loader2 size={16} className="animate-spin" /> Generando…</> : <><Sparkles size={16} /> Sustituir zona (1 imagen)</>}
            </button>

            {jobStatus && (
                <div className="mt-3 text-[11px] opacity-80">
                    Job {jobStatus.id?.slice(0, 8)}… — {jobStatus.status} — {jobStatus.message || ""}
                </div>
            )}
            {resultUrl && (
                <div className="mt-4">
                    <div className="text-[11px] mb-2 font-medium">Resultado</div>
                    <img src={resultUrl} alt="Resultado edición identidad" className="max-w-full rounded-lg border" style={{ borderColor: "var(--border)" }} />
                </div>
            )}
        </div>
    );
}
