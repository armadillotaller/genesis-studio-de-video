import { useCallback, useEffect, useMemo, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import {
    FileText,
    Image as ImageIcon,
    Loader2,
    MapPin,
    Palette,
    Send,
    Sparkles,
    User,
    Video,
    Wand2,
} from "lucide-react";

const LS_MODEL_KEY = "genesis_narrative_prompt_model";

export default function NarrativePromptDirectorPanel({ onError, onSendToImage, onSendToVideo }) {
    const [status, setStatus] = useState(null);
    const [presets, setPresets] = useState(null);
    const [characters, setCharacters] = useState([]);
    const [characterId, setCharacterId] = useState("");

    const [model, setModel] = useState(() => localStorage.getItem(LS_MODEL_KEY) || "");
    const [instruction, setInstruction] = useState("");
    const [goal, setGoal] = useState("");
    const [tone, setTone] = useState("editorial");
    const [sceneCount, setSceneCount] = useState(6);
    const [seriesTitle, setSeriesTitle] = useState("");
    const [episodesHint, setEpisodesHint] = useState(5);
    const [durationSec, setDurationSec] = useState(24);

    const [subjectUrls, setSubjectUrls] = useState([]);
    const [styleUrls, setStyleUrls] = useState([]);
    const [locUrls, setLocUrls] = useState([]);

    const [output, setOutput] = useState("");
    const [busy, setBusy] = useState(false);
    const [lastMeta, setLastMeta] = useState(null);
    const [llamaHealth, setLlamaHealth] = useState(null);
    const [llamaHealthBusy, setLlamaHealthBusy] = useState(false);

    const modelList = useMemo(() => {
        const p = presets?.model_profiles;
        return Array.isArray(p) ? p : [];
    }, [presets]);

    useEffect(() => {
        api
            .get("/narrative-prompt/status")
            .then((r) => setStatus(r.data))
            .catch(() => setStatus(null));
        api
            .get("/narrative-prompt/presets")
            .then((r) => setPresets(r.data))
            .catch(() => setPresets(null));
        api
            .get("/characters")
            .then((r) => setCharacters(Array.isArray(r.data) ? r.data : []))
            .catch(() => setCharacters([]));
    }, []);

    useEffect(() => {
        if (model) localStorage.setItem(LS_MODEL_KEY, model);
    }, [model]);

    const refreshLlamaHealth = useCallback(() => {
        setLlamaHealthBusy(true);
        api
            .get("/narrative-prompt/llama-health")
            .then((r) => setLlamaHealth(r.data))
            .catch(() => setLlamaHealth({ ok: false, message: "No se pudo llamar a /narrative-prompt/llama-health" }))
            .finally(() => setLlamaHealthBusy(false));
    }, []);

    useEffect(() => {
        if (status?.engine_mode === "llama_server") refreshLlamaHealth();
    }, [status?.engine_mode, refreshLlamaHealth]);

    useEffect(() => {
        if (model) return;
        if (!status) return;
        if (status.engine_mode === "llama_server" && status.llama_server_model) {
            setModel(status.llama_server_model);
            return;
        }
        if (status.default_model) setModel(status.default_model);
    }, [status, model]);

    const uploadMany = useCallback(
        async (files, push) => {
            for (const file of files) {
                const fd = new FormData();
                fd.append("file", file);
                try {
                    const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                    if (r.data?.url) push((prev) => [...prev, r.data.url]);
                } catch (e) {
                    onError?.(formatAxiosDetail(e));
                    return;
                }
            }
        },
        [onError]
    );

    const run = useCallback(
        async (path, body) => {
            setBusy(true);
            setLastMeta(null);
            try {
                const r = await api.post(`/narrative-prompt/${path}`, { ...body, model: model || undefined });
                setLastMeta(r.data);
                if (r.data?.status === "needs_configuration") {
                    setOutput(r.data?.message || "needs_configuration");
                    return;
                }
                if (r.data?.status === "error") {
                    onError?.(r.data?.message || "Error del motor textual");
                    setOutput(r.data?.message || "");
                    return;
                }
                setOutput(r.data?.text || "");
            } catch (e) {
                onError?.(formatAxiosDetail(e));
            } finally {
                setBusy(false);
            }
        },
        [model, onError]
    );

    const payloadCommon = () => ({
        instruction: instruction.trim(),
        subject_image_urls: subjectUrls,
        style_reference_urls: styleUrls,
        location_context_urls: locUrls,
        model: model.trim(),
        character_id: characterId || undefined,
    });

    return (
        <div className="npd-shell" data-testid="narrative-prompt-director">
            {/* ── Hero band ─────────────────────────────────────────── */}
            <div className="studio-hero-band npd-hero">
                <div className="studio-hero-band__img">
                    <img src="/examples/example_director.jpg" alt="Director de prompts" loading="lazy" />
                </div>
                <div className="studio-hero-band__body">
                    <span className="studio-hero-band__eyebrow">IA textual · llama-server / Ollama</span>
                    <h2 className="studio-hero-band__title">Director de prompts</h2>
                    <p className="studio-hero-band__desc">
                        Escribe un briefing creativo y el Director genera el texto que alimenta tus imágenes o vídeos:
                        escenas, shot list, prompt maestro y guión de serie. No genera píxeles aquí — envía el resultado al
                        laboratorio de imagen o al generador de vídeo.
                    </p>
                    <div className="studio-steps studio-steps--row">
                        <div className="studio-step"><div className="studio-step__n">1</div><div className="studio-step__t">Escribe briefing</div></div>
                        <div className="studio-step"><div className="studio-step__n">2</div><div className="studio-step__t">Elige tono y escenas</div></div>
                        <div className="studio-step"><div className="studio-step__n">3</div><div className="studio-step__t">Genera dirección</div></div>
                        <div className="studio-step"><div className="studio-step__n">4</div><div className="studio-step__t">Envía a imagen / vídeo</div></div>
                    </div>
                    {/* Estado técnico discreto */}
                    {status && (
                        <div className="npd-status-pill">
                            <span className={status.engine_mode === "mock" ? "npd-pill--warn" : "npd-pill--ok"}>
                                Motor: {status.engine_mode}
                                {status.engine_mode === "mock" ? " · modo local sin red" : ""}
                            </span>
                            {status.engine_mode === "llama_server" && (
                                <>
                                    <span className={llamaHealth?.ok ? "npd-pill--ok" : "npd-pill--warn"}>
                                        {llamaHealthBusy ? "Comprobando…" : llamaHealth?.ok ? "llama-server OK" : "llama-server sin respuesta"}
                                    </span>
                                    <button type="button" className="g2-btn g2-btn--ghost g2-btn--xs" disabled={llamaHealthBusy} onClick={refreshLlamaHealth}>
                                        Recomprobar
                                    </button>
                                </>
                            )}
                        </div>
                    )}
                </div>
            </div>

            <div className="npd-grid">
                <section className="npd-card">
                    <h3 className="npd-card__title">
                        <Sparkles size={16} /> Modelo textual
                    </h3>
                    <label className="npd-label">Perfil rápido</label>
                    <select
                        className="npd-input"
                        value={modelList.some((x) => x.model === model) ? model : ""}
                        onChange={(e) => {
                            const v = e.target.value;
                            if (!v) return;
                            setModel(v);
                        }}
                    >
                        <option value="">— Elegir —</option>
                        {modelList.map((p) => (
                            <option key={p.id} value={p.model}>
                                {p.label}
                            </option>
                        ))}
                    </select>
                    <label className="npd-label">
                        {status?.engine_mode === "llama_server"
                            ? "Modelo en API (llama-server; suele ser gpt-4)"
                            : "Modelo Ollama (texto libre)"}
                    </label>
                    <input
                        className="npd-input"
                        placeholder={
                            status?.engine_mode === "llama_server"
                                ? "gpt-4 (o el id que arranques en llama-server)"
                                : "hf.co/… o gemma4:e4b"
                        }
                        value={model}
                        onChange={(e) => setModel(e.target.value)}
                    />
                    <label className="npd-label">Personaje (opcional · FASE 3)</label>
                    <select className="npd-input" value={characterId} onChange={(e) => setCharacterId(e.target.value)}>
                        <option value="">— Sin ficha —</option>
                        {characters.map((c) => (
                            <option key={c.id} value={c.id}>
                                {c.name || c.id}
                            </option>
                        ))}
                    </select>
                </section>

                <section className="npd-card">
                    <h3 className="npd-card__title">
                        <User size={16} /> Sujeto / modelo
                    </h3>
                    <input
                        type="file"
                        accept="image/*"
                        multiple
                        className="npd-file"
                        onChange={(e) => uploadMany(Array.from(e.target.files || []), setSubjectUrls)}
                    />
                    <ul className="npd-thumbs">
                        {subjectUrls.map((u) => (
                            <li key={u}>
                                <img src={absUrl(u)} alt="" />
                            </li>
                        ))}
                    </ul>
                </section>

                <section className="npd-card">
                    <h3 className="npd-card__title">
                        <Palette size={16} /> Referencia estética
                    </h3>
                    <input
                        type="file"
                        accept="image/*"
                        multiple
                        className="npd-file"
                        onChange={(e) => uploadMany(Array.from(e.target.files || []), setStyleUrls)}
                    />
                    <ul className="npd-thumbs">
                        {styleUrls.map((u) => (
                            <li key={u}>
                                <img src={absUrl(u)} alt="" />
                            </li>
                        ))}
                    </ul>
                </section>

                <section className="npd-card">
                    <h3 className="npd-card__title">
                        <MapPin size={16} /> Localización / contexto
                    </h3>
                    <input
                        type="file"
                        accept="image/*"
                        multiple
                        className="npd-file"
                        onChange={(e) => uploadMany(Array.from(e.target.files || []), setLocUrls)}
                    />
                    <ul className="npd-thumbs">
                        {locUrls.map((u) => (
                            <li key={u}>
                                <img src={absUrl(u)} alt="" />
                            </li>
                        ))}
                    </ul>
                </section>
            </div>

            <section className="npd-card npd-card--wide">
                <h3 className="npd-card__title">
                    <FileText size={16} /> Briefing
                </h3>
                <textarea
                    className="npd-textarea"
                    rows={5}
                    placeholder="Describe la serie, escenas deseadas (puente, canal, góndola…), tono editorial, etc."
                    value={instruction}
                    onChange={(e) => setInstruction(e.target.value)}
                />
                <label className="npd-label">Objetivo creativo adicional (image-prompt)</label>
                <textarea className="npd-textarea" rows={3} placeholder="Opcional" value={goal} onChange={(e) => setGoal(e.target.value)} />

                <div className="npd-row">
                    <div>
                        <label className="npd-label">Tono (escena)</label>
                        <input className="npd-input" value={tone} onChange={(e) => setTone(e.target.value)} />
                    </div>
                    <div>
                        <label className="npd-label">Nº planos orientativo</label>
                        <input
                            type="number"
                            className="npd-input"
                            min={1}
                            max={32}
                            value={sceneCount}
                            onChange={(e) => setSceneCount(Number(e.target.value))}
                        />
                    </div>
                    <div>
                        <label className="npd-label">Título serie</label>
                        <input className="npd-input" value={seriesTitle} onChange={(e) => setSeriesTitle(e.target.value)} />
                    </div>
                    <div>
                        <label className="npd-label">Entregas serie</label>
                        <input
                            type="number"
                            className="npd-input"
                            min={1}
                            max={80}
                            value={episodesHint}
                            onChange={(e) => setEpisodesHint(Number(e.target.value))}
                        />
                    </div>
                    <div>
                        <label className="npd-label">Duración vídeo (s)</label>
                        <input
                            type="number"
                            className="npd-input"
                            min={3}
                            max={900}
                            value={durationSec}
                            onChange={(e) => setDurationSec(Number(e.target.value))}
                        />
                    </div>
                </div>

                <div className="npd-actions">
                    <button type="button" className="g2-btn g2-btn--primary" disabled={busy} onClick={() => run("image-prompt", { ...payloadCommon(), goal: goal.trim() })}>
                        {busy ? <Loader2 size={16} className="animate-spin" /> : <Wand2 size={16} />}
                        Generar briefing foto / serie
                    </button>
                    <button type="button" className="g2-btn g2-btn--ghost" disabled={busy} onClick={() => run("scene", { ...payloadCommon(), tone, scene_count: sceneCount })}>
                        Escena(s)
                    </button>
                    <button
                        type="button"
                        className="g2-btn g2-btn--ghost"
                        disabled={busy}
                        onClick={() => run("series", { ...payloadCommon(), series_title: seriesTitle, episodes_hint: episodesHint })}
                    >
                        Serie
                    </button>
                    <button
                        type="button"
                        className="g2-btn g2-btn--ghost"
                        disabled={busy}
                        onClick={() => run("video-prompt", { ...payloadCommon(), duration_seconds_hint: durationSec })}
                    >
                        <Video size={16} /> Brief vídeo
                    </button>
                    <button
                        type="button"
                        className="g2-btn g2-btn--ghost"
                        disabled={busy}
                        onClick={() =>
                            run("generate", {
                                messages: [{ role: "user", content: instruction.trim() || "Brief creativo" }],
                                subject_image_urls: subjectUrls,
                                style_reference_urls: styleUrls,
                                location_context_urls: locUrls,
                                model: model.trim(),
                                character_id: characterId || undefined,
                            })
                        }
                    >
                        Chat libre
                    </button>
                </div>
            </section>

            <section className="npd-card npd-card--wide">
                <h3 className="npd-card__title">Salida (editable)</h3>
                <textarea className="npd-textarea npd-textarea--out" rows={18} value={output} onChange={(e) => setOutput(e.target.value)} />
                {lastMeta?.output_file && (
                    <p className="npd-meta">
                        Guardado: <code>{lastMeta.output_file}</code> · modelo usado: {lastMeta.model_used || "—"}
                    </p>
                )}
                <div className="npd-actions">
                    <button type="button" className="g2-btn g2-btn--primary" disabled={!output.trim()} onClick={() => onSendToImage?.(output)}>
                        <ImageIcon size={16} /> Enviar texto a laboratorio de imagen
                    </button>
                    <button type="button" className="g2-btn g2-btn--ghost" disabled={!output.trim()} onClick={() => onSendToVideo?.(output)}>
                        <Send size={16} /> Enviar texto a Texto → Vídeo
                    </button>
                </div>
            </section>
        </div>
    );
}
