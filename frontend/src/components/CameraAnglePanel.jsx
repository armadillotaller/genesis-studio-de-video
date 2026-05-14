import { useCallback, useEffect, useMemo, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { Camera, Image as ImageIcon, Loader2, RefreshCw, Upload } from "lucide-react";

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
            return "Motor en modo mock: PNG de aviso + JSON de metadatos; no hay llamada a proveedor externo.";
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
        <div className="camera-ia space-y-5" data-testid="camera-angle-panel">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                    <h2 className="text-lg font-semibold flex items-center gap-2">
                        <Camera size={20} /> Cámara IA · Multiángulo
                    </h2>
                    <p className="text-sm mt-1" style={{ color: "var(--text-muted)" }}>
                        Foto multiángulo vía proveedor externo (fal / Replicate / endpoint). Sin Qwen local ni pesos gigantes: mock funcional
                        hoy; ComfyUI solo como opción legacy.
                    </p>
                </div>
                <button type="button" className="btn btn-ghost" onClick={() => { refreshMeta(); refreshResults(); }}>
                    <RefreshCw size={14} /> Refrescar
                </button>
            </div>

            {warnBanner && (
                <div className="text-sm p-3 rounded border" style={{ borderColor: "var(--warn, #b45309)", background: "rgba(180,83,9,0.08)" }}>
                    {warnBanner}
                </div>
            )}

            <div className="grid gap-4 md:grid-cols-2">
                <section className="char-panel space-y-3">
                    <div className="label">Entrada</div>
                    <div className="flex flex-wrap gap-2">
                        <label className="btn btn-primary cursor-pointer">
                            <Upload size={14} /> Subir imagen
                            <input type="file" accept="image/*" className="hidden" disabled={busy} onChange={handleUpload} />
                        </label>
                    </div>
                    {imageUrl ? (
                        <div className="mt-2">
                            <img src={absUrl(imageUrl)} alt="" className="max-h-48 rounded border object-contain" style={{ borderColor: "var(--border)" }} />
                            <p className="text-xs mt-1 font-mono break-all" style={{ color: "var(--text-muted)" }}>{imageUrl}</p>
                        </div>
                    ) : null}

                    <div>
                        <div className="label mt-2">Personaje (opcional)</div>
                        <select
                            className="select mt-1 w-full"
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
                                <option key={c.id} value={c.id}>
                                    {c.name}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div>
                        <div className="label mt-2">Recientes (FLUX)</div>
                        <div className="flex flex-wrap gap-2 mt-1">
                            {recentJobs.map((j) => (
                                <button
                                    key={j.id}
                                    type="button"
                                    className="g2-chip-action"
                                    onClick={() => setImageUrl(j.thumbnail_url)}
                                >
                                    <ImageIcon size={12} /> {(j.prompt || j.id).slice(0, 20)}…
                                </button>
                            ))}
                            {!recentJobs.length ? <span className="text-xs" style={{ color: "var(--text-muted)" }}>Sin imágenes FLUX recientes.</span> : null}
                        </div>
                    </div>
                </section>

                <section className="char-panel space-y-3">
                    <div>
                        <div className="label">Preset de cámara</div>
                        <select className="select mt-1 w-full" value={presetId} onChange={(e) => setPresetId(e.target.value)}>
                            {presets.map((p) => (
                                <option key={p.id} value={p.id}>{p.label}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <div className="label">Encuadre / distancia</div>
                        <select className="select mt-1 w-full" value={framing} onChange={(e) => setFraming(e.target.value)}>
                            {framingOpts.map((f) => (
                                <option key={f} value={f}>{f}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <div className="label">Motor (opcional: por defecto env)</div>
                        <select className="select mt-1 w-full" value={engineMode} onChange={(e) => setEngineMode(e.target.value)}>
                            <option value="">(predeterminado del servidor)</option>
                            {ENGINES.map((m) => (
                                <option key={m.id} value={m.id}>{m.label}</option>
                            ))}
                        </select>
                    </div>
                    <button type="button" className="btn btn-primary w-full mt-2" disabled={busy} onClick={runGenerate}>
                        {busy ? <Loader2 className="animate-spin inline" size={16} /> : null} Generar
                    </button>
                </section>
            </div>

            {activeJob ? (
                <section className="char-panel space-y-2">
                    <div className="label">Job activo</div>
                    <p className="text-sm font-mono">id: {activeJob.id} · estado: <strong>{activeJob.status}</strong></p>
                    {activeJob.error_message ? <p className="text-sm text-red-600">{activeJob.error_message}</p> : null}
                    {activeJob.result_urls?.length ? (
                        <div className="flex flex-wrap gap-2">
                            {activeJob.result_urls.map((u) => (
                                <a key={u} href={absUrl(u)} target="_blank" rel="noreferrer" className="block">
                                    <img src={absUrl(u)} alt="" className="h-40 rounded border" style={{ borderColor: "var(--border)" }} />
                                </a>
                            ))}
                        </div>
                    ) : null}
                    {activeJob.status === "completed" && activeJob.result_urls?.length ? (
                        <div className="flex flex-wrap gap-2">
                            {activeJob.result_urls.map((u) => (
                                <a
                                    key={`dl-${u}`}
                                    href={absUrl(u)}
                                    download
                                    className="btn btn-ghost"
                                >
                                    Descargar resultado
                                </a>
                            ))}
                        </div>
                    ) : null}
                    {activeJob.status === "completed" && characterId ? (
                        <button type="button" className="btn btn-ghost" disabled={busy} onClick={attachToCharacter}>
                            Asociar a ficha del personaje
                        </button>
                    ) : null}
                </section>
            ) : null}

            <section className="char-panel space-y-2">
                <div className="label">Resultados recientes</div>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {results.map((j) => (
                        <div key={j.id} className="rounded border p-2 text-xs" style={{ borderColor: "var(--border)" }}>
                            <div className="font-mono truncate">{j.id}</div>
                            <div>{j.status} · {j.preset_id}</div>
                            {(j.result_urls || []).map((u) => (
                                <img key={u} src={absUrl(u)} alt="" className="mt-2 w-full rounded object-cover max-h-32" />
                            ))}
                        </div>
                    ))}
                    {!results.length ? <span style={{ color: "var(--text-muted)" }}>Aún no hay jobs.</span> : null}
                </div>
            </section>

            <section className="text-xs space-y-1 p-3 rounded" style={{ background: "var(--surface-2)", color: "var(--text-muted)" }}>
                <div><strong>Proveedor externo:</strong> variables <code>CAMERA_ENGINE_MODE</code>, <code>CAMERA_PROVIDER_URL</code>, <code>CAMERA_PROVIDER_TOKEN</code>, <code>CAMERA_WEBHOOK_PUBLIC_BASE_URL</code> (imagen pública para APIs que exijan URL).</div>
                <div><strong>ComfyUI (legacy):</strong> solo si <code>CAMERA_ENGINE_MODE=comfyui</code>; workflow con <code>LoadImage</code> y <code>GENESIS_CAMERA_PROMPT</code> en <code>CAMERA_COMFYUI_WORKFLOW_PATH</code>.</div>
            </section>
        </div>
    );
}
