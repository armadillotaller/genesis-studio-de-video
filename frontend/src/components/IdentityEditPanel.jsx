import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import {
    AlertTriangle,
    Brush,
    CheckCircle2,
    Eraser,
    Loader2,
    RotateCcw,
    Shield,
    Sparkles,
    Upload,
} from "lucide-react";
import "./sculptor-lovable.css";

const ZONE_OPTIONS = [
    { id: "face", label: "Solo rostro", denoise: 0.55 },
    { id: "face_hair", label: "Rostro + pelo", denoise: 0.58 },
    { id: "torso", label: "Torso / cuerpo visible", denoise: 0.65 },
    { id: "full_body", label: "Cuerpo completo", denoise: 0.72 },
];

const MASK_FILL = "rgba(255, 45, 45, 0.72)";
const MASK_STROKE = "rgba(255, 220, 80, 0.95)";
const MIN_MASK_PAINTED_PIXELS = 48;
const MIN_MASK_WHITE_PIXELS = 48;

function exportMaskFromOverlay(overlayCanvas) {
    if (!overlayCanvas?.width || !overlayCanvas?.height) {
        return { dataUrl: "", whitePixels: 0 };
    }
    const tmp = document.createElement("canvas");
    tmp.width = overlayCanvas.width;
    tmp.height = overlayCanvas.height;
    const ctx = tmp.getContext("2d");
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, tmp.width, tmp.height);
    const out = ctx.getImageData(0, 0, tmp.width, tmp.height);
    const overlay = overlayCanvas.getContext("2d")?.getImageData(0, 0, overlayCanvas.width, overlayCanvas.height);
    if (!overlay) return { dataUrl: "", whitePixels: 0 };
    let whitePixels = 0;
    for (let i = 0; i < overlay.data.length; i += 4) {
        const a = overlay.data[i + 3];
        if (a < 12) continue;
        if (overlay.data[i] > 80 || overlay.data[i + 1] < 120) {
            out.data[i] = 255;
            out.data[i + 1] = 255;
            out.data[i + 2] = 255;
            out.data[i + 3] = 255;
            whitePixels += 1;
        }
    }
    ctx.putImageData(out, 0, 0);
    return { dataUrl: tmp.toDataURL("image/png"), whitePixels };
}

const PANEL = {
    maxWidth: 920,
    stepGap: "1.25rem",
    cardPad: "1.25rem 1.35rem",
    titleSize: "1.05rem",
    bodySize: "0.95rem",
    stepNumSize: "0.8rem",
};

function StepShell({ step, title, children }) {
    return (
        <section
            className="cf-identity-step"
            style={{
                border: "1px solid var(--border)",
                borderRadius: 14,
                background: "var(--surface-2)",
                padding: PANEL.cardPad,
            }}
        >
            <div style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem", marginBottom: "0.85rem" }}>
                <span
                    style={{
                        flexShrink: 0,
                        fontSize: PANEL.stepNumSize,
                        fontWeight: 700,
                        letterSpacing: "0.06em",
                        textTransform: "uppercase",
                        color: "var(--local)",
                        background: "color-mix(in srgb, var(--local) 14%, var(--surface))",
                        border: "1px solid color-mix(in srgb, var(--local) 35%, var(--border))",
                        borderRadius: 8,
                        padding: "0.35rem 0.55rem",
                    }}
                >
                    Paso {step}
                </span>
                <h2 style={{ margin: 0, fontSize: PANEL.titleSize, fontWeight: 600, color: "var(--text)", lineHeight: 1.35 }}>
                    {title}
                </h2>
            </div>
            {children}
        </section>
    );
}

function UploadThumb({ url, alt }) {
    if (!url) return null;
    return (
        <img
            src={absUrl(url)}
            alt={alt}
            style={{
                width: "100%",
                maxHeight: 140,
                objectFit: "cover",
                borderRadius: 10,
                border: "1px solid var(--border)",
                marginTop: "0.75rem",
            }}
        />
    );
}

export default function IdentityEditPanel({ onError, engineStatus }) {
    const [panelMode, setPanelMode] = useState("face_auto");
    const [baseImage, setBaseImage] = useState(null);
    const [subjectRef, setSubjectRef] = useState(null);
    const [bodyRef, setBodyRef] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [resultUrl, setResultUrl] = useState(null);
    const [jobStatus, setJobStatus] = useState(null);
    const [preview, setPreview] = useState(null);
    const [autoPreview, setAutoPreview] = useState(null);

    const [maskMode, setMaskMode] = useState("face");
    const [identityStrength, setIdentityStrength] = useState(0.85);
    const [denoise, setDenoise] = useState(0.45);
    const [brushSize, setBrushSize] = useState(36);
    const [brushMode, setBrushMode] = useState("paint");
    const [maskPainted, setMaskPainted] = useState(false);
    const [maskExportPreview, setMaskExportPreview] = useState(null);
    const [maskWhitePixels, setMaskWhitePixels] = useState(0);
    const [canvasAspect, setCanvasAspect] = useState("4/3");

    const overlayRef = useRef(null);
    const imgRef = useRef(null);
    const baseFileRef = useRef(null);
    const subjectFileRef = useRef(null);
    const bodyFileRef = useRef(null);
    const drawing = useRef(false);
    const lastPoint = useRef(null);
    const pollRef = useRef(null);

    const displayMaxW = 720;
    const comfyuiReachable = engineStatus?.comfyui_reachable === true;

    useEffect(() => {
        let alive = true;
        api.get("/engine/identity-face-auto-preview")
            .then((r) => { if (alive) setAutoPreview(r.data); })
            .catch(() => { if (alive) setAutoPreview(null); });
        return () => { alive = false; };
    }, []);

    useEffect(() => {
        if (panelMode !== "manual") return undefined;
        let alive = true;
        api.get("/engine/identity-edit-preview", { params: { mask_mode: maskMode } })
            .then((r) => { if (alive) setPreview(r.data); })
            .catch(() => { if (alive) setPreview(null); });
        return () => { alive = false; };
    }, [maskMode, panelMode]);

    useEffect(() => {
        if (panelMode === "face_auto") {
            setDenoise(0.52);
            return;
        }
        const z = ZONE_OPTIONS.find((o) => o.id === maskMode);
        if (z) setDenoise(z.denoise);
    }, [maskMode, panelMode]);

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

    function maskHasPaintedArea() {
        const src = overlayRef.current;
        if (!src?.width || !src?.height) return false;
        const ctx = src.getContext("2d");
        if (!ctx) return false;
        const id = ctx.getImageData(0, 0, src.width, src.height);
        let painted = 0;
        for (let i = 0; i < id.data.length; i += 4) {
            const a = id.data[i + 3];
            if (a < 12) continue;
            if (id.data[i] > 80 || id.data[i + 1] < 120) {
                painted += 1;
                if (painted >= MIN_MASK_PAINTED_PIXELS) return true;
            }
        }
        return false;
    }

    const refreshMaskStatus = useCallback(() => {
        const painted = maskHasPaintedArea();
        setMaskPainted(painted);
        if (!painted) {
            setMaskExportPreview(null);
            setMaskWhitePixels(0);
            return;
        }
        const exported = exportMaskFromOverlay(overlayRef.current);
        if (exported.dataUrl) {
            setMaskExportPreview(exported.dataUrl);
            setMaskWhitePixels(exported.whitePixels || 0);
        }
    }, []);

    const paintDot = useCallback((ctx, x, y, radius, mode) => {
        ctx.globalCompositeOperation = mode === "erase" ? "destination-out" : "source-over";
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        if (mode === "erase") {
            ctx.fill();
            return;
        }
        ctx.fillStyle = MASK_FILL;
        ctx.fill();
        ctx.strokeStyle = MASK_STROKE;
        ctx.lineWidth = Math.max(1.5, radius * 0.12);
        ctx.stroke();
    }, []);

    const drawOnCanvas = useCallback((clientX, clientY) => {
        const canvas = overlayRef.current;
        if (!canvas?.width || !canvas?.height) return;
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        const x = (clientX - rect.left) * scaleX;
        const y = (clientY - rect.top) * scaleY;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        const radius = brushSize * scaleX;
        const lp = lastPoint.current;
        if (lp) {
            const dist = Math.hypot(x - lp.x, y - lp.y);
            const steps = Math.max(1, Math.ceil(dist / Math.max(2, radius * 0.45)));
            for (let i = 0; i <= steps; i += 1) {
                const t = i / steps;
                paintDot(ctx, lp.x + (x - lp.x) * t, lp.y + (y - lp.y) * t, radius, brushMode);
            }
        } else {
            paintDot(ctx, x, y, radius, brushMode);
        }
        lastPoint.current = { x, y };
    }, [brushSize, brushMode, paintDot]);

    const syncCanvasToImage = useCallback(() => {
        const img = imgRef.current;
        const canvas = overlayRef.current;
        if (!img || !canvas) return;
        const w = img.naturalWidth || 640;
        const h = img.naturalHeight || 480;
        canvas.width = w;
        canvas.height = h;
        setCanvasAspect(`${w} / ${h}`);
        const ctx = canvas.getContext("2d");
        ctx?.clearRect(0, 0, w, h);
        setMaskPainted(false);
        setMaskExportPreview(null);
        setMaskWhitePixels(0);
        lastPoint.current = null;
    }, []);

    const onPointerDown = useCallback((e) => {
        e.preventDefault();
        drawing.current = true;
        lastPoint.current = null;
        try {
            e.currentTarget.setPointerCapture(e.pointerId);
        } catch {
            /* ignore */
        }
        drawOnCanvas(e.clientX, e.clientY);
    }, [drawOnCanvas]);

    const onPointerMove = useCallback((e) => {
        if (!drawing.current) return;
        drawOnCanvas(e.clientX, e.clientY);
    }, [drawOnCanvas]);

    const onPointerUp = useCallback((e) => {
        if (!drawing.current) return;
        drawing.current = false;
        lastPoint.current = null;
        refreshMaskStatus();
        try {
            e.currentTarget.releasePointerCapture(e.pointerId);
        } catch {
            /* ignore */
        }
    }, [refreshMaskStatus]);

    function clearMask() {
        const canvas = overlayRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        ctx?.clearRect(0, 0, canvas.width, canvas.height);
        setMaskPainted(false);
        setMaskExportPreview(null);
        setMaskWhitePixels(0);
        lastPoint.current = null;
    }

    function startJobPoll(job) {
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
    }

    async function handleAutoGenerate() {
        if (!baseImage) {
            onError?.("Sube la imagen base antes de cambiar el rostro.");
            return;
        }
        if (!subjectRef) {
            onError?.("Sube una referencia de rostro.");
            return;
        }
        if (!comfyuiReachable) {
            onError?.("ComfyUI local no está activo. Este modo no se envía a cloud.");
            return;
        }
        if (!autoPreview?.workflow_ready) {
            onError?.("Falta workflow identity_face_auto.json.");
            return;
        }
        if (!autoPreview?.faceid_operational) {
            onError?.(autoPreview?.faceid_status?.block_reason || "FaceID fuerte no está operativo.");
            return;
        }

        setSubmitting(true);
        setResultUrl(null);
        setJobStatus(null);
        onError?.(null);

        try {
            const r = await api.post("/generate/identity-face-auto", {
                image_url: baseImage.url,
                face_ref_url: subjectRef.url,
                identity_strength: identityStrength,
                denoise_strength: denoise,
            });
            startJobPoll(r.data);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
            setSubmitting(false);
        }
    }

    async function handleManualGenerate() {
        if (!baseImage) {
            onError?.("Sube la imagen base antes de generar.");
            return;
        }
        if (!subjectRef) {
            onError?.("Sube una referencia de rostro para el modo manual.");
            return;
        }
        if (!comfyuiReachable) {
            onError?.("ComfyUI local no está activo. Este modo no se envía a cloud.");
            return;
        }
        if (!preview?.workflow_ready) {
            onError?.("Falta workflow local identity_edit.json.");
            return;
        }
        if (!maskHasPaintedArea()) {
            onError?.("Pinta primero la zona que quieres modificar.");
            return;
        }
        const exportedMask = exportMaskFromOverlay(overlayRef.current);
        if (!exportedMask.dataUrl || exportedMask.dataUrl.length < 400) {
            onError?.("La máscara es demasiado pequeña. Pinta un poco más.");
            return;
        }
        if ((exportedMask.whitePixels || 0) < MIN_MASK_WHITE_PIXELS) {
            onError?.("La máscara exportada no tiene zona blanca suficiente.");
            return;
        }
        setMaskExportPreview(exportedMask.dataUrl);
        setMaskWhitePixels(exportedMask.whitePixels || 0);
        setSubmitting(true);
        setResultUrl(null);
        setJobStatus(null);
        onError?.(null);

        try {
            const r = await api.post("/generate/identity-edit", {
                image_url: baseImage.url,
                mask_dataurl: exportedMask.dataUrl,
                subject_ref_url: subjectRef?.url || "",
                body_ref_url: "",
                mask_mode: maskMode,
                identity_strength: identityStrength,
                denoise_strength: denoise,
                edit_mode: "manual",
                preserve_pose: true,
                preserve_lighting: true,
                preserve_framing: true,
            });
            startJobPoll(r.data);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
            setSubmitting(false);
        }
    }

    useEffect(() => () => { if (pollRef.current) clearInterval(pollRef.current); }, []);

    const uploadBtnStyle = {
        display: "inline-flex",
        alignItems: "center",
        gap: "0.5rem",
        marginTop: "0.75rem",
        padding: "0.65rem 1.1rem",
        fontSize: "0.95rem",
        fontWeight: 600,
        borderRadius: 10,
        border: "1px solid color-mix(in srgb, var(--local) 40%, var(--border))",
        background: "color-mix(in srgb, var(--local) 10%, var(--surface))",
        color: "var(--text)",
        cursor: uploading ? "wait" : "pointer",
    };

    const statusOkStyle = {
        display: "inline-flex",
        alignItems: "center",
        gap: "0.4rem",
        marginTop: "0.65rem",
        fontSize: "0.9rem",
        fontWeight: 600,
        color: "var(--local)",
    };

    return (
        <div
            className="cf-sculptor-lov sculptor"
            data-testid="identity-edit-panel"
            style={{ maxWidth: PANEL.maxWidth, margin: "0 auto", width: "100%" }}
        >
            <header style={{ marginBottom: "0.5rem" }}>
                <h1 style={{ margin: 0, fontSize: "clamp(1.6rem, 3vw, 2rem)", fontWeight: 600, color: "var(--text)" }}>
                    Cambiar rostro / cuerpo
                </h1>
                <p style={{ margin: "0.65rem 0 0", fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)", maxWidth: 640 }}>
                    Primero cambiar rostro automático. La máscara manual es solo para retoques avanzados.
                </p>
            </header>

            <div
                role="note"
                style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: "0.65rem",
                    marginBottom: "1rem",
                    padding: "0.85rem 1rem",
                    borderRadius: 12,
                    border: "1px solid color-mix(in srgb, var(--warn, #c9a227) 45%, var(--border))",
                    background: "color-mix(in srgb, var(--warn, #c9a227) 12%, var(--surface-2))",
                    fontSize: "0.92rem",
                    lineHeight: 1.55,
                    color: "var(--text-muted)",
                }}
            >
                <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2, color: "var(--warn, #c9a227)" }} />
                <span>
                    <strong style={{ color: "var(--text)" }}>Modo experimental local.</strong>{" "}
                    Puede funcionar con rostros claros y escenas simples, pero no garantiza sustitución perfecta
                    ni consistencia de personaje en varias escenas.
                </span>
            </div>

            <div style={{ display: "grid", gap: "0.75rem", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", marginBottom: "0.5rem" }}>
                <button
                    type="button"
                    onClick={() => setPanelMode("face_auto")}
                    style={{
                        textAlign: "left",
                        padding: "1rem 1.1rem",
                        borderRadius: 12,
                        border: panelMode === "face_auto" ? "2px solid var(--local)" : "1px solid var(--border)",
                        background: panelMode === "face_auto" ? "color-mix(in srgb, var(--local) 14%, var(--surface-2))" : "var(--surface-2)",
                        cursor: "pointer",
                    }}
                >
                    <div style={{ fontWeight: 700, color: "var(--text)", marginBottom: "0.35rem" }}>Cambiar rostro automático</div>
                    <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                        Sube imagen base y referencia de rostro. Génesis detecta la cara y adapta identidad. No hace falta pintar.
                    </div>
                </button>
                <button
                    type="button"
                    onClick={() => setPanelMode("manual")}
                    style={{
                        textAlign: "left",
                        padding: "1rem 1.1rem",
                        borderRadius: 12,
                        border: panelMode === "manual" ? "2px solid var(--local)" : "1px solid var(--border)",
                        background: panelMode === "manual" ? "color-mix(in srgb, var(--local) 14%, var(--surface-2))" : "var(--surface-2)",
                        cursor: "pointer",
                    }}
                >
                    <div style={{ fontWeight: 700, color: "var(--text)", marginBottom: "0.35rem" }}>Manual avanzado</div>
                    <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                        Usa máscara solo para retoques concretos. No recomendado para cambiar una cara completa.
                    </div>
                </button>
            </div>
            <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "0.75rem" }}>
                Rostro + cuerpo: <span style={{ opacity: 0.7 }}>experimental · pendiente workflow real</span>
            </div>

            <div
                style={{
                    display: "flex",
                    gap: "0.65rem",
                    alignItems: "flex-start",
                    padding: "0.85rem 1rem",
                    fontSize: "0.9rem",
                    lineHeight: 1.5,
                    borderRadius: 12,
                    background: "color-mix(in srgb, var(--local) 10%, var(--surface-2))",
                    border: "1px solid var(--border)",
                    color: "var(--text-muted)",
                }}
            >
                <Shield size={18} style={{ color: "var(--local)", flexShrink: 0, marginTop: 2 }} />
                <span>Solo imágenes propias o con consentimiento. <strong style={{ color: "var(--text)" }}>No se envía nada a cloud.</strong></span>
            </div>

            {!comfyuiReachable && (
                <div className="cf-sculptor-alert" role="alert" style={{ fontSize: "0.95rem" }}>
                    <AlertTriangle size={18} />
                    ComfyUI local no está activo. Este modo no se envía a cloud.
                </div>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: PANEL.stepGap }}>
                <StepShell step={1} title="Imagen que quieres modificar">
                    <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                        Sube aquí la foto original. Esta imagen se conserva como base: pose, luz, encuadre y fondo.
                    </p>
                    <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => baseFileRef.current?.click()}>
                        <Upload size={18} />
                        {baseImage ? "Cambiar imagen base" : "Subir imagen base"}
                    </button>
                    <input ref={baseFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setBaseImage)} />
                    {baseImage ? (
                        <>
                            <div style={statusOkStyle}><CheckCircle2 size={16} /> Imagen base cargada</div>
                            <UploadThumb url={baseImage.url} alt="Imagen base" />
                        </>
                    ) : null}
                </StepShell>

                <StepShell step={2} title="Referencia de rostro">
                    <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                        Sube una foto tuya o consentida con la cara que quieres adaptar en la imagen base.
                    </p>
                    <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => subjectFileRef.current?.click()}>
                        <Upload size={18} />
                        {subjectRef ? "Cambiar referencia de rostro" : "Subir referencia de rostro"}
                    </button>
                    <input ref={subjectFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setSubjectRef)} />
                    {subjectRef ? (
                        <>
                            <div style={statusOkStyle}><CheckCircle2 size={16} /> Referencia de rostro cargada</div>
                            <UploadThumb url={subjectRef.url} alt="Referencia de rostro" />
                        </>
                    ) : null}
                </StepShell>

                {panelMode === "face_auto" && (
                    <StepShell step={3} title="Ajustes y motor">
                        <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))" }}>
                            <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem" }}>
                                <span>Intensidad identidad — {identityStrength.toFixed(2)}</span>
                                <input type="range" min={0.3} max={1.2} step={0.05} value={identityStrength}
                                    onChange={(e) => setIdentityStrength(+e.target.value)} />
                            </label>
                            <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem" }}>
                                <span>Fuerza de edición — {denoise.toFixed(2)}</span>
                                <input type="range" min={0.3} max={0.75} step={0.05} value={denoise}
                                    onChange={(e) => setDenoise(+e.target.value)} />
                            </label>
                        </div>
                        <div style={{ marginTop: "0.85rem", fontSize: "0.9rem", lineHeight: 1.6, color: "var(--text-muted)" }}>
                            <div><strong style={{ color: "var(--text)" }}>Workflow:</strong> {autoPreview?.workflow_template || "identity_face_auto.json"}</div>
                            <div><strong style={{ color: "var(--text)" }}>FaceID:</strong> {autoPreview?.faceid_operational ? (autoPreview?.node_used || "IPAdapterFaceID") : "no operativo"}</div>
                            <div><strong style={{ color: "var(--text)" }}>Máscara:</strong> detección automática de rostro</div>
                            <div><strong style={{ color: "var(--text)" }}>Cloud:</strong> <span style={{ color: "var(--err)" }}>nunca</span></div>
                        </div>
                    </StepShell>
                )}

                {panelMode === "manual" && (
                <>
                <StepShell step={3} title="Qué zona quieres cambiar (manual)">
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.85rem" }}>
                        {ZONE_OPTIONS.map((z) => (
                            <button
                                key={z.id}
                                type="button"
                                className={`cf-sculptor-chip ${maskMode === z.id ? "is-active" : ""}`}
                                style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                onClick={() => setMaskMode(z.id)}
                            >
                                {z.label}
                            </button>
                        ))}
                    </div>
                    <p style={{ margin: "0 0 1rem", fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                        Pinta la máscara sobre la zona que quieres modificar. Lo que no pintes se intentará conservar.
                    </p>

                    <div className="cf-sculptor-stage">
                        {baseImage ? (
                            <div
                                className="cf-sculptor-canvas-wrap sculptor__canvas-wrap"
                                style={{ width: "100%", maxWidth: displayMaxW, margin: "0 auto" }}
                                data-testid="identity-edit-canvas-wrap"
                            >
                                <div
                                    className="sculptor__canvas-stack"
                                    style={{ aspectRatio: canvasAspect, minHeight: 280 }}
                                >
                                    <img
                                        ref={imgRef}
                                        src={absUrl(baseImage.url)}
                                        alt="Imagen base para editar"
                                        className="sculptor__img"
                                        draggable={false}
                                        onLoad={syncCanvasToImage}
                                    />
                                    <canvas
                                        ref={overlayRef}
                                        className="sculptor__overlay"
                                        data-testid="identity-edit-mask-canvas"
                                        style={{
                                            cursor: brushMode === "erase" ? "cell" : "crosshair",
                                            touchAction: "none",
                                        }}
                                        onPointerDown={onPointerDown}
                                        onPointerMove={onPointerMove}
                                        onPointerUp={onPointerUp}
                                        onPointerLeave={onPointerUp}
                                        onPointerCancel={onPointerUp}
                                    />
                                </div>
                                <span className="cf-sculptor-viewfinder__badge">
                                    MÁSCARA · {brushSize}px · {brushMode === "paint" ? "Pintando" : "Borrando"}
                                </span>
                            </div>
                        ) : (
                            <div className="cf-sculptor-empty" style={{ fontSize: "0.95rem", padding: "2rem 1rem" }}>
                                Primero sube la imagen base (Paso 1). Después podrás pintar aquí la zona a modificar.
                            </div>
                        )}
                    </div>

                    {baseImage && (
                        <div
                            style={{
                                marginTop: "1rem",
                                padding: "1rem",
                                borderRadius: 12,
                                border: "1px solid var(--border)",
                                background: "var(--surface-3)",
                                display: "flex",
                                flexDirection: "column",
                                gap: "0.85rem",
                            }}
                        >
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem" }}>
                                {[
                                    { id: "paint", label: "Pintar", Icon: Brush },
                                    { id: "erase", label: "Borrar", Icon: Eraser },
                                ].map(({ id, label, Icon }) => {
                                    const active = brushMode === id;
                                    return (
                                        <button
                                            key={id}
                                            type="button"
                                            data-testid={`identity-edit-tool-${id}`}
                                            onClick={() => setBrushMode(id)}
                                            style={{
                                                display: "inline-flex",
                                                alignItems: "center",
                                                gap: "0.45rem",
                                                padding: "0.65rem 1.15rem",
                                                fontSize: "0.95rem",
                                                fontWeight: 700,
                                                borderRadius: 10,
                                                border: active
                                                    ? "2px solid var(--local)"
                                                    : "1px solid var(--border)",
                                                background: active
                                                    ? "color-mix(in srgb, var(--local) 20%, var(--surface))"
                                                    : "var(--surface)",
                                                color: "var(--text)",
                                                cursor: "pointer",
                                            }}
                                        >
                                            <Icon size={18} />
                                            {label}
                                        </button>
                                    );
                                })}
                                <button
                                    type="button"
                                    data-testid="identity-edit-clear-mask"
                                    onClick={clearMask}
                                    style={{
                                        display: "inline-flex",
                                        alignItems: "center",
                                        gap: "0.45rem",
                                        padding: "0.65rem 1.15rem",
                                        fontSize: "0.95rem",
                                        fontWeight: 700,
                                        borderRadius: 10,
                                        border: "1px solid var(--border)",
                                        background: "var(--surface)",
                                        color: "var(--text)",
                                        cursor: "pointer",
                                    }}
                                >
                                    <RotateCcw size={18} />
                                    Limpiar máscara
                                </button>
                            </div>

                            <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.95rem", color: "var(--text)" }}>
                                <span>Tamaño pincel: <strong>{brushSize}px</strong></span>
                                <input
                                    type="range"
                                    min={8}
                                    max={100}
                                    value={brushSize}
                                    onChange={(e) => setBrushSize(+e.target.value)}
                                    data-testid="identity-edit-brush-size"
                                    style={{ width: "100%", maxWidth: 420, height: 8 }}
                                />
                            </label>

                            <div style={{ fontSize: "0.92rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                                <div>
                                    Modo actual:{" "}
                                    <strong style={{ color: "var(--text)" }}>
                                        {brushMode === "paint" ? "Pintando" : "Borrando"}
                                    </strong>
                                </div>
                                <div>
                                    Estado máscara:{" "}
                                    <strong style={{ color: maskPainted ? "var(--local)" : "var(--err)" }}>
                                        {maskPainted ? "Máscara pintada" : "Sin máscara"}
                                    </strong>
                                </div>
                                <div>
                                    Zona a editar (blanco):{" "}
                                    <strong style={{ color: maskWhitePixels >= MIN_MASK_WHITE_PIXELS ? "var(--local)" : "var(--err)" }}>
                                        {maskWhitePixels >= MIN_MASK_WHITE_PIXELS
                                            ? `${maskWhitePixels} px detectados`
                                            : "Zona vacía o demasiado pequeña"}
                                    </strong>
                                </div>
                                {maskExportPreview && (
                                    <div>
                                        <div style={{ marginBottom: "0.35rem", fontWeight: 600, color: "var(--text)" }}>
                                            Vista máscara enviada (blanco = editar)
                                        </div>
                                        <img
                                            src={maskExportPreview}
                                            alt="Máscara exportada"
                                            style={{
                                                maxWidth: 280,
                                                width: "100%",
                                                borderRadius: 8,
                                                border: "1px solid var(--border)",
                                                background: "#111",
                                            }}
                                        />
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </StepShell>

                <StepShell step={4} title="Ajustes manual">
                    <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", marginBottom: "1rem" }}>
                        <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem", color: "var(--text)" }}>
                            <span>Intensidad identidad — {identityStrength.toFixed(2)}</span>
                            <input type="range" min={0.3} max={1.2} step={0.05} value={identityStrength}
                                onChange={(e) => setIdentityStrength(+e.target.value)} />
                        </label>
                        <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem", color: "var(--text)" }}>
                            <span>Fuerza de edición (denoise) — {denoise.toFixed(2)}</span>
                            <input type="range" min={0.25} max={0.9} step={0.05} value={denoise}
                                onChange={(e) => setDenoise(+e.target.value)} />
                        </label>
                    </div>
                    <div style={{ fontSize: "0.9rem", lineHeight: 1.65, color: "var(--text-muted)" }}>
                        <div><strong style={{ color: "var(--text)" }}>Workflow:</strong> {preview?.workflow_template || "identity_edit.json"} (manual)</div>
                        <div><strong style={{ color: "var(--text)" }}>Cloud:</strong> <span style={{ color: "var(--err)" }}>nunca</span></div>
                    </div>
                </StepShell>
                </>
                )}
            </div>

            <button
                type="button"
                className="cf-sculptor-generate"
                disabled={submitting || uploading || !comfyuiReachable || (panelMode === "face_auto" && !autoPreview?.faceid_operational)}
                onClick={panelMode === "face_auto" ? handleAutoGenerate : handleManualGenerate}
                style={{ fontSize: "1.05rem", padding: "0.9rem 1.5rem", marginTop: "0.5rem" }}
                title={!comfyuiReachable ? "ComfyUI local no está activo." : undefined}
            >
                {submitting
                    ? <><Loader2 size={20} className="animate-spin" /> {panelMode === "face_auto" ? "Cambiando rostro…" : "Generando edición manual…"}</>
                    : <><Sparkles size={20} /> {panelMode === "face_auto" ? "Cambiar rostro" : "Generar edición manual"}</>}
            </button>

            {!comfyuiReachable && (
                <p style={{ margin: "0.5rem 0 0", fontSize: "0.9rem", color: "var(--err)", textAlign: "center" }}>
                    ComfyUI local no está activo. Este modo no se envía a cloud.
                </p>
            )}

            {jobStatus && (
                <div style={{ marginTop: "0.75rem", fontSize: "0.9rem", color: "var(--text-muted)" }}>
                    Estado: {jobStatus.status} — {jobStatus.message || ""}
                </div>
            )}
            {(baseImage || resultUrl) && (
                <section style={{ marginTop: "1.25rem" }}>
                    <h3 style={{ margin: "0 0 0.75rem", fontSize: "1.1rem", color: "var(--text)" }}>Comparación</h3>
                    <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))" }}>
                        {baseImage && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Imagen base</div>
                                <img src={absUrl(baseImage.url)} alt="Imagen base" style={{ width: "100%", borderRadius: 10, border: "1px solid var(--border)" }} />
                            </div>
                        )}
                        {maskExportPreview && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Máscara aplicada</div>
                                <img src={maskExportPreview} alt="Máscara" style={{ width: "100%", borderRadius: 10, border: "1px solid var(--border)", background: "#111" }} />
                            </div>
                        )}
                        {resultUrl && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--local)" }}>Resultado generado</div>
                                <img src={resultUrl} alt="Resultado edición identidad" style={{ width: "100%", borderRadius: 10, border: "2px solid var(--local)" }} />
                            </div>
                        )}
                    </div>
                </section>
            )}
        </div>
    );
}
