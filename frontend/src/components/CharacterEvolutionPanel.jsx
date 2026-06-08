import { useCallback, useEffect, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import {
    AlertTriangle,
    Clock,
    Image as ImageIcon,
    Loader2,
    Shield,
    Sparkles,
    Upload,
} from "lucide-react";
import ImageLightbox from "./ImageLightbox";
import "./sculptor-lovable.css";

const STAGES = [
    { id: "young_adult", label: "Adulto joven" },
    { id: "current", label: "Adulto actual" },
    { id: "mature", label: "Adulto maduro" },
    { id: "elder", label: "Adulto mayor" },
    { id: "ancient", label: "Anciano" },
    { id: "tired", label: "Cansado / herido" },
    { id: "heroic", label: "Heroico / final" },
    { id: "glam", label: "Glam / mejorado" },
    { id: "worn", label: "Deteriorado" },
];

export default function CharacterEvolutionPanel({ onError, engineStatus }) {
    const [preview, setPreview] = useState(null);
    const [baseImage, setBaseImage] = useState(null);
    const [refImage, setRefImage] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [jobStatus, setJobStatus] = useState(null);
    const [resultUrl, setResultUrl] = useState(null);
    const [lightboxUrl, setLightboxUrl] = useState(null);

    const [stage, setStage] = useState("mature");
    const [intensity, setIntensity] = useState(50);
    const [preserveIdentity, setPreserveIdentity] = useState(true);
    const [preservePose, setPreservePose] = useState(true);
    const [preserveClothing, setPreserveClothing] = useState(true);
    const [extraPrompt, setExtraPrompt] = useState("");

    const baseRef = useRef(null);
    const refFileRef = useRef(null);
    const pollRef = useRef(null);

    const comfyOk = preview?.comfyui_reachable ?? engineStatus?.comfyui_reachable;
    const operational = preview?.operational;

    const loadPreview = useCallback(async () => {
        try {
            const r = await api.get("/engine/character-evolution-preview");
            setPreview(r.data);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }, [onError]);

    useEffect(() => {
        loadPreview();
        return () => {
            if (pollRef.current) clearInterval(pollRef.current);
        };
    }, [loadPreview]);

    async function uploadFile(file) {
        const fd = new FormData();
        fd.append("file", file);
        const r = await api.post("/upload", fd, {
            headers: { "Content-Type": "multipart/form-data" },
        });
        return r.data?.url;
    }

    async function handleBaseUpload(e) {
        const file = e.target.files?.[0];
        if (!file) return;
        setUploading(true);
        onError?.(null);
        try {
            const url = await uploadFile(file);
            setBaseImage(url);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            e.target.value = "";
        }
    }

    async function handleRefUpload(e) {
        const file = e.target.files?.[0];
        if (!file) return;
        setUploading(true);
        onError?.(null);
        try {
            const url = await uploadFile(file);
            setRefImage(url);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setUploading(false);
            e.target.value = "";
        }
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
                    const out = pr.data.image_url || pr.data.thumbnail_url;
                    if (pr.data.status === "completed" && out) {
                        setResultUrl(absUrl(out));
                    } else if (pr.data.status === "failed") {
                        onError?.(pr.data.message || pr.data.error || "Generación fallida.");
                    }
                }
            } catch (pollErr) {
                console.error("[CHAR_EVOLUTION] poll", pollErr);
            }
        }, 1500);
    }

    async function handleGenerate() {
        if (!baseImage) {
            onError?.("Sube la imagen base del personaje.");
            return;
        }
        if (!comfyOk || !operational) {
            onError?.("ComfyUI no está disponible. Arranca ComfyUI antes de generar.");
            return;
        }
        setSubmitting(true);
        setResultUrl(null);
        onError?.(null);
        try {
            const payload = {
                image_url: baseImage,
                reference_image_url: refImage || undefined,
                evolution_stage: stage,
                intensity,
                preserve_identity: preserveIdentity,
                preserve_pose: preservePose,
                preserve_clothing: preserveClothing,
                prompt: extraPrompt.trim() || undefined,
            };
            const r = await api.post("/generate/character-evolution", payload);
            startJobPoll(r.data);
        } catch (err) {
            setSubmitting(false);
            onError?.(formatAxiosDetail(err));
        }
    }

    return (
        <div className="cf-sculptor-lov" data-testid="page-character-evolution">
            <header className="cf-sculptor-hero" style={{ marginBottom: "1.25rem" }}>
                <div className="cf-sculptor-hero__eyebrow">
                    <Clock size={14} /> Personajes · Experimental
                </div>
                <h1 className="cf-sculptor-hero__title">Evolución de personaje</h1>
                <p className="cf-sculptor-hero__lead">
                    Experimental local. Genera variaciones adultas de un personaje manteniendo identidad cuando sea posible.{" "}
                    <strong>No se envía a cloud.</strong>
                </p>
            </header>

            {!comfyOk && (
                <div className="cf-sculptor-alert" role="alert">
                    <AlertTriangle size={16} />
                    ComfyUI no responde. Arranca ComfyUI desde el launcher de Génesis.
                </div>
            )}

            <div className="cf-sculptor-alert" style={{ borderColor: "var(--local)", marginBottom: "1rem" }}>
                <Shield size={16} />
                Solo adultos · laboratorio local ComfyUI. Etapas de menor edad bloqueadas en este MVP.
            </div>

            <div style={{ display: "grid", gap: "1.25rem", maxWidth: 920 }}>
                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">1 · Imagen base</h2>
                    <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", alignItems: "flex-start" }}>
                        <button
                            type="button"
                            className="btn btn-secondary"
                            onClick={() => baseRef.current?.click()}
                            disabled={uploading}
                            data-testid="char-evolution-base-upload"
                        >
                            {uploading ? <Loader2 size={14} className="animate-spin" /> : <Upload size={14} />}
                            Subir base
                        </button>
                        <input ref={baseRef} type="file" accept="image/*" className="hidden" onChange={handleBaseUpload} />
                        {baseImage && (
                            <img
                                src={absUrl(baseImage)}
                                alt="Base"
                                style={{ maxHeight: 160, borderRadius: 10, border: "1px solid var(--border)" }}
                            />
                        )}
                    </div>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">2 · Referencia opcional</h2>
                    <p className="text-muted text-sm mb-2">
                        Ayuda a conservar identidad si difiere de la base. Si está vacía y «Preservar identidad» está ON, se usa la base.
                    </p>
                    <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", alignItems: "flex-start" }}>
                        <button
                            type="button"
                            className="btn btn-ghost"
                            onClick={() => refFileRef.current?.click()}
                            disabled={uploading}
                        >
                            <ImageIcon size={14} /> Subir referencia
                        </button>
                        <input ref={refFileRef} type="file" accept="image/*" className="hidden" onChange={handleRefUpload} />
                        {refImage && (
                            <img
                                src={absUrl(refImage)}
                                alt="Referencia"
                                style={{ maxHeight: 120, borderRadius: 10, border: "1px solid var(--border)" }}
                            />
                        )}
                    </div>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">3 · Etapa / evolución</h2>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                        {STAGES.map((s) => (
                            <button
                                key={s.id}
                                type="button"
                                className={`btn ${stage === s.id ? "btn-primary" : "btn-ghost"}`}
                                onClick={() => setStage(s.id)}
                                data-testid={`char-evolution-stage-${s.id}`}
                            >
                                {s.label}
                            </button>
                        ))}
                    </div>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">4 · Controles</h2>
                    <div style={{ display: "grid", gap: "0.85rem" }}>
                        <label className="label">
                            Intensidad de cambio: <strong>{intensity}</strong>
                            <input
                                type="range"
                                min={0}
                                max={100}
                                value={intensity}
                                onChange={(e) => setIntensity(parseInt(e.target.value, 10))}
                                className="gs-range"
                                data-testid="char-evolution-intensity"
                            />
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preserveIdentity}
                                onChange={(e) => setPreserveIdentity(e.target.checked)}
                            />
                            Preservar identidad
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preservePose}
                                onChange={(e) => setPreservePose(e.target.checked)}
                            />
                            Preservar pose / composición
                        </label>
                        <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <input
                                type="checkbox"
                                checked={preserveClothing}
                                onChange={(e) => setPreserveClothing(e.target.checked)}
                            />
                            Preservar ropa
                        </label>
                        <label className="label">
                            Prompt extra (opcional, solo adultos)
                            <textarea
                                className="input"
                                rows={2}
                                value={extraPrompt}
                                onChange={(e) => setExtraPrompt(e.target.value)}
                                placeholder="Detalles adicionales…"
                            />
                        </label>
                    </div>
                </section>

                <section className="cf-sculptor-card">
                    <h2 className="cf-sculptor-card__title">5 · Motor</h2>
                    <div className="text-sm" style={{ color: "var(--muted)" }}>
                        <div>ComfyUI: <strong style={{ color: comfyOk ? "var(--ok)" : "var(--err)" }}>{comfyOk ? "ON" : "OFF"}</strong></div>
                        <div>Workflow: {preview?.workflow_template || "character_evolution.json"}</div>
                        <div>Cloud: <strong>bloqueado</strong></div>
                        {preview?.age_lora_available ? (
                            <div>LoRA edad detectada en ComfyUI (opcional en futuras versiones UI)</div>
                        ) : null}
                    </div>
                    <button
                        type="button"
                        className="btn btn-primary"
                        style={{ marginTop: "1rem" }}
                        onClick={handleGenerate}
                        disabled={submitting || !baseImage || !operational}
                        data-testid="char-evolution-generate"
                    >
                        {submitting ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
                        Generar evolución local
                    </button>
                    {jobStatus && (
                        <p className="text-sm mt-2" style={{ color: "var(--muted)" }}>
                            {jobStatus.stage || jobStatus.status} — {jobStatus.message || ""}
                        </p>
                    )}
                </section>

                {resultUrl && (
                    <section className="cf-sculptor-card">
                        <h2 className="cf-sculptor-card__title">Resultado</h2>
                        <button type="button" onClick={() => setLightboxUrl(resultUrl)} style={{ border: "none", padding: 0, background: "none", cursor: "pointer" }}>
                            <img
                                src={resultUrl}
                                alt="Resultado evolución"
                                style={{ maxWidth: "100%", borderRadius: 12, border: "1px solid var(--border)" }}
                            />
                        </button>
                    </section>
                )}
            </div>

            {lightboxUrl && (
                <ImageLightbox url={lightboxUrl} alt="Evolución ampliada" onClose={() => setLightboxUrl(null)} />
            )}
        </div>
    );
}
