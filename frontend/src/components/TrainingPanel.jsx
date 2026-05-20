import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
import { loadLoraPack, saveLoraPack } from "../lib/genesisLoraPack";
import {
    ExternalLink,
    Loader2,
    RefreshCw,
    Copy,
    GraduationCap,
    UserCircle,
    FolderInput,
    Play,
} from "lucide-react";
import ModelPicker from "./ModelPicker";

const KOHYA_SCRIPTS = "https://github.com/kohya-ss/sd-scripts";
const KOHYA_GUI = "https://github.com/bmaltais/kohya_ss";
const MUSUBI_TUNER = "https://github.com/kohya-ss/musubi-tuner";
const SD_SCRIPTS_DOCS = "https://sd-scripts.readthedocs.io/en/latest/introduction.html";
const AGE_LORA_HF = "https://huggingface.co/dmsnoa/Age_S";
const CIVITAI_AGE_SEARCH = "https://civitai.com/?query=age%20slider%20lora";

export default function TrainingPanel({ onError }) {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState(null);
    const [prepBusy, setPrepBusy] = useState(false);
    const [trainBusy, setTrainBusy] = useState(false);
    const [kohyaStatus, setKohyaStatus] = useState(null);
    const [trainName, setTrainName] = useState("mi_lora_genesis");
    const [trainSteps, setTrainSteps] = useState(2000);
    const [captionOverwrite, setCaptionOverwrite] = useState(false);
    const [lastTrain, setLastTrain] = useState(null);

    const [identityStrength, setIdentityStrength] = useState(1);
    const [ageLoraName, setAgeLoraName] = useState("");
    const [ageLoraStrength, setAgeLoraStrength] = useState(0);

    const load = useCallback(async () => {
        setLoading(true);
        try {
            const r = await api.get("/datasets/training-summary", { params: { path: "entrenamiento" } });
            setData(r.data);
        } catch (e) {
            onError?.(e?.response?.data?.detail || e.message || "No se pudo analizar el dataset");
            setData(null);
        } finally {
            setLoading(false);
        }
    }, [onError]);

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
                path: "entrenamiento",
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
                train_data_subpath: "entrenamiento",
                output_name: trainName.replace(/\s+/g, "_") || "genesis_lora",
                max_train_steps: trainSteps,
                pretrained_model_name_or_path: "runwayml/stable-diffusion-v1-5",
                network_dim: 16,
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

    const folders = data?.by_top_level_folder ? Object.entries(data.by_top_level_folder) : [];

    return (
        <div className="g2-training" data-testid="training-panel">
            {/* ── Hero band ──────────────────────────────────────────── */}
            <div className="studio-hero-band training-hero">
                <div className="studio-hero-band__img">
                    <img src="/examples/example_training.jpg" alt="Entrenar LoRA" loading="lazy" />
                </div>
                <div className="studio-hero-band__body">
                    <span className="studio-hero-band__eyebrow">Kohya · sd-scripts · GPU local</span>
                    <h2 className="studio-hero-band__title">Entrenar LoRA</h2>
                    <p className="studio-hero-band__desc">
                        Entrena un LoRA personalizado con tus propias imágenes usando Kohya / sd-scripts en tu GPU.
                        Génesis prepara las captions, organiza las carpetas y lanza el entrenamiento.
                        El LoRA resultante se usa directamente en generación de imagen y vídeo.
                    </p>
                    <div className="studio-steps studio-steps--row">
                        <div className="studio-step"><div className="studio-step__n">1</div><div className="studio-step__t">Sube tus fotos</div></div>
                        <div className="studio-step"><div className="studio-step__n">2</div><div className="studio-step__t">Prepara dataset</div></div>
                        <div className="studio-step"><div className="studio-step__n">3</div><div className="studio-step__t">Lanza Kohya</div></div>
                        <div className="studio-step"><div className="studio-step__n">4</div><div className="studio-step__t">Usa en generación</div></div>
                    </div>
                </div>
            </div>

            <div className="g2-training__card">
                <span className="label mb-2">Controles LoRA (edad + identidad)</span>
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

            <div className="g2-training__card">
                <div className="flex items-center justify-between gap-2 flex-wrap mb-3">
                    <span className="label">Resumen del dataset</span>
                    <button type="button" className="g2-btn g2-btn--ghost" onClick={load} disabled={loading} data-testid="training-refresh">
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

            <div className="g2-training__card">
                <span className="label mb-2">Preparar dataset + entrenar (puente)</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    <strong>Preparar</strong>: renombra subcarpetas sin prefijo Kohya a <code className="pz-code">50_nombre</code> y crea <code className="pz-code">.txt</code> por imagen (etiqueta base = nombre de carpeta).{" "}
                    <strong>Lanzar Kohya</strong> ejecuta primero el tagger (mismas reglas) y después <code className="pz-code">accelerate launch …/train_network.py</code> con <code className="pz-code">cwd</code> en tu sd-scripts. Requiere <code className="pz-code">GENESIS_SD_SCRIPTS_DIR</code> y <code className="pz-code">accelerate</code> (PATH o venv actual).
                </p>
                {kohyaStatus && (
                    <p className="text-xs mb-3 pz-muted">
                        Carpeta entrenamiento: <code className="pz-code">{kohyaStatus.default_entrenamiento_dir || kohyaStatus.datasets_dir}</code>
                        {kohyaStatus.entrenamiento_exists === false && (
                            <span className="block mt-1 g2-training__warn">Crea la carpeta entrenamiento o revisa GENESIS_DATASETS_DIR.</span>
                        )}
                        <span className="block mt-1">
                            sd-scripts: {kohyaStatus.sd_scripts_configured ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>no configurado</strong>}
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
                    <button type="button" className="g2-btn g2-btn--ghost" disabled={prepBusy} onClick={prepareDataset} data-testid="training-prepare">
                        <FolderInput size={14} className={prepBusy ? "animate-pulse" : ""} /> Preparar dataset
                    </button>
                    <button type="button" className="g2-btn g2-btn--primary" disabled={trainBusy || !kohyaStatus?.sd_scripts_configured || kohyaStatus?.accelerate_found === false} onClick={launchKohya} data-testid="training-launch">
                        <Play size={14} /> Lanzar Kohya (sd-scripts)
                    </button>
                </div>
                {lastTrain && (
                    <p className={`text-sm mt-3 ${lastTrain.ok ? "pz-muted" : "g2-training__warn"}`}>
                        {lastTrain.message}
                    </p>
                )}
            </div>

            <div className="g2-training__card">
                <span className="label mb-2">Repos que ya entrenan (no desde cero)</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    Imagen (SD / SDXL / FLUX según rama): scripts oficiales y GUI. Vídeo (Wan, Hunyuan, etc.): <strong>musubi-tuner</strong> del ecosistema Kohya.
                </p>
                <div className="g2-training__links">
                    <a className="g2-btn g2-btn--ghost" href={KOHYA_SCRIPTS} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> kohya-ss / sd-scripts
                    </a>
                    <a className="g2-btn g2-btn--ghost" href={KOHYA_GUI} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> kohya_ss (GUI)
                    </a>
                    <a className="g2-btn g2-btn--ghost" href={SD_SCRIPTS_DOCS} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Docs sd-scripts
                    </a>
                    <a className="g2-btn g2-btn--ghost" href={MUSUBI_TUNER} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> musubi-tuner (vídeo / Wan…)
                    </a>
                </div>
            </div>

            <div className="g2-training__card">
                <span className="label mb-2">Más joven / más viejo: LoRAs (además del prompt)</span>
                <p className="pz-muted mb-3" style={{ marginTop: 0 }}>
                    Hay <strong>LoRAs públicos</strong> para deslizar edad aparente. Descarga el <code className="pz-code">.safetensors</code>,
                    cópialo a <strong>loras</strong> de ComfyUI y elige el archivo arriba / en Crear.
                </p>
                <div className="g2-training__links">
                    <a className="g2-btn g2-btn--ghost" href={AGE_LORA_HF} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Age_S (Hugging Face)
                    </a>
                    <a className="g2-btn g2-btn--ghost" href={CIVITAI_AGE_SEARCH} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={14} /> Civitai · “age slider lora”
                    </a>
                </div>
            </div>

            <div className="g2-training__card">
                <span className="label mb-2">Pasos recomendados (manual fino)</span>
                <ol className="g2-training__steps">
                    <li>Para <strong>imagen</strong> usa <strong>Kohya sd-scripts</strong> o <strong>kohya_ss</strong>; para <strong>vídeo</strong> (Wan, etc.) mira <strong>musubi-tuner</strong>.</li>
                    <li>Usa la ruta copiada arriba como carpeta de imágenes del dataset.</li>
                    <li>Para captions automáticos avanzados (BLIP/WD14) sigue usando la GUI Kohya o un tagger externo; Génesis genera captions base desde el nombre de carpeta.</li>
                    <li>Entrena, copia el <code className="pz-code">.safetensors</code> a ComfyUI y genera con motor local.</li>
                </ol>
            </div>

            <p className="pz-muted text-sm">
                Resumen: <strong>entrenar</strong> → Kohya / musubi-tuner + opción «Lanzar» si defines <code className="pz-code">GENESIS_SD_SCRIPTS_DIR</code>; <strong>edad</strong> → LoRA slider + fuerza con signo en API; <strong>prompt</strong> → Personalizador + motor HF/Comfy.
            </p>
        </div>
    );
}
