import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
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
                            Prepara el dataset y lanza un entrenamiento Kohya. La memoria del personaje queda fijada
                            para futuras generaciones — coherente en foto, vídeo e ilustración.
                        </p>
                        <div className="cf-training-hero__actions">
                            <button
                                type="button"
                                className="cf-training-btn-primary"
                                disabled={trainBusy || !kohyaStatus?.sd_scripts_configured || kohyaStatus?.accelerate_found === false}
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
                        <div className="cf-training-param__value">16</div>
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
                    <button type="button" className="cf-training-btn-ghost" disabled={prepBusy} onClick={prepareDataset}>
                        <FolderInput size={14} className={prepBusy ? "animate-pulse" : ""} /> Preparar dataset
                    </button>
                    <button type="button" className="cf-training-btn-primary" disabled={trainBusy || !kohyaStatus?.sd_scripts_configured || kohyaStatus?.accelerate_found === false} onClick={launchKohya}>
                        <Play size={14} /> Lanzar Kohya (sd-scripts)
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
