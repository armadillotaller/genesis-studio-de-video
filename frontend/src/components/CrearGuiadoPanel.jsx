import { useRef, useState } from "react";
import { Camera, Image as ImageIcon, Loader2, PenLine, Sparkles, WifiOff, X } from "lucide-react";
import { absUrl, api } from "../lib/api";
import { photoDropProps } from "../lib/photoDrop";
import { ILLUSTRATION_PROMPTS } from "../stylePresetCatalog";
import "./foto-lovable.css";

const JUGGERNAUT = "Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors";
const SUBJECT_REF_MAX = 4;
const POSE_REF_MAX = 4;

const ASPECTS = [
    { id: "1:1", w: 1280, h: 1280 },
    { id: "3:2", w: 1344, h: 896 },
    { id: "2:3", w: 896, h: 1344 },
    { id: "16:9", w: 1344, h: 768 },
    { id: "9:16", w: 768, h: 1344 },
    { id: "4:3", w: 1280, h: 960 },
];

const DRAW_TYPES = [
    { id: "libre", label: "Como la lámina", prompt: "painted story illustration, illustrated scene, not a photograph", lora: "" },
    { id: "cuento", label: "Cuento", prompt: ILLUSTRATION_PROMPTS.illus_novel, lora: "genesis_ilustracion/Illus_Libro_Antiguo_SDXL.safetensors" },
    { id: "grabado", label: "Grabado", prompt: ILLUSTRATION_PROMPTS.illus_engraving, lora: "genesis_ilustracion/Illus_Grabado_SDXL.safetensors" },
    { id: "lapiz", label: "Lápiz", prompt: ILLUSTRATION_PROMPTS.illus_pencil, lora: "genesis_ilustracion/Illus_Carboncillo_SDXL.safetensors" },
    { id: "oleo", label: "Óleo", prompt: ILLUSTRATION_PROMPTS.illus_19c, lora: "" },
];

const PAGE_CHOICES = [1, 2, 3, 4, 6];
const ILLUS_NEGATIVE = "photograph, photorealistic, dslr photo, color postcard, real skin pores, 3d render, cgi, letters, words, caption, title, subtitle, signature, stamp, seal, watermark, typography, inscription, printed text, latin text, logo";
const STORY_LOOK = "same printed plate as the reference, same line, same ink, same paper grain, same palette, another page of that series, blank margins, no letters";

function nearestAspect(w, h) {
    if (!w || !h) return ASPECTS.find((a) => a.id === "2:3");
    const r = w / h;
    return ASPECTS.reduce((best, a) => (
        Math.abs(a.w / a.h - r) < Math.abs(best.w / best.h - r) ? a : best
    ));
}

function PlateUpload({
    label,
    hint,
    images,
    maxImages,
    onChange,
    selectable = false,
    activeIndex = 0,
    onSelectActive,
}) {
    const fileRef = useRef(null);
    const [uploading, setUploading] = useState(false);

    async function handleFiles(files) {
        const room = maxImages - images.length;
        const batch = [...files].slice(0, room);
        if (!batch.length) return;
        setUploading(true);
        try {
            const urls = [];
            for (const file of batch) {
                const fd = new FormData();
                fd.append("file", file);
                const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                urls.push(r.data.url);
            }
            onChange([...images, ...urls].slice(0, maxImages));
        } catch (e) {
            console.error(e);
        } finally {
            setUploading(false);
            if (fileRef.current) fileRef.current.value = "";
        }
    }

    function removeAt(i) {
        const next = images.filter((_, idx) => idx !== i);
        onChange(next);
        if (selectable && onSelectActive) {
            if (activeIndex === i) onSelectActive(Math.max(0, Math.min(i, next.length - 1)));
            else if (activeIndex > i) onSelectActive(activeIndex - 1);
        }
    }

    return (
        <div
            className="cf-guia-upload"
            title="Arrastra fotos aquí o elige archivos"
            {...photoDropProps({
                disabled: uploading || images.length >= maxImages,
                onFiles: handleFiles,
            })}
        >
            <div className="cf-guia-upload__label">{label}</div>
            {hint && <p className="cf-guia-upload__hint">{hint}</p>}
            <div className="cf-guia-upload__row">
                {images.map((url, i) => (
                    <div
                        key={`${url}-${i}`}
                        className="cf-guia-upload__thumb"
                        data-active={selectable && activeIndex === i ? "true" : undefined}
                    >
                        <button
                            type="button"
                            className="cf-guia-upload__thumb-btn"
                            onClick={() => selectable && onSelectActive?.(i)}
                            title={selectable ? `Usar esta pose al generar (#${i + 1})` : undefined}
                            disabled={!selectable}
                        >
                            <img src={absUrl(url)} alt="" />
                        </button>
                        <button
                            type="button"
                            className="cf-guia-upload__rm"
                            onClick={() => removeAt(i)}
                            aria-label={`Quitar foto ${i + 1}`}
                        >
                            <X size={10} />
                        </button>
                    </div>
                ))}
                {images.length < maxImages && (
                    <button type="button" onClick={() => fileRef.current?.click()} disabled={uploading}>
                        {uploading ? "Subiendo…" : images.length ? "Añadir más" : "Arrastra o elige"}
                    </button>
                )}
            </div>
            {selectable && images.length > 1 && (
                <p className="cf-guia-upload__hint">
                    Activa: escena {activeIndex + 1} de {images.length}. Toca una miniatura para generar con esa pose.
                </p>
            )}
            {images.length > 0 && (
                <button type="button" className="cf-guia-textbtn" onClick={() => onChange([])}>
                    Quitar todas
                </button>
            )}
            <input
                ref={fileRef}
                type="file"
                accept="image/png,image/jpeg,image/webp"
                multiple={maxImages > 1}
                hidden
                onChange={(e) => handleFiles(e.target.files || [])}
            />
        </div>
    );
}

export default function CrearGuiadoPanel({
    onSubmit,
    submitting = false,
    engineStatus,
    onError,
    onNavigate,
}) {
    const [kind, setKind] = useState("");
    const [task, setTask] = useState("");
    const [drawType, setDrawType] = useState("libre");
    const [phrase, setPhrase] = useState("");
    const [plates, setPlates] = useState([]);
    const [mine, setMine] = useState([]);
    const [scene, setScene] = useState([]);
    const [activeSceneIdx, setActiveSceneIdx] = useState(0);
    const [aspect, setAspect] = useState(ASPECTS.find((a) => a.id === "2:3"));
    const [pages, setPages] = useState(1);
    const [seedText, setSeedText] = useState("");
    const [likeness, setLikeness] = useState(0.82);
    const [seriesSeed, setSeriesSeed] = useState(null);
    const [resultUrls, setResultUrls] = useState([]);

    const comfyOk = engineStatus?.comfyui_reachable === true;
    const motorOk = engineStatus?.connected === true;

    function pickKind(id) {
        setKind(id);
        setTask("");
        setPhrase("");
        setPlates([]);
        setMine([]);
        setScene([]);
        setActiveSceneIdx(0);
        setResultUrls([]);
        setSeriesSeed(null);
        setPages(1);
        setAspect(ASPECTS.find((a) => a.id === (id === "fotografia" ? "3:2" : "2:3")));
        onError?.(null);
    }

    function pickTask(id) {
        setTask(id);
        setResultUrls([]);
        setSeriesSeed(null);
        onError?.(null);
        if (id === "yo" || id === "escena" || id === "seguir") {
            setAspect(ASPECTS.find((a) => a.id === "2:3"));
        }
    }

    function rememberSize(url) {
        const img = new Image();
        img.onload = () => setAspect(nearestAspect(img.naturalWidth, img.naturalHeight));
        img.src = absUrl(url);
    }

    function handleGenerate() {
        const text = phrase.trim();
        if (!text) {
            onError?.("Escribe qué se tiene que ver.");
            return;
        }
        if (task === "seguir" && plates.length === 0) {
            onError?.("Sube una lámina de la historia.");
            return;
        }
        if (task === "yo" && mine.length === 0) {
            onError?.("Sube tu foto.");
            return;
        }
        if (task === "escena" && (mine.length === 0 || scene.length === 0)) {
            onError?.("Hacen falta tu foto y la escena.");
            return;
        }
        if (!comfyOk) {
            onError?.("El motor local no está encendido. Abre Génesis con Abrir-Génesis.bat y espera a que diga ComfyUI OK.");
            return;
        }

        const draw = DRAW_TYPES.find((t) => t.id === drawType) || DRAW_TYPES[0];
        const illustration = kind === "ilustracion";
        const pageCount = illustration ? pages : 1;
        const typedSeed = seedText.trim();
        const baseSeed = typedSeed && /^\d+$/.test(typedSeed)
            ? parseInt(typedSeed, 10)
            : Math.floor(Math.random() * 2147483646) + 1;
        const seriesId = illustration ? `serie-${baseSeed}-${Date.now()}` : "";
        const poseIdx = Math.min(activeSceneIdx, Math.max(0, scene.length - 1));
        const base = {
            prompt: text,
            narrative: text,
            subject_refs: [],
            pose_refs: [],
            location_refs: [],
            style_refs: [],
            style_preset: "",
            painting_style_prompt: "",
            painting_negative_prompt: illustration ? ILLUS_NEGATIVE : "",
            color_mode: "color",
            aspect_ratio: aspect.id,
            output_count: pageCount,
            width: aspect.w,
            height: aspect.h,
            steps: 0,
            quality_mode: illustration ? "quality" : (task === "yo" || task === "escena" ? "quality" : "ultra"),
            checkpoint: JUGGERNAUT,
            lora_name: illustration ? draw.lora : "",
            lora_strength: illustration && draw.lora ? 0.8 : 1,
            continuity_seed: illustration ? baseSeed : undefined,
            series_id: seriesId,
            image_engine: "",
            flux_mode: "hf_api",
            composition_hint: "",
            visual_profile: task === "yo" || task === "escena" ? "referencias" : "privado_local",
            allow_auto_privado_routing: false,
            guided_intent: "",
            style_strength: illustration && task === "seguir" ? likeness : 0.75,
            face_detailer: illustration ? false : undefined,
            subject_ref_index: 0,
            pose_ref_index: poseIdx,
        };

        if (task === "nueva") {
            base.guided_intent = "illustration_new";
            base.painting_style_prompt = draw.prompt;
            base.painting_negative_prompt = ILLUS_NEGATIVE;
        } else if (task === "seguir") {
            base.guided_intent = "illustration_continue";
            base.style_refs = plates.slice(0, 2);
            base.painting_style_prompt = `${STORY_LOOK}. ${draw.prompt}`;
            base.painting_negative_prompt = ILLUS_NEGATIVE;
        } else if (task === "yo") {
            base.guided_intent = "photo_self";
            base.subject_refs = mine.slice(0, SUBJECT_REF_MAX);
        } else if (task === "escena") {
            base.guided_intent = "photo_scene";
            base.subject_refs = mine.slice(0, SUBJECT_REF_MAX);
            // Selected pose drives; the full set travels so the engine knows the theme.
            base.pose_refs = scene.slice(0, POSE_REF_MAX);
            base.pose_ref_index = poseIdx;
        } else {
            base.guided_intent = "photo_text";
        }

        setResultUrls([]);
        setSeriesSeed(illustration ? baseSeed : null);
        if (illustration) setSeedText(String(baseSeed));
        onError?.(null);
        onSubmit?.(base, (urls) => {
            if (urls?.length) setResultUrls(urls.filter(Boolean));
        });
    }

    const tasks = kind === "ilustracion"
        ? [
            ["nueva", "Una nueva", "La describo y el programa la dibuja."],
            ["seguir", "Seguir una historia", "Varias páginas con la misma lámina, la misma semilla y el mismo estilo."],
        ]
        : kind === "fotografia"
            ? [
                ["describir", "Describirla", "Solo escribo lo que se ve."],
                ["yo", "Salgo yo", "Subo mi foto y digo dónde estoy."],
                ["escena", "Ponerme en otra escena", "Mi foto, más la escena que quiero imitar."],
            ]
            : [];

    return (
        <div className="cf-foto-lov cf-guia" data-testid="crear-guiado-panel">
            <div className="cf-foto-studio-hdr">
                <div className="cf-foto-studio-hdr__copy">
                    <div className="cf-foto-studio-hdr__row1">
                        <Sparkles size={18} style={{ color: "hsl(var(--lov-accent))", flexShrink: 0 }} />
                        <span className="cf-foto-studio-hdr__title">Crear</span>
                    </div>
                    <p className="cf-foto-studio-hdr__sub">
                        Elige qué quieres. Según eso, sale el siguiente paso. El motor prepara el resto.
                    </p>
                </div>
            </div>

            {!comfyOk && (
                <p className="cf-guia-warn" data-testid="crear-guiado-comfy">
                    <WifiOff size={14} /> El motor local no está encendido. Sin eso no se puede generar.
                </p>
            )}

            <section className="cf-guia-step">
                <h2>Qué quieres hacer</h2>
                <div className="cf-guia-choices">
                    <button type="button" data-active={kind === "ilustracion" || undefined} data-testid="guia-kind-ilustracion" onClick={() => pickKind("ilustracion")}>
                        <PenLine size={18} />
                        <strong>Una ilustración</strong>
                        <span>Un dibujo, un cuento, una lámina.</span>
                    </button>
                    <button type="button" data-active={kind === "fotografia" || undefined} data-testid="guia-kind-fotografia" onClick={() => pickKind("fotografia")}>
                        <Camera size={18} />
                        <strong>Una fotografía</strong>
                        <span>Una foto realista.</span>
                    </button>
                </div>
            </section>

            {kind && (
                <section className="cf-guia-step">
                    <h2>{kind === "ilustracion" ? "Qué ilustración" : "Qué foto"}</h2>
                    <div className="cf-guia-choices">
                        {tasks.map(([id, title, desc]) => (
                            <button key={id} type="button" data-active={task === id || undefined} data-testid={`guia-task-${id}`} onClick={() => pickTask(id)}>
                                <strong>{title}</strong>
                                <span>{desc}</span>
                            </button>
                        ))}
                    </div>
                </section>
            )}

            {(task === "nueva" || task === "seguir") && (
                <section className="cf-guia-step">
                    <h2>{task === "seguir" ? "Cómo está hecha la lámina" : "De qué tipo"}</h2>
                    <div className="cf-guia-types">
                        {DRAW_TYPES.map((t) => (
                            <button key={t.id} type="button" data-active={drawType === t.id || undefined} onClick={() => setDrawType(t.id)}>
                                {t.label}
                            </button>
                        ))}
                    </div>
                </section>
            )}

            {task === "seguir" && (
                <PlateUpload
                    label="Láminas de la historia"
                    hint="Una o dos. La primera manda la línea, la tinta y el papel. La frase dice qué ocurre en las páginas nuevas. No se copia el rótulo."
                    images={plates}
                    maxImages={2}
                    onChange={(urls) => {
                        setPlates(urls);
                        if (urls[0]) rememberSize(urls[0]);
                    }}
                />
            )}

            {task === "yo" && (
                <PlateUpload
                    label="Tus fotos"
                    hint={`Hasta ${SUBJECT_REF_MAX}. Cara de frente, bien visible.`}
                    images={mine}
                    maxImages={SUBJECT_REF_MAX}
                    onChange={(urls) => {
                        setMine(urls);
                        if (urls[0]) rememberSize(urls[0]);
                    }}
                />
            )}

            {task === "escena" && (
                <div className="cf-guia-two">
                    <PlateUpload
                        label="Tus fotos"
                        hint={`Hasta ${SUBJECT_REF_MAX}. La cara que tiene que salir.`}
                        images={mine}
                        maxImages={SUBJECT_REF_MAX}
                        onChange={setMine}
                    />
                    <PlateUpload
                        label="Escenas a imitar"
                        hint={`Hasta ${POSE_REF_MAX}. Toca una para generar con esa pose; las demás marcan el tema.`}
                        images={scene}
                        maxImages={POSE_REF_MAX}
                        selectable
                        activeIndex={activeSceneIdx}
                        onSelectActive={setActiveSceneIdx}
                        onChange={(urls) => {
                            setScene(urls);
                            setActiveSceneIdx((cur) => Math.min(cur, Math.max(0, urls.length - 1)));
                            if (urls[0]) rememberSize(urls[Math.min(activeSceneIdx, urls.length - 1)] || urls[0]);
                        }}
                    />
                </div>
            )}

            {kind === "ilustracion" && task && (
                <section className="cf-guia-step" data-testid="guia-serie">
                    <h2>La serie</h2>
                    <div className="cf-guia-types" data-testid="guia-pages">
                        {PAGE_CHOICES.map((n) => (
                            <button key={n} type="button" data-active={pages === n || undefined} onClick={() => setPages(n)}>
                                {n === 1 ? "1 página" : `${n} páginas`}
                            </button>
                        ))}
                    </div>
                    <label className="cf-guia-field">
                        Semilla
                        <input
                            data-testid="guia-seed"
                            inputMode="numeric"
                            value={seedText}
                            placeholder="Vacía: se elige una y se guarda"
                            onChange={(e) => setSeedText(e.target.value.replace(/\D/g, "").slice(0, 10))}
                        />
                    </label>
                    {task === "seguir" && (
                        <label className="cf-guia-field">
                            Parecido con la lámina · {Math.round(likeness * 100)}%
                            <input
                                data-testid="guia-likeness"
                                type="range"
                                min="45"
                                max="100"
                                value={Math.round(likeness * 100)}
                                onChange={(e) => setLikeness(Number(e.target.value) / 100)}
                            />
                        </label>
                    )}
                    <p className="cf-guia-upload__hint">
                        Motor Juggernaut XL. La primera página usa la semilla. Las siguientes suman 1, 2, 3… para poder repetirlas. Sin texto ni sello.
                    </p>
                </section>
            )}

            {task && (
                <section className="cf-guia-step">
                    <h2>{task === "seguir" ? "Qué pasa ahora" : "Qué se tiene que ver"}</h2>
                    <textarea
                        className="cf-foto-composer__textarea cf-prompt-hero"
                        rows={4}
                        data-testid="guia-phrase"
                        value={phrase}
                        placeholder={
                            task === "seguir"
                                ? "El personaje entra en el bosque, de noche, con un farol."
                                : task === "escena"
                                    ? "Yo en esa misma pose y situación."
                                    : "Describe la imagen en una frase."
                        }
                        onChange={(e) => setPhrase(e.target.value)}
                    />
                    <div className="cf-guia-go">
                        <button
                            type="button"
                            className="cf-foto-btn-primary"
                            data-testid="guia-generate"
                            disabled={submitting || !motorOk}
                            onClick={handleGenerate}
                        >
                            {submitting
                                ? <><Loader2 size={14} className="animate-spin" /> Generando…</>
                                : <><ImageIcon size={14} /> {kind === "ilustracion" && pages > 1 ? `Generar ${pages} páginas` : "Generar"}</>}
                        </button>
                    </div>
                </section>
            )}

            {resultUrls.length > 0 && (
                <div className="cf-foto-surface">
                    <div className="cf-foto-eyebrow">
                        {resultUrls.length > 1 ? `Serie · ${resultUrls.length} páginas` : "Resultado"}
                        {seriesSeed != null ? ` · semilla ${seriesSeed}` : ""}
                    </div>
                    <div className="cf-guia-results">
                        {resultUrls.map((url) => (
                            <img key={url} className="cf-guia-result" src={absUrl(url)} alt="Página de la serie" />
                        ))}
                    </div>
                </div>
            )}

            {onNavigate && (
                <button type="button" className="cf-guia-textbtn" onClick={() => onNavigate("foto")}>
                    Menú completo
                </button>
            )}
        </div>
    );
}
