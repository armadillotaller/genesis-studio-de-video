import { useCallback, useEffect, useRef, useState } from "react";
import {
    Camera, ChevronDown, ChevronUp, Image as ImageIcon, ImagePlus,
    Loader2, MapPin, Palette, Sparkles, User, X, Zap, Wand2, RefreshCw,
    CheckCircle2, AlertCircle, Wifi, WifiOff, Brush,
    ArrowUpToLine, Download, ExternalLink, Layers, Users,
} from "lucide-react";
import "./foto-lovable.css";
import { ILLUSTRATION_PROMPTS } from "../stylePresetCatalog";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { mergeContinuityNegative } from "../lib/continuityEngine";
import ModelPicker from "./ModelPicker";
import LoraRecommender from "./LoraRecommender";
import FooocusStylePicker from "./FooocusStylePicker";
import BatchSeriesPanel from "./BatchSeriesPanel";
import CharacterPicker from "./CharacterPicker";

/* ─── Presets de estilo (agrupados) ─────────────────────────── */
const STYLE_PRESET_GROUPS = [
    {
        label: "Fotografía",
        presets: [
            { id: "",          label: "Automático",    color: "var(--accent)" },
            { id: "color",     label: "Color",          color: "#22c55e" },
            { id: "bw",        label: "B&N",            color: "#6b7280" },
            { id: "fine_art",  label: "Fine Art",       color: "#a78bfa" },
            { id: "cinematic", label: "Cine",           color: "#f59e0b" },
            { id: "vintage",   label: "Vintage",        color: "#b45309" },
        ],
    },
    {
        label: "Óleo",
        presets: [
            { id: "paint_oil_baroque",         label: "Barroco",        color: "#78350f", prompt_key: "paint_oil_baroque" },
            { id: "paint_oil_impressionism",   label: "Impresionismo",  color: "#7c3aed", prompt_key: "paint_oil_impressionism" },
            { id: "paint_oil_postimpressionism", label: "Post-impresionismo", color: "#b45309", prompt_key: "paint_oil_postimpressionism" },
            { id: "paint_oil_romanticism",     label: "Romanticismo",   color: "#0f766e", prompt_key: "paint_oil_romanticism" },
            { id: "paint_oil_realism",         label: "Realismo",       color: "#1e40af", prompt_key: "paint_oil_realism" },
            { id: "paint_oil_preraphael",      label: "Pre-rafaelita",  color: "#9f1239", prompt_key: "paint_oil_preraphael" },
        ],
    },
    {
        label: "Acuarela",
        presets: [
            { id: "paint_watercolor_botanical", label: "Botánica",      color: "#15803d", prompt_key: "paint_watercolor_botanical" },
            { id: "paint_watercolor_classic",   label: "Clásica",       color: "#0369a1", prompt_key: "paint_watercolor_classic" },
            { id: "paint_watercolor_editorial", label: "Editorial",     color: "#6d28d9", prompt_key: "paint_watercolor_editorial" },
        ],
    },
    {
        label: "Pastel / Acrílico / Témpera",
        presets: [
            { id: "paint_pastel_degas",         label: "Pastel Degas",  color: "#c2410c", prompt_key: "paint_pastel_degas" },
            { id: "paint_pastel_soft",          label: "Pastel suave",  color: "#be185d", prompt_key: "paint_pastel_soft" },
            { id: "paint_acrylic_pop",          label: "Pop Art",       color: "#dc2626", prompt_key: "paint_acrylic_pop" },
            { id: "paint_acrylic_abstract",     label: "Abstracto",     color: "#4338ca", prompt_key: "paint_acrylic_abstract" },
            { id: "paint_acrylic_hyperreal",    label: "Hiperrealismo", color: "#374151", prompt_key: "paint_acrylic_hyperreal" },
            { id: "paint_tempera_medieval",     label: "Témpera medieval", color: "#92400e", prompt_key: "paint_tempera_medieval" },
            { id: "paint_fresco_renaissance",   label: "Fresco",        color: "#065f46", prompt_key: "paint_fresco_renaissance" },
            { id: "paint_tempera_botticelli",   label: "Botticelli",    color: "#7c3aed", prompt_key: "paint_tempera_botticelli" },
        ],
    },
    {
        label: "Dibujo / Grabado",
        presets: [
            { id: "engraving",  label: "Grabado",        color: "#374151" },
            { id: "charcoal",   label: "Carboncillo",    color: "#1f2937" },
            { id: "pencil",     label: "Lápiz",          color: "#9ca3af" },
            { id: "line_art",   label: "Line Art",       color: "#10b981" },
        ],
    },
    {
        label: "Tinta Azul / Cianotipia",
        presets: [
            { id: "ink_blue",   label: "Tinta Azul",     color: "#1d4ed8" },
            { id: "cyanotype",  label: "Cianotipia",     color: "#2563eb" },
        ],
    },
    {
        label: "Folk Nórdico",
        presets: [
            { id: "illus_nordic_folk_ocean",  label: "Nórdico oceánico", color: "#0369a1", prompt_key: "illus_nordic_folk_ocean" },
            { id: "illus_nordic_folk_forest", label: "Nórdico bosque",   color: "#15803d", prompt_key: "illus_nordic_folk_forest" },
            { id: "illus_nordic_folk_winter", label: "Nórdico invierno", color: "#4f46e5", prompt_key: "illus_nordic_folk_winter" },
        ],
    },
    {
        label: "Nórdico Moderno",
        presets: [
            { id: "nordic_inge_schuster",   label: "Inge Schuster",    color: "#be185d", prompt_key: "nordic_inge_schuster" },
            { id: "nordic_stina_wirsen",   label: "Stina Wirsén",     color: "#dc2626", prompt_key: "nordic_stina_wirsen" },
            { id: "nordic_rolf_lidberg",   label: "Rolf Lidberg",     color: "#92400e", prompt_key: "nordic_rolf_lidberg" },
            { id: "nordic_mats_gustafson", label: "Mats Gustafson",   color: "#374151", prompt_key: "nordic_mats_gustafson" },
            { id: "nordic_lars_elling",    label: "Lars Elling",      color: "#1e40af", prompt_key: "nordic_lars_elling" },
        ],
    },
];

// Flat list para lógica interna
const STYLE_PRESETS = STYLE_PRESET_GROUPS.flatMap(g => g.presets);

const ASPECT_OPTIONS = [
    { id: "1:1",  label: "1:1",   w: 1024, h: 1024 },
    { id: "3:2",  label: "3:2",   w: 1024, h: 682 },
    { id: "2:3",  label: "2:3",   w: 682,  h: 1024 },
    { id: "16:9", label: "16:9",  w: 1024, h: 576 },
    { id: "9:16", label: "9:16",  w: 576,  h: 1024 },
    { id: "4:3",  label: "4:3",   w: 1024, h: 768 },
];

const OUTPUT_COUNTS = [1, 2, 3, 4, 6, 9, 12];

const COMPOSITION_OPTIONS = [
    { id: "",            label: "Libre", hint: "Sin restricción — el modelo decide" },
    { id: "portrait",    label: "Retrato", hint: "Primer plano / headshot" },
    { id: "medium_shot", label: "Medio cuerpo", hint: "Torso y cara visible" },
    { id: "full_body",   label: "Cuerpo entero", hint: "De pies a cabeza" },
    { id: "landscape",   label: "Escena", hint: "Entorno, sin foco en cara" },
    { id: "product",     label: "Producto", hint: "Objeto centrado en fondo limpio" },
];

/** Chips visuales → presets fotográficos (no artísticos) para no confundir al usuario */
const FOTO_STYLE_TABS = [
    { label: "Fotográfico",      preset: "",                      colorMode: "color" },
    { label: "Cinematográfico",  preset: "cinematic",             colorMode: "color" },
    { label: "Fine Art",         preset: "fine_art",              colorMode: "color" },
    { label: "B&N",              preset: "bw",                    colorMode: "bw" },
    { label: "Vintage",          preset: "vintage",               colorMode: "color" },
    { label: "Documental",       preset: "color",                 colorMode: "color" },
];


function FotoParamRow({ label, value }) {
    return (
        <div className="cf-foto-param-row">
            <span className="cf-foto-param-row__label">{label}</span>
            <span className="cf-foto-param-row__value">{value}</span>
        </div>
    );
}

/* ─── Grupo de referencias ──────────────────────────────────── */
function RefGroup({ icon: Icon, label, color, images, onAdd, onRemove, maxImages = 10 }) {
    const [open, setOpen] = useState(false);
    const fileRef = useRef();
    const [uploading, setUploading] = useState(false);

    async function handleFiles(files) {
        const remaining = maxImages - images.length;
        const toUpload = [...files].slice(0, remaining);
        if (!toUpload.length) return;
        setUploading(true);
        try {
            const results = await Promise.all(toUpload.map(async (f) => {
                const fd = new FormData();
                fd.append("file", f);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                return r.data.url;
            }));
            results.forEach(url => onAdd(url));
        } catch (e) {
            console.error("Upload error", e);
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    return (
        <div
            className="rounded-xl border"
            style={{ borderColor: images.length > 0 ? color : "var(--border)", background: "var(--surface-2)" }}
        >
            <button
                type="button"
                className="w-full flex items-center gap-3 px-4 py-3 text-left"
                onClick={() => setOpen(o => !o)}
            >
                <Icon size={16} style={{ color, flexShrink: 0 }} />
                <span className="font-medium text-sm flex-1">{label}</span>
                {images.length > 0 && (
                    <span
                        className="rounded-full px-2 py-0.5 text-xs font-bold"
                        style={{ background: color, color: "#fff" }}
                    >
                        {images.length}
                    </span>
                )}
                {open ? <ChevronUp size={14} style={{ color: "var(--text-muted)" }} />
                       : <ChevronDown size={14} style={{ color: "var(--text-muted)" }} />}
            </button>

            {open && (
                <div className="px-4 pb-4 space-y-3">
                    {images.length > 0 && (
                        <div className="flex flex-wrap gap-2">
                            {images.map((url, i) => (
                                <div key={i} className="relative group w-16 h-16 shrink-0">
                                    <img
                                        src={absUrl(url)}
                                        alt=""
                                        className="w-full h-full object-cover rounded-lg border"
                                        style={{ borderColor: "var(--border)" }}
                                    />
                                    <button
                                        type="button"
                                        className="absolute -top-1 -right-1 w-5 h-5 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                                        style={{ background: "var(--err)", color: "#fff" }}
                                        onClick={() => onRemove(i)}
                                    >
                                        <X size={10} />
                                    </button>
                                </div>
                            ))}
                        </div>
                    )}

                    {images.length < maxImages && (
                        <button
                            type="button"
                            className="w-full py-3 rounded-lg border-dashed border-2 text-sm transition-colors hover:border-opacity-80"
                            style={{ borderColor: color, color, background: "transparent" }}
                            onClick={() => fileRef.current?.click()}
                            disabled={uploading}
                        >
                            {uploading
                                ? <span className="flex items-center justify-center gap-2"><Loader2 size={13} className="animate-spin" /> Subiendo...</span>
                                : `+ Añadir ${label.toLowerCase()} (${images.length}/${maxImages})`
                            }
                        </button>
                    )}
                    <input
                        ref={fileRef}
                        type="file"
                        accept="image/*"
                        multiple
                        className="hidden"
                        onChange={e => handleFiles(e.target.files)}
                    />
                    <p className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                        Hasta {maxImages} imágenes · JPG, PNG, WEBP
                    </p>
                </div>
            )}
        </div>
    );
}

/* ─── Panel de estado técnico ───────────────────────────────── */
function StatusPanel({ engineStatus }) {
    const comfyOk = engineStatus?.connected === true;
    const mode = engineStatus?.mode || "mock";
    const loraOk = (engineStatus?.lora_count ?? 0) > 0;

    const rows = [
        {
            label: "Motor generación",
            ok: mode !== "mock",
            detail: mode === "local_comfyui" ? "ComfyUI local" : mode === "hf_space" ? "Hugging Face" : "Demo (mock)",
        },
        {
            label: "ComfyUI",
            ok: comfyOk,
            detail: comfyOk ? engineStatus?.detail || "Conectado" : "Desconectado — abre D:\\ComfyUI_Portable\\run_nvidia_gpu.bat",
        },
        {
            label: "LoRAs detectadas",
            ok: loraOk,
            detail: loraOk
                ? `${engineStatus.lora_count} LoRAs disponibles`
                : "Define GENESIS_LORA_SCAN_DIRS en backend/.env apuntando a tu carpeta de LoRAs",
        },
        {
            label: "Generación imagen",
            ok: true,
            detail: "FLUX (HF API) — siempre disponible",
        },
        {
            label: "Upscale IA",
            ok: comfyOk,
            detail: comfyOk ? "Real-ESRGAN vía ComfyUI" : "Requiere ComfyUI conectado",
        },
    ];

    return (
        <div
            className="rounded-xl border p-4 space-y-2"
            style={{ background: "var(--surface-2)", borderColor: "var(--border)" }}
        >
            <div className="flex items-center gap-2 mb-1">
                {comfyOk ? <Wifi size={14} style={{ color: "var(--ok)" }} /> : <WifiOff size={14} style={{ color: "var(--err)" }} />}
                <span className="text-xs font-semibold" style={{ color: "var(--text)" }}>Estado del sistema</span>
            </div>
            {rows.map(({ label, ok, detail }) => (
                <div key={label} className="flex items-start gap-2">
                    {ok
                        ? <CheckCircle2 size={12} className="shrink-0 mt-0.5" style={{ color: "var(--ok)" }} />
                        : <AlertCircle size={12} className="shrink-0 mt-0.5" style={{ color: "var(--err)" }} />
                    }
                    <div className="min-w-0">
                        <span className="text-[11px] font-medium" style={{ color: "var(--text)" }}>{label}: </span>
                        <span className="text-[11px]" style={{ color: ok ? "var(--text-muted)" : "var(--err)" }}>{detail}</span>
                    </div>
                </div>
            ))}
        </div>
    );
}

/* ─── Creation mode tabs ───────────────────────────────────── */
const CREATION_MODES = [
    { id: "texto",       label: "Desde texto",       Icon: Wand2 },
    { id: "referencias", label: "Desde referencias",  Icon: ImagePlus },
    { id: "personaje",   label: "Con personaje",      Icon: Users },
];

/* ─── Panel principal ───────────────────────────────────────── */
export default function CrearFotografiaPanel({
    onSubmit,
    submitting = false,
    engineStatus,
    onError,
    initialCharacterId = null,
    initialCharacterNonce = 0,
    initialContinuityNarrative = "",
    initialContinuityNarrativeNonce = 0,
    initialContinuityStyleRef = "",
    initialContinuityNegativeAppend = "",
    initialContinuityProfileName = "",
}) {
    const [creationMode, setCreationMode] = useState("texto"); // "texto" | "referencias" | "personaje"
    const [selectedCharId, setSelectedCharId] = useState(null);
    const [characterProfile, setCharacterProfile] = useState(null);
    const [narrative, setNarrative] = useState("");
    const [subjectRefs, setSubjectRefs] = useState([]);
    const [poseRefs, setPoseRefs] = useState([]);
    const [locationRefs, setLocationRefs] = useState([]);
    const [styleRefs, setStyleRefs] = useState([]);
    const [stylePreset, setStylePreset] = useState("");
    const [colorMode, setColorMode] = useState("color");
    const [aspect, setAspect] = useState("1:1");
    const [outputCount, setOutputCount] = useState(1);
    const [loraName, setLoraName] = useState("");
    const [loraStrength, setLoraStrength] = useState(1.0);
    const [checkpoint, setCheckpoint] = useState(""); // "" = auto
    const [qualityMode, setQualityMode] = useState("quality"); // "fast" | "quality" | "ultra"
    const [compositionHint, setCompositionHint] = useState(""); // "" | portrait | medium_shot | full_body | landscape | product
    const [availableCheckpoints, setAvailableCheckpoints] = useState([]);
    const [showStatus, setShowStatus] = useState(false);
    const [showPipelineDiag, setShowPipelineDiag] = useState(false);
    const [openStyleGroups, setOpenStyleGroups] = useState({ "Fotografía": true });
    const [styleTab, setStyleTab] = useState("presets"); // "presets" | "fooocus"
    const [fooocusStyle, setFooocusStyle] = useState(null); // objeto {name, prompt, negative_prompt}
    const [loraCount, setLoraCount] = useState(0);
    // Modo single / batch
    const [genMode, setGenMode] = useState("single"); // "single" | "batch"
    // Resultado de generación
    const [resultImages, setResultImages] = useState([]); // array de URLs
    const [upscaling, setUpscaling] = useState(false);
    const [upscaleResult, setUpscaleResult] = useState(null);
    const [continuityNegative, setContinuityNegative] = useState("");
    const [showTechPrompt, setShowTechPrompt] = useState(false);
    const narrativeRef = useRef(null);

    useEffect(() => {
        try {
            if (sessionStorage.getItem("genesis_focus_foto_prompt") === "1") {
                sessionStorage.removeItem("genesis_focus_foto_prompt");
                setTimeout(() => narrativeRef.current?.focus(), 80);
            }
        } catch {
            /* private mode */
        }
    }, []);

    useEffect(() => {
        api.get("/engine/models").then(r => {
            setLoraCount((r.data.loras || []).length);
            setAvailableCheckpoints(r.data.checkpoints || []);
        }).catch(() => {});
    }, []);

    // Prefill desde personaje (viene de App.js via botón "Generar con este personaje")
    useEffect(() => {
        if (!initialCharacterNonce || !initialCharacterId) return;
        setCreationMode("personaje");
        setSelectedCharId(initialCharacterId);
    }, [initialCharacterNonce, initialCharacterId]);

    // Cuando cambia el perfil del personaje, rellenar LoRA + checkpoint automáticamente
    const handleCharacterProfileLoaded = useCallback((profile) => {
        setCharacterProfile(profile);
        if (profile?.lora_filename) setLoraName(profile.lora_filename);
        if (profile?.lora_weight_default != null) setLoraStrength(profile.lora_weight_default);
        if (profile?.checkpoint_recommended) setCheckpoint(profile.checkpoint_recommended);
    }, []);

    useEffect(() => {
        if (!initialContinuityNarrativeNonce) return;
        if (initialContinuityNarrative) setNarrative(initialContinuityNarrative);
        if (initialContinuityStyleRef) {
            setStyleRefs((prev) => (
                prev.includes(initialContinuityStyleRef)
                    ? prev
                    : [...prev, initialContinuityStyleRef]
            ));
        }
        if (initialContinuityNegativeAppend) setContinuityNegative(initialContinuityNegativeAppend);
    }, [
        initialContinuityNarrativeNonce,
        initialContinuityNarrative,
        initialContinuityStyleRef,
        initialContinuityNegativeAppend,
    ]);

    const aspectObj = ASPECT_OPTIONS.find(a => a.id === aspect) || ASPECT_OPTIONS[0];

    function addRef(setter) {
        return (url) => setter(prev => [...prev, url]);
    }
    function removeRef(setter) {
        return (idx) => setter(prev => prev.filter((_, i) => i !== idx));
    }

    function handleGenerate() {
        if (!narrative.trim()) {
            onError?.("Escribe un prompt o relato antes de generar.");
            return;
        }
        if (creationMode === "personaje" && !selectedCharId) {
            onError?.("Selecciona un personaje primero.");
            return;
        }
        setResultImages([]);
        setUpscaleResult(null);

        const fooocusSuffix = fooocusStyle?.prompt
            ? fooocusStyle.prompt.replace("{prompt}", "").trim().replace(/^[,.\s]+|[,.\s]+$/g, "")
            : "";
        const paintingStyleSuffix = !fooocusSuffix && stylePreset && ILLUSTRATION_PROMPTS[stylePreset]
            ? ILLUSTRATION_PROMPTS[stylePreset]
            : "";

        // En modo personaje: prepend trigger al prompt
        const trigger = creationMode === "personaje" && characterProfile?.trigger
            ? characterProfile.trigger
            : "";
        const finalPrompt = trigger && !narrative.startsWith(trigger)
            ? `${trigger}, ${narrative}`
            : narrative;

        const payload = {
            prompt: finalPrompt,
            narrative: finalPrompt,
            subject_refs: creationMode === "personaje" ? [] : subjectRefs,
            pose_refs: poseRefs,
            location_refs: locationRefs,
            style_refs: styleRefs,
            style_preset: stylePreset || (colorMode === "bw" ? "bw" : ""),
            painting_style_prompt: fooocusSuffix || paintingStyleSuffix,
            painting_negative_prompt: mergeContinuityNegative(
                fooocusStyle?.negative_prompt || "",
                continuityNegative,
            ),
            fooocus_style_name: fooocusStyle?.name || "",
            color_mode: colorMode,
            aspect_ratio: aspect,
            output_count: outputCount,
            width: aspectObj.w,
            height: aspectObj.h,
            steps: 0,  // 0 = auto por quality_mode en backend
            quality_mode: qualityMode,
            checkpoint: checkpoint || "",
            lora_name: loraName || "",
            lora_strength: loraStrength,
            flux_mode: "hf_api",
            composition_hint: compositionHint || "",
        };
        onSubmit?.(payload, (urls) => {
            if (urls && urls.length) setResultImages(urls);
        });
    }

    async function handleUpscale(imageUrl) {
        setUpscaling(true);
        setUpscaleResult(null);
        try {
            const r = await api.post("/upscale", { image_url: imageUrl });
            const jobId = r.data.id;
            // Polling simple
            let attempts = 0;
            while (attempts < 180) {
                await new Promise(res => setTimeout(res, 3000));
                const status = await api.get(`/jobs/${jobId}`);
                const job = status.data;
                if (job.status === "done") {
                    const url = job.result?.image_url || job.result?.video_url;
                    if (url) { setUpscaleResult(url); break; }
                }
                if (job.status === "error") {
                    onError?.(`Upscale falló: ${job.error || "error desconocido"}`);
                    break;
                }
                attempts++;
            }
        } catch (e) {
            onError?.(`Error upscale: ${e.response?.data?.detail || e.message}`);
        } finally {
            setUpscaling(false);
        }
    }

    const totalRefs = subjectRefs.length + poseRefs.length + locationRefs.length + styleRefs.length;

    const checkpointLabel = checkpoint
        ? checkpoint.replace(/\.safetensors$/i, "").slice(0, 28)
        : qualityMode === "fast" ? "DreamShaper Lightning" : "Juggernaut XL v9";
    const loraLabel = loraName ? loraName.replace(/\.safetensors$/i, "").slice(0, 22) : "Sin LoRA";

    const activeCompositionLabel = COMPOSITION_OPTIONS.find(o => o.id === compositionHint)?.label || "Libre";
    const activeStyleLabel = FOTO_STYLE_TABS.find(t => t.preset === stylePreset)?.label || "Fotográfico";
    const _STYLE_SUFFIX_PREVIEW = {
        cinematic: "cinematic photography, film still, anamorphic, color graded",
        fine_art: "fine art photography, editorial, professional studio lighting",
        bw: "black and white photography, monochrome, high contrast, fine art",
        vintage: "vintage photography, film grain, faded, warm tones",
        color: "",
    };
    const styleSuffix = _STYLE_SUFFIX_PREVIEW[stylePreset] || "";
    const compPrefix = compositionHint === "full_body" ? "full body shot, full length photo," :
                       compositionHint === "medium_shot" ? "medium shot photo, torso and face," :
                       compositionHint === "portrait" ? "portrait photo, headshot," :
                       compositionHint === "landscape" ? "wide scene photo, environment shot, no face required," :
                       compositionHint === "product" ? "product photo, object centered, clean background," : "";
    const previewPrompt = [compPrefix, narrative.trim(), styleSuffix].filter(Boolean).join(", ");

    return (
        <div className="cf-foto-lov cf-panel cf-panel--studio" data-testid="crear-foto-panel">

            <div className="cf-foto-topbar">
                <div className="cf-foto-topbar__left">
                    <Sparkles size={13} style={{ color: "var(--accent)" }} />
                    <span className="cf-foto-topbar__title">Crear Fotografía</span>
                    <span className="cf-foto-topbar__badge cf-foto-topbar__badge--real">REAL</span>
                </div>
                <span className="cf-foto-topbar__sub">
                    Genera imágenes reales con motor local (ComfyUI / FLUX). Sin límites de nube.
                </span>
            </div>

            {/* ── Tabs de modo de creación ─────────────────────── */}
            <div className="cf-foto-mode-toggle" style={{ marginBottom: 0 }}>
                {CREATION_MODES.map(({ id, label, Icon }) => (
                    <button
                        key={id}
                        type="button"
                        data-active={creationMode === id || undefined}
                        onClick={() => setCreationMode(id)}
                    >
                        <Icon size={14} />
                        {label}
                    </button>
                ))}
            </div>

            <div className="flex items-center justify-between gap-2 flex-wrap">
                {!engineStatus?.connected && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--err) 12%, var(--surface-2))", color: "var(--err)", border: "1px solid color-mix(in srgb, var(--err) 30%, transparent)" }}
                    >
                        <WifiOff size={13} /> Motor no conectado — activa ComfyUI o FLUX para generar
                    </div>
                )}
                {engineStatus?.connected && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--ok) 10%, var(--surface-2))", color: "var(--ok)" }}
                    >
                        <Wifi size={13} /> Motor conectado
                    </div>
                )}
                <button
                    type="button"
                    className="text-[11px] flex items-center gap-1 px-2 py-1 rounded-lg ml-auto"
                    style={{ color: "var(--text-muted)", background: "var(--surface-2)" }}
                    onClick={() => setShowStatus(s => !s)}
                >
                    {showStatus ? "Ocultar detalle" : "Ver detalle motor"}
                </button>
            </div>

            {showStatus && (
                <StatusPanel engineStatus={{ ...engineStatus, lora_count: loraCount }} />
            )}

            {/* ── Selector de personaje (solo en modo personaje) ── */}
            {creationMode === "personaje" && (
                <div
                    className="rounded-xl border p-4 space-y-3"
                    style={{ borderColor: "color-mix(in srgb, var(--accent) 30%, var(--border))", background: "color-mix(in srgb, var(--accent) 6%, var(--surface-2))" }}
                >
                    <div className="flex items-center gap-2">
                        <Users size={15} style={{ color: "var(--accent)" }} />
                        <span className="font-semibold text-sm" style={{ color: "var(--text)" }}>
                            Selecciona personaje
                        </span>
                        {characterProfile && (
                            <span className="ml-auto text-[11px] px-2 py-0.5 rounded-full"
                                  style={{ background: "color-mix(in srgb, var(--accent) 15%, transparent)", color: "var(--accent)" }}>
                                LoRA + trigger cargados automáticamente
                            </span>
                        )}
                    </div>
                    <CharacterPicker
                        selectedId={selectedCharId}
                        onSelect={(profile) => {
                            setSelectedCharId(profile.character_id);
                            handleCharacterProfileLoaded(profile);
                        }}
                    />
                </div>
            )}

            {/* ── Modo single / batch ─────────────────────────── */}
            <div className="cf-foto-mode-toggle">
                {[
                    { id: "single", label: "Imagen única", Icon: Camera },
                    { id: "batch", label: "Batch Series", Icon: Layers },
                ].map(({ id, label, Icon }) => (
                    <button
                        key={id}
                        type="button"
                        data-active={genMode === id || undefined}
                        onClick={() => setGenMode(id)}
                    >
                        <Icon size={14} />
                        {label}
                    </button>
                ))}
            </div>

            {/* ── MODO BATCH SERIES ── */}
            {genMode === "batch" && (
                <BatchSeriesPanel
                    subjectRefs={subjectRefs}
                    poseRefs={poseRefs}
                    locationRefs={locationRefs}
                    styleRefs={styleRefs}
                    stylePreset={stylePreset}
                    paintingStylePrompt={
                        fooocusStyle?.prompt
                            ? fooocusStyle.prompt.replace("{prompt}", "").trim().replace(/^[,.\s]+|[,.\s]+$/g, "")
                            : (stylePreset && ILLUSTRATION_PROMPTS[stylePreset] ? ILLUSTRATION_PROMPTS[stylePreset] : "")
                    }
                    paintingNegativePrompt={fooocusStyle?.negative_prompt || ""}
                    colorMode={colorMode}
                    aspectRatio={aspect}
                    loraName={loraName}
                    loraStrength={loraStrength}
                    qualityMode={qualityMode}
                    checkpoint={checkpoint}
                    onError={onError}
                />
            )}

            {genMode === "single" && (
            <div className="cf-foto-grid">
            <div className="cf-foto-main">

            <div className="cf-foto-composer">
                {initialContinuityProfileName && initialContinuityNarrativeNonce > 0 && (
                    <div className="cf-foto-continuity-active" data-testid="foto-continuity-active">
                        <span className="cf-foto-continuity-active__name">
                            Perfil de continuidad: {initialContinuityProfileName}
                        </span>
                        {initialContinuityStyleRef && (
                            <span className="cf-foto-continuity-active__ref" title={initialContinuityStyleRef}>
                                Referencia visual en estilo
                            </span>
                        )}
                        {continuityNegative && (
                            <span className="cf-foto-continuity-active__neg">
                                Negativos del perfil aplicados al generar
                            </span>
                        )}
                    </div>
                )}
                <div className="cf-foto-composer__top">
                    <div className="cf-foto-composer__label"><Sparkles size={13} /> Prompt</div>
                    <button type="button" className="cf-foto-chip" title="Próximamente" disabled>
                        <RefreshCw size={11} /> Mejorar
                    </button>
                </div>
                <textarea
                    ref={narrativeRef}
                    className="cf-foto-composer__textarea cf-prompt-hero"
                    rows={5}
                    placeholder={
                        creationMode === "personaje"
                            ? "Describe la escena: ropa, lugar, emoción, postura, luz… El personaje se incluye automáticamente."
                            : "Describe la escena, el personaje, el ambiente, la luz… Cuanto más detalle, mejor el resultado."
                    }
                    value={narrative}
                    onChange={e => setNarrative(e.target.value)}
                    data-testid="foto-narrative"
                />
                <div className="cf-foto-composer__bottom">
                    <div className="cf-foto-chips-row">
                        <div className="cf-foto-chips-row__section">
                            <span className="cf-foto-chips-row__label">Estilo</span>
                            <div className="cf-foto-composer__chips">
                                {FOTO_STYLE_TABS.map(tab => (
                                    <button
                                        key={tab.label}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={stylePreset === tab.preset || undefined}
                                        onClick={() => {
                                            setStylePreset(tab.preset);
                                            setColorMode(tab.colorMode);
                                            if (tab.preset === "bw") setColorMode("bw");
                                        }}
                                    >
                                        {tab.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div className="cf-foto-chips-row__section">
                            <span className="cf-foto-chips-row__label">Composición</span>
                            <div className="cf-foto-composer__chips">
                                {COMPOSITION_OPTIONS.map(opt => (
                                    <button
                                        key={opt.id}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={compositionHint === opt.id || undefined}
                                        title={opt.hint}
                                        onClick={() => setCompositionHint(compositionHint === opt.id ? "" : opt.id)}
                                    >
                                        {opt.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                    <div className="flex flex-col items-end gap-1">
                        <button
                            type="button"
                            className="cf-foto-btn-primary"
                            onClick={handleGenerate}
                            disabled={submitting || !engineStatus?.connected}
                            title={!engineStatus?.connected ? "Motor no conectado" : ""}
                            data-testid="foto-generate"
                        >
                            {submitting
                                ? <><Loader2 size={14} className="animate-spin" /> Generando…</>
                                : !engineStatus?.connected
                                    ? <><WifiOff size={14} /> Motor no conectado</>
                                    : <><Wand2 size={14} /> Generar {outputCount > 1 ? `${outputCount} fotos` : "foto"}</>
                            }
                        </button>
                        <span className="text-[10px]" style={{ color: "hsl(var(--lov-muted))", opacity: 0.8 }}>
                            ⚙ {checkpointLabel}
                            {qualityMode === "fast" && <span style={{ color: "hsl(38 80% 60%)" }}> · estilo artístico</span>}
                        </span>
                    </div>
                </div>
            </div>

            {/* Panel prompt técnico colapsable */}
            <div className="cf-foto-techpanel">
                <button
                    type="button"
                    className="cf-foto-techpanel__toggle"
                    onClick={() => setShowTechPrompt(v => !v)}
                >
                    <span>{showTechPrompt ? "▾" : "▸"} Ver prompt técnico</span>
                    <span className="cf-foto-techpanel__info">
                        {checkpointLabel} · {qualityMode === "fast" ? "Rápido" : qualityMode === "ultra" ? "Ultra" : "Calidad"} · {aspectObj.w}×{aspectObj.h}
                    </span>
                </button>
                {showTechPrompt && (
                    <div className="cf-foto-techpanel__body">
                        <div className="cf-foto-techpanel__row">
                            <span className="cf-foto-techpanel__key">Checkpoint</span>
                            <span className="cf-foto-techpanel__val">{checkpointLabel}</span>
                        </div>
                        <div className="cf-foto-techpanel__row">
                            <span className="cf-foto-techpanel__key">Modo</span>
                            <span className="cf-foto-techpanel__val">{qualityMode === "fast" ? "Rápido (DreamShaper — artístico)" : qualityMode === "ultra" ? "Ultra (Juggernaut XL, más pasos)" : "Calidad fotográfica (Juggernaut XL)"}</span>
                        </div>
                        <div className="cf-foto-techpanel__row">
                            <span className="cf-foto-techpanel__key">Canvas</span>
                            <span className="cf-foto-techpanel__val">{aspectObj.w}×{aspectObj.h}px · ratio {aspect}</span>
                        </div>
                        <div className="cf-foto-techpanel__row">
                            <span className="cf-foto-techpanel__key">Estilo</span>
                            <span className="cf-foto-techpanel__val">{activeStyleLabel}{styleSuffix ? ` → "${styleSuffix.slice(0, 60)}…"` : " → sin sufijo"}</span>
                        </div>
                        <div className="cf-foto-techpanel__row">
                            <span className="cf-foto-techpanel__key">Composición</span>
                            <span className="cf-foto-techpanel__val">{activeCompositionLabel}{compPrefix ? ` → prefijo: "${compPrefix}"` : " → sin prefijo (libre)"}</span>
                        </div>
                        {loraName && (
                            <div className="cf-foto-techpanel__row">
                                <span className="cf-foto-techpanel__key">LoRA</span>
                                <span className="cf-foto-techpanel__val">{loraLabel} · fuerza {loraStrength}</span>
                            </div>
                        )}
                        <div className="cf-foto-techpanel__row cf-foto-techpanel__row--prompt">
                            <span className="cf-foto-techpanel__key">Prompt final (previsión)</span>
                            <span className="cf-foto-techpanel__val cf-foto-techpanel__val--code">{previewPrompt || "(escribe un prompt para ver la previsión)"}</span>
                        </div>
                        <div className="cf-foto-techpanel__note">
                            El negative prompt técnico se añade automáticamente en el backend (sin cartoon, anime, illustration, wax skin…).
                        </div>
                    </div>
                )}
            </div>

            <div className="cf-foto-surface" id="cf-foto-refs">
                <div className="cf-foto-surface__head">
                    <div className="cf-foto-eyebrow">
                        {creationMode === "personaje" ? "Referencias opcionales" : "Referencias visuales"}
                    </div>
                    {totalRefs > 0 && (
                        <button
                            type="button"
                            className="text-[11px]"
                            style={{ color: "var(--text-muted)" }}
                            onClick={() => { setSubjectRefs([]); setPoseRefs([]); setLocationRefs([]); setStyleRefs([]); }}
                        >
                            Limpiar
                        </button>
                    )}
                </div>
                {creationMode === "personaje" && (
                    <p className="text-[11px] mb-2" style={{ color: "var(--text-muted)" }}>
                        En modo personaje, la referencia de sujeto no es necesaria — el LoRA define la identidad.
                        Puedes añadir pose, lugar o estilo opcionales.
                    </p>
                )}
                <div className="space-y-2">
                {creationMode !== "personaje" && (
                    <RefGroup
                        icon={User}
                        label="Modelo / Sujeto"
                        color="#8b5cf6"
                        images={subjectRefs}
                        onAdd={addRef(setSubjectRefs)}
                        onRemove={removeRef(setSubjectRefs)}
                    />
                )}
                <RefGroup
                    icon={Sparkles}
                    label="Pose / Composición"
                    color="#f59e0b"
                    images={poseRefs}
                    onAdd={addRef(setPoseRefs)}
                    onRemove={removeRef(setPoseRefs)}
                />
                <RefGroup
                    icon={MapPin}
                    label="Lugar / Ambiente"
                    color="#10b981"
                    images={locationRefs}
                    onAdd={addRef(setLocationRefs)}
                    onRemove={removeRef(setLocationRefs)}
                />
                <RefGroup
                    icon={Palette}
                    label="Estilo / Referencia visual"
                    color="#ec4899"
                    images={styleRefs}
                    onAdd={addRef(setStyleRefs)}
                    onRemove={removeRef(setStyleRefs)}
                />
                </div>
            </div>

            {/* Presets de estilo — tabs Presets / Fooocus */}
            <div>
                <div className="cf-foto-section-rule">
                    <div className="cf-foto-section-rule__title">Estilo artístico</div>
                    <div className="cf-foto-section-rule__count">{String(STYLE_PRESETS.length).padStart(2, "0")} PRESETS</div>
                    <div className="cf-foto-section-rule__line" />
                </div>
                <div className="flex items-center gap-2 mb-2">
                    <label className="label flex-1">Estilo artístico</label>
                    {/* tabs */}
                    <div className="flex rounded-lg overflow-hidden border" style={{ borderColor: "var(--border)" }}>
                        {[["presets","Presets"],["fooocus","Fooocus 275"]].map(([id, lbl]) => (
                            <button
                                key={id} type="button"
                                className="px-2.5 py-1 text-[11px] font-medium transition-colors"
                                style={{
                                    background: styleTab === id ? "var(--accent)" : "var(--surface-2)",
                                    color: styleTab === id ? "#fff" : "var(--text-muted)",
                                }}
                                onClick={() => setStyleTab(id)}
                            >{lbl}</button>
                        ))}
                    </div>
                </div>

                {/* indicador estilo activo */}
                {(fooocusStyle || stylePreset) && (
                    <div className="flex items-center gap-2 mb-2 px-2 py-1 rounded-lg text-[11px]"
                         style={{ background: "color-mix(in srgb, var(--accent) 10%, var(--surface-2))", color: "var(--accent)" }}>
                        <Brush size={11} className="shrink-0" />
                        <span className="flex-1">{fooocusStyle ? fooocusStyle.name : stylePreset}</span>
                        <button type="button" onClick={() => { setFooocusStyle(null); setStylePreset(""); }}>
                            <X size={11} style={{ color: "var(--text-muted)" }} />
                        </button>
                    </div>
                )}

                {styleTab === "fooocus" ? (
                    <FooocusStylePicker
                        value={fooocusStyle?.name}
                        onChange={s => { setFooocusStyle(s); if (s) setStylePreset(""); }}
                    />
                ) : (
                <div className="space-y-2">
                {/* — presets internos — */}
                <div className="flex items-center justify-between">
                    <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>Presets curados</span>
                    {stylePreset && (
                        <button type="button" className="text-[11px]" style={{ color: "var(--text-muted)" }} onClick={() => setStylePreset("")}>
                            Quitar
                        </button>
                    )}
                </div>
                <div className="space-y-2">
                    {STYLE_PRESET_GROUPS.map(group => {
                        const isOpen = openStyleGroups[group.label] !== false;
                        const activeInGroup = group.presets.find(p => p.id === stylePreset);
                        return (
                            <div
                                key={group.label}
                                className="rounded-lg border overflow-hidden"
                                style={{ borderColor: activeInGroup ? activeInGroup.color : "var(--border)" }}
                            >
                                <button
                                    type="button"
                                    className="w-full flex items-center gap-2 px-3 py-2 text-left"
                                    style={{ background: "var(--surface-2)" }}
                                    onClick={() => setOpenStyleGroups(s => ({ ...s, [group.label]: !isOpen }))}
                                >
                                    <Brush size={12} style={{ color: activeInGroup ? activeInGroup.color : "var(--text-muted)", flexShrink: 0 }} />
                                    <span className="text-xs font-semibold flex-1" style={{ color: activeInGroup ? activeInGroup.color : "var(--text)" }}>
                                        {group.label}
                                        {activeInGroup && <span className="ml-2 font-normal opacity-70">· {activeInGroup.label}</span>}
                                    </span>
                                    {isOpen ? <ChevronUp size={12} style={{ color: "var(--text-muted)" }} />
                                             : <ChevronDown size={12} style={{ color: "var(--text-muted)" }} />}
                                </button>
                                {isOpen && (
                                    <div className="px-3 pb-3 pt-1 flex flex-wrap gap-1.5" style={{ background: "var(--surface-2)" }}>
                                        {group.presets.map(p => (
                                            <button
                                                key={p.id}
                                                type="button"
                                                className="px-2.5 py-1 rounded-lg text-xs font-medium transition-all"
                                                style={{
                                                    border: `1px solid ${stylePreset === p.id ? p.color : "var(--border)"}`,
                                                    background: stylePreset === p.id ? `color-mix(in srgb, ${p.color} 20%, var(--surface-3, var(--surface-2)))` : "transparent",
                                                    color: stylePreset === p.id ? p.color : "var(--text-muted)",
                                                }}
                                                onClick={() => {
                                                    setStylePreset(p.id);
                                                    if (p.id === "bw") setColorMode("bw");
                                                    else if (p.id !== "") setColorMode("color");
                                                }}
                                            >
                                                {p.label}
                                            </button>
                                        ))}
                                    </div>
                                )}
                            </div>
                        );
                    })}
                </div>
                </div>
                )} {/* fin tab presets */}
            </div>

            {/* Color / B&N */}
            <div className="flex gap-2">
                {["color", "bw"].map(m => (
                    <button
                        key={m}
                        type="button"
                        className="flex-1 py-2 rounded-lg text-sm font-medium transition-all"
                        style={{
                            border: `1px solid ${colorMode === m ? "var(--accent)" : "var(--border)"}`,
                            background: colorMode === m ? "color-mix(in srgb, var(--accent) 15%, var(--surface-2))" : "var(--surface-2)",
                            color: colorMode === m ? "var(--accent)" : "var(--text-muted)",
                        }}
                        onClick={() => setColorMode(m)}
                    >
                        {m === "color" ? "Color" : "Blanco y Negro"}
                    </button>
                ))}
            </div>

            {/* ── Pipeline fotográfico ─────────────────────────── */}
            <div className="rounded-xl overflow-hidden" style={{ border: "1px solid var(--border)" }}>
                {/* Cabecera colapsable */}
                <button
                    type="button"
                    className="w-full flex items-center justify-between px-3 py-2 text-xs font-semibold select-none"
                    style={{ background: "var(--surface-2)" }}
                    onClick={() => setShowPipelineDiag(v => !v)}
                >
                    <span className="flex items-center gap-2">
                        <span style={{ color: "var(--local)" }}>⚙</span>
                        Pipeline fotográfico
                        {/* Estado rápido inline */}
                        <span className="font-mono text-[10px] opacity-60">
                            {qualityMode === "fast" ? "8 steps · rápido · Lightning" : qualityMode === "ultra" ? "45 steps · ultra" : "28 steps · calidad · Juggernaut"}
                            {checkpoint ? ` · ${checkpoint.replace(/\.safetensors$/i,"").slice(0,22)}` : " · Juggernaut XL v9"}
                            {loraName ? ` · LoRA` : ""}
                        </span>
                    </span>
                    <span style={{ transform: showPipelineDiag ? "rotate(90deg)" : "rotate(0)", transition: "transform 0.15s", display: "inline-block", opacity: 0.5 }}>›</span>
                </button>

                {showPipelineDiag && (
                    <div className="p-3 space-y-3" style={{ borderTop: "1px solid var(--border)" }}>
                        {/* Modo calidad */}
                        <div>
                            <label className="label mb-1 block text-[11px]">Modo de calidad</label>
                            <div className="flex gap-1">
                                {[
                                    { id: "fast",    label: "Rápido",  detail: "6-8 steps" },
                                    { id: "quality", label: "Calidad", detail: "30 steps" },
                                    { id: "ultra",   label: "Ultra",   detail: "45 steps" },
                                ].map(m => (
                                    <button
                                        key={m.id}
                                        type="button"
                                        onClick={() => setQualityMode(m.id)}
                                        className="flex-1 py-1.5 rounded-lg text-[11px] font-medium transition-all"
                                        style={{
                                            background: qualityMode === m.id ? "var(--local)" : "var(--surface-3)",
                                            color: qualityMode === m.id ? "#fff" : "var(--text-muted)",
                                            border: qualityMode === m.id ? "1px solid var(--local)" : "1px solid transparent",
                                        }}
                                    >
                                        <div>{m.label}</div>
                                        <div className="text-[9px] opacity-70">{m.detail}</div>
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Checkpoint */}
                        <div>
                            <label className="label mb-1 block text-[11px]">
                                Checkpoint
                                <span className="ml-1 opacity-50 font-normal">(auto = Juggernaut XL v9)</span>
                            </label>
                            <select
                                className="input text-xs w-full"
                                value={checkpoint}
                                onChange={e => setCheckpoint(e.target.value)}
                            >
                                <option value="">Auto (Juggernaut XL v9)</option>
                                {availableCheckpoints.map(c => (
                                    <option key={c} value={c}>{c.replace(/\.safetensors$/i, "")}</option>
                                ))}
                            </select>
                        </div>

                        {/* LoRA — auto en modo personaje, manual en otros modos */}
                        {creationMode === "personaje" ? (
                            <div className="rounded-lg px-3 py-2 text-[11px]"
                                 style={{ background: "color-mix(in srgb, var(--accent) 10%, var(--surface-2))", color: "var(--accent)" }}>
                                <span className="font-semibold">LoRA automático:</span>{" "}
                                {loraName ? loraName.replace(/\.safetensors$/i, "") : "cargando…"} · fuerza {loraStrength.toFixed(2)}
                            </div>
                        ) : (
                            <LoraRecommender
                                prompt={narrative}
                                stylePreset={stylePreset}
                                paintingStylePrompt={
                                    fooocusStyle?.prompt
                                        ? fooocusStyle.prompt.replace("{prompt}", "").trim()
                                        : ""
                                }
                                colorMode={colorMode}
                                hasSubjectRefs={subjectRefs.length > 0}
                                value={loraName}
                                strength={loraStrength}
                                onChange={setLoraName}
                                onStrengthChange={setLoraStrength}
                            />
                        )}

                        {/* Diagnóstico */}
                        <div className="rounded-lg p-2 text-[10px] font-mono space-y-0.5" style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}>
                            <div className="font-semibold text-[9px] uppercase tracking-wider mb-1 opacity-60">Diagnóstico pipeline</div>
                            <div>Workflow: <span style={{ color: "var(--text)" }}>flux_image{subjectRefs.length > 0 ? "_ref" : ""}{poseRefs.length > 0 ? "_pose" : ""}{styleRefs.length > 0 && subjectRefs.length > 0 && poseRefs.length > 0 ? "_full" : ""}.json</span></div>
                            <div>Checkpoint: <span style={{ color: "var(--text)" }}>{checkpoint ? checkpoint.replace(/\.safetensors$/i,"") : qualityMode === "fast" ? "DreamShaperXL Lightning (auto)" : "Juggernaut-XL v9 (auto)"}</span></div>
                            <div>Modo: <span style={{ color: qualityMode === "fast" ? "#facc15" : qualityMode === "ultra" ? "#a78bfa" : "#4ade80" }}>{qualityMode === "fast" ? "Rápido · 8 steps · CFG 3.0" : qualityMode === "ultra" ? "Ultra · 45 steps · CFG 7.0" : "Calidad · 28 steps · CFG 6.5"}</span></div>
                            <div>Sampler: <span style={{ color: "var(--text)" }}>{qualityMode === "fast" ? "dpmpp_sde / karras" : qualityMode === "ultra" ? "dpmpp_2m_sde / karras" : "dpmpp_2m / karras"}</span></div>
                            <div>LoRA: <span style={{ color: loraName ? "var(--local)" : "var(--text-muted)" }}>{loraName ? loraName.replace(/\.safetensors$/i,"") : "Sin LoRA"}</span>{loraName ? <span> · fuerza {loraStrength.toFixed(2)}</span> : ""}</div>
                            <div>Negative: <span style={{ color: "var(--text)" }}>técnico automático + Fooocus si aplica</span></div>
                        </div>
                    </div>
                )}
            </div>

            {/* Nota sobre referencias */}
            {totalRefs > 0 && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px] flex items-start gap-2"
                    style={{ background: "color-mix(in srgb, var(--accent) 8%, var(--surface-2))", color: "var(--text-muted)" }}
                >
                    <ImageIcon size={12} className="shrink-0 mt-0.5" style={{ color: "var(--accent)" }} />
                    <span>
                        {totalRefs} imagen{totalRefs > 1 ? "es" : ""} de referencia.
                        {subjectRefs.length > 0 && poseRefs.length > 0
                            ? " IPAdapter activo: sujeto + pose" + (styleRefs.length > 0 ? " + estilo" : "") + "."
                            : subjectRefs.length > 0
                            ? " IPAdapter activo: referencia de sujeto."
                            : " Referencias usadas como guía de prompt."
                        }
                    </span>
                </div>
            )}

            {resultImages.length > 0 && (
                <div className="space-y-3 pt-1">
                    <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold" style={{ color: "var(--text)" }}>
                            Resultado{resultImages.length > 1 ? `s (${resultImages.length})` : ""}
                        </span>
                        <div className="flex-1 h-px" style={{ background: "var(--border)" }} />
                    </div>
                    <div className="grid gap-3" style={{ gridTemplateColumns: resultImages.length === 1 ? "1fr" : "repeat(auto-fill, minmax(160px, 1fr))" }}>
                        {resultImages.map((url, i) => (
                            <div key={i} className="relative group rounded-xl overflow-hidden" style={{ border: "1px solid var(--border)", background: "var(--surface-2)" }}>
                                <img
                                    src={absUrl(url)}
                                    alt={`Resultado ${i + 1}`}
                                    className="w-full object-contain"
                                    style={{ display: "block", maxHeight: resultImages.length === 1 ? "640px" : "280px" }}
                                />
                                <div className="absolute inset-0 flex items-end justify-center gap-2 p-2 opacity-0 group-hover:opacity-100 transition-opacity"
                                    style={{ background: "linear-gradient(to top, rgba(0,0,0,0.7) 0%, transparent 50%)" }}>
                                    <a
                                        href={absUrl(url)}
                                        download
                                        className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium"
                                        style={{ background: "rgba(255,255,255,0.15)", color: "#fff", backdropFilter: "blur(4px)" }}
                                    >
                                        <Download size={11} /> Guardar
                                    </a>
                                    <a
                                        href={absUrl(url)}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium"
                                        style={{ background: "rgba(255,255,255,0.15)", color: "#fff", backdropFilter: "blur(4px)" }}
                                    >
                                        <ExternalLink size={11} /> Abrir
                                    </a>
                                    <button
                                        type="button"
                                        disabled={upscaling}
                                        onClick={() => handleUpscale(url)}
                                        className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium"
                                        style={{ background: upscaling ? "rgba(255,255,255,0.08)" : "rgba(139,92,246,0.8)", color: "#fff", backdropFilter: "blur(4px)" }}
                                    >
                                        {upscaling ? <Loader2 size={11} className="animate-spin" /> : <ArrowUpToLine size={11} />}
                                        4× Upscale
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>

                    {upscaleResult && (
                        <div className="space-y-2">
                            <div className="flex items-center gap-2">
                                <ArrowUpToLine size={12} style={{ color: "#8b5cf6" }} />
                                <span className="text-xs font-semibold" style={{ color: "#8b5cf6" }}>Upscale 4× Real-ESRGAN</span>
                            </div>
                            <div className="relative rounded-xl overflow-hidden" style={{ border: "1px solid #8b5cf6" }}>
                                <img src={absUrl(upscaleResult)} alt="Upscale result" className="w-full object-contain" style={{ maxHeight: "800px", background: "var(--surface-2)" }} />
                                <div className="absolute bottom-2 right-2">
                                    <a
                                        href={absUrl(upscaleResult)}
                                        download
                                        className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium"
                                        style={{ background: "rgba(139,92,246,0.85)", color: "#fff" }}
                                    >
                                        <Download size={11} /> Guardar 4×
                                    </a>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            )}

            </div>{/* cf-foto-main */}

            <aside className="cf-foto-aside">
                <div className="cf-foto-surface">
                    <div className="cf-foto-surface__head">
                        <div className="cf-foto-eyebrow">Parámetros</div>
                        <button
                            type="button"
                            className="text-[11px] inline-flex items-center gap-0.5"
                            style={{ color: "var(--text-muted)" }}
                            onClick={() => setShowPipelineDiag(v => !v)}
                        >
                            Avanzado <ChevronDown size={11} />
                        </button>
                    </div>
                    <div className="space-y-1">
                        <FotoParamRow label="Modelo" value={checkpointLabel} />
                        <FotoParamRow label="Formato" value={`${aspect} · ${aspectObj.w}×${aspectObj.h}`} />
                        <FotoParamRow label="Calidad" value={qualityMode === "fast" ? "Rápido" : qualityMode === "ultra" ? "Ultra" : "Calidad"} />
                        <FotoParamRow label="Variantes" value={String(outputCount)} />
                        <FotoParamRow label="Seed" value="aleatorio" />
                        <FotoParamRow label="Personaje" value={loraLabel} />
                    </div>
                    <div className="mt-4 space-y-3">
                        <div>
                            <label className="label mb-1 block text-[11px]">Proporción</label>
                            <div className="flex flex-wrap gap-1">
                                {ASPECT_OPTIONS.map(a => (
                                    <button
                                        key={a.id}
                                        type="button"
                                        className="px-2 py-1 rounded text-xs font-mono transition-all"
                                        style={{
                                            border: `1px solid ${aspect === a.id ? "var(--accent)" : "var(--border)"}`,
                                            background: aspect === a.id ? "color-mix(in srgb, var(--accent) 15%, var(--surface-2))" : "var(--surface-2)",
                                            color: aspect === a.id ? "var(--accent)" : "var(--text-muted)",
                                        }}
                                        onClick={() => setAspect(a.id)}
                                    >
                                        {a.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                        <div>
                            <label className="label mb-1 block text-[11px]">Número de imágenes</label>
                            <div className="flex flex-wrap gap-1">
                                {OUTPUT_COUNTS.map(n => (
                                    <button
                                        key={n}
                                        type="button"
                                        className="w-9 py-1 rounded text-xs font-mono transition-all"
                                        style={{
                                            border: `1px solid ${outputCount === n ? "var(--accent)" : "var(--border)"}`,
                                            background: outputCount === n ? "color-mix(in srgb, var(--accent) 15%, var(--surface-2))" : "var(--surface-2)",
                                            color: outputCount === n ? "var(--accent)" : "var(--text-muted)",
                                        }}
                                        onClick={() => setOutputCount(n)}
                                    >
                                        {n}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>

                {resultImages.length > 0 && (
                    <div className="cf-foto-surface">
                        <div className="cf-foto-surface__head">
                            <div className="cf-foto-eyebrow">Último resultado</div>
                        </div>
                        <div className="cf-foto-aside__preview">
                            <img src={absUrl(resultImages[0])} alt="" />
                        </div>
                    </div>
                )}
            </aside>

            </div>
            )}

        </div>
    );
}
