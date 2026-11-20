import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import { clearFileInput, filesFromInput, photoDropProps } from "../lib/photoDrop";
import { loadLoraPack, saveLoraPack } from "../lib/genesisLoraPack";
import {
    Activity,
    Cpu,
    Database,
    ExternalLink,
    GraduationCap,
    Loader2,
    Play,
    RefreshCw,
    Copy,
    FolderInput,
    UserCircle,
    Wand2,
} from "lucide-react";
import ModelPicker from "./ModelPicker";
import "./training-lovable.css";

const TRAINING_HERO_ART = "/examples/example_training.jpg";

const KOHYA_SCRIPTS = "https://github.com/kohya-ss/sd-scripts";
const KOHYA_GUI = "https://github.com/bmaltais/kohya_ss";
const MUSUBI_TUNER = "https://github.com/kohya-ss/musubi-tuner";
const SD_SCRIPTS_DOCS = "https://sd-scripts.readthedocs.io/en/latest/introduction.html";
const AGE_LORA_HF = "https://huggingface.co/dmsnoa/Age_S";
const CIVITAI_AGE_SEARCH = "https://civitai.com/?query=age%20slider%20lora";

const TRAIN_GOALS = [
    { id: "yo", label: "Yo / persona real", hint: "Tu cara y tu cuerpo." },
    { id: "personaje", label: "Personaje", hint: "Una identidad que quieras repetir." },
    { id: "producto", label: "Producto", hint: "El mismo objeto, varios ángulos." },
    { id: "estilo", label: "Estilo visual", hint: "Aprende un estilo, no una persona." },
    { id: "marca", label: "Estilo de marca", hint: "Colores, producto y composición." },
    { id: "mascota", label: "Mascota", hint: "La misma mascota, varios ángulos." },
    { id: "seguro", label: "No estoy seguro", hint: "Usa la configuración estándar." },
];

const TRAIN_PRIORITIES = [
    { id: "cuerpo", label: "Cuerpo y piel", hint: "Rango 32 y tasa 0,0001. El ajuste estable para un cuerpo realista.", steps: 1500, rank: 32, lr: 0.0001 },
    { id: "general", label: "Resultado general", hint: "Misma base, para persona, estilo o marca.", steps: 1500, rank: 32, lr: 0.0001 },
    { id: "rapido", label: "Primera prueba", hint: "1000 pasos y rango 16. Sirve para ver si las fotos van bien.", steps: 1000, rank: 16, lr: 0.0001 },
    { id: "detalle", label: "Más detalle", hint: "2000 pasos. Tarda más en esta Quadro.", steps: 2000, rank: 32, lr: 0.0001 },
];

const GOAL_NOTES = {
    yo: "Una sola persona. Entre 15 y 25 fotos: cara de frente, perfil y cuerpo entero, con fondos distintos.",
    personaje: "De 12 a 25 imágenes del mismo personaje: cara, pelo, ropa y ángulo variados.",
    producto: "El mismo objeto desde varios ángulos y con fondo limpio.",
    estilo: "Un solo estilo. No mezcles foto, dibujo y otro look en el mismo lote.",
    marca: "Mismos colores, producto y composición en todo el lote.",
    mascota: "La misma mascota, con ángulos e iluminación variados.",
    seguro: "Configuración de persona: cara, cuerpo entero y de 15 a 25 fotos claras.",
};

const TRAIN_BASES = [
    {
        id: "sdxl",
        label: "SDXL · Juggernaut",
        hint: "Entrenamiento exacto en esta máquina. El LoRA sirve en Crear fotografía.",
        ok: true,
    },
    {
        id: "zimage",
        label: "Z-Image",
        hint: "En esa web es un trainer de pago. Aquí Z-Image solo genera: en 8 GB no se entrena.",
        ok: false,
    },
    {
        id: "flux",
        label: "FLUX en la nube",
        hint: "Esa web lo cobra en créditos y lo entrena en sus servidores. Esta GPU no corre FLUX.",
        ok: false,
    },
];

function folderSlug(name) {
    const slug = (name || "yo")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/[^a-z0-9]+/g, "_")
        .replace(/^_+|_+$/g, "")
        .slice(0, 40) || "yo";
    return slug === "isa" ? "yo" : slug;
}

export default function TrainingPanel({ onError }) {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState(null);
    const [prepBusy, setPrepBusy] = useState(false);
    const [trainBusy, setTrainBusy] = useState(false);
    const [kohyaStatus, setKohyaStatus] = useState(null);
    const [goal, setGoal] = useState("yo");
    const [priority, setPriority] = useState("cuerpo");
    const [trainName, setTrainName] = useState("mi_lora");
    const [triggerWord, setTriggerWord] = useState("yo_lora");
    const [trainSteps, setTrainSteps] = useState(1500);
    const [trainRank, setTrainRank] = useState(32);
    const [trainLr, setTrainLr] = useState(0.0001);
    const [uploading, setUploading] = useState(false);
    const [captionOverwrite, setCaptionOverwrite] = useState(false);
    const [lastTrain, setLastTrain] = useState(null);

    const [identityStrength, setIdentityStrength] = useState(1);
    const [ageLoraName, setAgeLoraName] = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);

    const trainSlug = useMemo(() => folderSlug(triggerWord || trainName), [triggerWord, trainName]);
    const trainPath = `entrenamiento/${trainSlug}`;

    const load = useCallback(async () => {
        setLoading(true);
        try {
            const r = await api.get("/datasets/training-summary", { params: { path: trainPath } });
            setData(r.data);
        } catch (e) {
            onError?.(e?.response?.data?.detail || e.message || "No se pudo analizar el dataset");
            setData(null);
        } finally {
            setLoading(false);
        }
    }, [onError, trainPath]);

    useEffect(() => {
        load();
    }, [load]);

    useEffect(() => {
        const p = loadLoraPack();
        setIdentityStrength(p.identityStrength);
        setAgeLoraName(p.ageLoraName);
        setAgeLoraStrength(p.ageLoraStrength);
    }, []);

    useEffect(() => {
        function onPack(e) {
            const d = e.detail || loadLoraPack();
            setIdentityStrength(d.identityStrength);
            setAgeLoraName(d.ageLoraName);
            setAgeLoraStrength(d.ageLoraStrength);
        }
        window.addEventListener("genesis-lora-pack", onPack);
        return () => window.removeEventListener("genesis-lora-pack", onPack);
    }, []);

    useEffect(() => {
        api.get("/training/kohya-status")
            .then((r) => setKohyaStatus(r.data))
            .catch(() => setKohyaStatus(null));
    }, []);

    async function copyPath(txt) {
        try {
            await navigator.clipboard.writeText(txt);
        } catch {
            onError?.("No se pudo copiar la ruta");
        }
    }

    async function prepareDataset() {
        setPrepBusy(true);
        setLastTrain(null);
        try {
            const r = await api.post("/datasets/prepare", {
                path: trainPath,
                organize_folders: true,
                default_repeat: 50,
                tag_captions: true,
                overwrite_captions: false,
            });
            await load();
            onError?.(null);
            const tag = r.data?.tagging;
            const msg = tag
                ? `Dataset preparado: ${(tag.captions_written ?? 0)} captions nuevos, ${(tag.captions_skipped ?? 0)} ya existían.`
                : "Dataset preparado.";
            setLastTrain({ ok: true, message: msg, detail: r.data });
        } catch (e) {
            onError?.(e?.response?.data?.detail || e.message || "Error al preparar dataset");
        } finally {
            setPrepBusy(false);
        }
    }

    async function launchKohya() {
        setTrainBusy(true);
        setLastTrain(null);
        try {
            const r = await api.post("/training/kohya-launch", {
                train_data_subpath: trainPath,
                output_name: trainSlug || "genesis_lora",
                max_train_steps: trainSteps,
                model_family: "sdxl",
                network_dim: trainRank,
                network_alpha: Math.max(1, Math.round(trainRank / 2)),
                learning_rate: trainLr,
                pretrained_model_name_or_path: "",
                run_caption_first: true,
                caption_overwrite: captionOverwrite,
            });
            setLastTrain({
                ok: true,
                message: `Entrenamiento iniciado (PID ${r.data.pid}). Log: ${r.data.log_path}` +
                    (r.data.tagging ? ` · Captions: +${r.data.tagging.captions_written ?? 0} / omitidos ${r.data.tagging.captions_skipped ?? 0}` : ""),
                detail: r.data,
            });
            onError?.(null);
        } catch (e) {
            const d = e?.response?.data?.detail;
            setLastTrain({ ok: false, message: typeof d === "string" ? d : e.message || "Error" });
            onError?.(d || e.message || "No se pudo lanzar Kohya");
        } finally {
            setTrainBusy(false);
        }
    }

    const photoCount = data?.total_images || 0;
    const canTrain = Boolean(
        kohyaStatus?.sd_scripts_sdxl_configured
        && kohyaStatus?.sdxl_checkpoint_found
        && kohyaStatus?.accelerate_found
        && photoCount >= 4
    );

    async function uploadPhotos(input) {
        const files = filesFromInput(input);
        clearFileInput(input);
        if (!files.length) return;
        setUploading(true);
        try {
            const fd = new FormData();
            files.forEach((file) => fd.append("files", file));
            fd.append("folder", trainSlug);
            const r = await api.post("/training/dataset-images", fd, {
                headers: { "Content-Type": "multipart/form-data" },
            });
            await load();
            const extra = r.data?.skipped ? ` ${r.data.skipped} se dejaron fuera: el lote acepta 25 fotos.` : "";
            setLastTrain({
                ok: true,
                message: `${r.data?.saved || files.length} fotos guardadas en ${trainPath}.${extra} No se mezclan con otros datasets.`,
            });
            onError?.(null);
        } catch (e) {
            const d = e?.response?.data?.detail;
            onError?.(typeof d === "string" ? d : e.message || "No se pudieron subir las fotos");
        } finally {
            setUploading(false);
        }
    }

    async function publishLora() {
        setTrainBusy(true);
        try {
            const r = await api.post("/training/publish-lora");
            setLastTrain({
                ok: true,
                message: r.data?.already
                    ? `El LoRA ${r.data.name} ya está en ComfyUI.`
                    : `LoRA instalado en ComfyUI: ${r.data?.name || ""}`,
            });
            onError?.(null);
        } catch (e) {
            const d = e?.response?.data?.detail;
            onError?.(typeof d === "string" ? d : e.message || "No se pudo instalar el LoRA");
        } finally {
            setTrainBusy(false);
        }
    }

    const folders = data?.by_top_level_folder ? Object.entries(data.by_top_level_folder) : [];

    return (
        <div className="cf-training-lov g2-training" data-testid="training-panel">
            <section className="cf-training-hero">
                <div className="cf-training-hero__inner">
                    <div className="cf-training-hero__copy">
                        <span className="cf-training-hero__eyebrow">
                            <GraduationCap size={11} /> Personajes · Entrenamiento
                        </span>
                        <h1 className="cf-training-hero__title">
                            Forja una <em>identidad</em>.
                        </h1>
                        <p className="cf-training-hero__sub">
                            Mete 15–30 fotos tuyas (cara de frente y cuerpo entero) en la carpeta de entrenamiento.
                            Kohya entrena un LoRA SDXL con Juggernaut. Ese archivo sí lleva tu cara y tu cuerpo a Crear fotografía.
                            Deja la GPU libre: cierra otras generaciones antes de lanzarlo.
                        </p>
                        <div className="cf-training-hero__actions">
                            <button
                                type="button"
                                className="cf-training-btn-primary"
                                disabled={trainBusy || !canTrain}
                                onClick={launchKohya}
                                data-testid="training-launch"
                            >
                                {trainBusy ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                                Lanzar entrenamiento
                            </button>
                            <button type="button" className="cf-training-btn-ghost" disabled={prepBusy} onClick={prepareDataset} data-testid="training-prepare">
                                <FolderInput size={14} /> Preparar dataset
                            </button>
                        </div>
                    </div>
                    <div className="cf-training-hero__art" aria-hidden="true">
                        <img src={TRAINING_HERO_ART} alt="" />
                        <span className="cf-training-hero__halo" />
                    </div>
                </div>
            </section>

            <div className="cf-training-layout">
                <main className="cf-training-board">
            <div className="cf-training-surface" data-testid="lora-trainer-form">
                <div className="cf-training-surface__head">
                    <span className="cf-training-eyebrow">Trainer local · LoRA SDXL</span>
                </div>
                <p className="pz-muted" style={{ marginTop: 0 }}>
                    El mismo esquema que un trainer de LoRA: eliges qué aprender, subes tus fotos y lanzas el entrenamiento.
                    Aquí corre en tu PC, con Juggernaut. Las fotos no salen de esta máquina.
                </p>
                <div className="label mb-2">¿Qué quieres entrenar?</div>
                <div className="cf-train-choices">
                    {TRAIN_GOALS.map((item) => (
                        <button
                            key={item.id}
                            type="button"
                            className="cf-train-choice"
                            data-active={goal === item.id || undefined}
                            onClick={() => {
                                setGoal(item.id);
                                if (item.id === "seguro") {
                                    const standard = TRAIN_PRIORITIES[0];
                                    setPriority(standard.id);
                                    setTrainSteps(standard.steps);
                                    setTrainRank(standard.rank);
                                    setTrainLr(standard.lr);
                                }
                            }}
                        >
                            <strong>{item.label}</strong>
                            <span>{item.hint}</span>
                        </button>
                    ))}
                </div>
                <div className="label mb-2" style={{ marginTop: 16 }}>¿Qué es lo más importante?</div>
                <div className="cf-train-choices">
                    {TRAIN_PRIORITIES.map((item) => (
                        <button
                            key={item.id}
                            type="button"
                            className="cf-train-choice"
                            data-active={priority === item.id || undefined}
                            onClick={() => {
                                setPriority(item.id);
                                setTrainSteps(item.steps);
                                setTrainRank(item.rank);
                                setTrainLr(item.lr);
                            }}
                        >
                            <strong>{item.label}</strong>
                            <span>{item.hint}</span>
                        </button>
                    ))}
                </div>
                <p className="pz-muted" style={{ marginTop: 12 }}>
                    Entrenamiento recomendado: <strong>SDXL · Juggernaut</strong>, en esta máquina.
                    En una 4090 un lote así tarda media hora o una hora. En esta Quadro son varias horas, con la GPU libre.
                </p>
                <div className="label mb-2" style={{ marginTop: 16 }}>Modelo de entrenamiento</div>
                <div className="cf-train-choices">
                    {TRAIN_BASES.map((item) => (
                        <button
                            key={item.id}
                            type="button"
                            className="cf-train-choice"
                            data-active={item.ok || undefined}
                            disabled={!item.ok}
                            title={item.hint}
                        >
                            <strong>{item.label}</strong>
                            <span>{item.hint}</span>
                        </button>
                    ))}
                </div>
                <div className="grid gap-3" style={{ gridTemplateColumns: "1fr 1fr", maxWidth: 640, marginTop: 16 }}>
                    <div>
                        <span className="label text-xs">Nombre del LoRA</span>
                        <input
                            className="input w-full mt-1"
                            value={trainName}
                            onChange={(e) => {
                                const value = e.target.value;
                                setTrainName(value);
                                setTriggerWord(folderSlug(value));
                            }}
                            data-testid="training-output-name"
                        />
                    </div>
                    <div>
                        <span className="label text-xs">Palabra desencadenante</span>
                        <input
                            className="input w-full mt-1"
                            value={triggerWord}
                            onChange={(e) => setTriggerWord(folderSlug(e.target.value))}
                            data-testid="training-trigger"
                        />
                    </div>
                </div>
                <p className="pz-muted" style={{ marginTop: 8 }}>
                    Carpeta propia: <code className="pz-code">{trainPath}</code>
                    {" · "}
                    {loading ? "contando…" : `${photoCount} fotos`}
                    {photoCount < 4 ? " · hacen falta al menos 4, mejor 15–25" : ""}
                    {photoCount > 25 ? " · con 25 basta; las casi repetidas no suman" : ""}
                    .
                </p>
                <p className="pz-muted" style={{ marginTop: 4 }}>{GOAL_NOTES[goal]}</p>
                <ul className="cf-train-check">
                    <li>JPG, PNG o WebP. También vale un ZIP ya preparado, de hasta 100 MB.</li>
                    <li>Un solo objetivo por entrenamiento. No mezcles personas, productos o estilos.</li>
                    <li>Quita marcas de agua, capturas repetidas y fotos muy comprimidas.</li>
                </ul>
                <div
                    className="flex flex-wrap gap-2"
                    style={{ marginTop: 8 }}
                    title="Arrastra fotos o un ZIP aquí"
                    {...photoDropProps({
                        kind: "image-or-zip",
                        disabled: uploading,
                        onFiles: uploadPhotos,
                        onReject: () => onError?.("Suelta fotografías (JPG, PNG, WebP) o un ZIP."),
                    })}
                >
                    <label className="cf-training-btn-primary" style={{ cursor: uploading ? "wait" : "pointer" }}>
                        {uploading ? <Loader2 size={14} className="animate-spin" /> : <FolderInput size={14} />}
                        Subir fotos o ZIP · arrastra aquí
                        <input
                            type="file"
                            accept="image/png,image/jpeg,image/webp,.zip,application/zip"
                            multiple
                            hidden
                            disabled={uploading}
                            onChange={uploadPhotos}
                            data-testid="training-upload"
                        />
                    </label>
                    <button type="button" className="cf-training-btn-primary" disabled={trainBusy || !canTrain} onClick={launchKohya}>
                        <Play size={14} /> Entrenar LoRA SDXL
                    </button>
                </div>
                <details className="cf-train-advanced" open>
                    <summary>Ajustes avanzados</summary>
                    <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))", maxWidth: 640, marginTop: 10 }}>
                        <div>
                            <span className="label text-xs">Pasos</span>
                            <input
                                type="number"
                                className="input w-full mt-1"
                                min={500}
                                max={10000}
                                value={trainSteps}
                                onChange={(e) => setTrainSteps(Math.min(10000, Math.max(500, +e.target.value || 1500)))}
                                data-testid="training-steps-advanced"
                            />
                        </div>
                        <div>
                            <span className="label text-xs">Tasa de aprendizaje</span>
                            <input
                                type="number"
                                className="input w-full mt-1"
                                min={0.00001}
                                max={0.001}
                                step={0.0001}
                                value={trainLr}
                                onChange={(e) => setTrainLr(Math.min(0.001, Math.max(0.00001, +e.target.value || 0.0001)))}
                                data-testid="training-lr"
                            />
                        </div>
                        <div>
                            <span className="label text-xs">Rango LoRA</span>
                            <input
                                type="number"
                                className="input w-full mt-1"
                                min={4}
                                max={64}
                                value={trainRank}
                                onChange={(e) => setTrainRank(Math.min(64, Math.max(4, +e.target.value || 32)))}
                                data-testid="training-rank"
                            />
                        </div>
                    </div>
                </details>
                <p className="text-xs pz-muted" style={{ marginTop: 8 }}>
                    Trigger que escribirás al generar: <code className="pz-code">{triggerWord || trainSlug}</code>
                    {" · "}pasos {trainSteps} · rango {trainRank} · tasa {trainLr}.
                    Al terminar queda un <code className="pz-code">.safetensors</code>. Instalar último LoRA en ComfyUI lo deja listo en Crear fotografía.
                </p>
            </div>
            <div className="cf-training-surface">
                        <div className="cf-training-surface__head">
                            <span className="cf-training-eyebrow"><UserCircle size={13} /> Controles LoRA</span>
                        </div>
                        <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                            Misma configuración que en el panel de generación: se guarda en el navegador y se envía al backend como lista de LoRAs (identidad primero, edad después).
                        </p>
                <div className="space-y-4">
                    <div>
                        <div className="label mb-2">LoRA identidad · fuerza</div>
                        <div className="flex justify-between mb-1">
                            <span className="text-xs pz-muted">Peso hacia tu LoRA personal</span>
                            <span className="font-mono text-xs">{identityStrength.toFixed(2)}</span>
                        </div>
                        <input
                            type="range"
                            min={0}
                            max={1.5}
                            step={0.05}
                            value={identityStrength}
                            onChange={(e) => {
                                const v = parseFloat(e.target.value);
                                setIdentityStrength(v);
                                saveLoraPack({ identityStrength: v });
                            }}
                            data-testid="training-identity-strength"
                        />
                    </div>
                    <div>
                        <div className="label mb-2">LoRA edad (lista ComfyUI)</div>
                        <ModelPicker
                            kind="loras"
                            label="LoRA edad"
                            icon={UserCircle}
                            value={ageLoraName}
                            onChange={(v) => {
                                setAgeLoraName(v);
                                saveLoraPack({ ageLoraName: v });
                            }}
                            testid="training-age-lora"
                        />
                        <div className="flex justify-between mt-2 mb-1">
                            <span className="label">Fuerza edad (con signo)</span>
                            <span className="font-mono text-xs">{ageLoraStrength}</span>
                        </div>
                        <input
                            type="range"
                            min={-5}
                            max={5}
                            step={0.5}
                            value={ageLoraStrength}
                            onChange={(e) => {
                                const v = parseFloat(e.target.value);
                                setAgeLoraStrength(v);
                                saveLoraPack({ ageLoraStrength: v });
                            }}
                            data-testid="training-age-strength"
                        />
                    </div>
                </div>
            </div>

            <div className="cf-training-surface">
                <div className="cf-training-surface__head">
                    <span className="cf-training-eyebrow"><Database size={13} /> Dataset</span>
                    <span className="cf-training-meta">
                        {data?.total_images != null ? `${data.total_images} imágenes` : "—"}
                    </span>
                    <button type="button" className="cf-training-btn-ghost" onClick={load} disabled={loading} data-testid="training-refresh">
                        <RefreshCw size={14} className={loading ? "animate-spin" : ""} /> Reescanear
                    </button>
                </div>

                {loading && !data && (
                    <div className="flex items-center gap-2 pz-muted">
                        <Loader2 size={18} className="animate-spin" /> Analizando imágenes…
                    </div>
                )}

                {data && (
                    <>
                        <p className="pz-muted mb-2">
                            Ruta analizada: <code className="pz-code">{data.relative_path}</code>
                            {" · "}
                            <button type="button" className="g2-link" onClick={() => copyPath(data.root_abs)}>
                                <Copy size={12} className="inline mr-1" style={{ verticalAlign: "middle" }} />
                                Copiar ruta absoluta
                            </button>
                        </p>
                        {!data.exists ? (
                            <p className="g2-training__warn">No existe esa carpeta bajo el directorio de datasets. Crea <code className="pz-code">backend/data/datasets/entrenamiento</code> o ajusta <code className="pz-code">GENESIS_DATASETS_DIR</code>.</p>
                        ) : (
                            <>
                                <p className="g2-training__stat">
                                    <strong>{data.total_images}</strong> imágenes detectadas
                                    {data.truncated ? " (recorte por límite de escaneo)" : ""}
                                </p>
                                {folders.length > 0 ? (
                                    <div className="g2-training__table-wrap">
                                        <table className="g2-training__table">
                                            <thead>
                                                <tr>
                                                    <th>Carpeta (1.er nivel)</th>
                                                    <th>Imágenes</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {folders.map(([name, n]) => (
                                                    <tr key={name}>
                                                        <td><code className="pz-code">{name}</code></td>
                                                        <td>{n}</td>
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                ) : (
                                    <p className="pz-muted">No se encontraron imágenes en subcarpetas (revisa extensiones y que no esté vacío).</p>
                                )}
                            </>
                        )}
                    </>
                )}
            </div>

            <div className="cf-training-surface">
                <div className="cf-training-eyebrow mb-3">Configuración · entrenar</div>
                <div className="cf-training-params mb-3">
                    <div>
                        <div className="cf-training-param__label">Steps</div>
                        <div className="cf-training-param__value">{trainSteps.toLocaleString()}</div>
                    </div>
                    <div>
                        <div className="cf-training-param__label">Rank</div>
                        <div className="cf-training-param__value">{trainRank} · SDXL</div>
                    </div>
                    <div>
                        <div className="cf-training-param__label">Network</div>
                        <div className="cf-training-param__value">LoRA</div>
                    </div>
                    <div>
                        <div className="cf-training-param__label">Trigger</div>
                        <div className="cf-training-param__value">{trainName || "—"}</div>
                    </div>
                </div>
                <span className="label mb-2">Preparar dataset + entrenar (puente)</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    <strong>Preparar</strong>: renombra subcarpetas sin prefijo Kohya a <code className="pz-code">50_nombre</code> y crea <code className="pz-code">.txt</code> por imagen (etiqueta base = nombre de carpeta).{" "}
                    <strong>Lanzar Kohya</strong> entrena en SDXL con Juggernaut (<code className="pz-code">sdxl_train_network.py</code>). Un LoRA de SD 1.5 no sirve en las fotos de este estudio. Al terminar, pulsa instalar para dejarlo en ComfyUI.
                </p>
                {kohyaStatus && (
                    <p className="text-xs mb-3 pz-muted">
                        Carpeta entrenamiento: <code className="pz-code">{kohyaStatus.default_entrenamiento_dir || kohyaStatus.datasets_dir}</code>
                        {kohyaStatus.entrenamiento_exists === false && (
                            <span className="block mt-1 g2-training__warn">Crea la carpeta entrenamiento o revisa GENESIS_DATASETS_DIR.</span>
                        )}
                        <span className="block mt-1">
                            Kohya SDXL: {kohyaStatus.sd_scripts_sdxl_configured ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>no encontrado</strong>}
                            {" · "}
                            Juggernaut: {kohyaStatus.sdxl_checkpoint_found ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>falta el checkpoint</strong>}
                            {" · "}
                            accelerate: {kohyaStatus.accelerate_found ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>no encontrado</strong>}
                        </span>
                        {kohyaStatus.output_dir ? (
                            <>
                                {" · "}Salida: <code className="pz-code">{kohyaStatus.output_dir}</code>
                            </>
                        ) : null}
                    </p>
                )}
                <div className="grid gap-3 mb-3" style={{ gridTemplateColumns: "1fr 1fr", maxWidth: 480 }}>
                    <div>
                        <span className="label text-xs">Nombre salida LoRA</span>
                        <input
                            className="input w-full mt-1"
                            value={trainName}
                            onChange={(e) => setTrainName(e.target.value)}
                            data-testid="training-output-name"
                        />
                    </div>
                    <div>
                        <span className="label text-xs">Pasos</span>
                        <input
                            type="number"
                            className="input w-full mt-1"
                            min={100}
                            max={50000}
                            value={trainSteps}
                            onChange={(e) => setTrainSteps(+e.target.value || 2000)}
                            data-testid="training-steps"
                        />
                    </div>
                </div>
                <label className="flex items-center gap-2 text-sm mb-3 cursor-pointer">
                    <input type="checkbox" checked={captionOverwrite} onChange={(e) => setCaptionOverwrite(e.target.checked)} />
                    Sobrescribir captions (.txt) existentes antes de entrenar (por defecto solo rellena huecos)
                </label>
                <div className="flex flex-wrap gap-2">
                    <button type="button" className="cf-training-btn-ghost" disabled={prepBusy} onClick={prepareDataset}>
                        <FolderInput size={14} className={prepBusy ? "animate-pulse" : ""} /> Preparar dataset
                    </button>
                    <button type="button" className="cf-training-btn-primary" disabled={trainBusy || !canTrain} onClick={launchKohya}>
                        <Play size={14} /> Lanzar Kohya SDXL
                    </button>
                    <button type="button" className="cf-training-btn-ghost" disabled={trainBusy} onClick={publishLora}>
                        Instalar último LoRA en ComfyUI
                    </button>
                </div>
                {lastTrain && (
                    <p className={`text-sm mt-3 ${lastTrain.ok ? "pz-muted" : "g2-training__warn"}`}>
                        {lastTrain.message}
                    </p>
                )}
            </div>

            <div className="cf-training-surface">
                <div className="cf-training-eyebrow mb-3"><Activity size={13} style={{ display: "inline", marginRight: "0.35rem" }} /> Curva esperada</div>
                <svg viewBox="0 0 600 120" className="cf-training-loss" aria-hidden="true">
                    <defs>
                        <linearGradient id="cf-training-lg" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="hsl(var(--lov-accent))" stopOpacity="0.35" />
                            <stop offset="100%" stopColor="hsl(var(--lov-accent))" stopOpacity="0" />
                        </linearGradient>
                    </defs>
                    <path d="M0 20 C 80 30, 160 60, 240 70 S 400 95, 600 105 L 600 120 L 0 120 Z" fill="url(#cf-training-lg)" />
                    <path d="M0 20 C 80 30, 160 60, 240 70 S 400 95, 600 105" fill="none" stroke="hsl(var(--lov-accent))" strokeWidth="1.5" />
                </svg>
            </div>

            <div className="cf-training-surface">
                <span className="cf-training-eyebrow mb-2">Repos que ya entrenan</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    Imagen (SD / SDXL / FLUX según rama): scripts oficiales y GUI. Vídeo (Wan, Hunyuan, etc.): <strong>musubi-tuner</strong> del ecosistema Kohya.
                </p>
                <div className="cf-training-links">
                    <a className="cf-training-btn-ghost" href={KOHYA_SCRIPTS} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> kohya-ss / sd-scripts
                    </a>
                    <a className="cf-training-btn-ghost" href={KOHYA_GUI} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> kohya_ss (GUI)
                    </a>
                    <a className="cf-training-btn-ghost" href={SD_SCRIPTS_DOCS} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Docs sd-scripts
                    </a>
                    <a className="cf-training-btn-ghost" href={MUSUBI_TUNER} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> musubi-tuner (vídeo)
                    </a>
                </div>
            </div>

            <div className="cf-training-surface">
                <span className="cf-training-eyebrow mb-2">LoRAs de edad</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    Hay <strong>LoRAs públicos</strong> para deslizar edad aparente. Descarga el <code className="pz-code">.safetensors</code>,
                    cópialo a <strong>loras</strong> de ComfyUI y elige el archivo arriba / en Crear.
                </p>
                <div className="cf-training-links">
                    <a className="cf-training-btn-ghost" href={AGE_LORA_HF} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Age_S (Hugging Face)
                    </a>
                    <a className="cf-training-btn-ghost" href={CIVITAI_AGE_SEARCH} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Civitai · age slider
                    </a>
                </div>
            </div>

            <p className="pz-muted text-sm">
                Resumen: <strong>entrenar</strong> → Kohya + «Lanzar» con <code className="pz-code">GENESIS_SD_SCRIPTS_DIR</code>; <strong>edad</strong> → LoRA slider; <strong>prompt</strong> → Personalizador.
            </p>
                </main>

                <aside className="cf-training-aside">
                    <div className="cf-training-surface">
                        <div className="cf-training-eyebrow mb-3">Resumen dataset</div>
                        <div className="cf-training-aside-row"><span>Imágenes</span><span>{data?.total_images ?? "—"}</span></div>
                        <div className="cf-training-aside-row"><span>Carpetas</span><span>{folders.length}</span></div>
                        <div className="cf-training-aside-row"><span>Steps</span><span>{trainSteps}</span></div>
                        <div className="cf-training-aside-row"><span>Salida</span><span>{trainName || "—"}</span></div>
                    </div>

                    <div className="cf-training-surface">
                        <div className="cf-training-eyebrow mb-3"><Cpu size={13} style={{ display: "inline", marginRight: "0.35rem", color: "hsl(152 60% 52%)" }} /> Motor</div>
                        {kohyaStatus ? (
                            <>
                                <div className="cf-training-aside-row"><span>sd-scripts</span><span>{kohyaStatus.sd_scripts_configured ? "OK" : "no config."}</span></div>
                                <div className="cf-training-aside-row"><span>accelerate</span><span>{kohyaStatus.accelerate_found ? "OK" : "no encontrado"}</span></div>
                                <div className="cf-training-aside-row"><span>Checkpoints</span><span>cada ~800 steps</span></div>
                            </>
                        ) : (
                            <p className="pz-muted">Comprobando motor…</p>
                        )}
                    </div>

                    <div className="cf-training-surface">
                        <div className="cf-training-eyebrow mb-3">Salida</div>
                        <div className="cf-training-output">
                            {kohyaStatus?.output_dir ? (
                                <>
                                    {kohyaStatus.output_dir}
                                    <br />
                                    <strong>{trainName.replace(/\s+/g, "_") || "genesis_lora"}.safetensors</strong>
                                </>
                            ) : (
                                "Define GENESIS_SD_SCRIPTS_DIR para ver ruta de salida."
                            )}
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    );
}
