import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { Camera, Image as ImageIcon, Loader2, RefreshCw, Upload, Sparkles, Wand2, RotateCw } from "lucide-react";
import "./camera-ia-lovable.css";

const CAMERA_HERO_ART = "/assets/characters/characters/10e676c4652d4776b870df769795d92d.jpeg";

const ENGINES = [
    { id: "mock", label: "Mock (sin red, salida simulada)" },
    { id: "fal", label: "fal.ai (API — pendiente de cableado)" },
    { id: "replicate", label: "Replicate (API — pendiente de cableado)" },
    { id: "custom_endpoint", label: "Endpoint propio (HTTP — pendiente)" },
    { id: "comfyui", label: "ComfyUI local (legacy, workflow JSON)" },
];

export default function CameraAnglePanel({ onError, engineStatus }) {
    const [status, setStatus] = useState(null);
    const [presets, setPresets] = useState([]);
    const [framingOpts, setFramingOpts] = useState([]);
    const [characters, setCharacters] = useState([]);
    const [recentJobs, setRecentJobs] = useState([]);

    const [imageUrl, setImageUrl] = useState("");
    const [characterId, setCharacterId] = useState("");
    const [presetId, setPresetId] = useState("left_side");
    const [framing, setFraming] = useState("medium");
    const [engineMode, setEngineMode] = useState("");
    const [busy, setBusy] = useState(false);
    const [activeJob, setActiveJob] = useState(null);
    const [results, setResults] = useState([]);

    const fileRef = useRef(null);

    const comfyConnected = engineStatus?.mode === "local_comfyui" && engineStatus?.connected;

    const refreshMeta = useCallback(async () => {
        try {
            const [s, p, ch, rj] = await Promise.all([
                api.get("/camera-angle/status"),
                api.get("/camera-angle/presets"),
                api.get("/characters").catch(() => ({ data: [] })),
                api.get("/jobs?limit=24").catch(() => ({ data: [] })),
            ]);
            setStatus(s.data);
            setPresets(p.data.presets || []);
            setFramingOpts(p.data.framing_options || []);
            setCharacters(Array.isArray(ch.data) ? ch.data : []);
            const fluxish = (rj.data || []).filter((j) => j.type === "flux_image" && j.thumbnail_url);
            setRecentJobs(fluxish.slice(0, 12));
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }, [onError]);

    useEffect(() => {
        refreshMeta();
    }, [refreshMeta]);

    const refreshResults = useCallback(async () => {
        try {
            const r = await api.get("/camera-angle/results?limit=24");
            setResults(r.data.jobs || []);
        } catch {
            /* ignore */
        }
    }, []);

    useEffect(() => {
        refreshResults();
    }, [refreshResults]);

    useEffect(() => {
        if (!activeJob?.id) return;
        if (["completed", "failed", "needs_configuration"].includes(activeJob.status)) return;
        const t = setInterval(async () => {
            try {
                const r = await api.get(`/camera-angle/jobs/${activeJob.id}`);
                setActiveJob(r.data);
                if (["completed", "failed", "needs_configuration"].includes(r.data.status)) {
                    refreshResults();
                }
            } catch {
                /* ignore */
            }
        }, 1200);
        return () => clearInterval(t);
    }, [activeJob?.id, activeJob?.status, refreshResults]);

    async function handleUpload(e) {
        const f = e.target.files?.[0];
        if (!f) return;
        setBusy(true);
        try {
            const fd = new FormData();
            fd.append("file", f);
            const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
            setImageUrl(r.data.url);
            onError?.(null);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setBusy(false);
            e.target.value = "";
        }
    }

    async function pickCharacter(c) {
        setCharacterId(c.id);
        const u = (c.image_urls || [])[0];
        if (u) setImageUrl(u);
    }

    async function runGenerate() {
        if (!imageUrl.trim()) {
            onError?.("Sube una imagen o elige personaje / reciente.");
            return;
        }
        setBusy(true);
        try {
            const body = {
                image_url: imageUrl.trim(),
                preset_id: presetId,
                framing,
                engine_mode: engineMode || undefined,
                character_id: characterId || undefined,
            };
            const r = await api.post("/camera-angle/generate", body);
            setActiveJob(r.data);
            onError?.(null);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setBusy(false);
        }
    }

    async function attachToCharacter() {
        if (!activeJob?.id || !characterId) {
            onError?.("Elige una ficha de personaje y espera a que el job termine.");
            return;
        }
        setBusy(true);
        try {
            await api.post(`/camera-angle/jobs/${activeJob.id}/attach-character`, { character_id: characterId });
            onError?.(null);
            await refreshMeta();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setBusy(false);
        }
    }

    const warnBanner = useMemo(() => {
        const mode = (engineMode || status?.engine_mode || "mock").toLowerCase();
        if (mode === "mock") {
            return "Modo demostración: genera una vista simulada para probar el flujo. Conecta fal/Replicate cuando esté configurado.";
        }
        if (mode === "fal" || mode === "replicate" || mode === "custom_endpoint") {
            return "Proveedor externo: el job terminará en «necesita configuración» hasta que se implemente el cliente HTTP (sin modelo local).";
        }
        if (mode === "comfyui") {
            if (!status?.comfyui_url_configured) return "ComfyUI: el motor Génesis no tiene COMFYUI_URL activo.";
            if (!status?.workflow_file_exists) return `Falta el workflow JSON en ${status?.workflow_path}`;
            if (!comfyConnected) return "ComfyUI no responde o el motor no está en modo local_comfyui.";
            return null;
        }
        return null;
    }, [engineMode, status, comfyConnected]);

    function presetDegree(index, total) {
        if (total <= 1) return 0;
        return Math.round((index / total) * 360);
    }

    function thumbForPreset(pid) {
        const hit = results.find((j) => j.preset_id === pid && j.result_urls?.[0]);
        if (hit) return absUrl(hit.result_urls[0]);
        if (activeJob?.preset_id === pid && activeJob.result_urls?.[0]) {
            return absUrl(activeJob.result_urls[0]);
        }
        return imageUrl ? absUrl(imageUrl) : "";
    }

    return (
        <div className="cf-camera-lov gs-panel" data-testid="camera-angle-panel">

            <section className="cf-camera-hero">
                <div className="cf-camera-hero__inner">
                    <div className="cf-camera-hero__copy">
                        <span className="cf-camera-hero__eyebrow">
                            <Sparkles size={11} /> Laboratorio · Cámara IA
                            {(engineMode || status?.engine_mode || "mock") === "mock" && (
                                <span style={{
                                    marginLeft: "0.5rem",
                                    padding: "2px 7px",
                                    borderRadius: "999px",
                                    fontSize: "9px",
                                    fontWeight: 700,
                                    letterSpacing: "0.12em",
                                    background: "hsl(var(--lov-accent) / 0.18)",
                                    color: "hsl(var(--lov-accent))",
                                    border: "1px solid hsl(var(--lov-accent) / 0.35)",
                                }}>DEMO</span>
                            )}
                        </span>
                        <h1 className="cf-camera-hero__title">Variantes de <em>encuadre</em>.</h1>
                        <p className="cf-camera-hero__sub">
                            Genera la misma escena desde múltiples ángulos a partir de una fotografía.
                            {(engineMode || status?.engine_mode || "mock") === "mock"
                                ? " Modo demo activo — conecta fal.ai o ComfyUI para resultados reales."
                                : " Selecciona ángulo, encuadre y genera."}
                        </p>
                        <div className="cf-camera-hero__actions">
                            <button
                                type="button"
                                className="cf-camera-btn-primary"
                                style={{ width: "auto", marginTop: 0 }}
                                disabled={busy || !imageUrl}
                                onClick={runGenerate}
                                data-testid="camera-angle-generate"
                            >
                                {busy
                                    ? <><Loader2 size={15} className="animate-spin" /> Generando…</>
                                    : <><Wand2 size={15} /> Generar vista</>
                                }
                            </button>
                            <button
                                type="button"
                                className="cf-camera-btn-ghost"
                                style={{ width: "auto", marginTop: 0 }}
                                onClick={() => fileRef.current?.click()}
                                disabled={busy}
                            >
                                <Upload size={14} /> {imageUrl ? "Cambiar foto" : "Subir foto"}
                            </button>
                        </div>
                    </div>
                    <div className="cf-camera-hero__art" aria-hidden="true">
                        <img src={CAMERA_HERO_ART} alt="" />
                        <span className="cf-camera-hero__halo" />
                    </div>
                </div>
            </section>

            {warnBanner && (
                <div className="cf-camera-warn" role="status">
                    <strong>Estado del motor: </strong>{warnBanner}
                </div>
            )}
            {!warnBanner && status && (
                <div className="cf-camera-warn" style={{ borderLeftColor: "hsl(var(--lov-success, 158 38% 52%))", background: "hsl(158 38% 52% / 0.1)" }}>
                    <strong>Motor activo.</strong> Listo para generar.
                </div>
            )}

            <div className="cf-camera-grid">
                <aside className="cf-camera-aside">
                    <div className="cf-camera-surface">
                        <div className="cf-camera-surface__head">
                            <div className="cf-camera-eyebrow">Foto origen</div>
                            <span className="cf-camera-meta">640 × 480</span>
                        </div>
                        {imageUrl ? (
                            <div className="cf-camera-origin">
                                <img src={absUrl(imageUrl)} alt="Imagen seleccionada" />
                                <button
                                    type="button"
                                    className="cf-camera-origin__clear"
                                    onClick={() => { setImageUrl(""); setCharacterId(""); }}
                                >
                                    Quitar
                                </button>
                            </div>
                        ) : (
                            <button
                                type="button"
                                className="cf-camera-origin cf-camera-origin--empty"
                                onClick={() => fileRef.current?.click()}
                                disabled={busy}
                            >
                                <Camera size={28} />
                                <strong>{busy ? "Subiendo…" : "Sube una imagen"}</strong>
                                <span>JPG, PNG, WebP</span>
                            </button>
                        )}
                        <input ref={fileRef} type="file" accept="image/*" className="hidden" disabled={busy} onChange={handleUpload} />
                        <button
                            type="button"
                            className="cf-camera-btn-ghost"
                            onClick={() => fileRef.current?.click()}
                            disabled={busy}
                        >
                            <Upload size={13} /> Cambiar foto
                        </button>
                    </div>

                    <div className="cf-camera-surface">
                        <div className="cf-camera-surface__head">
                            <div className="cf-camera-eyebrow">Turntable</div>
                            <RotateCw size={12} style={{ color: "hsl(var(--lov-accent))" }} />
                        </div>
                        <div className="cf-camera-turntable">
                            <span className="cf-camera-turntable__ring" aria-hidden="true" />
                            <span className="cf-camera-turntable__hub" aria-hidden="true" />
                            {presets.map((p, i) => {
                                const deg = presetDegree(i, presets.length);
                                return (
                                    <button
                                        key={p.id}
                                        type="button"
                                        className="cf-camera-turntable__dot"
                                        data-active={presetId === p.id || undefined}
                                        style={{ transform: `translate(-50%, -50%) rotate(${deg}deg) translateY(-46%)` }}
                                        title={p.label}
                                        onClick={() => setPresetId(p.id)}
                                    />
                                );
                            })}
                        </div>
                        <div className="cf-camera-turntable__caption">
                            {presets.length} ángulos · 1 sujeto
                        </div>
                    </div>

                    <div className="cf-camera-surface">
                        <div className="cf-camera-eyebrow">Personaje</div>
                        <select
                            className="cf-camera-select"
                            value={characterId}
                            onChange={(e) => {
                                const id = e.target.value;
                                setCharacterId(id);
                                const c = characters.find((x) => x.id === id);
                                if (c?.image_urls?.[0]) setImageUrl(c.image_urls[0]);
                            }}
                        >
                            <option value="">— Ninguno —</option>
                            {characters.map((c) => (
                                <option key={c.id} value={c.id}>{c.name}</option>
                            ))}
                        </select>
                    </div>

                    {recentJobs.length > 0 && (
                        <div className="cf-camera-surface">
                            <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Recientes</div>
                            <div className="cf-camera-chip-row">
                                {recentJobs.slice(0, 8).map((j) => (
                                    <button
                                        key={j.id}
                                        type="button"
                                        className="cf-camera-chip"
                                        data-active={imageUrl === j.thumbnail_url || undefined}
                                        onClick={() => setImageUrl(j.thumbnail_url)}
                                    >
                                        <ImageIcon size={11} /> {(j.prompt || j.id).slice(0, 16)}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    <details className="gs-adv">
                        <summary className="gs-adv__toggle">Motor avanzado</summary>
                        <div className="gs-adv__body">
                            <div className="cf-camera-eyebrow">Motor</div>
                            <select className="cf-camera-select" value={engineMode} onChange={(e) => setEngineMode(e.target.value)}>
                                <option value="">(predeterminado del servidor)</option>
                                {ENGINES.map((m) => (
                                    <option key={m.id} value={m.id}>{m.label}</option>
                                ))}
                            </select>
                            <p style={{ fontSize: "0.75rem", color: "hsl(var(--lov-muted))", marginTop: "0.5rem" }}>
                                Variables: <code>CAMERA_ENGINE_MODE</code>, <code>CAMERA_PROVIDER_URL</code>, <code>CAMERA_PROVIDER_TOKEN</code>
                            </p>
                        </div>
                    </details>
                </aside>

                <div className="cf-camera-main">
                    <div className="cf-camera-angles-head">
                        <div className="cf-camera-eyebrow">Ángulos generados</div>
                        <div className="cf-camera-chip-row">
                            <span className="cf-camera-chip" data-active="true" style={{ cursor: "default" }}>Todos</span>
                            <span className="cf-camera-chip" style={{ opacity: 0.45, cursor: "not-allowed" }} title="Próximamente">Aprobados</span>
                            <span className="cf-camera-chip" style={{ opacity: 0.45, cursor: "not-allowed" }} title="Próximamente">Descartados</span>
                        </div>
                    </div>

                    <div className="cf-camera-surface" style={{ marginBottom: "0.75rem" }}>
                        <div className="cf-camera-eyebrow" style={{ marginBottom: "0.5rem" }}>Encuadre</div>
                        <div className="cf-camera-chip-row">
                            {framingOpts.map((f) => (
                                <button
                                    key={f}
                                    type="button"
                                    className="cf-camera-chip"
                                    data-active={framing === f || undefined}
                                    onClick={() => setFraming(f)}
                                >
                                    {f}
                                </button>
                            ))}
                        </div>
                        <div className="cf-camera-eyebrow" style={{ margin: "0.75rem 0 0.5rem" }}>Ángulo</div>
                        <select className="cf-camera-select" value={presetId} onChange={(e) => setPresetId(e.target.value)}>
                            {presets.map((p) => (
                                <option key={p.id} value={p.id}>{p.label}</option>
                            ))}
                        </select>
                    </div>

                    <div className="cf-camera-angles-grid">
                        {presets.map((p, i) => {
                            const thumb = thumbForPreset(p.id);
                            const hasResult = results.some((j) => j.preset_id === p.id && j.status === "completed");
                            return (
                                <button
                                    key={p.id}
                                    type="button"
                                    className="cf-camera-angle-card"
                                    data-active={presetId === p.id || undefined}
                                    onClick={() => setPresetId(p.id)}
                                >
                                    <div className="cf-camera-angle-card__img">
                                        {thumb ? (
                                            <img src={thumb} alt="" />
                                        ) : (
                                            <div className="w-full h-full flex items-center justify-center text-xs pz-muted">Sin vista</div>
                                        )}
                                        <span className="cf-camera-angle-card__badge">
                                            {presetDegree(i, presets.length)}°
                                        </span>
                                        {hasResult && <span className="cf-camera-angle-card__status" />}
                                    </div>
                                    <div className="cf-camera-angle-card__foot">
                                        <span>{p.label}</span>
                                        <Camera size={12} style={{ color: "hsl(var(--lov-muted))" }} />
                                    </div>
                                </button>
                            );
                        })}
                    </div>

                    <button
                        type="button"
                        className="cf-camera-btn-primary"
                        disabled={busy || !imageUrl}
                        onClick={runGenerate}
                        data-testid="camera-angle-generate"
                    >
                        {busy ? <Loader2 size={18} className="animate-spin" /> : <Camera size={18} />}
                        {busy ? "Generando nueva vista…" : "Generar vista de cámara"}
                    </button>

                    {activeJob && (
                        <div className="cf-camera-job">
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "0.75rem" }}>
                                <span style={{ fontWeight: 700, fontSize: "0.875rem" }}>Job · {activeJob.status}</span>
                                {activeJob.status === "completed" && characterId && (
                                    <button type="button" className="g2-btn g2-btn--ghost" style={{ fontSize: "0.8rem" }} disabled={busy} onClick={attachToCharacter}>
                                        Asociar a ficha
                                    </button>
                                )}
                            </div>
                            {activeJob.error_message && (
                                <p style={{ color: "#dc2626", fontSize: "0.875rem" }}>{activeJob.error_message}</p>
                            )}
                            {activeJob.result_urls?.length > 0 && (
                                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem" }}>
                                    {activeJob.result_urls.map((u) => (
                                        <a key={u} href={absUrl(u)} target="_blank" rel="noreferrer">
                                            <img src={absUrl(u)} alt="" style={{ height: 200, borderRadius: 10, objectFit: "cover" }} />
                                        </a>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}

                    {results.length > 0 && (
                        <div style={{ marginTop: "1rem" }}>
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "0.75rem" }}>
                                <span className="cf-camera-eyebrow" style={{ letterSpacing: "0.12em" }}>Resultados recientes</span>
                                <button type="button" className="cf-camera-btn-ghost" style={{ width: "auto", marginTop: 0, padding: "0.4rem 0.75rem" }} onClick={() => { refreshMeta(); refreshResults(); }}>
                                    <RefreshCw size={13} /> Refrescar
                                </button>
                            </div>
                            <div className="cf-camera-angles-grid">
                                {results.map((j) => (
                                    <div key={j.id} className="cf-camera-angle-card" style={{ cursor: "default" }}>
                                        <div className="cf-camera-angle-card__img">
                                            {(j.result_urls || []).slice(0, 1).map((u) => (
                                                <img key={u} src={absUrl(u)} alt="" />
                                            ))}
                                            <span className="cf-camera-angle-card__badge">{j.preset_id}</span>
                                        </div>
                                        <div className="cf-camera-angle-card__foot">
                                            <span>{j.status}</span>
                                            <Camera size={12} style={{ color: "hsl(var(--lov-muted))" }} />
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
