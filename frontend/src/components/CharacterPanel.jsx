import { useCallback, useEffect, useMemo, useState } from "react";
import { api, absUrl, formatAxiosDetail } from "../lib/api";
import { clearFileInput, filesFromInput, photoDropProps } from "../lib/photoDrop";
import { useResourcePoll } from "../lib/useResourcePoll";
import { saveLoraPack } from "../lib/genesisLoraPack";
import {
    BookOpen,
    Brush,
    Clock,
    FolderOpen,
    GraduationCap,
    Image as ImageIcon,
    Loader2,
    Play,
    Plus,
    RefreshCw,
    Search,
    Sparkles,
    Trash2,
    Upload,
    Users,
    Video,
    Wand2,
    X,
} from "lucide-react";
import CharacterDatasetPrepPanel from "./CharacterDatasetPrepPanel";
import CharacterIdentityWizard from "./CharacterIdentityWizard";
import EmptyState from "./studio/EmptyState";
import ExampleStrip from "./studio/ExampleStrip";
import { CHARACTER_EXAMPLES, MODULE_HERO } from "../lib/moduleExamples";
import "./characters-lovable.css";

const CHAR_HERO_ART = MODULE_HERO.characters || "/assets/photo/photo/example_foto.jpg";

const STATUS_LABEL = {
    solo_referencias: "Solo referencias",
    dataset_preparado: "Dataset preparado",
    entrenando: "Entrenando",
    lora_listo: "LoRA listo",
    error: "Error",
    archivado: "Archivado",
};

const TYPES = [
    { id: "person", label: "Persona" },
    { id: "animal", label: "Animal" },
    { id: "cartoon", label: "Caricatura / dibujo animado" },
    { id: "creature", label: "Criatura" },
    { id: "object", label: "Objeto / producto visual" },
];

/**
 * Módulo Personajes: ficha maestra + dataset + fase Kohya + biblioteca.
 * initialAppView: char_lib | char_create | lora_train (desde App / sidebar).
 */
export function CharactersWorkshop({
    initialAppView = "char_lib",
    onError,
    onCreated,
    onUseInVideo,
    onUseInImage,
    onNavigateView,
}) {
    const [main, setMain] = useState(() =>
        initialAppView === "char_create" ? "create" : initialAppView === "lora_train" ? "train" : "library",
    );
    const [sub, setSub] = useState("ficha");
    const [list, setList] = useState([]);
    const [libQuery, setLibQuery] = useState("");
    const visibleList = useMemo(() => {
        const q = libQuery.trim().toLowerCase();
        if (!q) return list;
        return list.filter((c) => `${c.name || ""} ${c.description || ""}`.toLowerCase().includes(q));
    }, [list, libQuery]);
    const [loadingList, setLoadingList] = useState(true);
    const [selectedId, setSelectedId] = useState(null);
    const [detail, setDetail] = useState(null);
    const [loadingDetail, setLoadingDetail] = useState(false);

    const [createName, setCreateName] = useState("");
    const [createType, setCreateType] = useState("person");
    const [createTrigger, setCreateTrigger] = useState("");
    const [createNotesPhys, setCreateNotesPhys] = useState("");
    const [createNotesStyle, setCreateNotesStyle] = useState("");
    const [createPhotos, setCreatePhotos] = useState([]);
    const [createBusy, setCreateBusy] = useState(false);

    const [importPath, setImportPath] = useState("");
    const [importBusy, setImportBusy] = useState(false);
    const [repeat, setRepeat] = useState(50);
    const [prepBusy, setPrepBusy] = useState(false);
    const [trainBusy, setTrainBusy] = useState(false);
    const [regBusy, setRegBusy] = useState(false);
    const [kohyaStatus, setKohyaStatus] = useState(null);
    const [trainMeta, setTrainMeta] = useState(null);
    const [trainStatus, setTrainStatus] = useState(null);
    const [trainSteps, setTrainSteps] = useState(2000);
    const [outName, setOutName] = useState("");

    useEffect(() => {
        if (initialAppView === "char_create") setMain("create");
        else if (initialAppView === "lora_train") setMain("train");
        else setMain("library");
    }, [initialAppView]);

    const refreshList = useCallback(async () => {
        setLoadingList(true);
        try {
            const r = await api.get("/characters");
            setList(r.data);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setLoadingList(false);
        }
    }, [onError]);

    useEffect(() => {
        refreshList();
    }, [refreshList]);

    const loadDetail = useCallback(
        async (id) => {
            if (!id) {
                setDetail(null);
                return;
            }
            setLoadingDetail(true);
            try {
                const r = await api.get(`/characters/${id}`);
                setDetail(r.data);
                if (!outName && r.data?.character_slug) setOutName(`lora_${r.data.character_slug}`);
            } catch (e) {
                onError?.(formatAxiosDetail(e));
            } finally {
                setLoadingDetail(false);
            }
        },
        [onError, outName],
    );

    useEffect(() => {
        if (selectedId) loadDetail(selectedId);
    }, [selectedId, loadDetail]);

    useEffect(() => {
        api.get("/training/kohya-status")
            .then((r) => setKohyaStatus(r.data))
            .catch(() => setKohyaStatus(null));
    }, []);

    useResourcePoll(
        main === "train" && selectedId && detail?.status === "entrenando"
            ? `/characters/${selectedId}/training-status`
            : null,
        {
            enabled: main === "train" && Boolean(selectedId) && detail?.status === "entrenando",
            intervalMs: 3000,
            isTerminal: (data) => !data.process_running && Boolean(data.newest_output_safetensors),
            onUpdate: (data) => {
                setTrainStatus(data);
                if (!data.process_running && data.newest_output_safetensors) {
                    loadDetail(selectedId);
                }
            },
        },
    );

    async function handleCreatePhotos(input) {
        const files = filesFromInput(input);
        clearFileInput(input);
        if (!files.length) return;
        setCreateBusy(true);
        try {
            const results = await Promise.all(
                files.map(async (f) => {
                    const fd = new FormData();
                    fd.append("file", f);
                    const r = await api.post("/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
                    return { url: r.data.url, name: f.name };
                }),
            );
            setCreatePhotos((prev) => [...prev, ...results]);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setCreateBusy(false);
        }
    }

    async function saveNewCharacter() {
        const name = createName.trim();
        if (!name) {
            onError?.("Indica un nombre para la ficha.");
            return;
        }
        setCreateBusy(true);
        try {
            const r = await api.post("/characters", {
                name,
                character_type: createType,
                trigger_word: createTrigger.trim(),
                notes_physical: createNotesPhys.trim(),
                notes_style: createNotesStyle.trim(),
                image_urls: createPhotos.map((p) => p.url),
            });
            onError?.(null);
            setSelectedId(r.data.id);
            setDetail(r.data);
            setCreateName("");
            setCreateTrigger("");
            setCreateNotesPhys("");
            setCreateNotesStyle("");
            setCreatePhotos([]);
            setCreateType("person");
            setOutName(`lora_${r.data.character_slug}`);
            await refreshList();
            setMain("detail");
            setSub("ficha");
            onCreated?.(r.data);
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setCreateBusy(false);
        }
    }

    async function patchFicha(patch) {
        if (!selectedId) return;
        try {
            const r = await api.patch(`/characters/${selectedId}`, patch);
            setDetail(r.data);
            onError?.(null);
            await refreshList();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }

    async function doImport() {
        if (!selectedId || !importPath.trim()) {
            onError?.("Escribe la ruta local de la carpeta a importar.");
            return;
        }
        setImportBusy(true);
        try {
            await api.post(`/characters/${selectedId}/import-folder`, { source_path: importPath.trim() });
            onError?.(null);
            setImportPath("");
            await loadDetail(selectedId);
            await refreshList();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setImportBusy(false);
        }
    }

    async function uploadToCharacter(input) {
        const files = filesFromInput(input);
        clearFileInput(input);
        if (!selectedId || !files.length) return;
        const fd = new FormData();
        files.forEach((f) => fd.append("files", f));
        setImportBusy(true);
        try {
            await api.post(`/characters/${selectedId}/upload-images`, fd, {
                headers: { "Content-Type": "multipart/form-data" },
            });
            onError?.(null);
            await loadDetail(selectedId);
            await refreshList();
        } catch (err) {
            onError?.(formatAxiosDetail(err));
        } finally {
            setImportBusy(false);
        }
    }

    async function syncAllRawToSelected() {
        if (!selectedId) return;
        setPrepBusy(true);
        try {
            await api.post(`/characters/${selectedId}/sync-selection`, { use_all_raw: true });
            await loadDetail(selectedId);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setPrepBusy(false);
        }
    }

    async function prepareDs() {
        if (!selectedId) return;
        setPrepBusy(true);
        try {
            await api.post(`/characters/${selectedId}/prepare-dataset`, {
                repeat,
                overwrite_captions: false,
            });
            onError?.(null);
            await loadDetail(selectedId);
            await refreshList();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setPrepBusy(false);
        }
    }

    async function launchTrain() {
        if (!selectedId) return;
        setTrainBusy(true);
        setTrainMeta(null);
        setTrainStatus(null);
        try {
            const r = await api.post(`/characters/${selectedId}/train-lora`, {
                output_name: outName.replace(/\s+/g, "_") || undefined,
                max_train_steps: trainSteps,
                model_family: "sdxl",
                network_dim: 32,
                network_alpha: 16,
                pretrained_model_name_or_path: "",
                run_caption_first: true,
                caption_overwrite: false,
            });
            setTrainMeta(r.data);
            onError?.(null);
            await loadDetail(selectedId);
            const st = await api.get(`/characters/${selectedId}/training-status`);
            setTrainStatus(st.data);
        } catch (e) {
            onError?.(formatAxiosDetail(e));
            await loadDetail(selectedId);
        } finally {
            setTrainBusy(false);
        }
    }

    async function refreshTrainStatus() {
        if (!selectedId) return;
        try {
            const st = await api.get(`/characters/${selectedId}/training-status`);
            setTrainStatus(st.data);
        } catch {
            /* ignore */
        }
    }

    async function registerLora() {
        if (!selectedId) return;
        setRegBusy(true);
        try {
            await api.post(`/characters/${selectedId}/register-lora`, { safetensors_name: "" });
            onError?.(null);
            await loadDetail(selectedId);
            await refreshList();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        } finally {
            setRegBusy(false);
        }
    }

    async function delCharacter(id) {
        if (!window.confirm("¿Eliminar esta ficha y su carpeta de dataset?")) return;
        try {
            await api.delete(`/characters/${id}`);
            if (selectedId === id) {
                setSelectedId(null);
                setDetail(null);
                setMain("library");
            }
            await refreshList();
        } catch (e) {
            onError?.(formatAxiosDetail(e));
        }
    }

    function activateLoraPack() {
        if (!detail?.lora_library_filename) return;
        saveLoraPack({ identityStrength: 1, loraName: detail.lora_library_filename });
    }

    const mainNavHighlight = main === "detail" ? "library" : main;

    const wizardActiveStep = useMemo(() => {
        if (main === "create") return "identity";
        if (main === "refs" || (main === "detail" && sub === "dataset")) return "refs";
        if (main === "detail" && sub === "train") return "train";
        if (main === "train") return "train";
        return "identity";
    }, [main, sub]);

    function handleWizardStep(key) {
        if (key === "identity") {
            setMain("create");
            onNavigateView?.("char_create");
            return;
        }
        if (key === "refs") {
            if (selectedId) {
                setMain("detail");
                setSub("dataset");
            } else {
                setMain("refs");
            }
            return;
        }
        if (key === "dataset") {
            if (selectedId) {
                setMain("detail");
                setSub("dataset");
            } else {
                setMain("create");
                onNavigateView?.("char_create");
            }
            return;
        }
        if (key === "train") {
            if (selectedId) {
                setMain("detail");
                setSub("train");
            } else {
                setMain("train");
                onNavigateView?.("lora_train");
            }
        }
    }

    function openAgeMirrorForCharacter(charId) {
        try {
            sessionStorage.setItem("genesis_age_mirror_character_id", charId);
        } catch {
            /* ignore */
        }
        onNavigateView?.("char_evolution");
    }

    const charStats = useMemo(() => {
        const trained = list.filter((c) => c.status === "lora_listo").length;
        const refs = list.reduce((n, c) => n + (c.image_urls?.length || 0), 0);
        const queue = list.filter((c) => c.status === "entrenando").length;
        return { total: list.length, trained, refs, queue };
    }, [list]);

    const mainTabs = useMemo(
        () => [
            { id: "library", label: "Biblioteca", legacy: "char_lib" },
            { id: "create", label: "Crear personaje", legacy: "char_create" },
            { id: "train", label: "Entrenar LoRA", legacy: "lora_train" },
            { id: "refs", label: "Datasets / referencias", legacy: null },
        ],
        [],
    );

    const subTabs = useMemo(
        () => [
            { id: "ficha", label: "Ficha", icon: Users },
            { id: "dataset", label: "Fotos y dataset", icon: FolderOpen },
            { id: "train", label: "Entrenar LoRA", icon: GraduationCap },
            { id: "history", label: "Historial", icon: BookOpen },
        ],
        [],
    );

    return (
        <div className="cf-characters-lov char-workshop" data-testid="characters-workshop">
            <section className="cf-char-hero">
                <div className="cf-char-hero__inner">
                    <div className="cf-char-hero__copy">
                        <span className="cf-char-hero__eyebrow">
                            <Users size={11} /> Personajes · Taller
                        </span>
                        <h1 className="cf-char-hero__title">
                            Biblioteca de <em>personajes</em>.
                        </h1>
                        <p className="cf-char-hero__sub">
                            Cada personaje vive como ficha, dataset y LoRA entrenado. Crea, entrena y reutiliza
                            identidades coherentes en foto, vídeo e ilustración.
                        </p>
                        <div className="cf-char-hero__actions">
                            <button
                                type="button"
                                className="cf-char-btn-primary"
                                onClick={() => { setMain("create"); onNavigateView?.("char_create"); }}
                            >
                                <Plus size={14} /> Nuevo personaje
                            </button>
                        </div>
                    </div>
                    <div className="cf-char-hero__art" aria-hidden="true">
                        <img src={CHAR_HERO_ART} alt="" />
                        <span className="cf-char-hero__halo" />
                    </div>
                </div>
            </section>

            <CharacterIdentityWizard activeStep={wizardActiveStep} onStep={handleWizardStep} />

            <div className="cf-char-stats">
                <div className="cf-char-stat"><div className="cf-char-stat__n">{charStats.total}</div><div className="cf-char-stat__l">Personajes</div></div>
                <div className="cf-char-stat"><div className="cf-char-stat__n">{charStats.trained}</div><div className="cf-char-stat__l">Entrenados</div></div>
                <div className="cf-char-stat"><div className="cf-char-stat__n">{charStats.refs}</div><div className="cf-char-stat__l">Refs totales</div></div>
                <div className="cf-char-stat"><div className="cf-char-stat__n">{charStats.queue}</div><div className="cf-char-stat__l">En cola</div></div>
            </div>

            {main === "library" && (
                <div className="cf-char-toolbar">
                    <button type="button" className="cf-char-toolbar__accent" onClick={() => { setMain("create"); onNavigateView?.("char_create"); }}>
                        <Plus size={14} /> Nuevo personaje
                    </button>
                    <label className="cf-char-toolbar__search-placeholder" title="Busca por nombre o descripción">
                        <Search size={13} style={{ color: "hsl(var(--lov-muted))" }} />
                        <input
                            type="search"
                            value={libQuery}
                            onChange={(e) => setLibQuery(e.target.value)}
                            placeholder="Buscar personaje"
                            data-testid="char-search"
                            style={{ border: 0, background: "transparent", outline: "none", fontSize: 12, minWidth: 140, color: "inherit" }}
                        />
                    </label>
                </div>
            )}

            <header className="char-workshop__head">
                <h2 className="char-workshop__title">Personajes</h2>
                <p className="char-workshop__sub">
                    La ficha es el archivo maestro: referencias, dataset y LoRA viven en la misma entidad. El entrenamiento Kohya es una fase dentro de la ficha.
                </p>
                <nav className="char-workshop__mainnav" role="tablist">
                    {mainTabs.map((t) => (
                        <button
                            key={t.id}
                            type="button"
                            role="tab"
                            className={`char-workshop__tab${mainNavHighlight === t.id ? " char-workshop__tab--on" : ""}`}
                            onClick={() => {
                                setMain(t.id);
                                if (["library", "create", "train", "refs"].includes(t.id)) setSelectedId(null);
                                if (t.legacy) onNavigateView?.(t.legacy);
                            }}
                        >
                            {t.label}
                        </button>
                    ))}
                </nav>
            </header>

            {main === "library" && (
                <section className="char-workshop__section">
                    {loadingList ? (
                        <Loader2 className="animate-spin" />
                    ) : !list.length ? (
                        <EmptyState
                            icon={Users}
                            imageSrc={MODULE_HERO.characters}
                            imageAlt="Ejemplo de personaje"
                            title="Crea tu primer personaje"
                            description="Una ficha reúne referencias, dataset de entrenamiento y LoRA. Úsala en Crear Fotografía e Imagen → Vídeo para mantener identidad visual coherente."
                            steps={[
                                "Sube 10–30 referencias del personaje",
                                "Prepara dataset y entrena LoRA (opcional)",
                                "Genera foto o vídeo con la misma identidad",
                            ]}
                            actions={
                                <>
                                    <button type="button" className="g2-btn g2-btn--primary" onClick={() => { setMain("create"); onNavigateView?.("char_create"); }}>
                                        Crear personaje
                                    </button>
                                    <button type="button" className="g2-btn g2-btn--ghost" onClick={() => setMain("refs")}>
                                        Importar referencias
                                    </button>
                                    <button type="button" className="g2-btn g2-btn--ghost" onClick={() => { setMain("train"); onNavigateView?.("lora_train"); }}>
                                        <GraduationCap size={14} /> Entrenar LoRA
                                    </button>
                                </>
                            }
                        >
                            <ExampleStrip items={CHARACTER_EXAMPLES} />
                        </EmptyState>
                    ) : (
                        <div className="char-lib-grid">
                            <button
                                type="button"
                                className="cf-char-create-tile"
                                onClick={() => { setMain("create"); onNavigateView?.("char_create"); }}
                            >
                                <span className="cf-char-create-tile__icon"><Plus size={22} strokeWidth={1.5} /></span>
                                <span className="cf-char-create-tile__title">Nuevo personaje</span>
                                <span className="cf-char-create-tile__sub">Sube referencias, etiqueta y entrena un LoRA propio.</span>
                            </button>
                            {visibleList.map((c) => (
                                <button
                                    key={c.id}
                                    type="button"
                                    className={`char-card char-card--btn${selectedId === c.id ? " char-card--active" : ""}`}
                                    onClick={() => {
                                        setSelectedId(c.id);
                                        setMain("detail");
                                        setSub("ficha");
                                        onNavigateView?.("char_lib");
                                    }}
                                >
                                    <div className="char-card__photos">
                                        {(c.image_urls || []).length > 0 ? (
                                            <img src={absUrl(c.image_urls[0])} alt="" className="char-card__photo" />
                                        ) : (
                                            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%" }}>
                                                <Users size={32} style={{ color: "hsl(var(--lov-muted))" }} />
                                            </div>
                                        )}
                                        {c.status === "lora_listo" && (
                                            <span style={{ position: "absolute", top: 8, left: 8, display: "inline-flex", alignItems: "center", gap: 4, padding: "3px 8px", borderRadius: 999, background: "hsl(var(--lov-bg) / 0.7)", fontSize: 10, color: "hsl(var(--lov-accent))" }}>
                                                <Sparkles size={11} /> LoRA
                                            </span>
                                        )}
                                    </div>
                                    <div className="char-card__name">{c.name}</div>
                                    <div className="char-card__sub">{STATUS_LABEL[c.status] || c.status} · {(c.image_urls || []).length} refs</div>
                                </button>
                            ))}
                        </div>
                    )}
                </section>
            )}

            {main === "create" && (
                <section className="char-workshop__section char-panel">
                    <div className="char-panel__field">
                        <div className="label">Nombre de la ficha</div>
                        <input className="input mt-1" value={createName} onChange={(e) => setCreateName(e.target.value)} />
                    </div>
                    <div className="char-panel__field">
                        <div className="label">Tipo</div>
                        <select className="select mt-1" value={createType} onChange={(e) => setCreateType(e.target.value)}>
                            {TYPES.map((t) => (
                                <option key={t.id} value={t.id}>
                                    {t.label}
                                </option>
                            ))}
                        </select>
                    </div>
                    <div className="char-panel__field">
                        <div className="label">Trigger principal (para captions / LoRA)</div>
                        <input
                            className="input mt-1"
                            placeholder="ej: mi_personaje_oc"
                            value={createTrigger}
                            onChange={(e) => setCreateTrigger(e.target.value)}
                        />
                    </div>
                    <div className="char-panel__field">
                        <div className="label">Notas físicas (rasgos, ropa…)</div>
                        <textarea className="textarea mt-1" rows={2} value={createNotesPhys} onChange={(e) => setCreateNotesPhys(e.target.value)} />
                    </div>
                    <div className="char-panel__field">
                        <div className="label">Notas de estilo</div>
                        <textarea className="textarea mt-1" rows={2} value={createNotesStyle} onChange={(e) => setCreateNotesStyle(e.target.value)} />
                    </div>
                    <div className="char-panel__field">
                        <div className="label">Fotos (opcional al crear; puedes añadir después en la ficha)</div>
                        <div
                            className="char-photo-grid mt-2"
                            title="Arrastra fotos aquí o elige archivos"
                            {...photoDropProps({
                                disabled: createBusy,
                                onFiles: handleCreatePhotos,
                                onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                            })}
                        >
                            {createPhotos.map((p, i) => (
                                <div key={i} className="char-photo-thumb">
                                    <img src={absUrl(p.url)} alt={p.name} />
                                    <button type="button" className="char-photo-thumb__del" onClick={() => setCreatePhotos((prev) => prev.filter((_, k) => k !== i))}>
                                        <X size={12} />
                                    </button>
                                </div>
                            ))}
                            <label className="char-photo-add">
                                <Upload size={20} style={{ color: "var(--text-muted)" }} />
                                <span>{createBusy ? "Subiendo…" : "Arrastra o elige"}</span>
                                <input type="file" accept="image/*" multiple className="hidden" onChange={handleCreatePhotos} />
                            </label>
                        </div>
                    </div>
                    <button type="button" className="btn btn-primary w-full mt-3" disabled={createBusy || !createName.trim()} onClick={saveNewCharacter}>
                        {createBusy ? "Guardando…" : "Crear ficha de personaje"}
                    </button>
                </section>
            )}

            {main === "refs" && (
                <section className="char-workshop__section char-workshop__panel space-y-3">
                    <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                        Cada <strong>ficha</strong> tiene su carpeta de dataset (raw, selected, captions, train). Abre un personaje en{" "}
                        <strong>Biblioteca</strong> y entra en <strong>Fotos y dataset</strong> para importar referencias, preparar captions y generar el árbol Kohya.
                    </p>
                    <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                        El <strong>LoRA</strong> es un resultado técnico ligado a la ficha: al terminar el entrenamiento, regístralo en la biblioteca Génesis desde la misma ficha.
                    </p>
                    <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => {
                            setMain("library");
                            setSelectedId(null);
                            onNavigateView?.("char_lib");
                        }}
                    >
                        Ir a biblioteca
                    </button>
                </section>
            )}

            {main === "detail" && selectedId && (
                <section className="char-workshop__section">
                    <button type="button" className="g2-btn g2-btn--ghost mb-3" onClick={() => { setMain("library"); setSelectedId(null); onNavigateView?.("char_lib"); }}>
                        ← Biblioteca
                    </button>
                    {loadingDetail || !detail ? (
                        <Loader2 className="animate-spin" />
                    ) : (
                        <>
                            <div className="char-workshop__ficha-head">
                                <h3 className="char-workshop__ficha-title">{detail.name}</h3>
                                <span className="char-workshop__badge">{STATUS_LABEL[detail.status] || detail.status}</span>
                            </div>
                            <nav className="char-workshop__subnav">
                                {subTabs.map((t) => {
                                    const Icon = t.icon;
                                    return (
                                        <button
                                            key={t.id}
                                            type="button"
                                            className={`char-workshop__subtab${sub === t.id ? " char-workshop__subtab--on" : ""}`}
                                            onClick={() => setSub(t.id)}
                                        >
                                            <Icon size={14} /> {t.label}
                                        </button>
                                    );
                                })}
                            </nav>

                            {sub === "ficha" && (
                                <div className="char-workshop__panel space-y-3">
                                    <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                                        Slug dataset: <code className="pz-code">{detail.character_slug}</code> · Carpeta:{" "}
                                        <code className="pz-code">{detail.dataset_root_abs}</code>
                                    </p>
                                    <div>
                                        <div className="label">Trigger</div>
                                        <input className="input mt-1" defaultValue={detail.trigger_word} key={detail.trigger_word} id="ficha-trigger" />
                                    </div>
                                    <div>
                                        <div className="label">Notas físicas</div>
                                        <textarea className="textarea mt-1" rows={2} defaultValue={detail.notes_physical} key={detail.notes_physical} id="ficha-phys" />
                                    </div>
                                    <div>
                                        <div className="label">Notas de estilo</div>
                                        <textarea className="textarea mt-1" rows={2} defaultValue={detail.notes_style} key={detail.notes_style} id="ficha-style" />
                                    </div>
                                    <button
                                        type="button"
                                        className="btn btn-primary"
                                        onClick={() => {
                                            const tw = document.getElementById("ficha-trigger")?.value ?? "";
                                            const np = document.getElementById("ficha-phys")?.value ?? "";
                                            const ns = document.getElementById("ficha-style")?.value ?? "";
                                            patchFicha({ trigger_word: tw, notes_physical: np, notes_style: ns });
                                        }}
                                    >
                                        Guardar ficha
                                    </button>
                                    <div className="flex flex-wrap gap-2 mt-4">
                                        <button type="button" className="btn btn-ghost" onClick={() => onUseInVideo?.(detail)}>
                                            <Video size={14} /> Usar en vídeo
                                        </button>
                                        <button type="button" className="btn btn-primary" onClick={() => onUseInImage?.(detail)}>
                                            <ImageIcon size={14} /> Generar con este personaje
                                        </button>
                                        <button type="button" className="btn btn-primary" onClick={() => openAgeMirrorForCharacter(detail.id)}>
                                            <Clock size={14} /> Espejo de edad
                                        </button>
                                        <button type="button" className="btn btn-ghost" onClick={() => { activateLoraPack(); onNavigateView?.("sculptor"); }}>
                                            <Brush size={14} /> Escultor (LoRA)
                                        </button>
                                        {detail.lora_library_filename && (
                                            <button type="button" className="btn btn-ghost" onClick={activateLoraPack}>
                                                <Wand2 size={14} /> Activar LoRA en pack
                                            </button>
                                        )}
                                        <button type="button" className="btn btn-ghost text-red-600" onClick={() => delCharacter(detail.id)}>
                                            <Trash2 size={14} /> Eliminar ficha
                                        </button>
                                    </div>
                                </div>
                            )}

                            {sub === "dataset" && (
                                <div className="char-workshop__panel space-y-3">
                                    <CharacterDatasetPrepPanel
                                        characterId={detail.id}
                                        triggerWord={detail.trigger_word || detail.character_slug}
                                        onError={onError}
                                        onDone={() => loadDetail(detail.id)}
                                    />
                                    <hr style={{ borderColor: "var(--border)", margin: "1rem 0" }} />
                                    <p>
                                        Raw: <strong>{detail.raw_image_count}</strong> · Selected: <strong>{detail.selected_image_count}</strong> · Train listo:{" "}
                                        <strong>{detail.train_ready ? "sí" : "no"}</strong>
                                    </p>
                                    <div>
                                        <div className="label">Importar carpeta local (solo copia imágenes; no borra el origen)</div>
                                        <div className="flex gap-2 mt-1">
                                            <input
                                                className="input flex-1 font-mono text-xs"
                                                placeholder="D:\ruta\carpeta_fotos"
                                                value={importPath}
                                                onChange={(e) => setImportPath(e.target.value)}
                                            />
                                            <button type="button" className="btn btn-primary" disabled={importBusy} onClick={doImport}>
                                                {importBusy ? "…" : "Importar"}
                                            </button>
                                        </div>
                                    </div>
                                    <div
                                        title="Arrastra fotos aquí o elige archivos"
                                        {...photoDropProps({
                                            disabled: importBusy || !selectedId,
                                            onFiles: uploadToCharacter,
                                            onReject: () => onError?.("Suelta fotografías (JPG, PNG o WebP)."),
                                        })}
                                    >
                                        <div className="label">Subir imágenes a raw/</div>
                                        <label className="btn btn-ghost mt-1 cursor-pointer">
                                            <Upload size={14} /> Elegir o arrastrar
                                            <input type="file" accept="image/*" multiple className="hidden" onChange={uploadToCharacter} />
                                        </label>
                                    </div>
                                    <button type="button" className="btn btn-ghost" disabled={prepBusy} onClick={syncAllRawToSelected}>
                                        Copiar todo raw → selected
                                    </button>
                                    <div>
                                        <div className="label">Repeats Kohya (carpeta N_trigger)</div>
                                        <input type="number" className="input mt-1 w-32" min={1} max={999} value={repeat} onChange={(e) => setRepeat(+e.target.value || 50)} />
                                    </div>
                                    <button type="button" className="btn btn-primary" disabled={prepBusy} onClick={prepareDs}>
                                        {prepBusy ? "Preparando…" : "Preparar dataset (train/ + captions)"}
                                    </button>
                                </div>
                            )}

                            {sub === "train" && (
                                <div className="char-workshop__panel space-y-3">
                                    {kohyaStatus && (
                                        <div className="text-sm p-3 rounded border" style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}>
                                            <div>
                                                Kohya SDXL: {kohyaStatus.sd_scripts_sdxl_configured ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>No encontrado</strong>}
                                            </div>
                                            <div>
                                                Juggernaut: {kohyaStatus.sdxl_checkpoint_found ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>Falta el checkpoint</strong>}
                                            </div>
                                            <div>
                                                accelerate: {kohyaStatus.accelerate_found ? <strong style={{ color: "var(--ok)" }}>OK</strong> : <strong style={{ color: "var(--err)" }}>No encontrado</strong>}
                                            </div>
                                        </div>
                                    )}
                                    <div>
                                        <div className="label">Nombre salida LoRA</div>
                                        <input className="input mt-1 font-mono text-sm" value={outName} onChange={(e) => setOutName(e.target.value)} />
                                    </div>
                                    <div>
                                        <div className="label">Pasos</div>
                                        <input type="number" className="input mt-1 w-40" value={trainSteps} min={100} onChange={(e) => setTrainSteps(+e.target.value || 2000)} />
                                    </div>
                                    <button
                                        type="button"
                                        className="btn btn-primary"
                                        disabled={trainBusy || !kohyaStatus?.sd_scripts_sdxl_configured || !kohyaStatus?.sdxl_checkpoint_found || kohyaStatus?.accelerate_found === false}
                                        onClick={launchTrain}
                                    >
                                        <Play size={14} /> Lanzar Kohya (esta ficha)
                                    </button>
                                    {trainMeta?.pid && (
                                        <p className="text-sm text-green-600">
                                            PID {trainMeta.pid} · Log: <code className="text-xs">{trainMeta.log_path}</code>
                                        </p>
                                    )}
                                    <button type="button" className="btn btn-ghost" onClick={refreshTrainStatus}>
                                        <RefreshCw size={14} /> Refrescar estado / log
                                    </button>
                                    {trainStatus && (
                                        <pre className="text-xs p-2 rounded overflow-auto max-h-48" style={{ background: "#111", color: "#ddd" }}>
                                            {trainStatus.log_tail || "(sin log aún)"}
                                        </pre>
                                    )}
                                    <button type="button" className="btn btn-primary mt-2" disabled={regBusy} onClick={registerLora}>
                                        {regBusy ? "…" : "Registrar LoRA en biblioteca Génesis"}
                                    </button>
                                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                                        Copia el .safetensors a <code>backend/data/loras/library/characters/</code> y crea el sidecar <code>.genesis.json</code>.
                                    </p>
                                </div>
                            )}

                            {sub === "history" && (
                                <div className="char-workshop__panel">
                                    <pre className="text-xs overflow-auto max-h-96 p-2 rounded" style={{ background: "var(--surface-2)" }}>
                                        {JSON.stringify(detail.training_versions || [], null, 2)}
                                    </pre>
                                </div>
                            )}
                        </>
                    )}
                </section>
            )}

            {main === "train" && !selectedId && (
                <section className="char-workshop__section">
                    <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                        Elige una ficha en <strong>Biblioteca</strong> y entra en <strong>Entrenar LoRA</strong> dentro de la ficha. Aquí el entrenamiento siempre está ligado al personaje.
                    </p>
                    <button type="button" className="btn btn-primary mt-2" onClick={() => { setMain("library"); setSelectedId(null); onNavigateView?.("char_lib"); }}>
                        Ir a biblioteca
                    </button>
                </section>
            )}
        </div>
    );
}

export default CharactersWorkshop;

/** Compatibilidad: la app puede seguir importando estos nombres; redirigen al taller unificado. */
export function CharacterCreatePanel({ onCreated, onError, onNavigateView }) {
    return <CharactersWorkshop initialAppView="char_create" onCreated={onCreated} onError={onError} onNavigateView={onNavigateView} />;
}

export function CharacterLibPanel({ onUseInVideo, onUseInImage, onError, onNavigateView }) {
    return (
        <CharactersWorkshop
            initialAppView="char_lib"
            onError={onError}
            onUseInVideo={onUseInVideo}
            onUseInImage={onUseInImage}
            onNavigateView={onNavigateView}
        />
    );
}
