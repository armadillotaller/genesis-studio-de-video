import { useCallback, useEffect, useRef, useState } from "react";
import {
    Camera, ChevronDown, ChevronUp, Image as ImageIcon, ImagePlus,
    Loader2, MapPin, Palette, Plus, Sparkles, User, X, Zap, Wand2, RefreshCw,
    CheckCircle2, AlertCircle, Wifi, WifiOff, Brush,
    ArrowUpToLine, Download, ExternalLink, Layers, Users,
} from "lucide-react";
import "./foto-lovable.css";
import { ILLUSTRATION_PROMPTS } from "../stylePresetCatalog";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import { mergeContinuityNegative } from "../lib/continuityEngine";
import ModelPicker from "./ModelPicker";
import LoraRecommender from "./LoraRecommender";
import NudeLibrary from "./NudeLibrary";
import LookLibrary from "./LookLibrary";
import FooocusStylePicker from "./FooocusStylePicker";
import BatchSeriesPanel from "./BatchSeriesPanel";
import CharacterPicker from "./CharacterPicker";
import ImageLightbox from "./ImageLightbox";
import {
    VISUAL_PROFILES,
    allowAutoPrivadoRouting,
    detectAdultLocalIntent,
    hasSavedVisualRoutingMode,
    loadVisualRoutingMode,
    saveVisualRoutingMode,
} from "../lib/visualProfiles";

function photoSamplerLabel(checkpoint, imageEngine, qualityMode) {
    const n = String(checkpoint || "").toLowerCase();
    if (imageEngine === "z_image_turbo") return "Z-Image · 8 steps · CFG 1";
    if (/lightning|turbo|lcm/.test(n)) return "Lightning · 8 steps · CFG 2";
    if (qualityMode === "ultra") return "Ultra · 45 steps · CFG 7.0";
    if (qualityMode === "fast") return "Rápido · 8 steps · CFG 3.0";
    return "Calidad · 28 steps · CFG 6.5";
}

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
    { id: "1:1",  label: "1:1",   w: 1280, h: 1280 },
    { id: "3:2",  label: "3:2",   w: 1344, h: 896 },
    { id: "2:3",  label: "2:3",   w: 896,  h: 1344 },
    { id: "16:9", label: "16:9",  w: 1344, h: 768 },
    { id: "9:16", label: "9:16",  w: 768,  h: 1344 },
    { id: "4:3",  label: "4:3",   w: 1280, h: 960 },
];

function nearestAspectId(w, h) {
    if (!w || !h) return "1:1";
    const r = w / h;
    let best = "1:1";
    let bestDiff = Infinity;
    for (const a of ASPECT_OPTIONS) {
        const d = Math.abs(a.w / a.h - r);
        if (d < bestDiff) {
            bestDiff = d;
            best = a.id;
        }
    }
    return best;
}

const OUTPUT_COUNTS = [1, 2, 3, 4, 6, 9, 12];

const COMPOSITION_OPTIONS = [
    { id: "",            label: "Libre", hint: "Sin restricción — el modelo decide" },
    { id: "portrait",    label: "Retrato", hint: "Primer plano / headshot" },
    { id: "medium_shot", label: "Medio cuerpo", hint: "Torso y cara visible" },
    { id: "full_body",   label: "Cuerpo entero", hint: "De pies a cabeza" },
    { id: "landscape",   label: "Escena", hint: "Entorno, sin foco en cara" },
    { id: "product",     label: "Producto", hint: "Objeto centrado en fondo limpio" },
];

/** Mapa de thumbnails disponibles para presets artísticos */
const PRESET_THUMB_MAP = {
    "paint_oil_baroque":           "/thumbnails/paint_oil_baroque.jpg",
    "paint_oil_impressionism":     "/thumbnails/paint_oil_impressionism.jpg",
    "paint_oil_postimpressionism": "/thumbnails/paint_oil_postimpressionism.jpg",
    "paint_oil_romanticism":       "/thumbnails/paint_oil_romanticism.jpg",
    "paint_oil_realism":           "/thumbnails/paint_oil_realism.jpg",
    "paint_oil_preraphael":        "/thumbnails/paint_oil_preraphael.jpg",
    "paint_watercolor_botanical":  "/thumbnails/paint_watercolor_botanical.jpg",
    "paint_watercolor_classic":    "/thumbnails/paint_watercolor_classic.jpg",
    "paint_watercolor_editorial":  "/thumbnails/paint_watercolor_editorial.jpg",
    "paint_pastel_degas":          "/thumbnails/paint_pastel_degas.jpg",
    "paint_pastel_soft":           "/thumbnails/paint_pastel_soft.jpg",
    "paint_acrylic_pop":           "/thumbnails/paint_acrylic_pop.jpg",
    "paint_acrylic_abstract":      "/thumbnails/paint_acrylic_abstract.jpg",
    "paint_acrylic_hyperreal":     "/thumbnails/paint_acrylic_hyperreal.jpg",
    "paint_tempera_medieval":      "/thumbnails/paint_tempera_medieval.jpg",
    "paint_fresco_renaissance":    "/thumbnails/paint_fresco_renaissance.jpg",
    "paint_tempera_botticelli":    "/thumbnails/paint_tempera_botticelli.jpg",
    "engraving":                   "/thumbnails/illus_engraving.jpg",
    "pencil":                      "/thumbnails/illus_pencil.jpg",
    "cyanotype":                   "/thumbnails/illus_cyanotype.jpg",
    "ink_blue":                    "/thumbnails/illus_navy_ink.jpg",
    "illus_nordic_folk_ocean":     "/thumbnails/illus_nordic_folk_ocean.jpg",
    "illus_nordic_folk_forest":    "/thumbnails/illus_nordic_folk_forest.jpg",
    "illus_nordic_folk_winter":    "/thumbnails/illus_nordic_folk_winter.jpg",
    "nordic_inge_schuster":        "/thumbnails/nordic_inge_schuster.jpg",
    "nordic_stina_wirsen":         "/thumbnails/nordic_stina_wirsen.jpg",
    "nordic_rolf_lidberg":         "/thumbnails/nordic_rolf_lidberg.jpg",
    "nordic_mats_gustafson":       "/thumbnails/nordic_mats_gustafson.jpg",
    "nordic_lars_elling":          "/thumbnails/nordic_lars_elling.jpg",
};

/** Chips visuales → presets fotográficos (no artísticos) para no confundir al usuario */
const FOTO_STYLE_TABS = [
    { label: "Fotográfico",      preset: "",                      colorMode: "color" },
    { label: "Cinematográfico",  preset: "cinematic",             colorMode: "color" },
    { label: "Fine Art",         preset: "fine_art",              colorMode: "color" },
    { label: "B&N",              preset: "photo_bw",              colorMode: "bw" },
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

/* ─── Tarjeta de referencia compacta ────────────────────────── */
function RefCard({
    icon: Icon,
    label,
    hint = "",
    color,
    images,
    onAdd,
    onRemove,
    maxImages = 10,
    selectable = false,
    activeIndex = 0,
    onSelectActive,
    onImageSize,
}) {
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
            for (const url of results) {
                onAdd(url);
                if (onImageSize) {
                    await new Promise((resolve) => {
                        const img = new Image();
                        img.onload = () => {
                            onImageSize(img.naturalWidth, img.naturalHeight);
                            resolve();
                        };
                        img.onerror = resolve;
                        img.src = absUrl(url);
                    });
                }
            }
        } catch (e) {
            console.error("Upload error", e);
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    const hasImages = images.length > 0;
    const canAdd = images.length < maxImages;

    return (
        <div
            className="cf-foto-refcard"
            title="Arrastra fotos aquí o elige archivos"
            style={hasImages ? { borderColor: color } : undefined}
            {...photoDropProps({
                disabled: uploading || !canAdd,
                onFiles: handleFiles,
            })}
        >
            <div className="cf-foto-refcard__header">
                <Icon size={13} style={{ color, flexShrink: 0 }} />
                <span className="cf-foto-refcard__label">{label}</span>
                {hasImages && (
                    <span className="cf-foto-refcard__count" style={{ background: color }}>
                        {images.length}
                    </span>
                )}
            </div>
            {hint && (
                <p className="cf-foto-refcard__hint" style={{ color: "var(--text-muted)", fontSize: 10, lineHeight: 1.4, margin: "0 0 6px" }}>
                    {hint}
                </p>
            )}

            {hasImages && (
                <div className="cf-foto-refcard__thumbs">
                    {images.map((url, i) => (
                        <div
                            key={i}
                            className="cf-foto-refcard__thumb-wrap"
                            style={selectable && activeIndex === i
                                ? { outline: `2px solid ${color}`, outlineOffset: 1, borderRadius: 6 }
                                : undefined}
                        >
                            <button
                                type="button"
                                className="cf-foto-refcard__thumb-btn"
                                onClick={() => selectable && onSelectActive?.(i)}
                                title={selectable ? `Usar esta imagen al generar (#${i + 1})` : undefined}
                                style={{
                                    padding: 0,
                                    border: "none",
                                    background: "none",
                                    cursor: selectable ? "pointer" : "default",
                                    display: "block",
                                    width: "100%",
                                }}
                            >
                                <img src={absUrl(url)} alt="" className="cf-foto-refcard__thumb" />
                            </button>
                            <button
                                type="button"
                                className="cf-foto-refcard__rm"
                                onClick={() => onRemove(i)}
                            >
                                <X size={8} />
                            </button>
                        </div>
                    ))}
                    {!selectable && images.length > 4 && (
                        <span className="cf-foto-refcard__overflow">+{images.length - 4}</span>
                    )}
                </div>
            )}
            {selectable && hasImages && (
                <p className="text-[10px] mt-1" style={{ color: "var(--text-muted)" }}>
                    Activa: imagen #{activeIndex + 1} de {images.length} · clic en miniatura para cambiar
                </p>
            )}

            {canAdd && (
                <button
                    type="button"
                    className="cf-foto-refcard__add"
                    style={{ color }}
                    onClick={() => fileRef.current?.click()}
                    disabled={uploading}
                >
                    {uploading
                        ? <><Loader2 size={11} className="animate-spin" /> Subiendo…</>
                        : <><Plus size={11} /> {hasImages ? "Añadir más" : "Arrastra o elige"}</>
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
        </div>
    );
}

/* ─── Panel de estado técnico ───────────────────────────────── */
function StatusPanel({ engineStatus }) {
    const mode = engineStatus?.mode || "mock";
    const isComfyUIMode = mode === "local_comfyui";
    const isHfSpace = mode === "hf_space";
    const comfyReachable = engineStatus?.comfyui_reachable === true;
    const cloudAvailable = engineStatus?.cloud_available === true;
    const privadoAvailable = engineStatus?.privado_local_available === true;
    const loraCount = engineStatus?.lora_count ?? 0;
    const lorasAvailable = engineStatus?.loras_available === true;

    const rows = [
        {
            label: "Motor configurado",
            ok: mode !== "mock",
            detail: isComfyUIMode
                ? "ComfyUI local — workflows SDXL/FLUX"
                : isHfSpace
                    ? "HF Space / FLUX API (cloud para foto en Auto)"
                    : "Demo mock — sin generación real",
        },
        {
            label: "Cloud disponible",
            ok: cloudAvailable,
            detail: cloudAvailable
                ? "HF Space / FLUX API responde — válido solo para Auto sin refs"
                : "Cloud no disponible (sin token HF o sin conexión)",
        },
        {
            label: "ComfyUI local",
            ok: comfyReachable,
            detail: comfyReachable
                ? (engineStatus?.detail || "OK · :8188")
                : "No activo — privado local, referencias, LoRA e identity_edit bloqueados",
        },
        {
            label: "Privado local disponible",
            ok: privadoAvailable,
            detail: privadoAvailable
                ? "ComfyUI OK — nunca se envía a cloud"
                : "Requiere ComfyUI local activo",
        },
        {
            label: "LoRAs detectadas",
            ok: lorasAvailable,
            detail: lorasAvailable
                ? `${loraCount} LoRAs en ComfyUI (loras/)`
                : comfyReachable
                    ? "ComfyUI activo — 0 LoRAs listadas en loras/"
                    : "Solo disponibles si ComfyUI local responde",
        },
        {
            label: "Generación imagen (Auto)",
            ok: cloudAvailable || comfyReachable,
            detail: cloudAvailable && !comfyReachable
                ? "HF FLUX API cloud — solo Auto sin referencias"
                : comfyReachable && cloudAvailable
                    ? "Cloud o ComfyUI según perfil/refs"
                    : comfyReachable
                        ? "Solo ComfyUI local"
                        : "Sin motor de imagen disponible",
        },
        {
            label: "Upscale IA",
            ok: comfyReachable,
            detail: comfyReachable
                ? "Real-ESRGAN vía ComfyUI"
                : "Requiere ComfyUI local activo",
        },
    ];

    return (
        <div
            className="rounded-xl border p-4 space-y-2"
            style={{ background: "var(--surface-2)", borderColor: "var(--border)" }}
        >
            <div className="flex items-center gap-2 mb-1">
                {comfyReachable
                    ? <Wifi size={14} style={{ color: "var(--local)" }} />
                    : <WifiOff size={14} style={{ color: "var(--err)" }} />}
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

/* ─── Panel informativo de motor de imagen ──────────────────── */
function PhotoEnginePanel({ engineStatus }) {
    const mode = engineStatus?.mode || "mock";
    const isComfyUI  = mode === "local_comfyui";
    const isHfSpace  = mode === "hf_space";
    const isConnected = engineStatus?.connected === true;

    const MOTOR_OPTIONS = [
        {
            id: "auto",
            label: "Auto",
            badge: "Recomendado",
            badgeColor: "var(--accent)",
            active: false,
            available: true,
            privacy: "auto",
            desc: "Usa HF FLUX si hay token activo, ComfyUI si está corriendo, o fallback si falla el modelo principal.",
        },
        {
            id: "hf_flux",
            label: "Cloud — HF FLUX API",
            badge: isHfSpace && isConnected ? "ACTIVO" : "Disponible",
            badgeColor: isHfSpace && isConnected ? "var(--hf)" : "var(--text-muted)",
            active: isHfSpace && isConnected,
            available: true,
            privacy: "cloud",
            desc: "Motor actual. HF Inference API con FLUX uncensored (NSFW-ready) y fallback comunitario. Prompts enviados a HuggingFace.",
        },
        {
            id: "local_comfyui",
            label: "Local — ComfyUI",
            badge: isComfyUI && isConnected ? "ACTIVO" : "No conectado",
            badgeColor: isComfyUI && isConnected ? "var(--local)" : "var(--text-muted)",
            active: isComfyUI && isConnected,
            available: isComfyUI && isConnected,
            privacy: "local",
            desc: "Modo privado y controlado. LoRAs y workflows propios. Ningún prompt sale del equipo.",
        },
        {
            id: "diffusers",
            label: "Local — FLUX diffusers",
            badge: "Futuro",
            badgeColor: "var(--proc)",
            active: false,
            available: false,
            privacy: "local",
            desc: "Requiere torch + diffusers + modelos locales (~12 GB primera vez). Sin coste de API.",
        },
        {
            id: "production",
            label: "Producción — FLUX API / BFL",
            badge: "Futuro",
            badgeColor: "var(--text-muted)",
            active: false,
            available: false,
            privacy: "cloud-own",
            desc: "Para producto comercial. Cuenta propia, límites por usuario, métricas y control de coste.",
        },
        {
            id: "private",
            label: "Modo privado / sensible",
            badge: "Requiere local",
            badgeColor: "var(--err)",
            active: false,
            available: false,
            privacy: "local",
            desc: "Sin envío de prompts ni imágenes a cloud. Solo ComfyUI o FLUX local. Para proyectos privados.",
        },
    ];

    const PRIVACY_LABELS = {
        auto: { label: "Auto · depende del motor activo",  color: "var(--accent)" },
        cloud: { label: "Cloud · prompts enviados a HuggingFace",  color: "var(--hf)" },
        local: { label: "Local · 100% privado",             color: "var(--local)" },
        "cloud-own": { label: "Cloud propio · cuenta y límites propios", color: "var(--proc)" },
    };

    return (
        <div className="cf-foto-engine-info" data-testid="foto-engine-info">
            <div className="cf-foto-engine-info__header">
                <span className="cf-foto-engine-info__title">Motor de imagen</span>
                <span className="cf-foto-engine-info__current" style={{
                    color: isHfSpace ? "var(--hf)" : isComfyUI ? "var(--local)" : "var(--text-muted)",
                }}>
                    {isHfSpace ? "HF FLUX API · cloud" : isComfyUI ? "ComfyUI · local" : "Demo mock"}
                </span>
            </div>

            <div className="cf-foto-engine-info__note">
                <strong style={{ color: isHfSpace ? "var(--hf)" : isComfyUI ? "var(--local)" : "var(--text-muted)" }}>
                    {isHfSpace
                        ? "Cloud · HF Inference API — Uso recomendado: pruebas, previews, desarrollo, MVP."
                        : isComfyUI
                        ? "Local · ComfyUI — Modo privado y controlado. LoRAs y workflows propios."
                        : "Demo · sin generación real."}
                </strong>
                {isHfSpace && (
                    <span style={{ color: "var(--text-muted)", marginLeft: 6 }}>
                        Modelo activo: FLUX Uncensored · Privacidad: prompt enviado a HuggingFace
                    </span>
                )}
            </div>

            <div className="cf-foto-engine-info__options">
                {MOTOR_OPTIONS.map(opt => {
                    const pv = PRIVACY_LABELS[opt.privacy] || {};
                    return (
                        <div
                            key={opt.id}
                            className={`cf-foto-engine-opt${opt.active ? " cf-foto-engine-opt--active" : ""}${!opt.available && !opt.active ? " cf-foto-engine-opt--dim" : ""}`}
                            style={opt.active ? { borderColor: opt.badgeColor, background: `color-mix(in srgb, ${opt.badgeColor} 6%, var(--surface-2))` } : {}}
                        >
                            <div className="cf-foto-engine-opt__head">
                                <span className="cf-foto-engine-opt__label">{opt.label}</span>
                                <span className="cf-foto-engine-opt__badge"
                                      style={{ color: opt.badgeColor, borderColor: `color-mix(in srgb, ${opt.badgeColor} 40%, transparent)`, background: `color-mix(in srgb, ${opt.badgeColor} 12%, transparent)` }}>
                                    {opt.badge}
                                </span>
                            </div>
                            <div className="cf-foto-engine-opt__desc">{opt.desc}</div>
                            <div className="cf-foto-engine-opt__privacy" style={{ color: pv.color }}>
                                {pv.label}
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

/* ─── Creation mode tabs ───────────────────────────────────── */
const CREATION_MODES = [
    {
        id: "texto",
        label: "Desde texto",
        Icon: Wand2,
        guide: "Primero elige qué quieres. Luego solo salen las opciones de eso. El LoRA y tu foto se pueden usar o dejar vacíos. El texto manda el sitio, la ropa y la luz.",
    },
    {
        id: "referencias",
        label: "Tú en otra escena",
        Icon: ImagePlus,
        guide: "Las fotos van primero. 1) Tú: una foto tuya de frente. 2) Escenas a imitar: la foto de muestra, con la pose y la situación. 3) Después escribe poco, por ejemplo «yo en esa misma pose». Sin esa frase no genera. La foto sale con la forma exacta de la escena, sin recortes. Si en la escena hay varias personas, se cambia la cara de la del mismo sexo que tú (la más grande). Z-Image ignora estas fotos.",
    },
    {
        id: "personaje",
        label: "Con personaje",
        Icon: Users,
        guide: "No subas foto tuya. Elige el personaje: su LoRA pone la cara. Luego escribe ropa, lugar y luz. Pose, lugar o estilo son opcionales.",
    },
];

const REF_SLOT_LABELS = {
    identity: {
        label: "Tú (cara y cuerpo)",
        hint: "Hasta 6 fotos tuyas. Cara de frente con los ojos abiertos, perfil y cuerpo. Si en una sales con los ojos cerrados, las otras los tienen.",
    },
    scene: {
        label: "Escenas a imitar",
        hint: "Fotos de la otra modelo: poses, encuadre y situación que quieres repetir contigo dentro.",
    },
    identityGeneric: {
        label: "Modelo / Sujeto",
        hint: "Hasta 6 fotos de la misma persona: cara con ojos abiertos y cuerpo.",
    },
    sceneGeneric: {
        label: "Pose / Composición",
        hint: "",
    },
};

/* ─── Panel principal ───────────────────────────────────────── */
function predictRefWorkflowName({ subjectRefs, poseRefs, styleRefs }) {
    const hasSubject = subjectRefs.length > 0;
    const hasPose = poseRefs.length > 0;
    const hasStyle = styleRefs.length > 0;
    if (hasSubject && hasPose && hasStyle) return "flux_image_ref_full.json";
    if (hasSubject && hasPose) return "flux_image_ref_pose.json";
    if (hasPose && !hasSubject) return "flux_image_pose.json";
    if (hasSubject) return "flux_image_ref.json";
    return "flux_image.json";
}

function predictRefEngineStack({ subjectRefs, poseRefs }) {
    const hasSubject = subjectRefs.length > 0;
    const hasPose = poseRefs.length > 0;
    if (hasSubject && hasPose) {
        return "Juggernaut XL v9 · img2img escena · PuLID (cara) · ReActor (sin censura)";
    }
    if (hasSubject) return "Juggernaut XL v9 · PuLID (tu cara, sin LoRA)";
    if (hasPose) return "Juggernaut XL v9 · img2img de la escena";
    return "Juggernaut XL v9 · IP-Adapter";
}

export default function CrearFotografiaPanel({
    onSubmit,
    submitting = false,
    engineStatus,
    onError,
    onNavigate,
    initialRefsModeNonce = 0,
    initialCharacterId = null,
    initialCharacterNonce = 0,
    initialDirectorScene = "",
    initialDirectorSceneNonce = 0,
    initialContinuityNarrative = "",
    initialContinuityNarrativeNonce = 0,
    initialContinuityStyleRef = "",
    initialContinuityNegativeAppend = "",
    initialContinuityProfileName = "",
}) {
    const [creationMode, setCreationMode] = useState("texto"); // "texto" | "referencias" | "personaje"
    const [visualProfile, setVisualProfile] = useState("auto");
    const [routingMode, setRoutingMode] = useState(() => loadVisualRoutingMode());
    const [selectedCharId, setSelectedCharId] = useState(null);
    const [characterProfile, setCharacterProfile] = useState(null);
    const [narrative, setNarrative] = useState("");
    const [nudeTags, setNudeTags] = useState("");
    const [improvingPrompt, setImprovingPrompt] = useState(false);
    const [subjectRefs, setSubjectRefs] = useState([]);
    const [poseRefs, setPoseRefs] = useState([]);
    const [locationRefs, setLocationRefs] = useState([]);
    const [styleRefs, setStyleRefs] = useState([]);
    const [stylePreset, setStylePreset] = useState("");
    const [colorMode, setColorMode] = useState("color");
    const [aspect, setAspect] = useState("1:1");
    const [outputCount, setOutputCount] = useState(1);
    const [loraName, setLoraName] = useState("");
    const [illusLora, setIllusLora] = useState("");
    const [illusPrompt, setIllusPrompt] = useState("");
    const [spaceLora, setSpaceLora] = useState("");
    const [spacePrompt, setSpacePrompt] = useState("");
    const [futureLora, setFutureLora] = useState("");
    const [futurePrompt, setFuturePrompt] = useState("");
    const [photoKind, setPhotoKind] = useState("foto");
    const [imageIntent, setImageIntent] = useState("persona");
    const [showExtraRefs, setShowExtraRefs] = useState(false);
    const [loraStrength, setLoraStrength] = useState(1.0);
    const [checkpoint, setCheckpoint] = useState(""); // "" = auto
    const [nudeModelId, setNudeModelId] = useState("");
    const [imageEngine, setImageEngine] = useState("");
    const [zimageUnet, setZimageUnet] = useState("");
    const [qualityMode, setQualityMode] = useState("quality"); // "fast" | "quality" | "ultra"
    const [compositionHint, setCompositionHint] = useState(""); // "" | portrait | medium_shot | full_body | landscape | product
    const [availableCheckpoints, setAvailableCheckpoints] = useState([]);
    const [showStatus, setShowStatus] = useState(false);
    const [showEngineInfo, setShowEngineInfo] = useState(false);
    const [showPipelineDiag, setShowPipelineDiag] = useState(false);
    const [openStyleGroups, setOpenStyleGroups] = useState({ "Fotografía": true });
    const [styleTab, setStyleTab] = useState("presets"); // "presets" | "fooocus"
    const [fooocusStyle, setFooocusStyle] = useState(null); // objeto {name, prompt, negative_prompt}
    const [loraCount, setLoraCount] = useState(0);
    // Modo single / batch
    const [genMode, setGenMode] = useState("single"); // "single" | "batch"
    // Resultado de generación
        const [resultImages, setResultImages] = useState([]); // array de URLs
        const [lecturaIa, setLecturaIa] = useState(null);
    const [upscaling, setUpscaling] = useState(false);
    const [upscaleResult, setUpscaleResult] = useState(null);
    const [continuityNegative, setContinuityNegative] = useState("");
    const [showTechPrompt, setShowTechPrompt] = useState(false);
    const [showArtisticStyles, setShowArtisticStyles] = useState(false);
    const [comfyuiReachable, setComfyuiReachable] = useState(false);
    const [lightboxUrl, setLightboxUrl] = useState(null);
    const [activeSubjectIdx, setActiveSubjectIdx] = useState(0);
    const [activePoseIdx, setActivePoseIdx] = useState(0);
    const [privadoPreview, setPrivadoPreview] = useState(null);
    const narrativeRef = useRef(null);

    useEffect(() => {
        let cancelled = false;
        (async () => {
            try {
                const r = await api.get("/visual-profiles");
                if (cancelled) return;
                const backendDefault = r.data?.default_allow_auto_privado_routing === true;
                if (!hasSavedVisualRoutingMode()) {
                    const mode = backendDefault ? "auto" : "explicit";
                    setRoutingMode(mode);
                    saveVisualRoutingMode(mode);
                }
            } catch {
                /* backend sin catálogo — localStorage / explicit */
            }
        })();
        return () => { cancelled = true; };
    }, []);

    useEffect(() => {
        if (!initialRefsModeNonce) return;
        setCreationMode("referencias");
        setVisualProfile("referencias");
        setGenMode("single");
        setQualityMode("quality");
        setTimeout(() => {
            document.getElementById("cf-foto-refs-hero")?.scrollIntoView({ behavior: "smooth", block: "start" });
        }, 120);
    }, [initialRefsModeNonce]);

    useEffect(() => {
        if (activeSubjectIdx >= subjectRefs.length) {
            setActiveSubjectIdx(Math.max(0, subjectRefs.length - 1));
        }
    }, [subjectRefs.length, activeSubjectIdx]);

    useEffect(() => {
        if (activePoseIdx >= poseRefs.length) {
            setActivePoseIdx(Math.max(0, poseRefs.length - 1));
        }
    }, [poseRefs.length, activePoseIdx]);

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

    useEffect(() => {
        if (engineStatus?.comfyui_reachable === true) {
            setComfyuiReachable(true);
            return undefined;
        }
        if (engineStatus?.comfyui_reachable === false) {
            setComfyuiReachable(false);
            return undefined;
        }

        let cancelled = false;
        async function pingComfyViaApi() {
            try {
                const r = await api.get("/engine/status");
                if (!cancelled) setComfyuiReachable(r.data?.comfyui_reachable === true);
            } catch {
                if (!cancelled) setComfyuiReachable(false);
            }
        }

        pingComfyViaApi();
        const interval = setInterval(pingComfyViaApi, 12000);
        return () => {
            cancelled = true;
            clearInterval(interval);
        };
    }, [engineStatus?.comfyui_reachable, engineStatus?.comfyui_url]);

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

    const handleCharacterPickerSelect = useCallback((profile) => {
        if (!profile?.character_id) return;
        setSelectedCharId(profile.character_id);
        handleCharacterProfileLoaded(profile);
    }, [handleCharacterProfileLoaded]);

    useEffect(() => {
        if (!initialDirectorSceneNonce) return;
        if (initialDirectorScene) setNarrative(initialDirectorScene);
        setImageEngine("z_image_turbo");
        setZimageUnet("");
    }, [initialDirectorSceneNonce, initialDirectorScene]);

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

    const totalRefs = subjectRefs.length + poseRefs.length + locationRefs.length + styleRefs.length;

    function resolveProfileForSubmit(profile = visualProfile) {
        return profile === "referencias" && totalRefs === 0 ? "auto" : profile;
    }

    function validateVisualProfile() {
        const effectiveLora = loraName || characterProfile?.lora_filename || "";
        const profileToSend = resolveProfileForSubmit();
        if (visualProfile === "referencias" && totalRefs === 0) {
            setVisualProfile("auto");
        }
        if (profileToSend === "personaje_lora" && !effectiveLora) {
            onError?.("El perfil Personaje/LoRA requiere seleccionar un LoRA o personaje con LoRA.");
            return null;
        }
        if (profileToSend === "personaje_lora" && !comfyuiReachable) {
            onError?.("Personaje/LoRA requiere ComfyUI local. No se envía a cloud.");
            return null;
        }
        const needsPrivado =
            profileToSend === "privado_local"
            || (allowAutoPrivadoRouting(routingMode) && detectAdultLocalIntent(narrative) && profileToSend === "auto");
        if (needsPrivado && !comfyuiReachable) {
            onError?.(
                "Privado local requiere ComfyUI activo. Abre Génesis desde Abrir-Génesis.bat "
                + "y espera «ComfyUI OK» (ventana ComfyUI · Génesis). Nunca se envía a cloud."
            );
            return null;
        }
        const comfyOffMsg =
            "ComfyUI no responde en :8188. Cierra todo y vuelve a abrir Abrir-Génesis.bat "
            + "(debe salir «ComfyUI OK»). Espera 1–2 min si la GPU está cargando.";
        if (profileToSend === "referencias" && !comfyuiReachable) {
            onError?.(comfyOffMsg);
            return null;
        }
        if (profileToSend === "auto" && totalRefs > 0 && !comfyuiReachable) {
            onError?.(comfyOffMsg);
            return null;
        }
        return profileToSend;
    }

    function scenePrompt() {
        return [narrative.trim(), photoKind === "nude" ? nudeTags.trim() : ""].filter(Boolean).join(", ");
    }

    function handleGenerate() {
        const scene = scenePrompt();
        if (!scene && !(loraName || illusLora || spaceLora || futureLora)) {
            onError?.("Escribe la escena, marca una pastilla o un LoRA. Con fotos y LoRA el recuadro puede ir vacío.");
            return;
        }
        if (creationMode === "personaje" && !selectedCharId) {
            onError?.("Selecciona un personaje primero.");
            return;
        }
        const fotoTipo = photoKind === "nude" ? "x" : imageIntent;
        if (fotoTipo === "persona" && creationMode !== "personaje" && subjectRefs.length === 0) {
            onError?.("Para un retrato hace falta la foto de la persona, o elige su canónigo.");
            return;
        }
        const profileToSend = validateVisualProfile();
        if (!profileToSend) return;
        setResultImages([]);
        setLecturaIa(null);
        setUpscaleResult(null);

        const fooocusSuffix = fooocusStyle?.prompt
            ? fooocusStyle.prompt.replace("{prompt}", "").trim().replace(/^[,.\s]+|[,.\s]+$/g, "")
            : "";
        const themePrompt = illusPrompt || spacePrompt || futurePrompt;
        const paintingStyleSuffix = !fooocusSuffix && stylePreset && ILLUSTRATION_PROMPTS[stylePreset]
            ? ILLUSTRATION_PROMPTS[stylePreset]
            : (!fooocusSuffix && themePrompt ? themePrompt : "");

        // En modo personaje: prepend trigger al prompt
        const trigger = creationMode === "personaje" && characterProfile?.trigger
            ? characterProfile.trigger
            : "";
        const finalPrompt = trigger && !scene.startsWith(trigger)
            ? `${trigger}, ${scene}`
            : scene;

        const payload = {
            prompt: finalPrompt,
            narrative: finalPrompt,
            subject_refs: creationMode === "personaje" ? [] : subjectRefs,
            pose_refs: poseRefs,
            location_refs: locationRefs,
            style_refs: styleRefs,
            style_preset: stylePreset || (colorMode === "bw" ? "photo_bw" : ""),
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
            lora_name: loraName || illusLora || spaceLora || futureLora || "",
            lora_strength: loraStrength,
            image_engine: (subjectRefs.length || poseRefs.length || locationRefs.length) && imageEngine === "z_image_turbo"
                ? ""
                : (imageEngine || ""),
            zimage_unet: imageEngine === "z_image_turbo" ? zimageUnet : "",
            subject_strength: subjectRefs.length && (poseRefs.length || locationRefs.length) ? 1.0 : 0.8,
            pose_strength: (poseRefs.length || locationRefs.length) ? 0.92 : 0.7,
            image_intent: photoKind === "nude" ? "x" : imageIntent,
            character_id: creationMode === "personaje" ? (selectedCharId || "") : "",
            flux_mode: "hf_api",
            composition_hint: compositionHint || "",
            visual_profile: profileToSend,
            allow_auto_privado_routing: allowAutoPrivadoRouting(routingMode),
            subject_ref_index: activeSubjectIdx,
            pose_ref_index: activePoseIdx,
        };
        onSubmit?.(payload, (urls, lectura) => {
            if (lectura) setLecturaIa(lectura);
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

    const activeVisualProfile = VISUAL_PROFILES.find(p => p.id === visualProfile) || VISUAL_PROFILES[0];
    const adultKeywordHint =
        detectAdultLocalIntent(scenePrompt()) && visualProfile !== "privado_local";
    const autoPromotePrivado =
        allowAutoPrivadoRouting(routingMode) && adultKeywordHint;
    const isPrivadoActive = visualProfile === "privado_local" || autoPromotePrivado;
    const isIdentitySwapMode =
        creationMode === "referencias" || visualProfile === "referencias";
    const subjectSlot = isIdentitySwapMode ? REF_SLOT_LABELS.identity : REF_SLOT_LABELS.identityGeneric;
    const poseSlot = isIdentitySwapMode ? REF_SLOT_LABELS.scene : REF_SLOT_LABELS.sceneGeneric;
    const usesRefEngine = isIdentitySwapMode || totalRefs > 0;
    const requiresComfyUILocal =
        isPrivadoActive
        || visualProfile === "privado_local"
        || visualProfile === "referencias"
        || visualProfile === "personaje_lora"
        || creationMode === "personaje"
        || (isIdentitySwapMode && totalRefs > 0)
        || (visualProfile === "auto" && totalRefs > 0);
    const cloudAvailable = engineStatus?.cloud_available === true;
    const headerReady = requiresComfyUILocal
        ? comfyuiReachable
        : (cloudAvailable || comfyuiReachable);

    useEffect(() => {
        if (!usesRefEngine) return;
        if (qualityMode === "fast") setQualityMode("quality");
    }, [usesRefEngine, qualityMode]);

    useEffect(() => {
        if (!isPrivadoActive) {
            setPrivadoPreview(null);
            return undefined;
        }
        const timer = setTimeout(() => {
            api.get("/engine/privado-local-preview", {
                params: {
                    has_subject: subjectRefs.length > 0,
                    has_pose: poseRefs.length > 0 || locationRefs.length > 0,
                    lora_name: loraName || illusLora || spaceLora || futureLora || "",
                    checkpoint: checkpoint || "",
                    prompt: narrative || "",
                },
            }).then((r) => setPrivadoPreview(r.data)).catch(() => setPrivadoPreview(null));
        }, 350);
        return () => clearTimeout(timer);
    }, [
        isPrivadoActive, subjectRefs.length, poseRefs.length, locationRefs.length,
        loraName, illusLora, spaceLora, futureLora, checkpoint, narrative,
    ]);

    function referenceStatusNote() {
        if (visualProfile === "privado_local") {
            return comfyuiReachable
                ? "Privado local · solo ComfyUI · nunca cloud."
                : "Privado local requiere ComfyUI activo.";
        }
        if (visualProfile === "personaje_lora") {
            return comfyuiReachable
                ? "Personaje/LoRA · solo ComfyUI local."
                : "Personaje/LoRA requiere ComfyUI activo.";
        }
        if (visualProfile === "referencias") {
            if (totalRefs === 0) {
                return "Sin imágenes: al generar se usará Auto (solo prompt). Sube refs o elige otro perfil.";
            }
            return comfyuiReachable
                ? "Motor: Juggernaut XL v9 + IP-Adapter (identidad + escena). No usa Lightning."
                : "Perfil Referencias requiere ComfyUI activo.";
        }
        if (!comfyuiReachable) {
            return "Las referencias reales requieren ComfyUI local activo.";
        }
        if (subjectRefs.length > 0 && (poseRefs.length > 0 || locationRefs.length > 0)) {
            const styleBit = styleRefs.length > 0 ? " + estilo" : "";
            return `Referencias visuales activas con ComfyUI · IP-Adapter: sujeto + pose/ambiente${styleBit}.`;
        }
        if (subjectRefs.length > 0) {
            const styleBit = styleRefs.length > 0 ? " + estilo" : "";
            return `Referencias visuales activas con ComfyUI · IP-Adapter: sujeto${styleBit}.`;
        }
        if (poseRefs.length > 0 || locationRefs.length > 0) {
            return "Referencias visuales activas con ComfyUI (pose/ambiente).";
        }
        if (styleRefs.length > 0) {
            return "Referencias visuales activas con ComfyUI (estilo).";
        }
        return "Referencias visuales activas con ComfyUI.";
    }

    const checkpointLabel = checkpoint
        ? checkpoint.replace(/\.safetensors$/i, "").slice(0, 28)
        : usesRefEngine ? "Juggernaut XL v9" : qualityMode === "fast" ? "DreamShaper Lightning" : "Juggernaut XL v9";
    const loraLabel = loraName ? loraName.replace(/\.safetensors$/i, "").slice(0, 22) : "Sin LoRA";

    const activeCompositionLabel = COMPOSITION_OPTIONS.find(o => o.id === compositionHint)?.label || "Libre";
    const activeStyleLabel = FOTO_STYLE_TABS.find(t => t.preset === stylePreset)?.label || "Fotográfico";
    const activeStyleInArtistic = STYLE_PRESETS.find(p => p.id === stylePreset && p.id !== "" && p.id !== "color" && p.id !== "bw" && p.id !== "fine_art" && p.id !== "cinematic" && p.id !== "vintage") || null;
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
    const previewPrompt = [compPrefix, scenePrompt(), styleSuffix].filter(Boolean).join(", ");
    const nudeLibraryOn = photoKind === "nude" && creationMode !== "referencias";

    function applyLook(look) {
        setPhotoKind(look.kind);
        setNudeTags("");
        setLoraName("");
        setIllusLora("");
        setIllusPrompt("");
        setSpaceLora("");
        setSpacePrompt("");
        setFutureLora("");
        setFuturePrompt("");
        setStylePreset(look.preset || "");
        setColorMode(look.colorMode || "color");
        if (look.kind === "foto") {
            setNudeModelId("");
            setImageEngine("");
            setZimageUnet("");
            setCheckpoint("");
            setVisualProfile("auto");
        } else if (look.kind !== "nude") {
            setNudeModelId("");
            setImageEngine("");
            setZimageUnet("");
            setCheckpoint("Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors");
            setVisualProfile("privado_local");
        } else {
            setVisualProfile("privado_local");
        }
    }

    function applyStylePreset(preset) {
        const fotoIds = new Set(["", "color", "bw", "fine_art", "cinematic", "vintage"]);
        applyLook({
            kind: fotoIds.has(preset.id) ? "foto" : "draw",
            preset: preset.id,
            colorMode: preset.id === "bw" ? "bw" : "color",
        });
    }

    function applyPackLora(row) {
        setIllusLora("");
        setIllusPrompt("");
        setSpaceLora("");
        setSpacePrompt("");
        setFutureLora("");
        setFuturePrompt("");
        setLoraName("");
        if (!row) return;
        if (photoKind === "space") {
            setSpaceLora(row.filename);
            setSpacePrompt(row.prompt || "");
        } else if (photoKind === "future") {
            setFutureLora(row.filename);
            setFuturePrompt(row.prompt || "");
        } else {
            setIllusLora(row.filename);
            setIllusPrompt(row.prompt || "");
            if (row.style_preset) setStylePreset(row.style_preset);
        }
        setLoraStrength(row.strength || 0.8);
        setImageEngine("");
        setNudeModelId("");
        setCheckpoint("Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors");
        setVisualProfile("privado_local");
    }

    async function handleImprovePrompt() {
        const text = narrative.trim();
        if (!text || improvingPrompt) return;
        setImprovingPrompt(true);
        onError?.(null);
        try {
            const response = await api.post("/assistant/photo-prompt", { message: text });
            const next = (response.data?.prompt || "").trim();
            if (next) setNarrative(next);
            if (response.data?.kept_original) {
                onError?.("Ollama no reescribió el texto. Se dejó el prompt original.");
            }
        } catch (err) {
            const detail = err.response?.data?.detail;
            onError?.((detail && detail.message) || err.message || "No se pudo mejorar el prompt.");
        } finally {
            setImprovingPrompt(false);
        }
    }

    return (
        <div className="cf-foto-lov cf-panel cf-panel--studio" data-testid="crear-foto-panel">

            <div className="cf-foto-studio-hdr">
                <div className="cf-foto-studio-hdr__copy">
                    <div className="cf-foto-studio-hdr__row1">
                        <Sparkles size={18} style={{ color: "hsl(var(--lov-accent))", flexShrink: 0 }} />
                        <span className="cf-foto-studio-hdr__title">Crear Fotografía</span>
                        <span className="cf-foto-topbar__badge cf-foto-topbar__badge--real">REAL</span>
                    </div>
                    <p className="cf-foto-studio-hdr__sub">
                        Motor local · <strong>{checkpointLabel}</strong> · fotografía realista con IA
                    </p>
                </div>
                <div className={`cf-foto-studio-hdr__engine ${headerReady ? "cf-foto-studio-hdr__engine--ok" : "cf-foto-studio-hdr__engine--off"}`}>
                    {requiresComfyUILocal && !comfyuiReachable
                        ? <><WifiOff size={11} /> ComfyUI local requerido</>
                        : headerReady
                            ? <><Wifi size={11} /> {requiresComfyUILocal ? "ComfyUI local OK" : "Listo para generar"}</>
                            : <><WifiOff size={11} /> Sin motor disponible</>
                    }
                </div>
            </div>

            {/* ── Tabs de modo de creación ─────────────────────── */}
            <div className="cf-foto-mode-toggle" style={{ marginBottom: 0 }}>
                {CREATION_MODES.map(({ id, label, Icon }) => (
                    <button
                        key={id}
                        type="button"
                        data-active={creationMode === id || undefined}
                        onClick={() => {
                            setCreationMode(id);
                            if (id === "texto" && !nudeModelId) setVisualProfile("auto");
                            if (id === "referencias") setVisualProfile("referencias");
                            if (id === "personaje") setVisualProfile("personaje_lora");
                        }}
                    >
                        <Icon size={14} />
                        {label}
                    </button>
                ))}
            </div>
            {creationMode === "referencias" && (
                <div className="cf-foto-refs-hero" id="cf-foto-refs-hero" data-testid="foto-refs-hero">
                    <p className="cf-foto-refs-hero__lead">
                        Sube las dos fotos aquí. La tuya pone la cara. La otra es la escena que se copia.
                    </p>
                    <div className="cf-foto-refcards-grid">
                        <RefCard
                            icon={User}
                            label={REF_SLOT_LABELS.identity.label}
                            hint={REF_SLOT_LABELS.identity.hint}
                            color="#8b5cf6"
                            images={subjectRefs}
                            onAdd={addRef(setSubjectRefs)}
                            onRemove={removeRef(setSubjectRefs)}
                            maxImages={6}
                            selectable={false}
                            activeIndex={activeSubjectIdx}
                            onSelectActive={setActiveSubjectIdx}
                            onImageSize={(w, h) => {
                                setAspect(nearestAspectId(w, h));
                                if (h >= w * 1.12) setCompositionHint("full_body");
                            }}
                        />
                        <RefCard
                            icon={Sparkles}
                            label={REF_SLOT_LABELS.scene.label}
                            hint={REF_SLOT_LABELS.scene.hint}
                            color="#f59e0b"
                            images={poseRefs}
                            onAdd={addRef(setPoseRefs)}
                            onRemove={removeRef(setPoseRefs)}
                            selectable={genMode === "single" && poseRefs.length > 1}
                            activeIndex={activePoseIdx}
                            onSelectActive={setActivePoseIdx}
                        />
                    </div>
                </div>
            )}

            {creationMode !== "referencias" && (
            <>
            <LookLibrary
                kind={photoKind}
                stylePreset={stylePreset}
                styleGroups={STYLE_PRESET_GROUPS}
                loraName={photoKind === "space" ? spaceLora : photoKind === "future" ? futureLora : illusLora}
                onLook={applyLook}
                onPreset={applyStylePreset}
                onLora={applyPackLora}
            />
            <details className="cf-lib-file" style={{ margin: "0 0 12px" }}>
                <summary>Más estilos</summary>
                <div style={{ marginTop: 8 }}>
                    <FooocusStylePicker
                        value={fooocusStyle?.name}
                        onChange={(s) => { setFooocusStyle(s); if (s) setStylePreset(""); }}
                    />
                </div>
            </details>
            {photoKind === "nude" && (
            <NudeLibrary
                modelId={nudeModelId}
                loraName={loraName}
                loraStrength={loraStrength}
                narrative={narrative}
                onNarrative={setNarrative}
                tags={nudeTags}
                onTags={setNudeTags}
                narrativeRef={narrativeRef}
                onImprove={handleImprovePrompt}
                improving={improvingPrompt}
                styleTabs={FOTO_STYLE_TABS}
                stylePreset={stylePreset}
                onStyle={(tab) => {
                    setStylePreset(tab.preset);
                    setColorMode(tab.preset === "bw" ? "bw" : tab.colorMode);
                }}
                compositionHint={compositionHint}
                onComposition={setCompositionHint}
                aspect={aspect}
                aspectOptions={ASPECT_OPTIONS}
                onAspect={setAspect}
                outputCount={outputCount}
                countOptions={OUTPUT_COUNTS}
                onOutputCount={setOutputCount}
                onLoadFace={() => {
                    document.getElementById("cf-foto-cara")?.scrollIntoView({ behavior: "smooth", block: "start" });
                }}
                onModel={(model) => {
                    if (!model) {
                        setNudeModelId("");
                        setImageEngine("");
                        setZimageUnet("");
                        return;
                    }
                    setNudeModelId(model.id);
                    if (model.family === "zimage") {
                        setImageEngine("z_image_turbo");
                        setZimageUnet(model.id === "z_image_turbo" ? "" : (model.filename || ""));
                        setCheckpoint("");
                    } else {
                        setImageEngine("");
                        setZimageUnet("");
                        setCheckpoint(model.filename || "");
                    }
                    setVisualProfile("privado_local");
                    setLoraName("");
                    setIllusLora("");
                    setIllusPrompt("");
                    setSpaceLora("");
                    setSpacePrompt("");
                    setFutureLora("");
                    setFuturePrompt("");
                }}
                onLora={(name) => {
                    setLoraName(name);
                    if (name) {
                        setIllusLora("");
                        setIllusPrompt("");
                        setSpaceLora("");
                        setSpacePrompt("");
                        setFutureLora("");
                        setFuturePrompt("");
                    }
                }}
                onStrength={setLoraStrength}
            />
            )}

            </>
            )}

            <details style={{ marginTop: 8, fontSize: 12 }} data-testid="foto-motor-avanzado">
                <summary style={{ cursor: "pointer", color: "var(--text-muted)" }}>
                    Ajustes del motor. No hace falta tocarlos.
                </summary>
            <div className="flex items-center gap-2 flex-wrap mb-1" style={{ marginTop: 8 }}>
                <span className="text-[11px] shrink-0" style={{ color: "var(--text-muted)" }}>
                    Routing privado:
                </span>
                <button
                    type="button"
                    className="cf-foto-chip"
                    data-active={routingMode === "explicit" || undefined}
                    onClick={() => {
                        setRoutingMode("explicit");
                        saveVisualRoutingMode("explicit");
                    }}
                    title="Solo «Privado local» si lo eliges tú"
                >
                    Explícito
                </button>
                <button
                    type="button"
                    className="cf-foto-chip"
                    data-active={routingMode === "auto" || undefined}
                    onClick={() => {
                        setRoutingMode("auto");
                        saveVisualRoutingMode("auto");
                    }}
                    title="Palabras adulto/local → Privado local automáticamente"
                >
                    Automático
                </button>
            </div>
            <div className="cf-foto-chips-row" style={{ marginBottom: 4, flexWrap: "wrap", gap: 6 }}>
                <span className="text-[11px] shrink-0" style={{ color: "var(--text-muted)", alignSelf: "center" }}>
                    Perfil visual:
                </span>
                {VISUAL_PROFILES.map(({ id, label, hint }) => (
                    <button
                        key={id}
                        type="button"
                        className="cf-foto-chip"
                        title={hint}
                        data-active={visualProfile === id || undefined}
                        onClick={() => setVisualProfile(id)}
                        style={visualProfile === id ? {
                            background: id === "privado_local"
                                ? "color-mix(in srgb, var(--err) 18%, var(--surface-2))"
                                : "var(--local)",
                            color: "#fff",
                            border: "1px solid transparent",
                        } : undefined}
                    >
                        {label}
                    </button>
                ))}
            </div>
            {visualProfile !== "auto" && (
                <p className="text-[11px] mb-1" style={{ color: "var(--text-muted)" }}>
                    {activeVisualProfile.hint}
                </p>
            )}
            {visualProfile === "auto" && (
                <p className="text-[11px] mb-1" style={{ color: "var(--text-muted)" }}>
                    {engineStatus?.mode === "local_comfyui"
                        ? "Foto, vídeo y desnudo salen de ComfyUI local. Un prompt adulto en Auto usa Privado local."
                        : activeVisualProfile.hint}
                    {engineStatus?.mode === "local_comfyui"
                        ? ""
                        : (routingMode === "explicit" ? " · Sin promoción automática a Privado local" : " · Keywords adulto → Privado local")}
                </p>
            )}

            {adultKeywordHint && routingMode === "explicit" && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px] mb-2 flex flex-wrap items-center gap-2"
                    style={{
                        background: "color-mix(in srgb, var(--warn) 10%, var(--surface-2))",
                        border: "1px solid color-mix(in srgb, var(--warn) 28%, var(--border))",
                        color: "var(--text-muted)",
                    }}
                >
                    <span>
                        El texto sugiere contenido adulto/local. Elige <strong>Privado local</strong> o activa routing Automático.
                    </span>
                    <button
                        type="button"
                        className="cf-foto-chip"
                        onClick={() => setVisualProfile("privado_local")}
                    >
                        Usar Privado local
                    </button>
                </div>
            )}

            {isPrivadoActive && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px] mb-2 space-y-1"
                    style={{
                        background: "color-mix(in srgb, var(--err) 8%, var(--surface-2))",
                        border: "1px solid color-mix(in srgb, var(--err) 22%, var(--border))",
                        color: "var(--text-muted)",
                    }}
                >
                    <div className="font-semibold" style={{ color: "var(--err)" }}>
                        Privado local · Nunca se envía a cloud
                        {autoPromotePrivado && visualProfile !== "privado_local" && (
                            <span className="font-normal opacity-80"> · detectado automáticamente</span>
                        )}
                    </div>
                    <div>Motor: <span style={{ color: "var(--text)" }}>ComfyUI local</span></div>
                    <div>
                        ComfyUI:{" "}
                        <span style={{ color: comfyuiReachable ? "var(--local)" : "var(--err)" }}>
                            {comfyuiReachable ? "OK · :8188" : "OFF — abre Abrir-Génesis.bat"}
                        </span>
                    </div>
                    {privadoPreview ? (
                        <>
                            <div>
                                Modelo:{" "}
                                <span style={{ color: "var(--text)" }}>
                                    {(privadoPreview.checkpoint || privadoPreview.checkpoint_hint || "SDXL local")
                                        .toString().replace(/\.safetensors$/i, "")}
                                </span>
                            </div>
                            <div>LoRA: <span style={{ color: "var(--text)" }}>{privadoPreview.lora_note || "ninguna segura"}</span></div>
                            {privadoPreview.warning && (
                                <div className="opacity-90">{privadoPreview.warning}</div>
                            )}
                        </>
                    ) : (
                        <div>Calculando modelo local compatible…</div>
                    )}
                    {!comfyuiReachable && (
                        <div style={{ color: "var(--err)" }}>
                            Generación bloqueada hasta que ComfyUI responda.
                        </div>
                    )}
                </div>
            )}
            </details>

            <div className="flex items-center justify-between gap-2 flex-wrap">
                {requiresComfyUILocal && !comfyuiReachable && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--err) 12%, var(--surface-2))", color: "var(--err)", border: "1px solid color-mix(in srgb, var(--err) 30%, transparent)" }}
                    >
                        <WifiOff size={13} />
                        ComfyUI local no está activo. Privado local y LoRAs no disponibles. No se enviará a cloud.
                    </div>
                )}
                {requiresComfyUILocal && comfyuiReachable && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--local) 10%, var(--surface-2))", color: "var(--local)" }}
                    >
                        <Wifi size={13} /> ComfyUI local OK · sin cloud
                    </div>
                )}
                {!requiresComfyUILocal && cloudAvailable && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--hf) 10%, var(--surface-2))", color: "var(--hf)" }}
                    >
                        <Wifi size={13} /> Cloud disponible (HF){comfyuiReachable ? " · ComfyUI también OK" : ""}
                    </div>
                )}
                {!requiresComfyUILocal && !cloudAvailable && !comfyuiReachable && (
                    <div
                        className="flex items-center gap-2 px-3 py-2 rounded-lg text-[12px]"
                        style={{ background: "color-mix(in srgb, var(--err) 12%, var(--surface-2))", color: "var(--err)", border: "1px solid color-mix(in srgb, var(--err) 30%, transparent)" }}
                    >
                        <WifiOff size={13} /> Sin motor de imagen — activa HF token o ComfyUI
                    </div>
                )}
                <div className="flex items-center gap-1 ml-auto">
                    <button
                        type="button"
                        className="text-[11px] flex items-center gap-1 px-2 py-1 rounded-lg"
                        style={{ color: "var(--text-muted)", background: "var(--surface-2)" }}
                        onClick={() => setShowEngineInfo(s => !s)}
                        title="Ver motores de imagen disponibles"
                    >
                        {showEngineInfo ? "Ocultar motores" : "Motor de imagen"}
                    </button>
                    <button
                        type="button"
                        className="text-[11px] flex items-center gap-1 px-2 py-1 rounded-lg"
                        style={{ color: "var(--text-muted)", background: "var(--surface-2)" }}
                        onClick={() => setShowStatus(s => !s)}
                    >
                        {showStatus ? "Ocultar detalle" : "Ver detalle motor"}
                    </button>
                </div>
            </div>

            {showEngineInfo && (
                <PhotoEnginePanel engineStatus={engineStatus} />
            )}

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
                        onSelect={handleCharacterPickerSelect}
                    />
                </div>
            )}

            {/* ── Modo single / batch ─────────────────────────── */}
            <div className="cf-foto-mode-toggle">
                {[
                    { id: "single", label: "Imagen única", Icon: Camera },
                    { id: "batch", label: "Sesión fotográfica", Icon: Layers },
                ].map(({ id, label, Icon }) => (
                    <button
                        key={id}
                        type="button"
                        data-active={genMode === id || undefined}
                        data-testid={`foto-mode-${id}`}
                        onClick={() => setGenMode(id)}
                    >
                        <Icon size={14} />
                        {label}
                    </button>
                ))}
            </div>
            {genMode === "batch" && (
                <p className="text-[11px] mt-2 mb-1" style={{ color: "var(--text-muted)" }}>
                    Hasta 30 fotos. Tu cara se queda. Un prompt para todas, o uno distinto en cada foto.
                </p>
            )}

            {/* Referencias compartidas: Imagen única + Batch Series */}
            <div className="cf-foto-surface" id="cf-foto-refs">
                {(creationMode === "referencias" || visualProfile === "referencias") && (
                    <div
                        className="rounded-lg px-3 py-2 text-[11px] mb-3"
                        style={{
                            background: "color-mix(in srgb, var(--accent) 10%, var(--surface-2))",
                            color: "var(--text-muted)",
                            border: "1px solid color-mix(in srgb, var(--accent) 25%, var(--border))",
                        }}
                    >
                        <strong style={{ color: "var(--accent)" }}>Tu foto pone la cara. La otra foto es la escena y se conserva.</strong>
                        <div className="mt-1.5 space-y-1">
                            <div>
                                <strong>1 · Tú</strong> — una foto tuya de frente, con la cara bien visible. De ahí sale tu cara (PuLID + ReActor).
                            </div>
                            <div>
                                <strong>2 · Escena a imitar</strong> — la foto de la otra persona. El resultado parte de esa imagen: pose, encuadre y lo que está pasando.
                            </div>
                            <div>
                                Varias escenas → cambia a <strong>Sesión fotográfica · Álbum de escenas</strong> (una imagen por escena).
                                Para probar: empieza con <strong>Imagen única</strong> + 1 foto tuya + 1 escena.
                            </div>
                            {subjectRefs.length > 0 && poseRefs.length > 0 && (
                                <div
                                    className="mt-2 rounded-md px-2.5 py-2 text-[10px]"
                                    style={{
                                        background: "color-mix(in srgb, var(--proc) 10%, var(--surface-2))",
                                        border: "1px solid color-mix(in srgb, var(--proc) 25%, var(--border))",
                                    }}
                                >
                                    <strong style={{ color: "var(--text)" }}>¿La IA «ve» la otra foto?</strong>
                                    <div className="mt-1 space-y-0.5" style={{ color: "var(--text-muted)" }}>
                                        <div>· <strong>Sí, la sube a ComfyUI</strong> — no es solo texto.</div>
                                        <div>· <strong>Tú:</strong> usa todas tus fotos (hasta 6) para cara y cuerpo. Si en una sales con los ojos cerrados, las otras los tienen.</div>
                                        <div>· <strong>Escena:</strong> en Imagen única usa <strong>solo la escena {activePoseIdx + 1}</strong> (haz clic en ella). Las demás no se mezclan.</div>
                                        <div>· Varias escenas a la vez → cambia a <strong>Sesión fotográfica</strong> (una foto por escena).</div>
                                        <div>· Escribe poco: «yo en esa misma pose y situación». Un relato que cuente otra cosa pelea con la foto y el cuerpo sale raro.</div>
                                        <div>· Si la escena es explícita, elige <strong>CocksXL</strong> en Nude o <strong>Privado local</strong>. Juggernaut la suaviza y deforma el cuerpo. Z-Image ignora estas fotos.</div>
                                    </div>
                                </div>
                            )}
                        </div>
                        {subjectRefs.length > 0 && poseRefs.length > 0 && (
                            <div
                                className="mt-2 rounded-md px-2.5 py-2 font-mono text-[10px]"
                                style={{
                                    background: "color-mix(in srgb, var(--local) 12%, var(--surface-2))",
                                    border: "1px solid color-mix(in srgb, var(--local) 30%, var(--border))",
                                    color: "var(--text-muted)",
                                }}
                            >
                                <div className="font-sans font-semibold text-[11px] mb-1" style={{ color: "var(--local)" }}>
                                    Motor automático para imitación
                                </div>
                                <div>Checkpoint: <span style={{ color: "var(--text)" }}>Juggernaut-XL v9</span> (fotorrealismo; no DreamShaper Lightning)</div>
                                <div>Workflow: <span style={{ color: "var(--text)" }}>{predictRefWorkflowName({ subjectRefs, poseRefs, styleRefs })}</span></div>
                                <div>Stack: <span style={{ color: "var(--text)" }}>{predictRefEngineStack({ subjectRefs, poseRefs })}</span></div>
                                <div className="font-sans mt-1 opacity-80">En la ventana de ComfyUI verás ese checkpoint en «Cargar punto de control».</div>
                            </div>
                        )}
                    </div>
                )}
                <div className="cf-foto-surface__head">
                    <div className="cf-foto-eyebrow">
                        {genMode === "batch"
                            ? (isIdentitySwapMode ? "Tú + escenas de la serie" : "Referencias de la serie")
                            : (creationMode === "personaje" ? "Referencias opcionales" : (isIdentitySwapMode ? "Tú + escenas a imitar" : "Referencias visuales"))}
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
                {creationMode === "texto" && (
                    <p className="text-[11px] mb-2" data-testid="foto-texto-lora-hint" style={{ color: "var(--text-muted)" }}>
                        Tu foto es opcional. Si la subes, manda la cara. Si no, la cara la pone el modelo.
                    </p>
                )}
                {creationMode !== "personaje" && subjectRefs[activeSubjectIdx] && (
                    <div className="cf-foto-subject-full" style={{ marginBottom: 10 }}>
                        <div className="text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>
                            Tu foto completa (sin recortar)
                        </div>
                        <img
                            src={absUrl(subjectRefs[activeSubjectIdx])}
                            alt="Referencia de sujeto a tamaño completo"
                            style={{
                                display: "block",
                                maxWidth: "100%",
                                maxHeight: 360,
                                width: "auto",
                                height: "auto",
                                objectFit: "contain",
                                objectPosition: "center top",
                                borderRadius: 10,
                                background: "hsl(var(--lov-bg))",
                                border: "1px solid hsl(var(--lov-border) / 0.45)",
                            }}
                        />
                    </div>
                )}
                <div className="cf-foto-refcards-grid" id="cf-foto-cara">
                {creationMode !== "personaje" && creationMode !== "referencias" && (
                    <RefCard
                        icon={User}
                        label={subjectSlot.label}
                        hint={subjectSlot.hint}
                        color="#8b5cf6"
                        images={subjectRefs}
                        onAdd={addRef(setSubjectRefs)}
                        onRemove={removeRef(setSubjectRefs)}
                        maxImages={6}
                        selectable={false}
                        activeIndex={activeSubjectIdx}
                        onSelectActive={setActiveSubjectIdx}
                        onImageSize={(w, h) => {
                            setAspect(nearestAspectId(w, h));
                            if (h >= w * 1.12) setCompositionHint("full_body");
                        }}
                    />
                )}
                {creationMode === "texto" && !showExtraRefs && poseRefs.length + locationRefs.length + styleRefs.length === 0 && (
                    <button
                        type="button"
                        className="cf-foto-chip"
                        data-testid="foto-extra-refs"
                        onClick={() => setShowExtraRefs(true)}
                        style={{ margin: "8px 0" }}
                    >
                        Usar también pose, lugar o estilo
                    </button>
                )}
                {(creationMode !== "texto" || showExtraRefs || poseRefs.length + locationRefs.length + styleRefs.length > 0) && creationMode !== "referencias" && (
                <RefCard
                    icon={Sparkles}
                    label={poseSlot.label}
                    hint={poseSlot.hint}
                    color="#f59e0b"
                    images={poseRefs}
                    onAdd={addRef(setPoseRefs)}
                    onRemove={removeRef(setPoseRefs)}
                    selectable={genMode === "single" && poseRefs.length > 1}
                    activeIndex={activePoseIdx}
                    onSelectActive={setActivePoseIdx}
                />
                )}
                {(creationMode !== "texto" || showExtraRefs || poseRefs.length + locationRefs.length + styleRefs.length > 0) && creationMode !== "referencias" && (
                <>
                <RefCard
                    icon={MapPin}
                    label="Lugar / Ambiente"
                    color="#10b981"
                    images={locationRefs}
                    onAdd={addRef(setLocationRefs)}
                    onRemove={removeRef(setLocationRefs)}
                />
                <RefCard
                    icon={Palette}
                    label="Estilo / Referencia visual"
                    color="#ec4899"
                    images={styleRefs}
                    onAdd={addRef(setStyleRefs)}
                    onRemove={removeRef(setStyleRefs)}
                />
                </>
                )}
                </div>
                {poseRefs[activePoseIdx] && (
                    <div className="cf-foto-subject-full" style={{ marginTop: 12 }}>
                        <div className="text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>
                            Escena que se copia ahora
                            {poseRefs.length > 1 ? ` (${activePoseIdx + 1} de ${poseRefs.length} — clic en otra miniatura para cambiar)` : ""}
                        </div>
                        <img
                            src={absUrl(poseRefs[activePoseIdx])}
                            alt="Escena a imitar"
                            style={{
                                display: "block",
                                maxWidth: "100%",
                                maxHeight: 320,
                                width: "auto",
                                height: "auto",
                                objectFit: "contain",
                                objectPosition: "center",
                                borderRadius: 10,
                                background: "hsl(var(--lov-bg))",
                                border: "1px solid color-mix(in srgb, #f59e0b 40%, hsl(var(--lov-border) / 0.45))",
                            }}
                        />
                    </div>
                )}
            </div>

            {totalRefs > 0 && genMode !== "batch" && (
                <div
                    className="rounded-lg px-3 py-2 text-[11px] flex items-start gap-2"
                    style={{
                        background: comfyuiReachable
                            ? "color-mix(in srgb, var(--accent) 8%, var(--surface-2))"
                            : "color-mix(in srgb, var(--err) 10%, var(--surface-2))",
                        color: comfyuiReachable ? "var(--text-muted)" : "var(--err)",
                    }}
                >
                    <ImageIcon size={12} className="shrink-0 mt-0.5" style={{ color: comfyuiReachable ? "var(--accent)" : "var(--err)" }} />
                    <span>
                        {totalRefs} imagen{totalRefs > 1 ? "es" : ""} de referencia.
                        {" "}{referenceStatusNote()}
                    </span>
                </div>
            )}

            {/* ── MODO BATCH SERIES ── */}
            {genMode === "batch" && (
                <BatchSeriesPanel
                    defaultPoseGallery={poseRefs.length >= 2}
                    subjectRefs={subjectRefs}
                    poseRefs={poseRefs}
                    locationRefs={locationRefs}
                    styleRefs={styleRefs}
                    totalRefs={totalRefs}
                    comfyuiReachable={comfyuiReachable}
                    visualProfile={visualProfile}
                    allowAutoPrivadoRouting={allowAutoPrivadoRouting(routingMode)}
                    loraName={loraName}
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
                    characterId={creationMode === "personaje" ? selectedCharId : ""}
                    imageIntent={photoKind === "nude" ? "x" : imageIntent}
                    onError={onError}
                    onOpenImage={setLightboxUrl}
                />
            )}

            {genMode === "single" && (
            <div className="cf-foto-grid">
            <div className="cf-foto-main">

            <div
                className="cf-foto-composer"
                style={nudeLibraryOn && !(initialContinuityProfileName && initialContinuityNarrativeNonce > 0) ? { display: "none" } : undefined}
            >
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
                {!nudeLibraryOn && (
                <>
                <div className="cf-foto-composer__top">
                    <div className="cf-foto-composer__label"><Sparkles size={13} /> Prompt</div>
                    <button
                        type="button"
                        className="cf-foto-chip"
                        data-testid="foto-improve-prompt"
                        title="Reescribe el prompt con Ollama local"
                        disabled={!narrative.trim() || improvingPrompt}
                        onClick={handleImprovePrompt}
                    >
                        <RefreshCw size={11} /> {improvingPrompt ? "Mejorando…" : "Mejorar"}
                    </button>
                </div>
                <textarea
                    ref={narrativeRef}
                    className="cf-foto-composer__textarea cf-prompt-hero"
                    rows={5}
                    placeholder={
                        creationMode === "personaje"
                            ? "Opcional. El LoRA hace el acto. Si escribes, rectifica la foto (boca, sitio, luz). El personaje se incluye solo."
                            : "Opcional. El LoRA hace el acto. Si escribes, rectifica la foto: más cerca, otra boca, otro sitio, más luz…"
                    }
                    value={narrative}
                    onChange={e => setNarrative(e.target.value)}
                    data-testid="foto-narrative"
                />
                <div className="cf-foto-composer__bottom">
                    <div className="cf-foto-chips-row">
                        <div className="cf-foto-chips-row__section">
                            <span className="cf-foto-chips-row__label">Qué foto</span>
                            <div className="cf-foto-composer__chips">
                                {[
                                    ["persona", "Personas"],
                                    ["entorno", "Entorno"],
                                    ["x", "Intimidad"],
                                ].map(([id, label]) => (
                                    <button
                                        key={id}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={(photoKind === "nude" ? "x" : imageIntent) === id || undefined}
                                        onClick={() => setImageIntent(id)}
                                    >
                                        {label}
                                    </button>
                                ))}
                            </div>
                        </div>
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
                        <span className="text-[10px]" style={{ color: "hsl(var(--lov-muted))", opacity: 0.8 }}>
                            ⚙ {checkpointLabel}
                            {qualityMode === "fast" && <span style={{ color: "hsl(38 80% 60%)" }}> · estilo artístico</span>}
                        </span>
                    </div>
                </div>
                </>
                )}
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

            {/* El menú de pastillas ya cubre foto, ilustración, dibujo e historia. */}
            {creationMode === "referencias" && (
            <div className="cf-foto-art-styles">
                <button
                    type="button"
                    className="cf-foto-art-styles__toggle"
                    onClick={() => setShowArtisticStyles(v => !v)}
                >
                    <div className="cf-foto-art-styles__toggle-left">
                        <Brush size={14} style={{ color: activeStyleInArtistic ? activeStyleInArtistic.color : "hsl(var(--lov-muted))", flexShrink: 0 }} />
                        <span className="cf-foto-art-styles__toggle-title">Estilos artísticos y creativos</span>
                        {activeStyleInArtistic && (
                            <span className="cf-foto-art-styles__active-badge" style={{ color: activeStyleInArtistic.color, borderColor: `${activeStyleInArtistic.color}50`, background: `${activeStyleInArtistic.color}18` }}>
                                {activeStyleInArtistic.label}
                            </span>
                        )}
                    </div>
                    <div className="cf-foto-art-styles__toggle-right">
                        <span className="cf-foto-art-styles__count">{String(STYLE_PRESETS.length).padStart(2, "0")} presets · {STYLE_PRESET_GROUPS.length} categ.</span>
                        {showArtisticStyles ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </div>
                </button>

                {showArtisticStyles && (
                    <div className="cf-foto-art-styles__body">
                        {/* Tabs Presets / Fooocus */}
                        <div className="flex items-center gap-2 mb-3">
                            <div className="flex rounded-lg overflow-hidden border" style={{ borderColor: "hsl(var(--lov-border) / 0.55)" }}>
                                {[["presets", "Presets"], ["fooocus", "Fooocus 275"]].map(([id, lbl]) => (
                                    <button
                                        key={id} type="button"
                                        className="px-3 py-1.5 text-[11px] font-medium transition-colors"
                                        style={{
                                            background: styleTab === id ? "hsl(var(--lov-accent))" : "hsl(var(--lov-elev))",
                                            color: styleTab === id ? "hsl(36 30% 8%)" : "hsl(var(--lov-muted))",
                                        }}
                                        onClick={() => setStyleTab(id)}
                                    >{lbl}</button>
                                ))}
                            </div>
                            {(fooocusStyle || stylePreset) && (
                                <button type="button" className="ml-auto text-[11px]" style={{ color: "hsl(var(--lov-muted))" }} onClick={() => { setFooocusStyle(null); setStylePreset(""); }}>
                                    Quitar estilo
                                </button>
                            )}
                        </div>

                        {/* Indicador estilo activo */}
                        {(fooocusStyle || stylePreset) && (
                            <div className="flex items-center gap-2 mb-3 px-3 py-1.5 rounded-lg text-[11px]"
                                 style={{ background: "hsl(var(--lov-accent) / 0.1)", color: "hsl(var(--lov-accent))", border: "1px solid hsl(var(--lov-accent) / 0.2)" }}>
                                <Brush size={11} style={{ flexShrink: 0 }} />
                                <span style={{ flex: 1 }}>{fooocusStyle ? fooocusStyle.name : (STYLE_PRESETS.find(p => p.id === stylePreset)?.label || stylePreset)}</span>
                                <button type="button" onClick={() => { setFooocusStyle(null); setStylePreset(""); }}>
                                    <X size={11} style={{ color: "hsl(var(--lov-muted))" }} />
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
                                {STYLE_PRESET_GROUPS.map(group => {
                                    const isOpen = openStyleGroups[group.label] !== false;
                                    const activeInGroup = group.presets.find(p => p.id === stylePreset);
                                    return (
                                        <div
                                            key={group.label}
                                            className="rounded-xl overflow-hidden"
                                            style={{ border: `1px solid ${activeInGroup ? `${activeInGroup.color}55` : "hsl(var(--lov-border) / 0.5)"}` }}
                                        >
                                            <button
                                                type="button"
                                                className="w-full flex items-center gap-2 px-3 py-2.5 text-left"
                                                style={{ background: activeInGroup ? `color-mix(in srgb, ${activeInGroup.color} 10%, hsl(var(--lov-panel)))` : "hsl(var(--lov-panel))" }}
                                                onClick={() => setOpenStyleGroups(s => ({ ...s, [group.label]: !isOpen }))}
                                            >
                                                <Brush size={12} style={{ color: activeInGroup ? activeInGroup.color : "hsl(var(--lov-muted))", flexShrink: 0 }} />
                                                <span className="text-xs font-semibold" style={{ color: activeInGroup ? activeInGroup.color : "hsl(var(--lov-text))", flex: 1 }}>
                                                    {group.label}
                                                    {activeInGroup && <span className="ml-2 font-normal opacity-70">· {activeInGroup.label}</span>}
                                                </span>
                                                <span className="text-[10px] opacity-35 mr-1">{group.presets.length}</span>
                                                {isOpen ? <ChevronUp size={12} style={{ color: "hsl(var(--lov-muted))" }} />
                                                         : <ChevronDown size={12} style={{ color: "hsl(var(--lov-muted))" }} />}
                                            </button>
                                            {isOpen && (
                                                <div className="cf-foto-preset-grid">
                                                    {group.presets.map(p => {
                                                        const thumb = PRESET_THUMB_MAP[p.id];
                                                        const isActive = stylePreset === p.id;
                                                        const handleClick = () => {
                                                            setStylePreset(p.id);
                                                            if (p.id === "bw") setColorMode("bw");
                                                            else if (p.id !== "") setColorMode("color");
                                                        };
                                                        return thumb ? (
                                                            <button
                                                                key={p.id}
                                                                type="button"
                                                                className={`cf-foto-preset-card${isActive ? " cf-foto-preset-card--active" : ""}`}
                                                                style={isActive ? { borderColor: p.color, boxShadow: `0 0 0 2px ${p.color}44` } : {}}
                                                                onClick={handleClick}
                                                                title={p.label}
                                                            >
                                                                <img src={thumb} alt="" className="cf-foto-preset-card__img" />
                                                                <span className="cf-foto-preset-card__label" style={isActive ? { color: p.color } : {}}>{p.label}</span>
                                                            </button>
                                                        ) : (
                                                            <button
                                                                key={p.id}
                                                                type="button"
                                                                className="px-2.5 py-1 rounded-lg text-xs font-medium transition-all"
                                                                style={{
                                                                    border: `1px solid ${isActive ? p.color : "hsl(var(--lov-border) / 0.55)"}`,
                                                                    background: isActive ? `color-mix(in srgb, ${p.color} 18%, hsl(var(--lov-panel)))` : "transparent",
                                                                    color: isActive ? p.color : "hsl(var(--lov-muted))",
                                                                }}
                                                                onClick={handleClick}
                                                            >
                                                                {p.label}
                                                            </button>
                                                        );
                                                    })}
                                                </div>
                                            )}
                                        </div>
                                    );
                                })}
                            </div>
                        )}
                    </div>
                )}
            </div>
            )}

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
                            {photoSamplerLabel(checkpoint, imageEngine, qualityMode)}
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
                                            background: qualityMode === m.id ? "var(--local-fill)" : "var(--surface-3)",
                                            color: qualityMode === m.id ? "#fff" : "var(--text-muted)",
                                            border: qualityMode === m.id ? "1px solid var(--local-fill)" : "1px solid transparent",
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
                            <div>Workflow: <span style={{ color: "var(--text)" }}>{predictRefWorkflowName({ subjectRefs, poseRefs, styleRefs })}</span></div>
                            <div>Checkpoint: <span style={{ color: "var(--text)" }}>{checkpoint ? checkpoint.replace(/\.safetensors$/i,"") : usesRefEngine ? "Juggernaut-XL v9 (refs)" : qualityMode === "fast" ? "DreamShaperXL Lightning (auto)" : "Juggernaut-XL v9 (auto)"}</span></div>
                            {usesRefEngine && (
                                <div>Stack: <span style={{ color: "var(--text)" }}>{predictRefEngineStack({ subjectRefs, poseRefs })}</span></div>
                            )}
                            <div>Modo: <span style={{ color: qualityMode === "fast" ? "#facc15" : qualityMode === "ultra" ? "#a78bfa" : "#4ade80" }}>{photoSamplerLabel(checkpoint, imageEngine, qualityMode)}</span></div>
                            <div>Sampler: <span style={{ color: "var(--text)" }}>{qualityMode === "fast" ? "dpmpp_sde / karras" : qualityMode === "ultra" ? "dpmpp_2m_sde / karras" : "dpmpp_2m / karras"}</span></div>
                            <div>LoRA: <span style={{ color: loraName ? "var(--local)" : "var(--text-muted)" }}>{loraName ? loraName.replace(/\.safetensors$/i,"") : "Sin LoRA"}</span>{loraName ? <span> · fuerza {loraStrength.toFixed(2)}</span> : ""}</div>
                            <div>Negative: <span style={{ color: "var(--text)" }}>técnico automático + Fooocus si aplica</span></div>
                        </div>
                    </div>
                )}
            </div>

            {lecturaIa && (lecturaIa.aviso || lecturaIa.resumen || lecturaIa.orden) && (
                <div className="text-xs space-y-1 pt-2" style={{ color: "var(--text)" }}>
                    {lecturaIa.aviso ? <div>{lecturaIa.aviso}</div> : null}
                    {lecturaIa.resumen ? <div><strong>La IA entendió: </strong>{lecturaIa.resumen}</div> : null}
                    {lecturaIa.motor ? <div>Motor: {lecturaIa.motor}</div> : null}
                    {lecturaIa.orden ? <div>Orden: {lecturaIa.orden}</div> : null}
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
                                <button
                                    type="button"
                                    className="w-full block"
                                    onClick={() => setLightboxUrl(url)}
                                    title="Ver en grande"
                                    style={{ cursor: "zoom-in" }}
                                >
                                    <img
                                        src={absUrl(url)}
                                        alt={`Resultado ${i + 1}`}
                                        className="w-full object-contain"
                                        style={{ display: "block", maxHeight: resultImages.length === 1 ? "640px" : "280px" }}
                                    />
                                </button>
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
                                <button type="button" className="w-full block" onClick={() => setLightboxUrl(upscaleResult)} title="Ver en grande" style={{ cursor: "zoom-in" }}>
                                    <img src={absUrl(upscaleResult)} alt="Upscale result" className="w-full object-contain" style={{ maxHeight: "800px", background: "var(--surface-2)" }} />
                                </button>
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
                            {poseRefs.length > 0 && (
                                <p className="mt-1 text-[11px]" style={{ color: "var(--text-muted)" }} data-testid="foto-aspect-scene-note">
                                    Con «Escenas a imitar» se usa la forma exacta de esa foto, para no recortarla.
                                </p>
                            )}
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
                            <button type="button" className="w-full block" onClick={() => setLightboxUrl(resultImages[0])} title="Ver en grande" style={{ cursor: "zoom-in" }}>
                                <img src={absUrl(resultImages[0])} alt="" />
                            </button>
                        </div>
                    </div>
                )}
            </aside>

            </div>
            )}

            <ImageLightbox url={lightboxUrl} onClose={() => setLightboxUrl(null)} />

            {genMode === "single" && (
                <div className="cf-foto-generate-bar" data-testid="foto-generate-bar">
                    <span className="cf-foto-generate-bar__hint">
                        {submitting
                            ? "Generando. El resultado sale a la derecha, no hace falta bajar."
                            : "Escribe la escena arriba. Este botón no se esconde."}
                    </span>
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
                </div>
            )}

        </div>
    );
}
