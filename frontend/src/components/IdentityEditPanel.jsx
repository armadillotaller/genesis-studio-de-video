import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import { useImageJobPoll } from "../lib/useImageJobPoll";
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

const MANUAL_ZONE_OPTIONS = [
    { id: "face", label: "Solo rostro", denoise: 0.55 },
    { id: "face_hair", label: "Rostro + pelo", denoise: 0.58 },
];

const ZONE_PART_OPTIONS = [
    { id: "face", label: "Rostro", denoise: 0.55 },
    { id: "chest", label: "Pecho", denoise: 0.60 },
    { id: "torso", label: "Torso", denoise: 0.65 },
    { id: "full_body", label: "Cuerpo completo", denoise: 0.72 },
];

const FACE_SELECTION_OPTIONS = [
    { id: "auto", label: "Automático (recomendado)" },
    { id: "manual_box", label: "Seleccionar cara manualmente" },
];

const ZONE_SELECTION_OPTIONS = [
    { id: "auto", label: "Automático (recomendado)" },
    { id: "manual_assisted", label: "Manual asistido (rectángulo)" },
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

function StepShell({ step, title, children, dropProps }) {
    return (
        <section
            className="cf-identity-step"
            title={dropProps ? "Arrastra una foto aquí o elige archivo" : undefined}
            style={{
                border: "1px solid var(--border)",
                borderRadius: 14,
                background: "var(--surface-2)",
                padding: PANEL.cardPad,
            }}
            {...(dropProps || {})}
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

function UploadThumb({ url, alt, label }) {
    if (!url) return null;
    return (
        <div style={{ marginTop: "0.75rem" }}>
            {label ? (
                <div style={{ fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem", color: "var(--text-muted)" }}>
                    {label}
                </div>
            ) : null}
            <div
                style={{
                    width: "100%",
                    maxHeight: 320,
                    borderRadius: 10,
                    border: "1px solid var(--border)",
                    background: "#111",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    overflow: "hidden",
                }}
            >
                <img
                    src={absUrl(url)}
                    alt={alt}
                    style={{
                        width: "100%",
                        maxHeight: 320,
                        objectFit: "contain",
                        display: "block",
                    }}
                />
            </div>
        </div>
    );
}

const FACE_ENGINE_OPTIONS = [
    { id: "reactor", label: "ReActor Face Swap (recomendado)" },
    { id: "faceid", label: "FaceID experimental" },
];

export default function IdentityEditPanel({ onError, engineStatus }) {
    const [panelMode, setPanelMode] = useState("face_auto");
    const [faceEngine, setFaceEngine] = useState("reactor");
    const [baseImage, setBaseImage] = useState(null);
    const [subjectRef, setSubjectRef] = useState(null);
    const [sourceImage, setSourceImage] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const {
        jobStatus,
        resultUrl,
        setResultUrl,
        beginJob,
        clearJob,
    } = useImageJobPoll({ onError, setSubmitting });
    const [preview, setPreview] = useState(null);
    const [autoPreview, setAutoPreview] = useState(null);
    const [swapPreview, setSwapPreview] = useState(null);
    const [zonePreview, setZonePreview] = useState(null);
    const [bodyPart, setBodyPart] = useState("chest");
    const [selectionMethod, setSelectionMethod] = useState("auto");
    const [zoneMaskPreview, setZoneMaskPreview] = useState(null);
    const [manualRect, setManualRect] = useState(null);
    const [faceSelectionMethod, setFaceSelectionMethod] = useState("auto");
    const [faceTargetBox, setFaceTargetBox] = useState(null);
    const [detectedFaces, setDetectedFaces] = useState([]);
    const [selectedFaceIndex, setSelectedFaceIndex] = useState(0);
    const [faceDetecting, setFaceDetecting] = useState(false);
    const [faceDetectMessage, setFaceDetectMessage] = useState(null);
    const [refineFace, setRefineFace] = useState(false);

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
    const sourceFileRef = useRef(null);
    const drawing = useRef(false);
    const lastPoint = useRef(null);
    const rectStart = useRef(null);

    const displayMaxW = 720;
    const comfyuiReachable = engineStatus?.comfyui_reachable === true;

    useEffect(() => {
        let alive = true;
        api.get("/engine/identity-face-auto-preview")
            .then((r) => { if (alive) setAutoPreview(r.data); })
            .catch(() => { if (alive) setAutoPreview(null); });
        api.get("/engine/identity-face-swap-preview")
            .then((r) => { if (alive) setSwapPreview(r.data); })
            .catch(() => { if (alive) setSwapPreview(null); });
        return () => { alive = false; };
    }, []);

    useEffect(() => {
        if (swapPreview?.reactor_operational) {
            setFaceEngine("reactor");
        } else if (autoPreview?.faceid_operational) {
            setFaceEngine("faceid");
        }
    }, [swapPreview?.reactor_operational, autoPreview?.faceid_operational]);

    useEffect(() => {
        if (panelMode !== "manual") return undefined;
        let alive = true;
        api.get("/engine/identity-edit-preview", { params: { mask_mode: maskMode } })
            .then((r) => { if (alive) setPreview(r.data); })
            .catch(() => { if (alive) setPreview(null); });
        return () => { alive = false; };
    }, [maskMode, panelMode]);

    useEffect(() => {
        if (panelMode !== "zone_replace") return undefined;
        let alive = true;
        api.get("/engine/identity-body-zone-preview", { params: { body_part: bodyPart } })
            .then((r) => { if (alive) setZonePreview(r.data); })
            .catch(() => { if (alive) setZonePreview(null); });
        return () => { alive = false; };
    }, [bodyPart, panelMode]);

    useEffect(() => {
        if (panelMode === "face_auto") {
            setDenoise(0.52);
            return;
        }
        if (panelMode === "zone_replace") {
            const z = ZONE_PART_OPTIONS.find((o) => o.id === bodyPart);
            if (z) setDenoise(z.denoise);
            return;
        }
        const z = MANUAL_ZONE_OPTIONS.find((o) => o.id === maskMode);
        if (z) setDenoise(z.denoise);
    }, [maskMode, bodyPart, panelMode]);

    useEffect(() => {
        if (panelMode === "manual" && !MANUAL_ZONE_OPTIONS.some((z) => z.id === maskMode)) {
            setMaskMode("face");
        }
    }, [panelMode, maskMode]);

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

    const canvasCoords = useCallback((clientX, clientY) => {
        const canvas = overlayRef.current;
        if (!canvas?.width) return null;
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return null;
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        return {
            x: (clientX - rect.left) * scaleX,
            y: (clientY - rect.top) * scaleY,
            w: canvas.width,
            h: canvas.height,
        };
    }, []);

    const drawRectPreview = useCallback((x0, y0, x1, y1, color = "rgba(80, 200, 255, 0.95)") => {
        const canvas = overlayRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const rx = Math.min(x0, x1);
        const ry = Math.min(y0, y1);
        const rw = Math.abs(x1 - x0);
        const rh = Math.abs(y1 - y0);
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.setLineDash([8, 6]);
        ctx.strokeRect(rx, ry, rw, rh);
        ctx.fillStyle = color.replace("0.95", "0.18");
        ctx.fillRect(rx, ry, rw, rh);
    }, []);

    const drawFaceOverlays = useCallback((faces, activeIndex = 0, manualBox = null) => {
        const canvas = overlayRef.current;
        if (!canvas?.width) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const w = canvas.width;
        const h = canvas.height;
        (faces || []).forEach((face, i) => {
            const active = i === activeIndex;
            const color = active ? "rgba(80, 255, 140, 0.95)" : "rgba(255, 200, 80, 0.85)";
            const x = face.x * w;
            const y = face.y * h;
            const rw = face.width * w;
            const rh = face.height * h;
            ctx.strokeStyle = color;
            ctx.lineWidth = active ? 3 : 2;
            ctx.setLineDash(active ? [] : [6, 4]);
            ctx.strokeRect(x, y, rw, rh);
            ctx.fillStyle = color.replace("0.95", "0.15").replace("0.85", "0.12");
            ctx.fillRect(x, y, rw, rh);
        });
        if (manualBox) {
            drawRectPreview(
                manualBox.x * w,
                manualBox.y * h,
                (manualBox.x + manualBox.width) * w,
                (manualBox.y + manualBox.height) * h,
                "rgba(80, 200, 255, 0.95)",
            );
        }
    }, [drawRectPreview]);

    const runFaceDetect = useCallback(async (method = "auto", box = null) => {
        if (!baseImage?.url) return;
        setFaceDetecting(true);
        setFaceDetectMessage(null);
        onError?.(null);
        try {
            const payload = {
                image_url: baseImage.url,
                selection_method: method,
            };
            if (box && method === "manual_box") {
                payload.target_face_box = box;
            }
            const r = await api.post("/engine/identity-face-detect", payload);
            const faces = r.data?.faces || [];
            setDetectedFaces(faces);
            setSelectedFaceIndex(0);
            if (faces.length > 0) {
                setFaceDetectMessage(
                    faces.length === 1
                        ? "Cara detectada automáticamente."
                        : `${faces.length} caras detectadas — elige cuál cambiar.`
                );
                requestAnimationFrame(() => drawFaceOverlays(faces, 0));
            } else if (method === "auto") {
                setFaceDetectMessage("No se detectó cara. Marca la zona con un rectángulo.");
            } else {
                setFaceDetectMessage("No se detectó rostro en la zona marcada. Ajusta el rectángulo.");
            }
        } catch (err) {
            setDetectedFaces([]);
            onError?.(formatAxiosDetail(err));
        } finally {
            setFaceDetecting(false);
        }
    }, [baseImage?.url, drawFaceOverlays, onError]);

    useEffect(() => {
        if (panelMode !== "face_auto" || !baseImage?.url) return undefined;
        setFaceTargetBox(null);
        setDetectedFaces([]);
        setSelectedFaceIndex(0);
        setFaceDetectMessage(null);
        const t = setTimeout(() => { runFaceDetect("auto"); }, 300);
        return () => clearTimeout(t);
    }, [panelMode, baseImage?.url, runFaceDetect]);

    useEffect(() => {
        if (panelMode !== "face_auto") return;
        drawFaceOverlays(detectedFaces, selectedFaceIndex, faceSelectionMethod === "manual_box" ? faceTargetBox : null);
    }, [panelMode, detectedFaces, selectedFaceIndex, faceTargetBox, faceSelectionMethod, drawFaceOverlays]);

    const onPointerDown = useCallback((e) => {
        e.preventDefault();
        if (panelMode === "face_auto" && faceSelectionMethod === "manual_box") {
            const c = canvasCoords(e.clientX, e.clientY);
            if (!c) return;
            drawing.current = true;
            rectStart.current = { x: c.x, y: c.y };
            try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ignore */ }
            drawRectPreview(c.x, c.y, c.x, c.y);
            return;
        }
        if (panelMode === "zone_replace" && selectionMethod === "manual_assisted") {
            const c = canvasCoords(e.clientX, e.clientY);
            if (!c) return;
            drawing.current = true;
            rectStart.current = { x: c.x, y: c.y };
            try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ignore */ }
            drawRectPreview(c.x, c.y, c.x, c.y);
            return;
        }
        drawing.current = true;
        lastPoint.current = null;
        try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* ignore */ }
        drawOnCanvas(e.clientX, e.clientY);
    }, [canvasCoords, drawOnCanvas, drawRectPreview, faceSelectionMethod, panelMode, selectionMethod]);

    const onPointerMove = useCallback((e) => {
        if (!drawing.current) return;
        if (panelMode === "face_auto" && faceSelectionMethod === "manual_box") {
            const c = canvasCoords(e.clientX, e.clientY);
            const s = rectStart.current;
            if (!c || !s) return;
            drawRectPreview(s.x, s.y, c.x, c.y);
            return;
        }
        if (panelMode === "zone_replace" && selectionMethod === "manual_assisted") {
            const c = canvasCoords(e.clientX, e.clientY);
            const s = rectStart.current;
            if (!c || !s) return;
            drawRectPreview(s.x, s.y, c.x, c.y);
            return;
        }
        drawOnCanvas(e.clientX, e.clientY);
    }, [canvasCoords, drawOnCanvas, drawRectPreview, faceSelectionMethod, panelMode, selectionMethod]);

    const onPointerUp = useCallback((e) => {
        if (!drawing.current) return;
        drawing.current = false;
        if (panelMode === "face_auto" && faceSelectionMethod === "manual_box") {
            const c = canvasCoords(e.clientX, e.clientY);
            const s = rectStart.current;
            rectStart.current = null;
            if (c && s) {
                const x0 = Math.min(s.x, c.x) / c.w;
                const y0 = Math.min(s.y, c.y) / c.h;
                const x1 = Math.max(s.x, c.x) / c.w;
                const y1 = Math.max(s.y, c.y) / c.h;
                if ((x1 - x0) * (y1 - y0) > 0.005) {
                    const box = { x: x0, y: y0, width: x1 - x0, height: y1 - y0 };
                    setFaceTargetBox(box);
                    runFaceDetect("manual_box", box);
                }
            }
            return;
        }
        if (panelMode === "zone_replace" && selectionMethod === "manual_assisted") {
            const c = canvasCoords(e.clientX, e.clientY);
            const s = rectStart.current;
            rectStart.current = null;
            if (c && s) {
                const x0 = Math.min(s.x, c.x) / c.w;
                const y0 = Math.min(s.y, c.y) / c.h;
                const x1 = Math.max(s.x, c.x) / c.w;
                const y1 = Math.max(s.y, c.y) / c.h;
                if ((x1 - x0) * (y1 - y0) > 0.01) {
                    setManualRect({ x: x0, y: y0, width: x1 - x0, height: y1 - y0 });
                }
            }
        } else {
            lastPoint.current = null;
            refreshMaskStatus();
        }
        try { e.currentTarget.releasePointerCapture(e.pointerId); } catch { /* ignore */ }
    }, [canvasCoords, faceSelectionMethod, panelMode, refreshMaskStatus, runFaceDetect, selectionMethod]);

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
        beginJob(job);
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
        if (faceEngine === "reactor") {
            if (!swapPreview?.workflow_ready) {
                onError?.("Falta workflow identity_face_reactor.json.");
                return;
            }
            if (!swapPreview?.reactor_operational) {
                onError?.(
                    swapPreview?.install_hint
                    || swapPreview?.reactor_status?.block_reason
                    || "ReActor no está instalado. Instálalo para cambio de rostro fuerte."
                );
                return;
            }
            if (refineFace && !swapPreview?.reactor_refine_available) {
                onError?.("Refinado de rostro no disponible. Faltan modelos CodeFormer/GFPGAN en ComfyUI.");
                return;
            }
        } else if (!autoPreview?.workflow_ready) {
            onError?.("Falta workflow identity_face_auto.json.");
            return;
        } else if (!autoPreview?.faceid_operational) {
            onError?.(autoPreview?.faceid_status?.block_reason || "FaceID fuerte no está operativo.");
            return;
        }
        if (faceSelectionMethod === "manual_box" && !faceTargetBox && detectedFaces.length < 1) {
            onError?.("Marca la cara destino con un rectángulo o usa detección automática.");
            return;
        }
        if (faceSelectionMethod === "auto" && detectedFaces.length < 1) {
            onError?.("No se detectó cara en la imagen base. Marca la zona manualmente o sube otra foto.");
            return;
        }

        setSubmitting(true);
        setResultUrl(null);
        clearJob();
        onError?.(null);

        try {
            const endpoint = faceEngine === "reactor"
                ? "/generate/identity-face-swap"
                : "/generate/identity-face-auto";
            const basePayload = {
                image_url: baseImage.url,
                face_ref_url: subjectRef.url,
                selection_method: faceSelectionMethod,
                input_faces_index: String(selectedFaceIndex),
                refine_face: faceEngine === "reactor" ? refineFace : false,
            };
            if (faceSelectionMethod === "manual_box" && faceTargetBox) {
                basePayload.target_face_box = faceTargetBox;
            }
            const payload = faceEngine === "reactor"
                ? basePayload
                : {
                    ...basePayload,
                    identity_strength: identityStrength,
                    denoise_strength: denoise,
                };
            const r = await api.post(endpoint, payload);
            startJobPoll(r.data);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
            setSubmitting(false);
        }
    }

    async function previewZoneMask() {
        if (!baseImage) {
            onError?.("Sube la imagen base para previsualizar la zona.");
            return;
        }
        onError?.(null);
        try {
            const payload = {
                image_url: baseImage.url,
                body_part: bodyPart,
                selection_method: selectionMethod,
            };
            if (selectionMethod === "manual_assisted" && manualRect) {
                payload.manual_rect = manualRect;
            }
            const r = await api.post("/engine/identity-body-zone-mask-preview", payload);
            setZoneMaskPreview(r.data);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        }
    }

    async function handleZoneReplace() {
        if (!baseImage) {
            onError?.("Sube la imagen base.");
            return;
        }
        if (!sourceImage) {
            onError?.("Sube la imagen fuente de la zona.");
            return;
        }
        if (!comfyuiReachable) {
            onError?.("ComfyUI local no está activo. Este modo no se envía a cloud.");
            return;
        }
        if (!zonePreview?.body_zone_operational) {
            onError?.(zonePreview?.body_zone_status?.block_reason || "Modo no operativo.");
            return;
        }
        if (selectionMethod === "manual_assisted" && !manualRect) {
            onError?.("Dibuja un rectángulo en la imagen base o usa selección automática.");
            return;
        }
        setSubmitting(true);
        setResultUrl(null);
        clearJob();
        onError?.(null);

        try {
            const payload = {
                image_url: baseImage.url,
                source_image_url: sourceImage.url,
                body_part: bodyPart,
                selection_method: selectionMethod,
                composition_strength: identityStrength,
                denoise_strength: denoise,
            };
            if (selectionMethod === "manual_assisted" && manualRect) {
                payload.manual_rect = manualRect;
            }
            const r = await api.post("/generate/identity-body-zone-replace", payload);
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
        clearJob();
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
                edit_mode: "manual_advanced",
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
                    Tres modos separados: rostro automático, cuerpo experimental y retoques manuales. Sin mezclar referencia facial con cuerpo.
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
                    <strong style={{ color: "var(--text)" }}>Motor local.</strong>{" "}
                    {swapPreview?.reactor_operational
                        ? "ReActor Face Swap recomendado para cambio de rostro fuerte."
                        : "ReActor no está instalado. Instálalo para cambio de rostro fuerte, o usa FaceID experimental."}
                </span>
            </div>

            <div style={{ display: "grid", gap: "0.75rem", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", marginBottom: "0.5rem" }}>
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
                        Sube imagen base y referencia de rostro. No hace falta pintar.
                    </div>
                </button>
                <button
                    type="button"
                    onClick={() => setPanelMode("zone_replace")}
                    style={{
                        textAlign: "left",
                        padding: "1rem 1.1rem",
                        borderRadius: 12,
                        border: panelMode === "zone_replace" ? "2px solid var(--warn, #c9a227)" : "1px solid var(--border)",
                        background: panelMode === "zone_replace" ? "color-mix(in srgb, var(--warn, #c9a227) 12%, var(--surface-2))" : "var(--surface-2)",
                        cursor: "pointer",
                    }}
                >
                    <div style={{ fontWeight: 700, color: "var(--text)", marginBottom: "0.35rem" }}>Reemplazar zona corporal</div>
                    <div style={{ fontSize: "0.9rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                        Transfiere una zona desde imagen fuente a la base. Selección automática por defecto.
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
                        Retoques con máscara. No recomendado para cambio completo de identidad.
                    </div>
                </button>
            </div>

            {panelMode === "zone_replace" && (
                <div
                    role="note"
                    style={{
                        marginBottom: "0.75rem",
                        padding: "0.75rem 1rem",
                        borderRadius: 10,
                        border: "1px solid color-mix(in srgb, var(--warn, #c9a227) 40%, var(--border))",
                        background: "color-mix(in srgb, var(--warn, #c9a227) 10%, var(--surface-2))",
                        fontSize: "0.9rem",
                        color: "var(--text-muted)",
                    }}
                >
                    <strong style={{ color: "var(--text)" }}>Modo experimental.</strong> Puede requerir retoques. No mezcla con cambio de rostro automático.
                </div>
            )}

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
                <StepShell
                    step={1}
                    title="Imagen base (la foto que quieres modificar)"
                    dropProps={photoDropProps({
                        disabled: uploading,
                        onFiles: (files) => uploadFile(files[0], setBaseImage),
                        onReject: () => onError?.("Suelta una fotografía (JPG, PNG o WebP)."),
                    })}
                >
                    <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                        Sube aquí la foto original. Esta imagen se conserva como base: pose, luz, encuadre y fondo.
                        {panelMode === "face_auto" ? " Se muestra completa para que veas dónde está la cara." : ""}
                    </p>
                    <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => baseFileRef.current?.click()}>
                        <Upload size={18} />
                        {baseImage ? "Cambiar imagen base" : "Elegir imagen base"}
                    </button>
                    <p style={{ margin: "0.35rem 0 0", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                        Arrastra la foto a este recuadro o pulsa el botón.
                    </p>
                    <input ref={baseFileRef} type="file" accept="image/*" hidden
                        onChange={(e) => uploadFile(e.target.files?.[0], setBaseImage)} />
                    {baseImage ? (
                        <>
                            <div style={statusOkStyle}><CheckCircle2 size={16} /> Imagen base cargada</div>
                            <UploadThumb url={baseImage.url} alt="Imagen base" label="Vista previa — imagen base completa" />
                        </>
                    ) : null}
                </StepShell>

                {panelMode === "face_auto" && (
                    <StepShell
                        step={2}
                        title="Rostro de referencia (la cara que quieres aplicar)"
                        dropProps={photoDropProps({
                            disabled: uploading,
                            onFiles: (files) => uploadFile(files[0], setSubjectRef),
                            onReject: () => onError?.("Suelta una fotografía (JPG, PNG o WebP)."),
                        })}
                    >
                        <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                            Sube una foto con la cara que quieres aplicar en la imagen base. No hace falta pintar ni recortar al milímetro.
                        </p>
                        <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => subjectFileRef.current?.click()}>
                            <Upload size={18} />
                            {subjectRef ? "Cambiar referencia de rostro" : "Elegir referencia de rostro"}
                        </button>
                        <p style={{ margin: "0.35rem 0 0", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                            Arrastra la foto a este recuadro o pulsa el botón.
                        </p>
                        <input ref={subjectFileRef} type="file" accept="image/*" hidden
                            onChange={(e) => uploadFile(e.target.files?.[0], setSubjectRef)} />
                        {subjectRef ? (
                            <>
                                <div style={statusOkStyle}><CheckCircle2 size={16} /> Referencia de rostro cargada</div>
                                <UploadThumb url={subjectRef.url} alt="Referencia de rostro" label="Vista previa — rostro de referencia" />
                            </>
                        ) : null}
                    </StepShell>
                )}

                {panelMode === "zone_replace" && (
                    <StepShell
                        step={2}
                        title="Imagen fuente (zona a tomar)"
                        dropProps={photoDropProps({
                            disabled: uploading,
                            onFiles: (files) => uploadFile(files[0], setSourceImage),
                            onReject: () => onError?.("Suelta una fotografía (JPG, PNG o WebP)."),
                        })}
                    >
                        <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                            Foto de la que se extrae la zona (pecho, torso, etc.). No es la imagen que se modifica.
                        </p>
                        <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => sourceFileRef.current?.click()}>
                            <Upload size={18} />
                            {sourceImage ? "Cambiar imagen fuente" : "Elegir imagen fuente"}
                        </button>
                        <p style={{ margin: "0.35rem 0 0", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                            Arrastra la foto a este recuadro o pulsa el botón.
                        </p>
                        <input ref={sourceFileRef} type="file" accept="image/*" hidden
                            onChange={(e) => uploadFile(e.target.files?.[0], setSourceImage)} />
                        {sourceImage ? (
                            <>
                                <div style={statusOkStyle}><CheckCircle2 size={16} /> Imagen fuente cargada</div>
                                <UploadThumb url={sourceImage.url} alt="Imagen fuente" />
                            </>
                        ) : null}
                    </StepShell>
                )}

                {panelMode === "manual" && (
                    <StepShell
                        step={2}
                        title="Referencia de rostro (retoque)"
                        dropProps={photoDropProps({
                            disabled: uploading,
                            onFiles: (files) => uploadFile(files[0], setSubjectRef),
                            onReject: () => onError?.("Suelta una fotografía (JPG, PNG o WebP)."),
                        })}
                    >
                        <p style={{ margin: 0, fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                            Solo para retoques faciales en zona enmascarada. No para cuerpo completo.
                        </p>
                        <button type="button" style={uploadBtnStyle} disabled={uploading} onClick={() => subjectFileRef.current?.click()}>
                            <Upload size={18} />
                            {subjectRef ? "Cambiar referencia de rostro" : "Elegir referencia de rostro"}
                        </button>
                        <p style={{ margin: "0.35rem 0 0", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                            Arrastra la foto a este recuadro o pulsa el botón.
                        </p>
                        <input ref={subjectFileRef} type="file" accept="image/*" hidden
                            onChange={(e) => uploadFile(e.target.files?.[0], setSubjectRef)} />
                        {subjectRef ? (
                            <>
                                <div style={statusOkStyle}><CheckCircle2 size={16} /> Referencia de rostro cargada</div>
                                <UploadThumb url={subjectRef.url} alt="Referencia de rostro" label="Vista previa — referencia facial" />
                            </>
                        ) : null}
                    </StepShell>
                )}

                {panelMode === "face_auto" && (
                    <StepShell step={3} title="Cara destino en la imagen base">
                        <p style={{ margin: "0 0 0.85rem", fontSize: PANEL.bodySize, lineHeight: 1.6, color: "var(--text-muted)" }}>
                            El sistema intentará detectar la cara de la imagen base automáticamente.
                            Si no acierta, marca la cara con un rectángulo. No hace falta pintar ni recortar al milímetro.
                        </p>
                        <div style={{ marginBottom: "0.85rem" }}>
                            <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>
                                Método de selección
                            </div>
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                                {FACE_SELECTION_OPTIONS.map((opt) => (
                                    <button
                                        key={opt.id}
                                        type="button"
                                        className={`cf-sculptor-chip ${faceSelectionMethod === opt.id ? "is-active" : ""}`}
                                        style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                        onClick={() => {
                                            setFaceSelectionMethod(opt.id);
                                            setFaceTargetBox(null);
                                            if (opt.id === "auto") runFaceDetect("auto");
                                        }}
                                    >
                                        {opt.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        {baseImage && (
                            <div className="cf-sculptor-stage" style={{ marginBottom: "1rem" }}>
                                <div className="cf-sculptor-canvas-wrap sculptor__canvas-wrap" style={{ maxWidth: displayMaxW, margin: "0 auto" }}>
                                    <div className="sculptor__canvas-stack" style={{ aspectRatio: canvasAspect, minHeight: 280, background: "#111" }}>
                                        <img
                                            ref={imgRef}
                                            src={absUrl(baseImage.url)}
                                            alt="Imagen base — selección de cara"
                                            className="sculptor__img"
                                            draggable={false}
                                            onLoad={syncCanvasToImage}
                                        />
                                        <canvas
                                            ref={overlayRef}
                                            className="sculptor__overlay"
                                            style={{
                                                cursor: faceSelectionMethod === "manual_box" ? "crosshair" : "default",
                                                touchAction: "none",
                                                pointerEvents: faceSelectionMethod === "manual_box" ? "auto" : "none",
                                            }}
                                            onPointerDown={onPointerDown}
                                            onPointerMove={onPointerMove}
                                            onPointerUp={onPointerUp}
                                            onPointerLeave={onPointerUp}
                                        />
                                    </div>
                                    <span className="cf-sculptor-viewfinder__badge">
                                        {faceSelectionMethod === "manual_box" ? "MARCA LA CARA — rectángulo" : "DETECCIÓN AUTOMÁTICA"}
                                    </span>
                                </div>
                            </div>
                        )}
                        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem", marginBottom: "0.85rem" }}>
                            <button
                                type="button"
                                style={uploadBtnStyle}
                                disabled={!baseImage || faceDetecting}
                                onClick={() => runFaceDetect("auto")}
                            >
                                {faceDetecting ? <Loader2 size={16} className="animate-spin" /> : null}
                                Detectar cara automáticamente
                            </button>
                            <button
                                type="button"
                                style={uploadBtnStyle}
                                disabled={!baseImage}
                                onClick={() => {
                                    setFaceSelectionMethod("manual_box");
                                    setFaceTargetBox(null);
                                    setDetectedFaces([]);
                                    setFaceDetectMessage("Dibuja un rectángulo sobre la cara en la imagen.");
                                    const canvas = overlayRef.current;
                                    canvas?.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);
                                }}
                            >
                                Seleccionar cara manualmente
                            </button>
                            <button
                                type="button"
                                style={uploadBtnStyle}
                                disabled={!baseImage}
                                onClick={() => {
                                    setFaceTargetBox(null);
                                    setDetectedFaces([]);
                                    setSelectedFaceIndex(0);
                                    setFaceSelectionMethod("auto");
                                    setFaceDetectMessage(null);
                                    const canvas = overlayRef.current;
                                    canvas?.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);
                                    runFaceDetect("auto");
                                }}
                            >
                                Borrar selección
                            </button>
                        </div>
                        {detectedFaces.length > 1 && (
                            <div style={{ marginBottom: "0.85rem" }}>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>
                                    Varias caras detectadas — elige cuál cambiar
                                </div>
                                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                                    {detectedFaces.map((face, i) => (
                                        <button
                                            key={face.index ?? i}
                                            type="button"
                                            className={`cf-sculptor-chip ${selectedFaceIndex === i ? "is-active" : ""}`}
                                            style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                            onClick={() => setSelectedFaceIndex(i)}
                                        >
                                            Cara {i + 1}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}
                        {faceDetectMessage && (
                            <p style={{ margin: 0, fontSize: "0.9rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                                {faceDetectMessage}
                            </p>
                        )}
                    </StepShell>
                )}

                {panelMode === "face_auto" && (
                    <StepShell step={4} title="Motor de rostro">
                        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "1rem" }}>
                            {FACE_ENGINE_OPTIONS.map((opt) => (
                                <button
                                    key={opt.id}
                                    type="button"
                                    className={`cf-sculptor-chip ${faceEngine === opt.id ? "is-active" : ""}`}
                                    style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                    onClick={() => setFaceEngine(opt.id)}
                                >
                                    {opt.label}
                                </button>
                            ))}
                        </div>
                        {faceEngine === "faceid" && (
                            <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", marginBottom: "1rem" }}>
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
                        )}
                        {faceEngine === "reactor" && (
                            <label
                                style={{
                                    display: "flex",
                                    alignItems: "flex-start",
                                    gap: "0.65rem",
                                    marginBottom: "1rem",
                                    padding: "0.85rem 1rem",
                                    borderRadius: 10,
                                    border: "1px solid var(--border)",
                                    background: "var(--surface-3)",
                                    cursor: swapPreview?.reactor_refine_available ? "pointer" : "not-allowed",
                                    opacity: swapPreview?.reactor_refine_available ? 1 : 0.65,
                                }}
                            >
                                <input
                                    type="checkbox"
                                    checked={refineFace}
                                    disabled={!swapPreview?.reactor_refine_available}
                                    onChange={(e) => setRefineFace(e.target.checked)}
                                    style={{ marginTop: 3 }}
                                />
                                <span style={{ fontSize: "0.92rem", lineHeight: 1.55, color: "var(--text-muted)" }}>
                                    <strong style={{ color: "var(--text)" }}>Refinar rostro después del cambio</strong>
                                    <br />
                                    Mejora bordes y detalle facial. Puede cambiar ligeramente la textura.
                                    {swapPreview?.face_restore_model_default ? (
                                        <> Modelo: {swapPreview.face_restore_model_default}.</>
                                    ) : null}
                                </span>
                            </label>
                        )}
                        <div style={{ fontSize: "0.9rem", lineHeight: 1.6, color: "var(--text-muted)" }}>
                            <div>
                                <strong style={{ color: "var(--text)" }}>Motor:</strong>{" "}
                                {faceEngine === "reactor"
                                    ? (swapPreview?.reactor_operational ? "ReActor" : "ReActor (no instalado)")
                                    : (autoPreview?.faceid_operational ? "FaceID" : "FaceID (no operativo)")}
                            </div>
                            <div>
                                <strong style={{ color: "var(--text)" }}>ComfyUI local:</strong>{" "}
                                {comfyuiReachable ? "OK" : "OFF"}
                            </div>
                            <div>
                                <strong style={{ color: "var(--text)" }}>Workflow:</strong>{" "}
                                {faceEngine === "reactor"
                                    ? (refineFace && swapPreview?.refine_workflow_template
                                        ? swapPreview.refine_workflow_template
                                        : (swapPreview?.workflow_template || "identity_face_reactor.json"))
                                    : (autoPreview?.workflow_template || "identity_face_auto.json")}
                            </div>
                            <div><strong style={{ color: "var(--text)" }}>Máscara:</strong> no obligatoria</div>
                            <div><strong style={{ color: "var(--text)" }}>Cloud:</strong> <span style={{ color: "var(--err)" }}>nunca</span></div>
                            {faceEngine === "reactor" && !swapPreview?.reactor_operational && (
                                <div style={{ marginTop: "0.5rem", color: "var(--warn, #c9a227)" }}>
                                    {swapPreview?.install_hint || "ReActor no está instalado. Instálalo para cambio de rostro fuerte."}
                                </div>
                            )}
                        </div>
                    </StepShell>
                )}

                {panelMode === "zone_replace" && (
                    <StepShell step={3} title="Parte y selección de zona">
                        <p style={{ margin: "0 0 0.85rem", fontSize: PANEL.bodySize, color: "var(--text-muted)" }}>
                            <strong style={{ color: "var(--text)" }}>Imagen base</strong> = la que se modifica.{" "}
                            <strong style={{ color: "var(--text)" }}>Imagen fuente</strong> = de donde se toma la zona.
                        </p>
                        <div style={{ marginBottom: "0.85rem" }}>
                            <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Parte a reemplazar</div>
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                                {ZONE_PART_OPTIONS.map((z) => (
                                    <button
                                        key={z.id}
                                        type="button"
                                        className={`cf-sculptor-chip ${bodyPart === z.id ? "is-active" : ""}`}
                                        style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                        onClick={() => { setBodyPart(z.id); setZoneMaskPreview(null); }}
                                    >
                                        {z.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div style={{ marginBottom: "1rem" }}>
                            <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Método de selección</div>
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                                {ZONE_SELECTION_OPTIONS.map((opt) => (
                                    <button
                                        key={opt.id}
                                        type="button"
                                        className={`cf-sculptor-chip ${selectionMethod === opt.id ? "is-active" : ""}`}
                                        style={{ fontSize: "0.9rem", padding: "0.5rem 0.85rem" }}
                                        onClick={() => { setSelectionMethod(opt.id); setManualRect(null); }}
                                    >
                                        {opt.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        {baseImage && selectionMethod === "manual_assisted" && (
                            <div className="cf-sculptor-stage" style={{ marginBottom: "1rem" }}>
                                <div className="cf-sculptor-canvas-wrap sculptor__canvas-wrap" style={{ maxWidth: displayMaxW, margin: "0 auto" }}>
                                    <div className="sculptor__canvas-stack" style={{ aspectRatio: canvasAspect, minHeight: 240 }}>
                                        <img ref={imgRef} src={absUrl(baseImage.url)} alt="Base" className="sculptor__img" draggable={false} onLoad={syncCanvasToImage} />
                                        <canvas
                                            ref={overlayRef}
                                            className="sculptor__overlay"
                                            style={{ cursor: "crosshair", touchAction: "none" }}
                                            onPointerDown={onPointerDown}
                                            onPointerMove={onPointerMove}
                                            onPointerUp={onPointerUp}
                                            onPointerLeave={onPointerUp}
                                        />
                                    </div>
                                    <span className="cf-sculptor-viewfinder__badge">RECTÁNGULO en imagen base</span>
                                </div>
                            </div>
                        )}
                        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem", marginBottom: "1rem" }}>
                            <button type="button" style={uploadBtnStyle} disabled={!baseImage} onClick={previewZoneMask}>
                                Previsualizar máscara auto
                            </button>
                        </div>
                        {zoneMaskPreview?.mask_dataurl && (
                            <div style={{ marginBottom: "1rem" }}>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.35rem" }}>Máscara detectada (zona en base)</div>
                                <img src={zoneMaskPreview.mask_dataurl} alt="Máscara zona" style={{ maxWidth: 280, borderRadius: 8, border: "1px solid var(--border)" }} />
                            </div>
                        )}
                        <div style={{ fontSize: "0.9rem", lineHeight: 1.6, color: "var(--text-muted)" }}>
                            <div><strong style={{ color: "var(--text)" }}>Workflow:</strong> {zonePreview?.workflow_template || "identity_body_zone_replace.json"}</div>
                            <div><strong style={{ color: "var(--text)" }}>Cloud:</strong> <span style={{ color: "var(--err)" }}>nunca</span></div>
                        </div>
                    </StepShell>
                )}

                {panelMode === "zone_replace" && (
                    <StepShell step={4} title="Integración">
                        <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))" }}>
                            <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem" }}>
                                <span>Composición zona — {identityStrength.toFixed(2)}</span>
                                <input type="range" min={0.3} max={1.0} step={0.05} value={identityStrength}
                                    onChange={(e) => setIdentityStrength(+e.target.value)} />
                            </label>
                            <label style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.95rem" }}>
                                <span>Fuerza inpaint — {denoise.toFixed(2)}</span>
                                <input type="range" min={0.4} max={0.85} step={0.05} value={denoise}
                                    onChange={(e) => setDenoise(+e.target.value)} />
                            </label>
                        </div>
                    </StepShell>
                )}

                {panelMode === "manual" && (
                <>
                <StepShell step={3} title="Zona facial y máscara (manual)">
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.85rem" }}>
                        {MANUAL_ZONE_OPTIONS.map((z) => (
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
                disabled={
                    submitting
                    || uploading
                    || !comfyuiReachable
                    || (panelMode === "face_auto" && faceEngine === "reactor" && !swapPreview?.reactor_operational)
                    || (panelMode === "face_auto" && faceEngine === "faceid" && !autoPreview?.faceid_operational)
                    || (panelMode === "zone_replace" && !zonePreview?.body_zone_operational)
                }
                onClick={
                    panelMode === "face_auto"
                        ? handleAutoGenerate
                        : panelMode === "zone_replace"
                            ? handleZoneReplace
                            : handleManualGenerate
                }
                style={{ fontSize: "1.05rem", padding: "0.9rem 1.5rem", marginTop: "0.5rem" }}
                title={!comfyuiReachable ? "ComfyUI local no está activo." : undefined}
            >
                {submitting
                    ? <><Loader2 size={20} className="animate-spin" /> {
                        panelMode === "face_auto" ? "Cambiando rostro…"
                            : panelMode === "zone_replace" ? "Reemplazando zona…"
                                : "Generando retoque manual…"
                    }</>
                    : <><Sparkles size={20} /> {
                        panelMode === "face_auto" ? "Cambiar rostro"
                            : panelMode === "zone_replace" ? "Reemplazar zona"
                                : "Generar retoque manual"
                    }</>}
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
                                <img src={absUrl(baseImage.url)} alt="Imagen base" style={{ width: "100%", maxHeight: 320, objectFit: "contain", background: "#111", borderRadius: 10, border: "1px solid var(--border)" }} />
                            </div>
                        )}
                        {maskExportPreview && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Máscara aplicada</div>
                                <img src={maskExportPreview} alt="Máscara" style={{ width: "100%", borderRadius: 10, border: "1px solid var(--border)", background: "#111" }} />
                            </div>
                        )}
                        {submitting && !resultUrl && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--text-muted)" }}>Generando…</div>
                                <div style={{ minHeight: 180, borderRadius: 10, border: "1px dashed var(--border)", display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-muted)" }}>
                                    <Loader2 size={22} className="animate-spin" />
                                </div>
                            </div>
                        )}
                        {resultUrl && (
                            <div>
                                <div style={{ fontSize: "0.85rem", fontWeight: 600, marginBottom: "0.4rem", color: "var(--local)" }}>Resultado generado</div>
                                <img
                                    src={resultUrl}
                                    alt="Resultado edición identidad"
                                    style={{ width: "100%", borderRadius: 10, border: "2px solid var(--local)" }}
                                    onError={() => {
                                        setResultUrl(null);
                                        onError?.("No se pudo cargar la imagen generada. Revisa que ComfyUI siga activo y vuelve a intentar.");
                                    }}
                                />
                            </div>
                        )}
                    </div>
                </section>
            )}
        </div>
    );
}
