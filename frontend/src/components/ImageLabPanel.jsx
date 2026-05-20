import { useCallback, useEffect, useMemo, useState } from "react";
import { Cpu, Download, Image as ImageIcon, Loader2, Maximize2, Palette, Sparkles, Wand2, Cloud } from "lucide-react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { EFFECT_CATALOG } from "../lib/moduleExamples";

const MAX_SIDE_CHOICES = [
    { label: "HD ~1920", value: 1920 },
    { label: "2K ~2560", value: 2560 },
    { label: "4K ~3840", value: 3840 },
    { label: "4K+ 4096", value: 4096 },
];

/**
 * Laboratorio de imagen: efectos/upscale locales (Pillow) y opcional FLUX (HF API o diffusers).
 * variant: "effects" | "upscale" | "studio" (studio: efectos + upscale + FLUX si onFluxSubmit)
 */
export default function ImageLabPanel({
    variant = "studio",
    initialEffectId = null,
    initialIllustrationStyleId = "",
    initialIllustrationStyleNonce = 0,
    engineStatus,
    onError,
    onFluxSubmit,
    submitting = false,
}) {
    const [tab, setTab] = useState(() => (variant === "upscale" ? "upscale" : variant === "effects" ? "effects" : "effects"));
    const [file, setFile] = useState(null);
    const [preview, setPreview] = useState("");
    const [resultUrl, setResultUrl] = useState("");
    const [busy, setBusy] = useState(false);
    const [maxSide, setMaxSide] = useState(3840);
    const [effectId, setEffectId] = useState("filmgrain");
    const [meta, setMeta] = useState(null);

    const [fluxPrompt, setFluxPrompt] = useState("");
    const [fluxMode, setFluxMode] = useState("hf_api");
    const [fluxW, setFluxW] = useState(512);
    const [fluxH, setFluxH] = useState(512);
    const [fluxSteps, setFluxSteps] = useState(4);
    const [fluxHfModel, setFluxHfModel] = useState("");
    const [fluxLocalModel, setFluxLocalModel] = useState("");
    const [illusStyles, setIllusStyles] = useState([]);
    const [illusGroup, setIllusGroup] = useState("Illustration Styles");
    const [illusStyleId, setIllusStyleId] = useState("");
    const [illusEngine, setIllusEngine] = useState("flux");
    const [illusFooocusOk, setIllusFooocusOk] = useState(false);

    const comfyReady = engineStatus?.mode === "local_comfyui" && (engineStatus?.comfyui_url || "").length > 0;

    useEffect(() => {
        if (tab === "flux" && !onFluxSubmit) setTab("effects");
    }, [tab, onFluxSubmit]);

    useEffect(() => {
        if (variant === "upscale") setTab("upscale");
        else if (variant === "effects") setTab("effects");
        else setTab("effects");
    }, [variant]);

    useEffect(() => {
        if (initialEffectId) {
            setEffectId(initialEffectId);
            setTab("effects");
        }
    }, [initialEffectId]);

    useEffect(() => {
        if (initialIllustrationStyleId) {
            setIllusStyleId(initialIllustrationStyleId);
            setTab("flux");
        }
    }, [initialIllustrationStyleId, initialIllustrationStyleNonce]);

    useEffect(() => {
        let cancelled = false;
        (async () => {
            try {
                const r = await api.get("/illustration-styles");
                if (cancelled) return;
                setIllusGroup(r.data?.group || "Illustration Styles");
                setIllusFooocusOk(Boolean(r.data?.fooocus_loaded));
                const all = Array.isArray(r.data?.styles) ? r.data.styles : [];
                setIllusStyles(all.filter((s) => s.ui_visible !== false));
            } catch {
                if (!cancelled) setIllusStyles([]);
            }
        })();
        return () => {
            cancelled = true;
        };
    }, []);

    useEffect(() => {
        if (!file) {
            setPreview("");
            return;
        }
        const u = URL.createObjectURL(file);
        setPreview(u);
        return () => URL.revokeObjectURL(u);
    }, [file]);

    const postForm = useCallback(
        async (path, extra) => {
            if (!file) {
                onError?.("Selecciona una imagen.");
                return;
            }
            setBusy(true);
            setResultUrl("");
            setMeta(null);
            try {
                const fd = new FormData();
                fd.append("file", file);
                Object.entries(extra || {}).forEach(([k, v]) => fd.append(k, String(v)));
                const r = await api.post(path, fd, { headers: { "Content-Type": "multipart/form-data" } });
                setResultUrl(r.data.url || "");
                setMeta(r.data);
            } catch (e) {
                onError?.(formatAxiosDetail(e));
            } finally {
                setBusy(false);
            }
        },
        [file, onError]
    );

    const downloadResult = () => {
        if (!resultUrl) return;
        const a = document.createElement("a");
        a.href = absUrl(resultUrl);
        a.download = "genesis-lab.png";
        a.click();
    };

    const FLUX_SIZE_PRESETS = useMemo(
        () => [
            { label: "512²", w: 512, h: 512 },
            { label: "768×512", w: 768, h: 512 },
            { label: "1024²", w: 1024, h: 1024 },
            { label: "9:16", w: 576, h: 1024 },
        ],
        []
    );

    const runFlux = useCallback(
        async (overrides = {}) => {
            const p = fluxPrompt.trim();
            if (!p) {
                onError?.("Escribe un prompt para FLUX.");
                return;
            }
            if (!onFluxSubmit) return;
            const sid = overrides.illustration_style_id ?? illusStyleId;
            const body = {
                prompt: p,
                flux_mode: overrides.flux_mode ?? fluxMode,
                width: overrides.width ?? fluxW,
                height: overrides.height ?? fluxH,
                steps: overrides.steps ?? fluxSteps,
                hf_model: (overrides.hf_model ?? fluxHfModel).trim(),
                local_model: (overrides.local_model ?? fluxLocalModel).trim(),
                illustration_style_id: sid || "",
                illustration_engine:
                    overrides.illustration_engine ??
                    (illusEngine === "comfyui" && comfyReady ? "comfyui" : "flux"),
            };
            try {
                await onFluxSubmit(body);
            } catch (e) {
                onError?.(formatAxiosDetail(e));
            }
        },
        [
            fluxPrompt,
            fluxMode,
            fluxW,
            fluxH,
            fluxSteps,
            fluxHfModel,
            fluxLocalModel,
            illusStyleId,
            illusEngine,
            comfyReady,
            onFluxSubmit,
            onError,
        ]
    );

    const tabs = useMemo(() => {
        if (variant === "studio") {
            const t = [
                { id: "effects", label: "Efectos", icon: Palette },
                { id: "upscale", label: "Upscale", icon: Maximize2 },
            ];
            if (onFluxSubmit) t.push({ id: "flux", label: "FLUX", icon: Wand2 });
            return t;
        }
        if (variant === "effects") return [{ id: "effects", label: "Efectos", icon: Palette }];
        return [{ id: "upscale", label: "Upscale", icon: Maximize2 }];
    }, [variant, onFluxSubmit]);

    return (
        <div className="g2-image-lab" data-testid="image-lab-panel">
            {/* Hero band compacto */}
            <div className="ilab-hero-row">
                <div className="ilab-hero-row__body">
                    <span className="studio-hero-band__eyebrow">Pillow · FLUX · Upscale local</span>
                    <h2 className="studio-hero-band__title" style={{ fontSize: "1.1rem" }}>Laboratorio de imagen</h2>
                    <p className="studio-hero-band__desc" style={{ marginBottom: 0 }}>
                        Aplica efectos cinematográficos, amplía resolución hasta 4K y genera variantes con FLUX —
                        todo en local sin coste por inferencia.
                    </p>
                </div>
            </div>

            <div className="g2-image-lab__tabs">
                {tabs.map((t) => {
                    const I = t.icon;
                    return (
                        <button
                            key={t.id}
                            type="button"
                            className={`g2-il-tab${tab === t.id ? " g2-il-tab--on" : ""}`}
                            onClick={() => setTab(t.id)}
                        >
                            <I size={14} /> {t.label}
                        </button>
                    );
                })}
            </div>

            <div className="g2-image-lab__grid">
                <div className="g2-image-lab__col">
                    {tab === "flux" ? (
                        <div className="g2-muted-sm space-y-3" style={{ lineHeight: 1.5 }}>
                            <div className="flex items-start gap-2">
                                <Cloud size={18} className="shrink-0 mt-0.5" style={{ color: "var(--hf)" }} />
                                <div>
                                    <strong className="text-[var(--text)]">hf_api</strong>
                                    <p className="mb-0 mt-1">
                                        Hugging Face Inference API (token en Motor o variable{" "}
                                        <code className="font-mono text-[11px]">HF_TOKEN</code>). Cuota gratuita con
                                        límites; el modelo por defecto del servidor es un merge sin restricciones BFL
                                        (configurable con variables de entorno).
                                    </p>
                                </div>
                            </div>
                            <div className="flex items-start gap-2">
                                <Cpu size={18} className="shrink-0 mt-0.5" style={{ color: "var(--ok)" }} />
                                <div>
                                    <strong className="text-[var(--text)]">local</strong>
                                    <p className="mb-0 mt-1">
                                        <code className="font-mono text-[11px]">torch</code> +{" "}
                                        <code className="font-mono text-[11px]">diffusers</code> en el servidor Génesis.
                                        GPU modesta: resoluciones bajas; el primer arranque descarga pesos
                                        del Hub. El servidor usa por defecto un merge sin restricciones BFL; puedes
                                        fijar otro id o carpeta en variables de entorno.
                                    </p>
                                </div>
                            </div>
                            <div
                                className="mt-2 pt-3 border-t"
                                style={{ borderColor: "var(--border)" }}
                            >
                                <strong className="text-[var(--text)] text-[12px]">Estrategia manual (muchas imágenes)</strong>
                                <ul className="mb-0 mt-1.5 pl-4 list-disc space-y-1 text-[11px]">
                                    <li>
                                        Itera barato: bocetos <strong>local</strong> pequeños (CPU/RAM); afinas el prompt
                                        sin créditos de API.
                                    </li>
                                    <li>
                                        Cuando una composición encaje, un solo pase <strong>HF API</strong> en tamaño
                                        grande para el asset del libro.
                                    </li>
                                    <li>
                                        Colab / Tensor / Together son complementos fuera de esta pantalla; aquí el
                                        flujo es &quot;boceto → final&quot; con dos botones.
                                    </li>
                                </ul>
                            </div>
                        </div>
                    ) : (
                        <>
                            <label className="g2-field-label">Archivo</label>
                            <input
                                type="file"
                                accept="image/png,image/jpeg,image/webp"
                                className="g2-file"
                                onChange={(e) => {
                                    setFile(e.target.files?.[0] || null);
                                    setResultUrl("");
                                    setMeta(null);
                                }}
                            />
                            {preview && (
                                <div className="g2-image-lab__preview">
                                    <img src={preview} alt="entrada" />
                                </div>
                            )}
                        </>
                    )}
                </div>

                <div className="g2-image-lab__col">
                    {tab === "upscale" && (
                        <>
                            <label className="g2-field-label">Lado largo (px)</label>
                            <div className="g2-image-lab__chips">
                                {MAX_SIDE_CHOICES.map((c) => (
                                    <button
                                        key={c.value}
                                        type="button"
                                        className={`g2-il-chip${maxSide === c.value ? " g2-il-chip--on" : ""}`}
                                        onClick={() => setMaxSide(c.value)}
                                    >
                                        {c.label}
                                    </button>
                                ))}
                            </div>
                            <p className="g2-muted-sm">
                                Reescalado LANCZOS (claro, no es RealESRGAN). Si usas{" "}
                                <strong>ComfyUI local</strong>, monta ahí RealESRGAN / modelos de restauración para
                                máxima calidad.
                            </p>
                            <button
                                type="button"
                                className="g2-btn g2-btn--primary mt-2"
                                disabled={busy || !file}
                                onClick={() => postForm("/process/image-upscale", { max_side: maxSide })}
                            >
                                {busy ? <Loader2 className="animate-spin" size={16} /> : null}
                                Aplicar upscale
                            </button>
                        </>
                    )}

                    {tab === "effects" && (
                        <>
                            <label className="g2-field-label">Efecto fotográfico</label>
                            <p className="g2-muted-sm mb-2">
                                Procesado local en tu PC (Pillow). Sube una imagen y elige un look.
                            </p>
                            <div className="studio-card-grid mb-3">
                                {EFFECT_CATALOG.map((fx) => (
                                    <button
                                        key={fx.id}
                                        type="button"
                                        className={`studio-card studio-card--btn${effectId === fx.id ? " studio-card--active" : ""}`}
                                        onClick={() => setEffectId(fx.id)}
                                    >
                                        <div className="studio-card__thumb">
                                            <img src={fx.thumb} alt="" loading="lazy" />
                                        </div>
                                        <div className="studio-card__body">
                                            <div className="studio-card__title">{fx.title}</div>
                                            <div className="studio-card__desc">{fx.cat} · {fx.desc}</div>
                                        </div>
                                    </button>
                                ))}
                            </div>
                            <p className="g2-muted-sm text-[11px] mb-2">
                                Más efectos ComfyUI en el laboratorio completo próximamente.
                            </p>
                            <button
                                type="button"
                                className="g2-btn g2-btn--primary mt-3"
                                disabled={busy || !file}
                                onClick={() => postForm("/process/image-effect", { effect: effectId })}
                            >
                                {busy ? <Loader2 className="animate-spin" size={16} /> : null}
                                Aplicar efecto
                            </button>
                        </>
                    )}

                    {tab === "flux" && onFluxSubmit && (
                        <>
                            <label className="g2-field-label">{illusGroup}</label>
                            <p className="g2-muted-sm mb-2" style={{ fontSize: "11px" }}>
                                Presets Fooocus vía ComfyUI-Easy-Use (sin modelos nuevos). Tu prompt se enriquece, no se
                                sustituye.
                                {!illusFooocusOk && (
                                    <span className="text-[var(--warn)]">
                                        {" "}
                                        Instala ComfyUI-Easy-Use o define GENESIS_FOOOCUS_STYLES_JSON.
                                    </span>
                                )}
                            </p>
                            <select
                                className="g2-select"
                                value={illusStyleId}
                                onChange={(e) => setIllusStyleId(e.target.value)}
                                data-testid="illustration-style-select"
                            >
                                <option value="">Sin estilo de ilustración</option>
                                {illusStyles.map((s) => (
                                    <option key={s.id} value={s.id} disabled={!s.available}>
                                        {s.label}
                                        {s.status === "pending" ? " (pendiente)" : ""}
                                    </option>
                                ))}
                            </select>
                            {illusStyleId && (() => {
                                const sel = illusStyles.find((s) => s.id === illusStyleId);
                                if (!sel) return null;
                                return (
                                    <p className="g2-muted-sm mt-1" style={{ fontSize: "11px" }}>
                                        {sel.description || ""}
                                        {sel.internal_note ? (
                                            <span className="block mt-1 opacity-80">Nota: {sel.internal_note}</span>
                                        ) : null}
                                    </p>
                                );
                            })()}
                            {comfyReady && (
                                <>
                                    <label className="g2-field-label mt-2">Motor del estilo</label>
                                    <div className="g2-image-lab__chips">
                                        <button
                                            type="button"
                                            className={`g2-il-chip${illusEngine === "flux" ? " g2-il-chip--on" : ""}`}
                                            onClick={() => setIllusEngine("flux")}
                                        >
                                            FLUX (HF/local)
                                        </button>
                                        <button
                                            type="button"
                                            className={`g2-il-chip${illusEngine === "comfyui" ? " g2-il-chip--on" : ""}`}
                                            onClick={() => setIllusEngine("comfyui")}
                                        >
                                            ComfyUI SDXL
                                        </button>
                                    </div>
                                </>
                            )}
                            <label className="g2-field-label mt-3">Prompt</label>
                            <textarea
                                className="textarea"
                                rows={4}
                                value={fluxPrompt}
                                onChange={(e) => setFluxPrompt(e.target.value)}
                                placeholder="Describe la imagen…"
                                data-testid="flux-prompt"
                            />
                            <label className="g2-field-label mt-3">Modo</label>
                            <div className="g2-image-lab__chips">
                                <button
                                    type="button"
                                    className={`g2-il-chip${fluxMode === "hf_api" ? " g2-il-chip--on" : ""}`}
                                    onClick={() => setFluxMode("hf_api")}
                                >
                                    Hugging Face API
                                </button>
                                <button
                                    type="button"
                                    className={`g2-il-chip${fluxMode === "local" ? " g2-il-chip--on" : ""}`}
                                    onClick={() => setFluxMode("local")}
                                >
                                    Local (diffusers)
                                </button>
                            </div>
                            <label className="g2-field-label mt-3">Tamaño</label>
                            <div className="g2-image-lab__chips flex-wrap">
                                {FLUX_SIZE_PRESETS.map((s) => (
                                    <button
                                        key={s.label}
                                        type="button"
                                        className={`g2-il-chip${fluxW === s.w && fluxH === s.h ? " g2-il-chip--on" : ""}`}
                                        onClick={() => {
                                            setFluxW(s.w);
                                            setFluxH(s.h);
                                        }}
                                    >
                                        {s.label}
                                    </button>
                                ))}
                            </div>
                            <label className="g2-field-label mt-3">Pasos (sobre todo modo local)</label>
                            <input
                                type="number"
                                className="input"
                                min={1}
                                max={50}
                                value={fluxSteps}
                                onChange={(e) => setFluxSteps(Number(e.target.value) || 4)}
                            />
                            <label className="g2-field-label mt-3">Modelo HF (opcional)</label>
                            <input
                                className="input font-mono text-xs"
                                value={fluxHfModel}
                                onChange={(e) => setFluxHfModel(e.target.value)}
                                placeholder="Vacío = modelo por defecto del servidor (merge uncensored)"
                            />
                            <label className="g2-field-label mt-2">Modelo local (opcional)</label>
                            <input
                                className="input font-mono text-xs"
                                value={fluxLocalModel}
                                onChange={(e) => setFluxLocalModel(e.target.value)}
                                placeholder="mismo id Hub o ruta en disco"
                            />
                            <label className="g2-field-label mt-3">Atajos (misma frase del prompt)</label>
                            <div className="flex flex-col gap-2">
                                <button
                                    type="button"
                                    className="g2-btn g2-btn--ghost"
                                    style={{ justifyContent: "flex-start", textAlign: "left" }}
                                    disabled={submitting || !fluxPrompt.trim()}
                                    onClick={() =>
                                        runFlux({ flux_mode: "local", width: 512, height: 512, steps: 4 })
                                    }
                                    title="CPU/GPU local; no usa cuota Hugging Face"
                                >
                                    1 — Boceto local (512² · ~0 €, tarda más en CPU)
                                </button>
                                <button
                                    type="button"
                                    className="g2-btn g2-btn--ghost"
                                    style={{ justifyContent: "flex-start", textAlign: "left" }}
                                    disabled={submitting || !fluxPrompt.trim()}
                                    onClick={() =>
                                        runFlux({ flux_mode: "hf_api", width: 1024, height: 1024, steps: 12 })
                                    }
                                    title="Requiere HF_TOKEN; consume cuota del Inference API"
                                >
                                    2 — Final Hugging Face (1024² · solo cuando el boceto vale la pena)
                                </button>
                            </div>
                            <button
                                type="button"
                                className="g2-btn g2-btn--primary mt-4"
                                disabled={submitting || !fluxPrompt.trim()}
                                onClick={() => runFlux()}
                                data-testid="flux-generate"
                            >
                                {submitting ? <Loader2 className="animate-spin" size={16} /> : <Wand2 size={16} />}
                                Generar con los ajustes de arriba
                            </button>
                            <p className="g2-muted-sm mt-3 mb-0">
                                Preview e historial muestran cada generación. Usa el paso 1 muchas veces y el 2 solo al
                                cerrar ilustración.
                            </p>
                        </>
                    )}

                    {resultUrl && tab !== "flux" && (
                        <div className="g2-image-lab__out mt-4">
                            <label className="g2-field-label">Resultado</label>
                            <img src={absUrl(resultUrl)} alt="resultado" className="g2-image-lab__preview" />
                            <div className="flex gap-2 mt-2">
                                <button type="button" className="g2-btn g2-btn--ghost" onClick={downloadResult}>
                                    <Download size={16} /> Descargar
                                </button>
                                <a className="g2-btn g2-btn--ghost" href={absUrl(resultUrl)} target="_blank" rel="noreferrer">
                                    Abrir
                                </a>
                            </div>
                            {meta && (
                                <p className="g2-muted-sm font-mono">
                                    {meta.width}×{meta.height} {meta.effect ? `· ${meta.effect}` : ""}
                                </p>
                            )}
                        </div>
                    )}
                </div>
            </div>

            <div
                className="g2-image-lab__comfy mt-6 p-4 rounded-xl"
                style={{ border: "1px solid var(--border)", background: "var(--surface-2)" }}
            >
                <div className="flex items-start gap-2">
                    <Cpu size={18} />
                    <div>
                        <strong>ComfyUI en tu PC (opcional)</strong>
                        <p className="g2-muted-sm mb-2">
                            No conectamos a APIs ajenas: si pones <code className="font-mono">COMFYUI_URL</code> y modo{" "}
                            <em>ComfyUI local</em> en el motor, el vídeo y workflows pesados van por tu servidor.
                        </p>
                        <p className="g2-muted-sm mb-0">
                            Estado motor:{" "}
                            {comfyReady ? (
                                <span style={{ color: "var(--ok)" }}>Comfy detectado en configuración</span>
                            ) : (
                                <span>
                                    motor {engineStatus?.mode || "—"} — configura Comfy si quieres 4K “de verdad” con
                                    modelos propios
                                </span>
                            )}
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}
