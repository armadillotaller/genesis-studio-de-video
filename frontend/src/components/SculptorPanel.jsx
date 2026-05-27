import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail, loraPreviewUrl } from "../lib/api";
import ModelPicker from "./ModelPicker";
import {
    Brush,
    Eraser,
    FolderSync,
    Image as ImageIcon,
    Loader2,
    Minus,
    Plus,
    RotateCcw,
    Sparkles,
    Trash2,
    Layers,
    Eye,
    Wand2,
} from "lucide-react";
import "./sculptor-lovable.css";

const SCULPTOR_HERO_ART = "/assets/characters/characters/example_sculptor.jpg";

const SCULPTOR_INPAINT_PRESETS = [
    { label: "Identidad alta", denoise: 0.45 },
    { label: "Suave", denoise: 0.55 },
    { label: "Quirúrgico", denoise: 0.85 },
];

const BODY_SLIDERS = [
    { id: "breast_size", label: "Pecho · volumen", defaultFile: "breast_size_slider.safetensors" },
    { id: "belly", label: "Abdomen · definición", defaultFile: "belly_slider.safetensors" },
    { id: "hips", label: "Caderas · ancho", defaultFile: "hips_slider.safetensors" },
    { id: "nose_shape", label: "Nariz · forma", defaultFile: "nose_shape_slider.safetensors" },
    { id: "eye_size", label: "Ojos · tamaño", defaultFile: "eye_size_slider.safetensors" },
    { id: "jaw", label: "Mandíbula", defaultFile: "jaw_slider.safetensors" },
    { id: "muscle", label: "Musculatura", defaultFile: "muscle_slider.safetensors" },
    { id: "age", label: "Edad aparente", defaultFile: "age_slider.safetensors" },
];

export default function SculptorPanel({ onError, engineStatus }) {
    const [image, setImage] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [resultUrl, setResultUrl] = useState(null);
    const [jobStatus, setJobStatus] = useState(null);

    const [brushSize, setBrushSize] = useState(30);
    const [brushMode, setBrushMode] = useState("paint");
    const [prompt, setPrompt] = useState("same person, same pose, high quality, detailed");
    const [denoise, setDenoise] = useState(0.65);

    const [sliders, setSliders] = useState(() =>
        BODY_SLIDERS.map((s) => ({ ...s, value: 0, active: false }))
    );
    const [customLora, setCustomLora] = useState("");
    const [customStrength, setCustomStrength] = useState(0);

    const [bindings, setBindings] = useState({});
    const [comfyLoras, setComfyLoras] = useState([]);
    const [libraryItems, setLibraryItems] = useState([]);
    const [libraryConfigured, setLibraryConfigured] = useState(false);
    const [organizeBusy, setOrganizeBusy] = useState(false);
    const [organizeSummary, setOrganizeSummary] = useState("");

    const overlayRef = useRef(null);
    const imgRef = useRef(null);
    const fileRef = useRef(null);
    const drawing = useRef(false);
    const pollRef = useRef(null);

    const canvasW = 640;
    const canvasH = 480;

    const metaByFilename = useCallback(() => {
        const m = {};
        for (const it of libraryItems) {
            if (it.filename) m[it.filename] = it;
        }
        return m;
    }, [libraryItems]);

    useEffect(() => {
        let alive = true;
        Promise.all([
            api.get("/loras/sculptor-bindings").catch(() => ({ data: { bindings: {} } })),
            api.get("/loras/library").catch(() => ({ data: { items: [], configured: false } })),
            api.get("/engine/models").catch(() => ({ data: { loras: [] } })),
        ]).then(([b, lib, models]) => {
            if (!alive) return;
            setBindings(b.data?.bindings || {});
            setLibraryItems(lib.data?.items || []);
            setLibraryConfigured(!!lib.data?.configured);
            setComfyLoras(models.data?.loras || []);
        });
        return () => { alive = false; };
    }, []);

    async function persistBinding(sliderId, filenameOrNull) {
        try {
            await api.put("/loras/sculptor-bindings", { bindings: { [sliderId]: filenameOrNull } });
            const r = await api.get("/loras/sculptor-bindings");
            setBindings(r.data?.bindings || {});
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }

    async function runOrganizeLibrary() {
        if (!libraryConfigured) {
            onError?.("Configura GENESIS_LORA_SCAN_DIRS (carpeta de loras de ComfyUI) antes de organizar.");
            return;
        }
        setOrganizeBusy(true);
        setOrganizeSummary("");
        onError?.(null);
        try {
            const planRes = await api.post("/loras/organize-sync", {
                apply: false,
                max_files: 800,
                skip_sorted: true,
                hash_workers: 8,
            });
            const plan = planRes.data;
            if (!plan.ok) {
                onError?.(plan.error || "No se pudo planificar la reorganización.");
                return;
            }
            const acts = plan.actions || [];
            if (acts.length === 0) {
                window.alert("No hay archivos candidatos (o ya están en estilos/, anatomia/, nude/, artistas/). Aumenta max_files o desactiva skip_sorted para reprocesar.");
                return;
            }
            const nOrg = acts.filter((a) => a.type === "organize").length;
            const nOrp = acts.filter((a) => a.type === "move_orphan").length;
            const nSk = acts.filter((a) => a.type === "skip").length;
            const okApply = window.confirm(
                `Simulación Civitai: ${acts.length} acciones previstas.\n` +
                    `· Reorganizar y renombrar: ${nOrg}\n` +
                    `· Mover a _POR_CLASIFICAR (sin match / corrupto): ${nOrp}\n` +
                    `· Sin cambios: ${nSk}\n\n` +
                    "¿Aplicar ahora (mover archivos y descargar previews oficiales cuando existan)?"
            );
            if (!okApply) return;

            const doneRes = await api.post("/loras/organize-sync", {
                apply: true,
                max_files: 800,
                skip_sorted: true,
                hash_workers: 8,
            });
            const done = doneRes.data;
            if (!done.ok) {
                onError?.(done.error || "Fallo al aplicar la reorganización.");
                return;
            }
            const withErr = (done.actions || []).filter((a) => a.error);
            setOrganizeSummary(
                `Listo: ${(done.actions || []).length} acciones ejecutadas` +
                    (withErr.length ? ` (${withErr.length} con error; revisa el backend).` : ".")
            );
            const [lib, models] = await Promise.all([
                api.get("/loras/library"),
                api.get("/engine/models").catch(() => ({ data: { loras: [] } })),
            ]);
            setLibraryItems(lib.data?.items || []);
            setComfyLoras(models.data?.loras || []);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setOrganizeBusy(false);
        }
    }

    function loraLabel(fn) {
        const meta = metaByFilename()[fn];
        if (meta?.display_name && meta.display_name !== fn) return meta.display_name;
        return fn;
    }

    function updateSlider(idx, val) {
        setSliders((prev) => prev.map((s, i) => (i === idx ? { ...s, value: val, active: val !== 0 } : s)));
    }

    function resetSliders() {
        setSliders((prev) => prev.map((s) => ({ ...s, value: 0, active: false })));
    }

    async function handleUpload(e) {
        const f = e.target.files?.[0];
        if (!f) return;
        setUploading(true);
        setResultUrl(null);
        setJobStatus(null);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setImage({ url: r.data.url, name: f.name });
            onError?.(null);
            clearMask();
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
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

    function onPointerDown(e) {
        drawing.current = true;
        drawOnCanvas(e.clientX, e.clientY);
    }
    function onPointerMove(e) {
        if (!drawing.current) return;
        drawOnCanvas(e.clientX, e.clientY);
    }
    function onPointerUp() { drawing.current = false; }

    function clearMask() {
        const canvas = overlayRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0, 0, canvas.width, canvas.height);
    }

    const MIN_MASK_PAINTED_PIXELS = 48;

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

    function resolvedFilename(slider) {
        const b = bindings[slider.id];
        if (typeof b === "string" && b.trim()) return b.trim();
        if (slider.defaultFile && comfyLoras.includes(slider.defaultFile)) return slider.defaultFile;
        const hint = slider.id.replace(/_/g, "");
        const loose = comfyLoras.find((n) => n.toLowerCase().includes(hint));
        return loose || slider.defaultFile || "";
    }

    async function handleGenerate() {
        if (!image) {
            onError?.("Sube una imagen antes de generar.");
            return;
        }
        const engineMode = engineStatus?.mode || "mock";
        if (engineMode === "hf_space") {
            onError?.(
                "Motor HF Space: Escultor necesita ComfyUI local. En Ajustes → Motor elige local_comfyui y define COMFYUI_URL."
            );
            return;
        }
        if (!maskHasPaintedArea()) {
            onError?.(
                "Pinta una máscara sobre la zona a modificar (mín. ~48 px). Sin máscara el servidor rechaza el archivo."
            );
            return;
        }
        const maskPreview = getMaskDataUrl();
        if (!maskPreview || maskPreview.length < 400) {
            onError?.("La máscara es demasiado pequeña. Usa el pincel sobre el rostro o la zona a retocar.");
            return;
        }
        setSubmitting(true);
        setResultUrl(null);
        setJobStatus(null);
        onError?.(null);

        const loras = [];
        for (const s of sliders) {
            if (!s.active || s.value === 0) continue;
            const fn = resolvedFilename(s);
            if (fn) loras.push({ name: fn, strength: s.value });
        }
        if (customLora && customStrength !== 0) {
            loras.push({ name: customLora, strength: customStrength });
        }

        const payload = {
            image_url: image.url,
            mask_dataurl: getMaskDataUrl(),
            prompt,
            denoise_strength: denoise,
            resolution: 512,
            loras,
        };
        console.info("[SCULPTOR] click generate", { ...payload, mask_dataurl: `[${payload.mask_dataurl?.length || 0} chars]` });

        try {
            const r = await api.post("/generate/sculptor", payload);
            console.info("[SCULPTOR] backend response", r.data);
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
                        const outUrl = pr.data.video_url || pr.data.thumbnail_url;
                        if (pr.data.status === "completed") {
                            if (outUrl) {
                                setResultUrl(absUrl(outUrl));
                                onError?.(null);
                            } else {
                                onError?.("El trabajo terminó pero no hay URL de resultado (revisa el backend).");
                            }
                        } else {
                            const msg =
                                pr.data.message ||
                                pr.data.error ||
                                "Generación fallida (revisa ComfyUI o el motor en Ajustes).";
                            console.error("[SCULPTOR] failed", pr.data);
                            onError?.(msg);
                        }
                    }
                } catch (pollErr) {
                    console.error("[SCULPTOR] poll error", pollErr);
                }
            }, 1500);
        } catch (err) {
            console.error("[SCULPTOR] failed", err);
            onError?.(formatAxiosDetail(err));
            setSubmitting(false);
        }
    }

    useEffect(() => () => { if (pollRef.current) clearInterval(pollRef.current); }, []);

    const activeCount = sliders.filter((s) => s.active).length + (customLora && customStrength !== 0 ? 1 : 0);
    const meta = metaByFilename();

    const activeInpaintPreset = SCULPTOR_INPAINT_PRESETS.find(p => Math.abs(p.denoise - denoise) < 0.03)?.label;
    const refThumbs = libraryItems
        .filter(it => it.has_preview && it.preview_rel != null)
        .slice(0, 5)
        .map(it => loraPreviewUrl(it.root_index ?? 0, it.preview_rel));

    return (
        <div className="cf-sculptor-lov sculptor" data-testid="sculptor-panel">

            <section className="cf-sculptor-hero">
                <div className="cf-sculptor-hero__inner">
                    <div className="cf-sculptor-hero__copy">
                        <span className="cf-sculptor-hero__eyebrow"><Sparkles size={11} /> Laboratorio · Escultor</span>
                        <h1 className="cf-sculptor-hero__title">Esculpe el <em>rostro</em>. Conserva el alma.</h1>
                        <p className="cf-sculptor-hero__sub">
                            Pinta una máscara y modela rasgos sutiles. La identidad se preserva;
                            la geometría se reescribe sin perder gesto ni luz.
                        </p>
                        <div className="cf-sculptor-hero__actions">
                            <button
                                type="button"
                                className="cf-sculptor-btn-primary"
                                style={{ width: "auto" }}
                                disabled={!image || submitting}
                                onClick={handleGenerate}
                            >
                                {submitting
                                    ? <><Loader2 size={15} className="animate-spin" /> Esculpiendo…</>
                                    : <><Wand2 size={15} /> Generar inpaint</>
                                }
                            </button>
                            <button
                                type="button"
                                className="cf-sculptor-btn-ghost"
                                style={{ border: "1px solid hsl(var(--lov-border) / 0.65)", borderRadius: "12px", padding: "0.6rem 1rem" }}
                                onClick={() => fileRef.current?.click()}
                                disabled={uploading}
                            >
                                <ImageIcon size={14} /> {image ? "Cambiar imagen" : "Subir imagen"}
                            </button>
                        </div>
                    </div>
                    <div className="cf-sculptor-hero__art" aria-hidden="true">
                        <img src={SCULPTOR_HERO_ART} alt="" />
                        <span className="cf-sculptor-hero__halo" />
                    </div>
                </div>
            </section>

            {engineStatus?.mode === "hf_space" && (
                <p className="g2-training__warn mb-3 text-sm" data-testid="sculptor-engine-warn">
                    El motor está en <strong>HF Space</strong>. Escultor solo funciona con{" "}
                    <strong>ComfyUI local</strong> (motor <code className="pz-code">local_comfyui</code> +{" "}
                    <code className="pz-code">COMFYUI_URL</code>).
                </p>
            )}
            {engineStatus?.mode === "local_comfyui" && !engineStatus?.connected && (
                <p className="g2-training__warn mb-3 text-sm">
                    ComfyUI no responde en <code className="pz-code">{engineStatus?.detail || "COMFYUI_URL"}</code>.
                    Arranca ComfyUI antes de esculpir.
                </p>
            )}
            {jobStatus?.status === "running" && (
                <p className="g2-muted-sm mb-2 text-sm">
                    {jobStatus.message || jobStatus.stage || "Generando…"} ({jobStatus.progress || 0}%)
                </p>
            )}
            {!libraryConfigured && (
                <p className="g2-training__warn mb-3 text-sm">
                    Biblioteca LoRA no configurada: define <code className="pz-code">GENESIS_LORA_SCAN_DIRS</code> apuntando a la misma carpeta
                    que ComfyUI (p. ej. <code className="pz-code">D:/ComfyUI/models/loras</code>) para ver nombres reales, triggers y miniaturas.
                </p>
            )}

            <div className="sculptor__card mb-3">
                <div className="flex items-start gap-2 mb-2">
                    <FolderSync size={18} className="shrink-0 mt-0.5" strokeWidth={1.6} />
                    <div className="min-w-0">
                        <span className="label">Sincronizar y Organizar Biblioteca</span>
                        <p className="text-[11px] pz-muted mt-1">
                            SHA-256 del archivo completo (sin fiar del nombre), consulta Civitai, renombra
                            (p. ej. <code className="pz-code">Estilo_Carboncillo_autor.safetensors</code>) y coloca en{" "}
                            <code className="pz-code">estilos/pintura</code>, <code className="pz-code">estilos/fotografia</code>,{" "}
                            <code className="pz-code">anatomia/sliders</code>, <code className="pz-code">nude</code> o{" "}
                            <code className="pz-code">artistas</code>. Descarga miniatura oficial; guarda triggers en{" "}
                            <code className="pz-code">.genesis.json</code> (Génesis los antepone al prompt al generar). Sin match →{" "}
                            <code className="pz-code">_POR_CLASIFICAR/</code>. Recomendado: <code className="pz-code">CIVITAI_API_KEY</code>.
                        </p>
                    </div>
                </div>
                <button
                    type="button"
                    className="g2-btn g2-btn--ghost text-sm"
                    disabled={organizeBusy || !libraryConfigured}
                    onClick={runOrganizeLibrary}
                    data-testid="sculptor-organize-library"
                >
                    {organizeBusy ? (
                        <>
                            <Loader2 size={16} className="inline animate-spin mr-1 align-text-bottom" />
                            Procesando biblioteca…
                        </>
                    ) : (
                        "Sincronizar y Organizar Biblioteca"
                    )}
                </button>
                {organizeSummary && (
                    <p className="text-xs pz-muted mt-2 font-mono">{organizeSummary}</p>
                )}
            </div>

            <div className="cf-sculptor-grid">
                <div className="cf-sculptor-canvas-col">
                    <div className="cf-sculptor-surface">
                        <div className="cf-sculptor-toolbar">
                            <div className="cf-sculptor-chip-row">
                                <button
                                    type="button"
                                    className="cf-sculptor-chip"
                                    data-active={brushMode === "paint" || undefined}
                                    onClick={() => setBrushMode("paint")}
                                >
                                    <Brush size={11} /> Pincel
                                </button>
                                <button
                                    type="button"
                                    className="cf-sculptor-chip"
                                    data-active={brushMode === "erase" || undefined}
                                    onClick={() => setBrushMode("erase")}
                                >
                                    <Eraser size={11} /> Borrar
                                </button>
                                <button type="button" className="cf-sculptor-chip" disabled title="Próximamente">
                                    <Layers size={11} /> Capas
                                </button>
                                <button type="button" className="cf-sculptor-chip cf-sculptor-chip--icon" onClick={() => setBrushSize((v) => Math.max(5, v - 5))} title="Reducir pincel">
                                    <Minus size={11} />
                                </button>
                                <span className="cf-sculptor-meta">{brushSize}px</span>
                                <button type="button" className="cf-sculptor-chip cf-sculptor-chip--icon" onClick={() => setBrushSize((v) => Math.min(100, v + 5))} title="Aumentar pincel">
                                    <Plus size={11} />
                                </button>
                                <button type="button" className="cf-sculptor-chip cf-sculptor-chip--icon" onClick={clearMask} title="Limpiar máscara" data-testid="sculptor-clear-mask">
                                    <RotateCcw size={11} />
                                </button>
                                {image && (
                                    <button type="button" className="cf-sculptor-chip cf-sculptor-chip--icon" onClick={() => { setImage(null); setResultUrl(null); clearMask(); }} title="Quitar imagen">
                                        <Trash2 size={11} />
                                    </button>
                                )}
                            </div>
                            <div className="cf-sculptor-meta">
                                {brushSize}px · suavizado 80 · {canvasW} × {canvasH}
                            </div>
                        </div>

                        <div className="cf-sculptor-canvas-wrap sculptor__canvas-wrap" style={{ width: canvasW, maxWidth: "100%" }}>
                            {!image ? (
                                <button
                                    type="button"
                                    className="sculptor__drop"
                                    onClick={() => fileRef.current?.click()}
                                    disabled={uploading}
                                >
                                    <ImageIcon size={32} style={{ color: "var(--text-muted)" }} />
                                    <span>{uploading ? "Subiendo…" : "Sube una imagen para esculpir"}</span>
                                </button>
                            ) : (
                                <>
                                    <div className="sculptor__canvas-stack" style={{ aspectRatio: `${canvasW}/${canvasH}` }}>
                                        <img
                                            ref={imgRef}
                                            src={absUrl(image.url)}
                                            alt=""
                                            className="sculptor__img"
                                            draggable={false}
                                        />
                                        <canvas
                                            ref={overlayRef}
                                            width={canvasW}
                                            height={canvasH}
                                            className="sculptor__overlay"
                                            style={{ cursor: brushMode === "erase" ? "crosshair" : `url("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='${brushSize * 2}' height='${brushSize * 2}'><circle cx='${brushSize}' cy='${brushSize}' r='${brushSize - 1}' fill='none' stroke='red' stroke-width='2'/></svg>") ${brushSize} ${brushSize}, crosshair` }}
                                            onPointerDown={onPointerDown}
                                            onPointerMove={onPointerMove}
                                            onPointerUp={onPointerUp}
                                            onPointerLeave={onPointerUp}
                                        />
                                    </div>
                                    <span className="cf-sculptor-viewfinder__glow" aria-hidden="true" />
                                    <span className="cf-sculptor-viewfinder__corner cf-sculptor-viewfinder__corner--tl" />
                                    <span className="cf-sculptor-viewfinder__corner cf-sculptor-viewfinder__corner--tr" />
                                    <span className="cf-sculptor-viewfinder__corner cf-sculptor-viewfinder__corner--bl" />
                                    <span className="cf-sculptor-viewfinder__corner cf-sculptor-viewfinder__corner--br" />
                                    <span className="cf-sculptor-viewfinder__badge">MÁSCARA · {brushSize}px</span>
                                </>
                            )}
                            <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={handleUpload} />
                        </div>

                        {refThumbs.length > 0 && (
                            <div className="cf-sculptor-refs">
                                <span className="cf-sculptor-eyebrow shrink-0">Referencias</span>
                                {refThumbs.map((src, i) => (
                                    <div key={i} className="cf-sculptor-ref-thumb">
                                        <img src={src} alt="" />
                                    </div>
                                ))}
                            </div>
                        )}

                        {resultUrl && (
                            <div className="sculptor__result">
                                <span className="label mb-1">Resultado</span>
                                {/\.(mp4|webm|mov)(\?|$)/i.test(resultUrl) ? (
                                    <video src={resultUrl} controls className="sculptor__result-img" />
                                ) : (
                                    <img src={resultUrl} alt="Sculptor result" className="sculptor__result-img" />
                                )}
                            </div>
                        )}

                        {jobStatus && submitting && (
                            <div className="flex items-center gap-2 mt-3 pz-muted">
                                <Loader2 size={16} className="animate-spin" />
                                <span>{jobStatus.message || jobStatus.stage || "Procesando…"}</span>
                                <span className="font-mono text-xs">{jobStatus.progress ?? 0}%</span>
                            </div>
                        )}
                    </div>
                </div>

                <aside className="cf-sculptor-aside">
                    <div className="cf-sculptor-surface">
                        <div className="cf-sculptor-surface__head">
                            <div className="cf-sculptor-eyebrow">Ajustes anatómicos</div>
                            <button type="button" className="cf-sculptor-reset" onClick={resetSliders}>reset</button>
                        </div>
                        <p className="text-[11px] pz-muted mb-2">
                            Sliders y LoRA vinculado ({activeCount} activos)
                        </p>
                        <div className="cf-sculptor-sliders sculptor__sliders sculptor__sliders--stack">
                            {sliders.map((s, i) => {
                                const bound = bindings[s.id];
                                const sel = bound !== undefined && bound !== "" ? bound : "";
                                const metaRow = sel ? meta[sel] : null;
                                const thumb = metaRow?.has_preview && metaRow.preview_rel != null
                                    ? loraPreviewUrl(metaRow.root_index ?? 0, metaRow.preview_rel)
                                    : "";
                                const sliderPct = Math.round(((s.value + 5) / 10) * 100);
                                return (
                                    <div key={s.id} className="sculptor__slider-block">
                                        <div className="flex items-start gap-2 mb-1">
                                            {thumb ? (
                                                <img src={thumb} alt="" className="w-9 h-9 rounded object-cover shrink-0 mt-0.5" />
                                            ) : (
                                                <div className="w-9 h-9 rounded shrink-0 bg-[var(--surface-3)] mt-0.5" />
                                            )}
                                            <div className="min-w-0 flex-1">
                                                <div className="sculptor__slider-label">{s.label}</div>
                                                <select
                                                    className="select w-full mt-1 text-xs"
                                                    value={sel}
                                                    onChange={(e) => {
                                                        const v = e.target.value;
                                                        persistBinding(s.id, v === "" ? null : v);
                                                    }}
                                                    data-testid={`sculptor-bind-${s.id}`}
                                                >
                                                    <option value="">Por defecto: {s.defaultFile}</option>
                                                    {bindings[s.id] && !comfyLoras.includes(bindings[s.id]) && (
                                                        <option value={bindings[s.id]}>{bindings[s.id]} (revisa ComfyUI)</option>
                                                    )}
                                                    {comfyLoras.map((fn) => (
                                                        <option key={fn} value={fn}>
                                                            {loraLabel(fn)}
                                                        </option>
                                                    ))}
                                                </select>
                                                {sel && meta[sel]?.trigger_word && (
                                                    <div className="text-[10px] text-[var(--text-muted)] mt-0.5 truncate">
                                                        trigger: {meta[sel].trigger_word}
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2 mt-1">
                                            <span className="sculptor__slider-val font-mono w-8 text-right">{s.value.toFixed(1)}</span>
                                            <input
                                                type="range"
                                                min={-5}
                                                max={5}
                                                step={0.5}
                                                value={s.value}
                                                onChange={(e) => updateSlider(i, parseFloat(e.target.value))}
                                                className="sculptor__slider-input flex-1"
                                                data-testid={`sculptor-${s.id}`}
                                            />
                                        </div>
                                        <div className="cf-sculptor-slider-visual" aria-hidden="true">
                                            <div className="cf-sculptor-slider-visual__track">
                                                <div className="cf-sculptor-slider-visual__fill" style={{ width: `${sliderPct}%` }} />
                                            </div>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </div>

                    <div className="cf-sculptor-surface">
                        <div className="cf-sculptor-eyebrow">Inpaint dirigido</div>
                        <textarea
                            className="cf-sculptor-textarea"
                            rows={3}
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            data-testid="sculptor-prompt"
                        />
                        <div className="cf-sculptor-chip-row" style={{ marginTop: "0.65rem" }}>
                            {SCULPTOR_INPAINT_PRESETS.map(p => (
                                <button
                                    key={p.label}
                                    type="button"
                                    className="cf-sculptor-chip"
                                    data-active={activeInpaintPreset === p.label || undefined}
                                    onClick={() => setDenoise(p.denoise)}
                                >
                                    {p.label}
                                </button>
                            ))}
                        </div>
                        <div className="flex justify-between mt-3 mb-1">
                            <span className="text-xs pz-muted">Intensidad (denoise)</span>
                            <span className="font-mono text-xs">{denoise.toFixed(2)}</span>
                        </div>
                        <input
                            type="range"
                            min={0.1}
                            max={1.0}
                            step={0.05}
                            value={denoise}
                            onChange={(e) => setDenoise(parseFloat(e.target.value))}
                            data-testid="sculptor-denoise"
                        />
                    </div>

                    <div className="cf-sculptor-surface">
                        <span className="label mb-2">LoRA personalizado (ComfyUI)</span>
                        <ModelPicker
                            kind="loras"
                            label="LoRA manual"
                            icon={Sparkles}
                            value={customLora}
                            strength={Math.abs(customStrength)}
                            onChange={setCustomLora}
                            onStrengthChange={(v) => setCustomStrength(customStrength < 0 ? -v : v)}
                            testid="sculptor-custom-lora"
                            richMetadata
                        />
                        {customLora && (
                            <>
                                <div className="flex justify-between mt-2 mb-1">
                                    <span className="label">Fuerza (con signo)</span>
                                    <span className="font-mono text-xs">{customStrength}</span>
                                </div>
                                <input
                                    type="range"
                                    min={-5}
                                    max={5}
                                    step={0.5}
                                    value={customStrength}
                                    onChange={(e) => setCustomStrength(parseFloat(e.target.value))}
                                    data-testid="sculptor-custom-strength"
                                />
                            </>
                        )}
                    </div>

                    <div className="cf-sculptor-surface">
                        <div className="cf-sculptor-surface__head">
                            <div className="cf-sculptor-eyebrow">Vista previa</div>
                            <Eye size={13} style={{ color: "hsl(var(--lov-muted))" }} />
                        </div>
                        <div className="cf-sculptor-preview-grid">
                            <div className="cf-sculptor-preview-cell">
                                {image ? (
                                    <img src={absUrl(image.url)} alt="Antes" style={{ opacity: resultUrl ? 0.7 : 1 }} />
                                ) : (
                                    <div className="w-full h-full flex items-center justify-center text-xs pz-muted">Sin imagen</div>
                                )}
                            </div>
                            <div className={`cf-sculptor-preview-cell${resultUrl ? " cf-sculptor-preview-cell--after" : ""}`}>
                                {resultUrl ? (
                                    /\.(mp4|webm|mov)(\?|$)/i.test(resultUrl) ? (
                                        <video src={resultUrl} muted playsInline />
                                    ) : (
                                        <img src={resultUrl} alt="Después" />
                                    )
                                ) : (
                                    <div className="w-full h-full flex items-center justify-center text-xs pz-muted">Resultado</div>
                                )}
                            </div>
                        </div>
                        <div className="cf-sculptor-preview-labels">
                            <span>Antes</span>
                            <span>Después</span>
                        </div>
                    </div>

                    <button
                        type="button"
                        className="cf-sculptor-btn-primary"
                        disabled={!image || submitting}
                        onClick={handleGenerate}
                        data-testid="sculptor-generate"
                    >
                        {submitting
                            ? <><Loader2 size={16} className="animate-spin" /> Esculpiendo…</>
                            : <><Wand2 size={16} /> Generar (Inpaint + Sliders)</>
                        }
                    </button>
                </aside>
            </div>
        </div>
    );
}
