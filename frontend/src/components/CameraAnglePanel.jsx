import { useCallback, useEffect, useMemo, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { Camera, Image as ImageIcon, Loader2, RefreshCw, Upload } from "lucide-react";
import ExampleStrip from "./studio/ExampleStrip";
import { CAMERA_EXAMPLES, MODULE_HERO } from "../lib/moduleExamples";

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

    return (
        <div className="gs-panel" data-testid="camera-angle-panel">

            {/* ── Dropzone / imagen de entrada ──────────────────── */}
            <div className="gs-upload-area">
                <label className="gs-dropzone" style={{ cursor: busy ? "wait" : "pointer" }}>
                    {imageUrl ? (
                        <div className="gs-thumb" style={{ position: "relative", width: "auto", height: "260px" }}>
                            <img
                                src={absUrl(imageUrl)}
                                alt="Imagen seleccionada"
                                style={{ width: "auto", maxWidth: "100%", height: "100%", objectFit: "contain", borderRadius: 10 }}
                            />
                            <button
                                type="button"
                                onClick={(e) => { e.preventDefault(); setImageUrl(""); setCharacterId(""); }}
                                style={{ position: "absolute", top: 8, right: 8, background: "rgba(0,0,0,.5)", border: "none", borderRadius: 6, color: "#fff", padding: "4px 8px", cursor: "pointer", fontSize: "0.75rem" }}
                            >
                                Quitar
                            </button>
                        </div>
                    ) : (
                        <>
                            <Camera size={36} style={{ color: "#94a3b8" }} />
                            <span style={{ fontWeight: 700, fontSize: "1.0625rem" }}>
                                {busy ? "Subiendo…" : "Sube una imagen"}
                            </span>
                            <span style={{ fontSize: "0.875rem", color: "#94a3b8" }}>
                                Arrastra o haz clic · JPG, PNG, WebP
                            </span>
                        </>
                    )}
                    <input type="file" accept="image/*" className="hidden" disabled={busy} onChange={handleUpload} />
                </label>

                {/* Recientes como chips */}
                {recentJobs.length > 0 && (
                    <div className="gs-chips" style={{ marginTop: "0.5rem" }}>
                        <span className="gs-label" style={{ marginBottom: 0, fontSize: "0.8rem" }}>Recientes:</span>
                        {recentJobs.slice(0, 8).map((j) => (
                            <button
                                key={j.id}
                                type="button"
                                className={`gs-chip${imageUrl === j.thumbnail_url ? " gs-chip--on" : ""}`}
                                onClick={() => setImageUrl(j.thumbnail_url)}
                            >
                                <ImageIcon size={11} /> {(j.prompt || j.id).slice(0, 18)}
                            </button>
                        ))}
                    </div>
                )}
            </div>

            {/* ── Aviso de motor ──────────────────────────────────── */}
            {warnBanner && (
                <div style={{ fontSize: "0.875rem", padding: "0.75rem 1rem", borderRadius: 10, borderLeft: "3px solid #b45309", background: "rgba(180,83,9,0.08)", color: "#92400e" }}>
                    {warnBanner}
                </div>
            )}

            {/* ── Control bar ─────────────────────────────────────── */}
            <div className="gs-ctrl-bar">
                <div className="gs-ctrl-group">
                    <span className="gs-label">Ángulo</span>
                    <select className="gs-select" value={presetId} onChange={(e) => setPresetId(e.target.value)}>
                        {presets.map((p) => (
                            <option key={p.id} value={p.id}>{p.label}</option>
                        ))}
                    </select>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <span className="gs-label">Encuadre</span>
                    <div className="gs-chips">
                        {framingOpts.map((f) => (
                            <button
                                key={f}
                                type="button"
                                className={`gs-chip${framing === f ? " gs-chip--on" : ""}`}
                                onClick={() => setFraming(f)}
                            >
                                {f}
                            </button>
                        ))}
                    </div>
                </div>

                <div className="gs-ctrl-sep" />

                <div className="gs-ctrl-group">
                    <span className="gs-label">Personaje</span>
                    <select
                        className="gs-select"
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
            </div>

            {/* ── Avanzado colapsado ──────────────────────────────── */}
            <details className="gs-adv">
                <summary className="gs-adv__toggle">Motor avanzado</summary>
                <div className="gs-adv__body">
                    <div className="gs-ctrl-group">
                        <span className="gs-label">Motor</span>
                        <select className="gs-select" value={engineMode} onChange={(e) => setEngineMode(e.target.value)}>
                            <option value="">(predeterminado del servidor)</option>
                            {ENGINES.map((m) => (
                                <option key={m.id} value={m.id}>{m.label}</option>
                            ))}
                        </select>
                    </div>
                    <p style={{ fontSize: "0.75rem", color: "#64748b", marginTop: "0.5rem" }}>
                        Variables: <code>CAMERA_ENGINE_MODE</code>, <code>CAMERA_PROVIDER_URL</code>, <code>CAMERA_PROVIDER_TOKEN</code>
                    </p>
                </div>
            </details>

            {/* ── Generar ─────────────────────────────────────────── */}
            <button
                type="button"
                className="gs-generate"
                disabled={busy || !imageUrl}
                onClick={runGenerate}
            >
                {busy ? <Loader2 size={20} className="animate-spin" /> : <Camera size={20} />}
                {busy ? "Generando nueva vista…" : "Generar vista de cámara"}
            </button>

            {/* ── Resultado activo ────────────────────────────────── */}
            {activeJob && (
                <div style={{ padding: "1rem", borderRadius: 12, background: "#f8fafc", border: "1px solid #e8eaf0" }}>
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

            {/* ── Resultados recientes ────────────────────────────── */}
            {results.length > 0 && (
                <div>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "0.75rem" }}>
                        <span style={{ fontWeight: 700, fontSize: "0.9375rem" }}>Resultados recientes</span>
                        <button type="button" className="g2-btn g2-btn--ghost" style={{ fontSize: "0.8rem" }} onClick={() => { refreshMeta(); refreshResults(); }}>
                            <RefreshCw size={13} /> Refrescar
                        </button>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: "0.75rem" }}>
                        {results.map((j) => (
                            <div key={j.id} style={{ borderRadius: 12, overflow: "hidden", border: "1px solid #e8eaf0", background: "#fff" }}>
                                {(j.result_urls || []).slice(0, 1).map((u) => (
                                    <img key={u} src={absUrl(u)} alt="" style={{ width: "100%", aspectRatio: "4/3", objectFit: "cover" }} />
                                ))}
                                <div style={{ padding: "0.5rem 0.75rem", fontSize: "0.75rem", color: "#64748b" }}>
                                    {j.preset_id} · {j.status}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
