import { useCallback, useEffect, useMemo, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import { fetchOllamaStatus, ollamaReadySummary } from "../lib/ollamaStatus";
import { buildContinuityDirectorPayload } from "../lib/continuityEngine";
import { getContinuityProfile } from "../lib/continuityStore";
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
import DirectorEngineSelector from "./DirectorEngineSelector";
import "./director-lovable.css";

const DIRECTOR_HERO_ART = "/examples/example_director.jpg";

const DIRECTOR_STRUCTURE = [
    { n: "01", t: "Brief narrativo", d: "instrucción + objetivo" },
    { n: "02", t: "Lista de planos", d: "escena(s) · tono" },
    { n: "03", t: "Prompts imagen", d: "briefing foto / serie" },
    { n: "04", t: "Continuidad", d: "referencias · personaje" },
];

const DIRECTOR_RECENT_MOCK = [
    { t: "Perfume otoñal · 3 escenas", ts: "ahora", cover: "/assets/photo/photo/example_foto.jpg" },
    { t: "Reel editorial · 6 takes", ts: "ayer", cover: "/examples/example_director.jpg" },
    { t: "Cover moda · 12 props", ts: "hace 3 d", cover: "/assets/photo/photo/example_foto.jpg" },
];

const DIRECTOR_TEMPLATES_MOCK = ["Anuncio 3 escenas", "Storyboard 8 viñetas", "Editorial moda", "Trailer narrativo"];

const LS_MODEL_KEY = "genesis_narrative_prompt_model";

export default function NarrativePromptDirectorPanel({
    onError,
    onSendToImage,
    onSendToVideo,
    initialContinuityInstruction = "",
    initialContinuityGoal = "",
    initialContinuityNonce = 0,
    initialContinuityProfileId = "",
}) {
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
    const [engineHealth, setEngineHealth] = useState(null);
    const [engineHealthBusy, setEngineHealthBusy] = useState(false);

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
    // eslint-disable-next-line react-hooks/exhaustive-deps -- carga inicial única
    }, []);

    useEffect(() => {
        if (model) localStorage.setItem(LS_MODEL_KEY, model);
    }, [model]);

    useEffect(() => {
        if (!initialContinuityNonce) return;
        if (initialContinuityInstruction) setInstruction(initialContinuityInstruction);
        if (initialContinuityGoal) setGoal(initialContinuityGoal);
    }, [initialContinuityNonce, initialContinuityInstruction, initialContinuityGoal]);

    const refreshEngineHealth = useCallback(() => {
        if (!status?.engine_mode) return;
        const mode = status.engine_mode;
        setEngineHealthBusy(true);
        if (mode === "llama_server") {
            api
                .get("/narrative-prompt/llama-health")
                .then((r) =>
                    setEngineHealth({
                        ok: Boolean(r.data?.ok),
                        label: "llama-server",
                        message: r.data?.ok
                            ? `Modelos: ${r.data?.models_reported ?? "?"} · ${r.data?.url || ""}`
                            : r.data?.message || "Sin respuesta en llama-server",
                    })
                )
                .catch(() =>
                    setEngineHealth({
                        ok: false,
                        label: "llama-server",
                        message: "No se pudo llamar a GET /api/narrative-prompt/llama-health",
                    })
                )
                .finally(() => setEngineHealthBusy(false));
            return;
        }
        if (mode === "ollama") {
            Promise.all([
                api.get("/narrative/ollama-health").catch(() => ({ data: null })),
                fetchOllamaStatus({ force: true }).catch(() => null),
            ])
                .then(([healthRes, ollamaSt]) => {
                    const d = healthRes.data || {};
                    const ok = Boolean(d.primary_ok || d.fallback_ok || ollamaSt?.ollama_reachable);
                    const gemma = ollamaReadySummary(ollamaSt);
                    const modelLine = gemma.ok
                        ? gemma.label
                        : `Modelo activo: ${d.effective_model || d.primary_model || "—"}`;
                    setEngineHealth({
                        ok,
                        label: "Ollama",
                        message: ok
                            ? `${modelLine}${d.effective_model && gemma.ok ? ` · chat: ${d.effective_model}` : ""}`
                            : [d.primary_error, d.fallback_error, !ollamaSt?.ollama_reachable && "ollama serve"]
                                  .filter(Boolean)
                                  .join(" · ") || "Ollama no responde — ejecuta «ollama serve»",
                    });
                })
                .catch(() =>
                    setEngineHealth({
                        ok: false,
                        label: "Ollama",
                        message: "No se pudo comprobar Ollama (GET /api/narrative/ollama-health)",
                    })
                )
                .finally(() => setEngineHealthBusy(false));
            return;
        }
        setEngineHealth({
            ok: mode === "mock",
            label: mode,
            message:
                mode === "mock"
                    ? "Modo mock: respuestas locales sin LLM"
                    : `Motor «${mode}»: comprueba .env y reinicia el backend`,
        });
        setEngineHealthBusy(false);
    }, [status?.engine_mode]);

    useEffect(() => {
        if (status) refreshEngineHealth();
    }, [status, refreshEngineHealth]);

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

    const continuityPayload = useMemo(() => {
        if (!initialContinuityProfileId) return undefined;
        const profile = getContinuityProfile(initialContinuityProfileId);
        return buildContinuityDirectorPayload(profile);
    }, [initialContinuityProfileId]);

    const payloadCommon = () => {
        const body = {
            instruction: instruction.trim(),
            subject_image_urls: subjectUrls,
            style_reference_urls: styleUrls,
            location_context_urls: locUrls,
            model: model.trim(),
            character_id: characterId || undefined,
        };
        if (continuityPayload) body.continuity = continuityPayload;
        return body;
    };

    return (
        <div className="cf-director-lov" data-testid="narrative-prompt-director">
            <section className="cf-director-hero">
                <div className="cf-director-hero__inner">
                    <div className="cf-director-hero__copy">
                        <span className="cf-director-hero__eyebrow">
                            <Sparkles size={11} /> Crear · Director de prompts
                        </span>
                        <h1 className="cf-director-hero__title">
                            De la idea al <em>guion visual</em>.
                        </h1>
                        <p className="cf-director-hero__sub">
                            Conversación dirigida que convierte intuiciones en briefings, planos y prompts listos
                            para generar. Memoria de proyecto, tono editorial, continuidad cuidada.
                        </p>
                        <div className="cf-director-hero__actions">
                            <button
                                type="button"
                                className="cf-director-btn-primary"
                                disabled={busy || !instruction.trim()}
                                onClick={() => run("image-prompt", { ...payloadCommon(), goal: goal.trim() })}
                                data-testid="director-generate-brief"
                            >
                                {busy ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                                Generar briefing
                            </button>
                            <button
                                type="button"
                                className="cf-director-btn-ghost"
                                disabled={!output.trim()}
                                onClick={() => onSendToImage?.(output)}
                            >
                                <ImageIcon size={14} /> Enviar al generador
                            </button>
                        </div>
                    </div>
                    <div className="cf-director-hero__art" aria-hidden="true">
                        <img src={DIRECTOR_HERO_ART} alt="" />
                        <span className="cf-director-hero__halo" />
                    </div>
                </div>
            </section>

            <DirectorEngineSelector
                onEngineChanged={() => {
                    reloadStatus();
                    refreshEngineHealth();
                }}
            />

            {status && (
                <div
                    className={`cf-director-health-banner ${engineHealth?.ok ? "cf-director-health-banner--ok" : "cf-director-health-banner--warn"}`}
                    data-testid="director-engine-health"
                    role="status"
                >
                    <div className="cf-director-health-banner__row">
                        <span className={status.engine_mode === "mock" ? "cf-director-pill--warn" : "cf-director-pill--ok"}>
                            Motor: {status.engine_mode}
                        </span>
                        <span className={engineHealth?.ok ? "cf-director-pill--ok" : "cf-director-pill--warn"}>
                            {engineHealthBusy
                                ? "Comprobando LLM…"
                                : engineHealth?.ok
                                  ? `${engineHealth.label} · conectado`
                                  : `${engineHealth?.label || "LLM"} · sin conexión`}
                        </span>
                        <button
                            type="button"
                            className="cf-director-btn-ghost"
                            disabled={engineHealthBusy}
                            onClick={refreshEngineHealth}
                        >
                            Recomprobar
                        </button>
                    </div>
                    {!engineHealthBusy && engineHealth?.message && (
                        <p className="cf-director-health-banner__msg">
                            {engineHealth.ok ? engineHealth.message : `⚠ ${engineHealth.message}`}
                        </p>
                    )}
                </div>
            )}

            <div className="cf-director-layout">
                <div className="cf-director-main">
                    <div className="cf-director-paper">
                        <div className="cf-director-paper__head">
                            <div className="cf-director-paper__avatar">
                                <img src={DIRECTOR_HERO_ART} alt="" />
                            </div>
                            <div>
                                <div className="cf-director-paper__title">Director · sesión activa</div>
                                <div className="cf-director-paper__meta">
                                    {model || "sin modelo"} · {instruction.trim() ? "briefing en curso" : "esperando instrucción"}
                                </div>
                            </div>
                            <span className="cf-director-paper__chip">
                                <Sparkles size={11} style={{ color: "hsl(var(--lov-accent))" }} /> {tone || "editorial"}
                            </span>
                        </div>
                        <div className="cf-director-paper__body">
                            <div className="cf-director-quick">
                                <button type="button" disabled title="Próximamente">+ contexto</button>
                                <button type="button" disabled title="Próximamente">+ referencia</button>
                                <button type="button" disabled title="Próximamente">+ LoRA</button>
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

                                <section
                                    className="npd-card"
                                    title="Arrastra fotos aquí o elige archivos"
                                    {...photoDropProps({
                                        onFiles: (files) => uploadMany(files, setSubjectUrls),
                                        onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                                    })}
                                >
                                    <h3 className="npd-card__title">
                                        <User size={16} /> Sujeto / modelo
                                    </h3>
                                    <p className="npd-label">Arrastra fotos aquí o elige archivos.</p>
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

                                <section
                                    className="npd-card"
                                    title="Arrastra fotos aquí o elige archivos"
                                    {...photoDropProps({
                                        onFiles: (files) => uploadMany(files, setStyleUrls),
                                        onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                                    })}
                                >
                                    <h3 className="npd-card__title">
                                        <Palette size={16} /> Referencia estética
                                    </h3>
                                    <p className="npd-label">Arrastra fotos aquí o elige archivos.</p>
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

                                <section
                                    className="npd-card"
                                    title="Arrastra fotos aquí o elige archivos"
                                    {...photoDropProps({
                                        onFiles: (files) => uploadMany(files, setLocUrls),
                                        onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                                    })}
                                >
                                    <h3 className="npd-card__title">
                                        <MapPin size={16} /> Localización / contexto
                                    </h3>
                                    <p className="npd-label">Arrastra fotos aquí o elige archivos.</p>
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
                        </div>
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
                            <button type="button" className="cf-director-btn-primary" disabled={busy} onClick={() => run("image-prompt", { ...payloadCommon(), goal: goal.trim() })}>
                                {busy ? <Loader2 size={16} className="animate-spin" /> : <Wand2 size={16} />}
                                Generar briefing foto / serie
                            </button>
                            <button type="button" className="cf-director-btn-ghost" disabled={busy} onClick={() => run("scene", { ...payloadCommon(), tone, scene_count: sceneCount })}>
                                Escena(s)
                            </button>
                            <button
                                type="button"
                                className="cf-director-btn-ghost"
                                disabled={busy}
                                onClick={() => run("series", { ...payloadCommon(), series_title: seriesTitle, episodes_hint: episodesHint })}
                            >
                                Serie
                            </button>
                            <button
                                type="button"
                                className="cf-director-btn-ghost"
                                disabled={busy}
                                onClick={() => run("video-prompt", { ...payloadCommon(), duration_seconds_hint: durationSec })}
                            >
                                <Video size={16} /> Brief vídeo
                            </button>
                            <button
                                type="button"
                                className="cf-director-btn-ghost"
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
                            <button type="button" className="cf-director-btn-primary" disabled={!output.trim()} onClick={() => onSendToImage?.(output)}>
                                <ImageIcon size={16} /> Enviar texto a laboratorio de imagen
                            </button>
                            <button type="button" className="cf-director-btn-ghost" disabled={!output.trim()} onClick={() => onSendToVideo?.(output)}>
                                <Send size={16} /> Enviar texto a Texto → Vídeo
                            </button>
                        </div>
                    </section>
                </div>

                <aside className="cf-director-aside">
                    <div className="cf-director-aside-surface">
                        <div className="cf-director-eyebrow">Estructura</div>
                        <ol className="cf-director-structure">
                            {DIRECTOR_STRUCTURE.map((s) => (
                                <li key={s.n}>
                                    <span className="cf-director-structure__n">{s.n}</span>
                                    <div>
                                        <div>{s.t}</div>
                                        <div className="cf-director-structure__d">{s.d}</div>
                                    </div>
                                </li>
                            ))}
                        </ol>
                    </div>

                    <div className="cf-director-aside-surface">
                        <div className="cf-director-eyebrow">Briefings recientes</div>
                        <div className="cf-director-recent">
                            {DIRECTOR_RECENT_MOCK.map((b) => (
                                <div key={b.t} className="cf-director-recent__item">
                                    <img src={b.cover} alt="" />
                                    <div>
                                        <strong>{b.t}</strong>
                                        <span>{b.ts}</span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="cf-director-aside-surface">
                        <div className="cf-director-eyebrow">
                            <FileText size={13} style={{ display: "inline", marginRight: "0.35rem", verticalAlign: "-2px", color: "hsl(var(--lov-accent))" }} />
                            Plantillas
                        </div>
                        <div className="cf-director-templates">
                            {DIRECTOR_TEMPLATES_MOCK.map((t) => (
                                <button key={t} type="button" disabled title="Próximamente">{t}</button>
                            ))}
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    );
}
