import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
    CircleDotDashed,
    Cloud,
    Cpu,
    Download,
    Image as ImageIcon,
    Layers3,
    Loader2,
    Maximize2,
    Palette,
    SlidersHorizontal,
    Sparkles,
    SunMedium,
    Wand2,
    Sliders,
    CheckCircle2,
    AlertCircle,
} from "lucide-react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import { clearImageLabPrefill, loadImageLabPrefill } from "../lib/imageLabPrefill";
import { EFFECT_CATALOG } from "../lib/moduleExamples";
import "./effects-lovable.css";
import "./upscale-lovable.css";
import "./flux-lovable.css";

const EFFECTS_HERO_ART = "/assets/photo/photo/example_foto.jpg";
const UPSCALE_HERO_ART = "/assets/photo/photo/example_foto.jpg";

const UPSCALE_CROP_MOCK = [
    { title: "Ojo izq · 1:1", img: EFFECT_CATALOG[0]?.thumb },
    { title: "Boca · 1:1", img: EFFECT_CATALOG[1]?.thumb },
    { title: "Cabello · 1:1", img: EFFECT_CATALOG[2]?.thumb },
    { title: "Tela · 1:1", img: EFFECT_CATALOG[3]?.thumb },
];

const EFFECT_CAT_EYEBROW = {
    Film: "Look analógico",
    "B/N": "Look & color",
    Vintage: "Look & color",
    Luz: "Ambiente",
    Color: "Look & color",
    Técnica: "Limpieza y mejora",
};

const EFFECT_MODES = ["Foto", "Vídeo", "Ilustración", "Montaje"];

const EFFECT_QUICK = [
    { icon: ImageIcon, label: "Referencia" },
    { icon: SunMedium, label: "Intensidad" },
    { icon: Layers3, label: "Máscara" },
    { icon: CircleDotDashed, label: "Variaciones" },
    { icon: SlidersHorizontal, label: "Parámetros" },
];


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
    initialFluxPrompt = "",
    initialFluxPromptNonce = 0,
    initialTab = null,
    engineStatus,
    onError,
    onFluxSubmit,
    submitting = false,
}) {
    const resolveStudioTab = () => {
        if (initialIllustrationStyleId) return "flux";
        if (initialTab === "flux" && onFluxSubmit) return "flux";
        if (initialTab === "effects" || initialTab === "upscale") return initialTab;
        if (initialTab === "flux") return "effects";
        return "effects";
    };

    const [tab, setTab] = useState(() => {
        if (variant === "upscale") return "upscale";
        if (variant === "effects") return "effects";
        return resolveStudioTab();
    });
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

    const fileRef = useRef(null);

    const comfyReady = engineStatus?.mode === "local_comfyui" && (engineStatus?.comfyui_url || "").length > 0;

    useEffect(() => {
        if (tab === "flux" && !onFluxSubmit) setTab("effects");
    }, [tab, onFluxSubmit]);

    useEffect(() => {
        if (variant === "upscale") setTab("upscale");
        else if (variant === "effects") setTab("effects");
        else {
            if (initialIllustrationStyleId) setTab("flux");
            else if (initialTab === "flux" && onFluxSubmit) setTab("flux");
            else if (initialTab === "effects" || initialTab === "upscale") setTab(initialTab);
            else setTab("effects");
        }
    }, [variant, initialTab, initialIllustrationStyleId, onFluxSubmit]);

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
        if (initialFluxPromptNonce && initialFluxPrompt) {
            setFluxPrompt(initialFluxPrompt);
            setTab("flux");
        }
    }, [initialFluxPrompt, initialFluxPromptNonce]);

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

    useEffect(() => {
        const pre = loadImageLabPrefill();
        if (!pre?.imageUrl) return undefined;
        let cancelled = false;
        (async () => {
            try {
                const r = await fetch(absUrl(pre.imageUrl), { credentials: "include" });
                if (!r.ok) throw new Error("fetch");
                const blob = await r.blob();
                const name = pre.imageUrl.split("/").pop() || "genesis-edit.png";
                const f = new File([blob], name, { type: blob.type || "image/png" });
                if (cancelled) return;
                setFile(f);
                setResultUrl("");
                setMeta(null);
                if (pre.tab === "effects" || pre.tab === "upscale") setTab(pre.tab);
                if (pre.effectId) setEffectId(pre.effectId);
                clearImageLabPrefill();
            } catch {
                if (!cancelled) onError?.("No se pudo cargar la imagen enviada desde otro menú.");
            }
        })();
        return () => {
            cancelled = true;
        };
    }, [onError]);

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
                { id: "edit",    label: "Mejora IA", icon: Sliders },
                { id: "upscale", label: "Upscale", icon: Maximize2 },
            ];
            if (onFluxSubmit) t.push({ id: "flux", label: "FLUX", icon: Wand2 });
            return t;
        }
        if (variant === "effects") return [
            { id: "effects", label: "Efectos", icon: Palette },
            { id: "edit",    label: "Mejora IA", icon: Sliders },
        ];
        return [{ id: "upscale", label: "Upscale", icon: Maximize2 }];
    }, [variant, onFluxSubmit]);

    const selectedEffect = useMemo(
        () => EFFECT_CATALOG.find((fx) => fx.id === effectId) || EFFECT_CATALOG[0],
        [effectId]
    );

    const effectGroups = useMemo(() => {
        const order = [];
        const map = new Map();
        for (const fx of EFFECT_CATALOG) {
            if (!map.has(fx.cat)) {
                map.set(fx.cat, []);
                order.push(fx.cat);
            }
            map.get(fx.cat).push(fx);
        }
        return order.map((cat) => ({ cat, items: map.get(cat) }));
    }, []);

    const applyEffect = () => postForm("/process/image-effect", { effect: effectId });

    const applyUpscale = () => postForm("/process/image-upscale", { max_side: maxSide });

    // ── Mejora IA state ──────────────────────────────────────────
    const [editUploadedUrl, setEditUploadedUrl] = useState(""); // URL en /static/uploads/ tras subir
    const [editBusy, setEditBusy] = useState(false);
    const [editActiveAction, setEditActiveAction] = useState("");
    const [editResultUrl, setEditResultUrl] = useState("");
    const [editStatus, setEditStatus] = useState("idle"); // idle | uploading | applying | done | error
    const [editError, setEditError] = useState("");
    const [editCompareMode, setEditCompareMode] = useState("result"); // result | original
    const [editMeta, setEditMeta] = useState(null);
    const [editDirectorMessage, setEditDirectorMessage] = useState("");
    const [editDirectorPlan, setEditDirectorPlan] = useState(null);
    const [editDirectorBusy, setEditDirectorBusy] = useState(false);
    const editFileRef = useRef(null);
    const [editFile, setEditFile] = useState(null);
    const [editPreview, setEditPreview] = useState("");

    useEffect(() => {
        if (!editFile) { setEditPreview(""); return; }
        const u = URL.createObjectURL(editFile);
        setEditPreview(u);
        return () => URL.revokeObjectURL(u);
    }, [editFile]);

    const EDIT_ACTIONS_BASE = [
        { id: "auto_color",      label: "Auto color",   desc: "Balance automático de exposición y color por canal" },
        { id: "smart_contrast",  label: "Contraste",    desc: "Contraste local sin quemar altas luces" },
        { id: "structure",       label: "Estructura",   desc: "Microcontraste tipo Luminar Structure" },
        { id: "sharpen",         label: "Nitidez",      desc: "Unsharp mask clásico" },
        { id: "cinematic_grade", label: "Cinemático",   desc: "Curva S · split tone · grano · viñeta" },
        { id: "bw_dramatic",     label: "B/N",          desc: "Blanco y negro dramático con mixer de canales" },
    ];
    const EDIT_ACTIONS_DEVELOP = [
        { id: "exposure",          label: "Exposición",   desc: "EV, luces, sombras, blancos y negros" },
        { id: "curves",            label: "Curvas",       desc: "Curva S suave / media / fuerte" },
        { id: "hsl_basic",         label: "HSL",          desc: "Saturación, vibrance, temperatura y tinte" },
        { id: "dehaze_basic",      label: "Dehaze",       desc: "Quitar bruma (canal oscuro, sin IA)" },
        { id: "denoise_basic",     label: "Denoise",      desc: "Reducción de ruido suave" },
        { id: "vignette",          label: "Viñeta",       desc: "Oscurecer bordes" },
        { id: "grain",             label: "Grano",        desc: "Grano fílmico" },
        { id: "matte",             label: "Matte",        desc: "Levantar negros / look matte" },
        { id: "glow",              label: "Glow",         desc: "Brillo suave tipo Orton" },
        { id: "skin_refine_basic", label: "Piel",         desc: "Suavizado bilateral básico" },
    ];
    const EDIT_ACTIONS_PRESETS = [
        { id: "preset", label: "Cine editorial", desc: "Contraste + grade + matte + grano + viñeta", params: { preset: "cinematic_editorial" } },
        { id: "preset", label: "Retrato limpio", desc: "Color + piel suave + nitidez + vibrance", params: { preset: "portrait_clean" } },
        { id: "preset", label: "Rescate plana", desc: "Sombras + contraste + curvas + estructura", params: { preset: "flat_photo_rescue" } },
        { id: "preset", label: "Vintage", desc: "Matte + grano + viñeta + curvas suaves", params: { preset: "vintage_archive" } },
        { id: "preset", label: "Producto", desc: "Color + nitidez + contraste + vibrance", params: { preset: "product_crisp" } },
    ];
    const EDIT_DEFAULT_PARAMS = {
        exposure: { exposure: 0.25, shadows: 0.2, highlights: -0.1 },
        curves: { preset: "medium" },
        hsl_basic: { vibrance: 0.25, saturation: 1.1 },
        dehaze_basic: { strength: 0.35 },
        denoise_basic: { strength: 0.35 },
        vignette: { strength: 0.25, feather: 1.6 },
        grain: { amount: 10 },
        matte: { lift: 0.06 },
        glow: { opacity: 0.25, radius: 16 },
        skin_refine_basic: { strength: 0.25 },
    };
    const EDIT_ACTIONS = [...EDIT_ACTIONS_BASE, ...EDIT_ACTIONS_DEVELOP];

    const editActionLabel = (key) => {
        if (key?.startsWith("preset:")) {
            const pid = key.replace("preset:", "");
            return EDIT_ACTIONS_PRESETS.find((p) => p.params?.preset === pid)?.label || key;
        }
        return [...EDIT_ACTIONS_BASE, ...EDIT_ACTIONS_DEVELOP].find((a) => a.id === key)?.label || key;
    };

    const takeEditFile = (file) => {
        setEditFile(file || null);
        setEditUploadedUrl("");
        setEditResultUrl("");
        setEditStatus("idle");
        setEditError("");
        setEditCompareMode("result");
        setEditMeta(null);
        setEditDirectorPlan(null);
        setEditDirectorMessage("");
    };

    const handleEditFileChange = (e) => takeEditFile(e.target.files?.[0] || null);

    const editFileDrop = photoDropProps({
        disabled: editBusy,
        onFiles: (files) => takeEditFile(files[0]),
        onReject: () => onError?.("Suelta una fotografía PNG, JPEG o WebP."),
    });

    const ensureEditUploaded = useCallback(async () => {
        if (editUploadedUrl) return editUploadedUrl;
        if (!editFile) throw new Error("Selecciona una imagen primero.");
        const fd = new FormData();
        fd.append("file", editFile);
        const up = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
        const uploadUrl = up.data.url;
        setEditUploadedUrl(uploadUrl);
        return uploadUrl;
    }, [editFile, editUploadedUrl]);

    const applyEditAction = useCallback(async (action, params = {}) => {
        if (!editFile) { onError?.("Selecciona una imagen primero."); return; }
        const actionKey = action === "preset" ? `preset:${params.preset || "custom"}` : action;
        setEditBusy(true);
        setEditActiveAction(actionKey);
        setEditResultUrl("");
        setEditError("");
        setEditMeta(null);
        const apiParams = params && Object.keys(params).length
            ? params
            : (EDIT_DEFAULT_PARAMS[action] || {});
        try {
            setEditStatus("uploading");
            const uploadUrl = await ensureEditUploaded();
            setEditStatus("applying");
            const r = await api.post("/image-edit/apply", {
                image_url: uploadUrl,
                action,
                params: apiParams,
            });
            setEditResultUrl(r.data.url);
            setEditMeta(r.data);
            setEditCompareMode("result");
            setEditStatus("done");
        } catch (e) {
            setEditStatus("error");
            setEditError(formatAxiosDetail(e) || "Error aplicando la acción.");
            onError?.(formatAxiosDetail(e));
        } finally {
            setEditBusy(false);
        }
    }, [editFile, ensureEditUploaded, onError]);

    const proposeDirectorPlan = useCallback(async () => {
        const msg = editDirectorMessage.trim();
        if (!msg) {
            onError?.("Escribe qué quieres lograr con el Director Visual.");
            return;
        }
        if (!editFile) {
            onError?.("Selecciona una imagen primero.");
            return;
        }
        setEditDirectorBusy(true);
        setEditDirectorPlan(null);
        setEditError("");
        try {
            await ensureEditUploaded();
            const r = await api.post("/assistant/visual-plan", {
                message: msg,
                view: "effects",
                execute: false,
            });
            setEditDirectorPlan(r.data);
        } catch (e) {
            setEditError(formatAxiosDetail(e) || "Error al proponer el plan.");
            onError?.(formatAxiosDetail(e));
        } finally {
            setEditDirectorBusy(false);
        }
    }, [editDirectorMessage, editFile, ensureEditUploaded, onError]);

    const applyDirectorPlan = useCallback(async () => {
        if (!editDirectorPlan || editDirectorPlan.blocked || !editDirectorPlan.can_execute) return;
        setEditDirectorBusy(true);
        setEditBusy(true);
        setEditError("");
        try {
            const uploadUrl = await ensureEditUploaded();
            setEditStatus("applying");
            const r = await api.post("/assistant/visual-plan", {
                message: editDirectorMessage.trim() || editDirectorPlan.text || "plan",
                view: "effects",
                image_url: uploadUrl,
                execute: true,
            });
            setEditResultUrl(r.data.url);
            setEditMeta(r.data);
            setEditDirectorPlan(r.data);
            setEditCompareMode("result");
            setEditStatus("done");
        } catch (e) {
            setEditStatus("error");
            setEditError(formatAxiosDetail(e) || "Error aplicando el plan.");
            onError?.(formatAxiosDetail(e));
        } finally {
            setEditDirectorBusy(false);
            setEditBusy(false);
        }
    }, [editDirectorPlan, editDirectorMessage, ensureEditUploaded, onError]);

    const selectedMaxChoice = useMemo(
        () => MAX_SIDE_CHOICES.find((c) => c.value === maxSide) || MAX_SIDE_CHOICES[2],
        [maxSide]
    );

    const takeLabFile = (file) => {
        setFile(file || null);
        setResultUrl("");
        setMeta(null);
    };

    const handleFileChange = (e) => takeLabFile(e.target.files?.[0] || null);

    const labFileDrop = photoDropProps({
        disabled: busy,
        onFiles: (files) => takeLabFile(files[0]),
        onReject: () => onError?.("Suelta una fotografía PNG, JPEG o WebP."),
    });

    const previewDisplay = resultUrl ? absUrl(resultUrl) : preview;

    const tabBar = (
        <div
            className={`g2-image-lab__tabs${
                tab === "effects" ? " cf-effects-tabs" : tab === "upscale" ? " cf-upscale-tabs" : ""
            }`}
        >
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
    );

    if (tab === "effects") {
        return (
            <div className="g2-image-lab" data-testid="image-lab-panel">
                <div className="cf-effects-lov" data-testid="effects-panel-lov">
                    {variant === "studio" && tabBar}

                    <section className="cf-effects-hero">
                        <div className="cf-effects-hero__inner">
                            <div className="cf-effects-hero__copy">
                                <span className="cf-effects-hero__eyebrow">
                                    <Sparkles size={11} /> Laboratorio · Efectos
                                </span>
                                <h1 className="cf-effects-hero__title">
                                    Catálogo
                                    <br />
                                    de efectos
                                </h1>
                                <p className="cf-effects-hero__sub">
                                    Looks fotográficos, mejoras técnicas y atmósferas de luz. Aplica un efecto
                                    sobre tu imagen y compáralo con el original — procesado local con Pillow.
                                </p>
                                <button type="button" className="cf-effects-hero__guide" disabled title="Próximamente">
                                    <CircleDotDashed size={13} /> Ver guía de efectos
                                </button>
                            </div>
                            <div className="cf-effects-hero__art" aria-hidden="true">
                                <img src={EFFECTS_HERO_ART} alt="" />
                                <span className="cf-effects-hero__halo" />
                            </div>
                        </div>
                    </section>

                    <div className="cf-effects-layout">
                        <main className="cf-effects-board">
                            <section className="cf-effects-composer">
                                <label className="cf-effects-label">Imagen de entrada</label>
                                <button
                                    type="button"
                                    className="cf-effects-drop"
                                    onClick={() => fileRef.current?.click()}
                                    disabled={busy}
                                    {...labFileDrop}
                                >
                                    <span>
                                        {file ? (
                                            <>
                                                <strong>{file.name}</strong>
                                                {" · "}
                                                Aplica <strong>{selectedEffect.title}</strong> sobre la imagen seleccionada.
                                            </>
                                        ) : (
                                            <>
                                                Arrastra una imagen o selecciona un archivo PNG/JPEG/WebP. Aplica{" "}
                                                <strong>{selectedEffect.title}</strong> al resultado.
                                            </>
                                        )}
                                    </span>
                                    <Sparkles size={16} />
                                </button>
                                <input
                                    ref={fileRef}
                                    type="file"
                                    accept="image/png,image/jpeg,image/webp"
                                    className="hidden"
                                    onChange={handleFileChange}
                                />

                                <div className="cf-effects-controls">
                                    <div className="cf-effects-pills">
                                        {EFFECT_MODES.map((m, i) => (
                                            <button
                                                key={m}
                                                type="button"
                                                className="cf-effects-pill"
                                                data-active={i === 0 || undefined}
                                                disabled
                                                title="Próximamente"
                                            >
                                                {m}
                                            </button>
                                        ))}
                                    </div>
                                    <button
                                        type="button"
                                        className="cf-effects-btn-primary"
                                        disabled={busy || !file}
                                        onClick={applyEffect}
                                        data-testid="effects-apply"
                                    >
                                        {busy ? <Loader2 className="animate-spin" size={14} /> : <Wand2 size={14} />}
                                        Aplicar {selectedEffect.title}
                                    </button>
                                </div>

                                <div className="cf-effects-quick">
                                    {EFFECT_QUICK.map(({ icon: Icon, label }) => (
                                        <button key={label} type="button" className="cf-effects-chip" disabled title="Próximamente">
                                            <Icon size={14} /> {label}
                                        </button>
                                    ))}
                                </div>
                            </section>

                            {effectGroups.map(({ cat, items }) => (
                                <div key={cat}>
                                    <div className="cf-effects-section-head">
                                        <div>
                                            <div className="cf-effects-section-eyebrow">
                                                {EFFECT_CAT_EYEBROW[cat] || cat}
                                            </div>
                                            <h2>
                                                {cat}
                                                <span> · {items.length}</span>
                                            </h2>
                                        </div>
                                    </div>
                                    <div className="cf-effects-grid">
                                        {items.map((fx) => (
                                            <button
                                                key={fx.id}
                                                type="button"
                                                className="cf-effect-card"
                                                data-active={effectId === fx.id || undefined}
                                                onClick={() => setEffectId(fx.id)}
                                                data-testid={`effect-card-${fx.id}`}
                                            >
                                                <div className="cf-effect-card__image">
                                                    <img src={fx.thumb} alt="" loading="lazy" />
                                                    <div className="cf-effect-card__shade" />
                                                    <div className="cf-effect-card__status">
                                                        <span className="cf-effect-card__status-dot" />
                                                        Listo
                                                    </div>
                                                </div>
                                                <div className="cf-effect-card__body">
                                                    <div className="cf-effect-card__title">{fx.title}</div>
                                                    <div className="cf-effect-card__desc">{fx.desc}</div>
                                                </div>
                                            </button>
                                        ))}
                                    </div>
                                </div>
                            ))}

                            <p className="cf-effects-footnote">
                                Más efectos ComfyUI en el laboratorio completo próximamente. Procesado local en tu PC
                                (Pillow).
                            </p>
                        </main>

                        <aside className="cf-effects-aside">
                            <div className="cf-effects-surface">
                                <div className="cf-effects-surface__head">
                                    <h2>Vista previa</h2>
                                    <span>Listo</span>
                                </div>
                                <div className="cf-effects-preview-wrap">
                                    {previewDisplay ? (
                                        <>
                                            <img src={previewDisplay} alt={resultUrl ? "Resultado" : "Entrada"} />
                                            <div className="cf-effects-preview-badge">
                                                <span className="cf-effect-card__status-dot" />
                                                {resultUrl ? "Resultado" : selectedEffect.cat}
                                            </div>
                                        </>
                                    ) : (
                                        <div className="cf-effects-preview-empty">
                                            <ImageIcon size={28} />
                                            <span>Selecciona un efecto y sube una imagen</span>
                                        </div>
                                    )}
                                </div>
                                <h3 className="cf-effects-detail-title">{selectedEffect.title}</h3>
                                <p className="cf-effects-detail-desc">{selectedEffect.desc}</p>
                                <button
                                    type="button"
                                    className="cf-effects-btn-primary cf-effects-btn-primary--block"
                                    disabled={busy || !file}
                                    onClick={applyEffect}
                                >
                                    {busy ? <Loader2 className="animate-spin" size={14} /> : <Wand2 size={14} />}
                                    Aplicar efecto
                                </button>
                                {resultUrl && (
                                    <div className="cf-effects-actions">
                                        <button type="button" className="cf-effects-btn-ghost" onClick={downloadResult}>
                                            <Download size={13} /> Descargar
                                        </button>
                                        <a
                                            className="cf-effects-btn-ghost"
                                            href={absUrl(resultUrl)}
                                            target="_blank"
                                            rel="noreferrer"
                                        >
                                            Abrir
                                        </a>
                                    </div>
                                )}
                                {meta && (
                                    <p className="cf-effects-meta">
                                        {meta.width}×{meta.height}
                                        {meta.effect ? ` · ${meta.effect}` : ""}
                                    </p>
                                )}
                            </div>

                            <div className="cf-effects-surface">
                                <div className="cf-effects-surface__head">
                                    <h2>Historial de edición</h2>
                                </div>
                                <div style={{ padding: "1.2rem 1rem", textAlign: "center", fontSize: "11px", color: "hsl(var(--lov-muted))", lineHeight: 1.6 }}>
                                    Aplica una acción o preset a una imagen<br />y el historial aparecerá aquí.
                                </div>
                            </div>
                        </aside>
                    </div>
                </div>
            </div>
        );
    }

    if (tab === "edit") {
        const editHasCompare = Boolean(editResultUrl && editPreview);
        const editMainSrc = editHasCompare && editCompareMode === "original"
            ? editPreview
            : (editResultUrl ? absUrl(editResultUrl) : editPreview);
        const editBadge = editHasCompare
            ? (editCompareMode === "original" ? "Original" : "Resultado")
            : (editResultUrl ? "Resultado" : "Original");
        const statusLabel = {
            idle:      "",
            uploading: "Subiendo imagen…",
            applying:  `Aplicando ${editActionLabel(editActiveAction)}…`,
            done:      "Listo",
            error:     editError,
        }[editStatus];

        return (
            <div className="g2-image-lab" data-testid="image-lab-panel">
                <div className="cf-effects-lov" data-testid="edit-panel-lov">
                    {tabBar}

                    <section className="cf-effects-hero">
                        <div className="cf-effects-hero__inner">
                            <div className="cf-effects-hero__copy">
                                <span className="cf-effects-hero__eyebrow">
                                    <Sliders size={11} /> Laboratorio · Mejora IA
                                    <span style={{
                                        marginLeft: "0.5rem",
                                        padding: "2px 7px",
                                        borderRadius: "999px",
                                        fontSize: "9px",
                                        fontWeight: 700,
                                        letterSpacing: "0.1em",
                                        background: "hsl(var(--lov-success, 158 38% 52%) / 0.15)",
                                        color: "hsl(var(--lov-success, 158 38% 52%))",
                                        border: "1px solid hsl(var(--lov-success, 158 38% 52%) / 0.4)",
                                    }}>REAL</span>
                                </span>
                                <h1 className="cf-effects-hero__title">
                                    Editar<br />imagen
                                </h1>
                                <p className="cf-effects-hero__sub">
                                    Edita una imagen existente — no genera desde cero.
                                    Acciones locales (Pillow): color, contraste, exposición, dehaze, denoise, grano, piel.
                                    También puedes pedir un plan al Director Visual.
                                </p>
                            </div>
                            <div className="cf-effects-hero__art" aria-hidden="true">
                                <img src={EFFECTS_HERO_ART} alt="" />
                                <span className="cf-effects-hero__halo" />
                            </div>
                        </div>
                    </section>

                    <div className="cf-effects-layout">
                        <main className="cf-effects-board">
                            <section className="cf-effects-composer">
                                <label className="cf-effects-label">Imagen de entrada</label>
                                <button
                                    type="button"
                                    className="cf-effects-drop"
                                    onClick={() => editFileRef.current?.click()}
                                    disabled={editBusy}
                                    {...editFileDrop}
                                >
                                    <span>
                                        {editFile
                                            ? <><strong>{editFile.name}</strong>{" · Elige una acción para aplicar"}</>
                                            : "Arrastra o selecciona una imagen PNG/JPEG/WebP."
                                        }
                                    </span>
                                    <Sliders size={16} />
                                </button>
                                <input
                                    ref={editFileRef}
                                    type="file"
                                    accept="image/png,image/jpeg,image/webp"
                                    className="hidden"
                                    onChange={handleEditFileChange}
                                />

                                {/* Chips de acción */}
                                <div className="cf-effects-controls">
                                    <div className="cf-effects-label" style={{ marginBottom: "0.35rem", fontSize: "0.68rem", opacity: 0.75 }}>Básico</div>
                                    <div className="cf-effects-pills" style={{ flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.65rem" }}>
                                        {EDIT_ACTIONS_BASE.map((a) => (
                                            <button
                                                key={a.id}
                                                type="button"
                                                className="cf-effects-pill"
                                                data-active={(editActiveAction === a.id && editStatus === "done") || undefined}
                                                disabled={editBusy || !editFile}
                                                title={a.desc}
                                                onClick={() => applyEditAction(a.id, EDIT_DEFAULT_PARAMS[a.id])}
                                            >
                                                {editBusy && editActiveAction === a.id
                                                    ? <Loader2 size={12} className="animate-spin" />
                                                    : null
                                                }
                                                {a.label}
                                            </button>
                                        ))}
                                    </div>
                                    <div className="cf-effects-label" style={{ marginBottom: "0.35rem", fontSize: "0.68rem", opacity: 0.75 }}>Develop</div>
                                    <div className="cf-effects-pills" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
                                        {EDIT_ACTIONS_DEVELOP.map((a) => (
                                            <button
                                                key={a.id}
                                                type="button"
                                                className="cf-effects-pill"
                                                data-active={(editActiveAction === a.id && editStatus === "done") || undefined}
                                                disabled={editBusy || !editFile}
                                                title={a.desc}
                                                onClick={() => applyEditAction(a.id, EDIT_DEFAULT_PARAMS[a.id])}
                                            >
                                                {editBusy && editActiveAction === a.id
                                                    ? <Loader2 size={12} className="animate-spin" />
                                                    : null
                                                }
                                                {a.label}
                                            </button>
                                        ))}
                                    </div>
                                    <div className="cf-effects-label" style={{ marginBottom: "0.35rem", marginTop: "0.5rem", fontSize: "0.68rem", opacity: 0.75 }}>Presets</div>
                                    <div className="cf-effects-pills" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
                                        {EDIT_ACTIONS_PRESETS.map((a) => {
                                            const pkey = `preset:${a.params.preset}`;
                                            return (
                                                <button
                                                    key={pkey}
                                                    type="button"
                                                    className="cf-effects-pill"
                                                    data-active={(editActiveAction === pkey && editStatus === "done") || undefined}
                                                    disabled={editBusy || !editFile}
                                                    title={a.desc}
                                                    onClick={() => applyEditAction("preset", a.params)}
                                                >
                                                    {editBusy && editActiveAction === pkey
                                                        ? <Loader2 size={12} className="animate-spin" />
                                                        : null
                                                    }
                                                    {a.label}
                                                </button>
                                            );
                                        })}
                                    </div>
                                </div>

                                <div className="cf-effects-composer" style={{ marginTop: "0.75rem" }}>
                                    <label className="cf-effects-label">Director Visual</label>
                                    <input
                                        type="text"
                                        className="cf-effects-drop"
                                        style={{ minHeight: "auto", padding: "0.55rem 0.75rem", textAlign: "left" }}
                                        placeholder="Pídele al Director Visual… (ej. hazla más cinematográfica)"
                                        value={editDirectorMessage}
                                        disabled={editBusy || editDirectorBusy || !editFile}
                                        onChange={(e) => setEditDirectorMessage(e.target.value)}
                                        onKeyDown={(e) => {
                                            if (e.key === "Enter") proposeDirectorPlan();
                                        }}
                                    />
                                    <div className="cf-effects-actions" style={{ marginTop: "0.5rem" }}>
                                        <button
                                            type="button"
                                            className="cf-effects-btn-ghost"
                                            disabled={editBusy || editDirectorBusy || !editFile}
                                            onClick={proposeDirectorPlan}
                                        >
                                            {editDirectorBusy && !editDirectorPlan?.executed
                                                ? <Loader2 size={12} className="animate-spin" />
                                                : <Wand2 size={12} />
                                            }
                                            {" "}Proponer plan
                                        </button>
                                        {editDirectorPlan && !editDirectorPlan.blocked && editDirectorPlan.can_execute && (
                                            <button
                                                type="button"
                                                className="cf-effects-btn-primary"
                                                style={{ padding: "0.35rem 0.75rem", fontSize: "0.72rem" }}
                                                disabled={editBusy || editDirectorBusy || !editFile}
                                                onClick={applyDirectorPlan}
                                            >
                                                {editDirectorBusy ? <Loader2 size={12} className="animate-spin" /> : null}
                                                {" "}Aplicar plan
                                            </button>
                                        )}
                                    </div>
                                    {editDirectorPlan && (
                                        <div
                                            className="mt-2 px-3 py-2 rounded-lg text-[11px]"
                                            style={{ background: "var(--surface-2)", color: "var(--text-muted)" }}
                                        >
                                            {editDirectorPlan.blocked ? (
                                                <p style={{ color: "var(--err)", margin: 0 }}>{editDirectorPlan.text}</p>
                                            ) : (
                                                <>
                                                    <p style={{ margin: "0 0 0.35rem", color: "var(--text)" }}>
                                                        {editDirectorPlan.text}
                                                    </p>
                                                    {Array.isArray(editDirectorPlan.plan) && editDirectorPlan.plan.length > 0 && (
                                                        <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
                                                            {editDirectorPlan.plan.map((step, idx) => (
                                                                <li key={`${step.action}-${idx}`}>
                                                                    {step.action}
                                                                    {step.params?.preset ? ` (${step.params.preset})` : ""}
                                                                </li>
                                                            ))}
                                                        </ul>
                                                    )}
                                                    {editDirectorPlan.requires_confirmation && (
                                                        <p style={{ margin: "0.35rem 0 0", opacity: 0.85 }}>
                                                            Requiere confirmación antes de aplicar.
                                                        </p>
                                                    )}
                                                </>
                                            )}
                                        </div>
                                    )}
                                </div>

                                {/* Status bar */}
                                {editStatus !== "idle" && (
                                    <div
                                        className="flex items-center gap-2 mt-2 px-3 py-2 rounded-lg text-[11px]"
                                        style={{
                                            background: editStatus === "error"
                                                ? "color-mix(in srgb, var(--err) 10%, var(--surface-2))"
                                                : editStatus === "done"
                                                ? "color-mix(in srgb, var(--ok) 10%, var(--surface-2))"
                                                : "var(--surface-2)",
                                            color: editStatus === "error" ? "var(--err)"
                                                : editStatus === "done" ? "var(--ok)"
                                                : "var(--text-muted)",
                                        }}
                                    >
                                        {editStatus === "done" && <CheckCircle2 size={12} />}
                                        {editStatus === "error" && <AlertCircle size={12} />}
                                        {(editStatus === "uploading" || editStatus === "applying") && (
                                            <Loader2 size={12} className="animate-spin" />
                                        )}
                                        {statusLabel}
                                    </div>
                                )}
                            </section>

                            {/* Catálogo de acciones */}
                            <div>
                                <div className="cf-effects-section-head">
                                    <div>
                                        <div className="cf-effects-section-eyebrow">Motor local · Pillow</div>
                                        <h2>Acciones disponibles <span>· {EDIT_ACTIONS.length}</span></h2>
                                    </div>
                                </div>
                                <div className="cf-effects-grid">
                                    {EDIT_ACTIONS.map((a) => (
                                        <button
                                            key={a.id}
                                            type="button"
                                            className="cf-effect-card"
                                            data-active={(editActiveAction === a.id && (editStatus === "done" || editStatus === "applying")) || undefined}
                                            disabled={editBusy || !editFile}
                                            onClick={() => applyEditAction(a.id)}
                                        >
                                            <div className="cf-effect-card__image" style={{ background: "var(--surface)" }}>
                                                <Sliders size={28} style={{ color: "var(--text-muted)", margin: "auto" }} />
                                                <div className="cf-effect-card__shade" />
                                                <div className="cf-effect-card__status">
                                                    <span className="cf-effect-card__status-dot" />
                                                    {editBusy && editActiveAction === a.id ? "Aplicando…" : "Listo"}
                                                </div>
                                            </div>
                                            <div className="cf-effect-card__body">
                                                <div className="cf-effect-card__title">{a.label}</div>
                                                <div className="cf-effect-card__desc">{a.desc}</div>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </main>

                        <aside className="cf-effects-aside">
                            <div className="cf-effects-surface">
                                <div className="cf-effects-surface__head">
                                    <h2>Vista previa</h2>
                                    <span>{editBadge}</span>
                                </div>
                                {editHasCompare && (
                                    <div className="cf-effects-pills" style={{ marginBottom: "0.5rem", flexWrap: "wrap", gap: "0.35rem" }}>
                                        <button
                                            type="button"
                                            className="cf-effects-pill"
                                            data-active={editCompareMode === "original" || undefined}
                                            onClick={() => setEditCompareMode("original")}
                                        >
                                            Original
                                        </button>
                                        <button
                                            type="button"
                                            className="cf-effects-pill"
                                            data-active={editCompareMode === "result" || undefined}
                                            onClick={() => setEditCompareMode("result")}
                                        >
                                            Resultado
                                        </button>
                                    </div>
                                )}
                                <div className="cf-effects-preview-wrap">
                                    {editMainSrc ? (
                                        <>
                                            <img src={editMainSrc} alt={editBadge} />
                                            <div className="cf-effects-preview-badge">
                                                <span className="cf-effect-card__status-dot" />
                                                {editBadge}
                                            </div>
                                        </>
                                    ) : (
                                        <div className="cf-effects-preview-empty">
                                            <Sliders size={28} />
                                            <span>Sube una imagen y elige una acción</span>
                                        </div>
                                    )}
                                </div>

                                {editResultUrl && (
                                    <div className="cf-effects-actions">
                                        <a
                                            className="cf-effects-btn-ghost"
                                            href={absUrl(editResultUrl)}
                                            download="genesis-edit.png"
                                        >
                                            <Download size={13} /> Descargar
                                        </a>
                                        <a
                                            className="cf-effects-btn-ghost"
                                            href={absUrl(editResultUrl)}
                                            target="_blank"
                                            rel="noreferrer"
                                        >
                                            Abrir
                                        </a>
                                    </div>
                                )}
                                {(editResultUrl || editMeta?.edit_id) && (
                                    <p className="cf-effects-meta">
                                        Original intacto · nueva imagen guardada
                                        {editMeta?.edit_id ? ` · id ${editMeta.edit_id.slice(0, 8)}` : ""}
                                    </p>
                                )}
                            </div>
                        </aside>
                    </div>
                </div>
            </div>
        );
    }

    if (tab === "upscale") {
        const compareAfter = resultUrl ? absUrl(resultUrl) : preview;
        const compareBefore = preview;
        const hasCompare = Boolean(compareBefore);

        return (
            <div className="g2-image-lab" data-testid="image-lab-panel">
                <div className="cf-upscale-lov" data-testid="upscale-panel-lov">
                    {variant === "studio" && tabBar}

                    <section className="cf-upscale-hero">
                        <div className="cf-upscale-hero__inner">
                            <div className="cf-upscale-hero__copy">
                                <span className="cf-upscale-hero__eyebrow">
                                    <Maximize2 size={11} /> Laboratorio · Upscale
                                </span>
                                <h1 className="cf-upscale-hero__title">
                                    Hasta el último <em>grano</em>.
                                </h1>
                                <p className="cf-upscale-hero__sub">
                                    Aumenta la resolución de cualquier imagen hasta 4K conservando textura, película
                                    y carácter. Reescalado LANCZOS local — sin coste por inferencia.
                                </p>
                                <div className="cf-upscale-hero__actions">
                                    <button
                                        type="button"
                                        className="cf-upscale-btn-primary"
                                        disabled={busy || !file}
                                        onClick={applyUpscale}
                                        data-testid="upscale-apply"
                                    >
                                        {busy ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                                        Aumentar resolución
                                    </button>
                                    <button
                                        type="button"
                                        className="cf-upscale-btn-ghost"
                                        onClick={() => fileRef.current?.click()}
                                        disabled={busy}
                                        {...labFileDrop}
                                    >
                                        <ImageIcon size={14} /> {file ? "Cambiar imagen" : "Subir imagen"}
                                    </button>
                                </div>
                            </div>
                            <div className="cf-upscale-hero__art" aria-hidden="true">
                                <img src={UPSCALE_HERO_ART} alt="" />
                                <span className="cf-upscale-hero__halo" />
                            </div>
                        </div>
                    </section>

                    <input
                        ref={fileRef}
                        type="file"
                        accept="image/png,image/jpeg,image/webp"
                        className="hidden"
                        onChange={handleFileChange}
                    />

                    <div className="cf-upscale-compare-surface" title="Arrastra una foto aquí o elige archivo" {...labFileDrop}>
                        {hasCompare ? (
                            <div className="cf-upscale-compare">
                                <div className="cf-upscale-compare__base">
                                    <img src={compareAfter} alt={resultUrl ? "Resultado" : "Entrada"} />
                                </div>
                                <div
                                    className={`cf-upscale-compare__overlay${
                                        resultUrl ? " cf-upscale-compare__overlay--result" : ""
                                    }`}
                                >
                                    <img src={compareBefore} alt="Original" />
                                </div>
                                <span className="cf-upscale-compare__badge cf-upscale-compare__badge--orig">
                                    ORIGINAL
                                    {meta?.width && meta?.height && !resultUrl
                                        ? ` · ${meta.width} × ${meta.height}`
                                        : ""}
                                </span>
                                <span className="cf-upscale-compare__badge cf-upscale-compare__badge--result">
                                    {resultUrl ? "RESULTADO" : "VISTA PREVIA"}
                                    {meta?.width && meta?.height && resultUrl
                                        ? ` · ${meta.width} × ${meta.height}`
                                        : ` · ${selectedMaxChoice.label}`}
                                </span>
                                <div className="cf-upscale-compare__divider">
                                    <span className="cf-upscale-compare__handle">
                                        <Maximize2 size={13} style={{ transform: "rotate(45deg)" }} />
                                    </span>
                                </div>
                                <span className="cf-upscale-compare__corner cf-upscale-compare__corner--tl" />
                                <span className="cf-upscale-compare__corner cf-upscale-compare__corner--br" />
                            </div>
                        ) : (
                            <div className="cf-upscale-compare">
                                <button
                                    type="button"
                                    className="cf-upscale-compare__empty"
                                    onClick={() => fileRef.current?.click()}
                                    disabled={busy}
                                >
                                    <ImageIcon size={32} />
                                    <span>Arrastra aquí o elige un PNG, JPEG o WebP</span>
                                </button>
                            </div>
                        )}
                        {resultUrl && (
                            <div className="cf-upscale-result-bar">
                                <button type="button" className="cf-upscale-btn-ghost" onClick={downloadResult}>
                                    <Download size={13} /> Descargar
                                </button>
                                <a
                                    className="cf-upscale-btn-ghost"
                                    href={absUrl(resultUrl)}
                                    target="_blank"
                                    rel="noreferrer"
                                >
                                    Abrir resultado
                                </a>
                            </div>
                        )}
                    </div>

                    <div className="cf-upscale-params">
                        <div className="cf-upscale-param cf-upscale-param--active">
                            <div className="cf-upscale-param__label">Lado largo</div>
                            <div className="cf-upscale-param__value">{selectedMaxChoice.label.split(" ")[0]}</div>
                            <div className="cf-upscale-param__hint">{selectedMaxChoice.label}</div>
                            <div className="cf-upscale-param__chips">
                                {MAX_SIDE_CHOICES.map((c) => (
                                    <button
                                        key={c.value}
                                        type="button"
                                        className="cf-upscale-chip"
                                        data-active={maxSide === c.value || undefined}
                                        onClick={() => setMaxSide(c.value)}
                                    >
                                        {c.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div className="cf-upscale-param cf-upscale-param--mock">
                            <div className="cf-upscale-param__label">Conservar grano</div>
                            <div className="cf-upscale-param__value">Sí</div>
                            <div className="cf-upscale-param__hint">film 35mm</div>
                        </div>
                        <div className="cf-upscale-param cf-upscale-param--mock">
                            <div className="cf-upscale-param__label">Nitidez</div>
                            <div className="cf-upscale-param__value">60</div>
                            <div className="cf-upscale-param__hint">balanceada</div>
                        </div>
                        <div className="cf-upscale-param cf-upscale-param--mock">
                            <div className="cf-upscale-param__label">Modelo</div>
                            <div className="cf-upscale-param__value">LANCZOS</div>
                            <div className="cf-upscale-param__hint">Pillow local</div>
                        </div>
                    </div>

                    <p className="cf-upscale-note">
                        Reescalado LANCZOS (claro, no es RealESRGAN). Si usas <strong>ComfyUI local</strong>, monta
                        ahí RealESRGAN / modelos de restauración para máxima calidad.
                    </p>

                    <div className="cf-upscale-crops">
                        {UPSCALE_CROP_MOCK.map((crop) => (
                            <div key={crop.title} className="cf-upscale-crop">
                                <div className="cf-upscale-crop__img">
                                    <img src={crop.img} alt="" />
                                </div>
                                <div className="cf-upscale-crop__label">{crop.title}</div>
                            </div>
                        ))}
                    </div>

                    <button
                        type="button"
                        className="cf-upscale-btn-primary"
                        style={{ alignSelf: "flex-start" }}
                        disabled={busy || !file}
                        onClick={applyUpscale}
                    >
                        {busy ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                        Aplicar upscale
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className={`g2-image-lab${tab === "flux" ? " cf-flux-lov" : ""}`} data-testid="image-lab-panel">
            {tab === "flux" ? (
                <section className="cf-flux-hero">
                    <div className="cf-flux-hero__inner">
                        <div className="cf-flux-hero__copy">
                            <div className="cf-flux-hero__eyebrow">Laboratorio · FLUX</div>
                            <h2 className="cf-flux-hero__title">Generar imagen</h2>
                            <p className="cf-flux-hero__sub">
                                Boceto local barato o pase final Hugging Face. Illustration styles vía ComfyUI cuando está disponible.
                            </p>
                        </div>
                        <div className="cf-flux-hero__art" aria-hidden="true">
                            <img src="/assets/ui-references/ui-references/illus_novel.jpg" alt="" />
                        </div>
                    </div>
                </section>
            ) : (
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
            )}

            {tabBar}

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
                            <div title="Arrastra una foto aquí o elige archivo" {...labFileDrop}>
                            <label className="g2-field-label">Archivo</label>
                            <input
                                type="file"
                                accept="image/png,image/jpeg,image/webp"
                                className="g2-file"
                                onChange={handleFileChange}
                            />
                            {preview && (
                                <div className="g2-image-lab__preview">
                                    <img src={preview} alt="entrada" />
                                </div>
                            )}
                            </div>
                        </>
                    )}
                </div>

                <div className="g2-image-lab__col">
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
                            <div className="g2-image-lab__chips flex-wrap" data-testid="illustration-style-select">
                                <button
                                    type="button"
                                    className={`g2-il-chip${!illusStyleId ? " g2-il-chip--on" : ""}`}
                                    onClick={() => setIllusStyleId("")}
                                >
                                    Sin estilo
                                </button>
                                {illusStyles.map((s) => (
                                    <button
                                        key={s.id}
                                        type="button"
                                        className={`g2-il-chip${illusStyleId === s.id ? " g2-il-chip--on" : ""}`}
                                        disabled={s.available === false}
                                        title={s.description || ""}
                                        onClick={() => setIllusStyleId(s.id)}
                                    >
                                        {s.label}{s.status === "pending" ? " · pendiente" : ""}
                                    </button>
                                ))}
                            </div>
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
