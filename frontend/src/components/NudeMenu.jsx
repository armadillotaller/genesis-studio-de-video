import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../lib/api";
import { assignActLoras } from "./NudeLibrary";
import "./foto-lovable.css";

function isFastVideoLora(lora) {
    const n = `${lora?.filename || ""} ${lora?.label || ""}`.toLowerCase();
    if (n.includes("14b") || n.includes("a14b")) return false;
    return n.includes("5b") || n.includes("ti2v") || n.includes("turbo") || n.includes("lightx2v");
}

const TYPE_LABEL = {
    video_desnudo: "Desnudo",
    video_explicito: "Explícito",
    video_mejorar: "Mejorar",
    video_cuerpo: "Cuerpo",
    desnudo: "Desnudo",
    explicito: "Explícito",
    mejorar: "Mejorar piel",
    cuerpo: "Cuerpo",
    estilo: "Estilo",
};

const MODEL_SHORT = {
    lustify_v9: "Lustify",
    z_image_nsfw: "Z-Image",
    juggernaut_xl_v9: "Juggernaut",
    z_image_turbo: "Turbo",
    epicrealism: "Epic",
    realvis_xl: "RealVis",
    cocksxl: "CocksXL",
    wan22_ti2v_5b: "Rápido",
    wan22_i2v_14b_q4: "Nude 14B",
};

function shortLoraLabel(lora) {
    const does = String(lora?.does || "").split(".")[0].trim();
    if (does && !does.startsWith("el nombre no dice")) return does.slice(0, 36);
    return String(lora?.label || lora?.filename || "").replace(/\s*\([^)]*\)\s*$/, "").slice(0, 36);
}

function strengthId(value) {
    const n = Number(value);
    if (n <= 0.85) return "suave";
    if (n >= 1.1) return "fuerte";
    return "normal";
}

/**
 * Menú Nude: un modelo y solo las LoRAs de esa familia.
 * medium: "image" (SDXL / Z-Image) o "video" (Wan).
 */
export default function NudeMenu({
    medium = "image",
    modelId = "",
    loraName = "",
    loraStrength = 0.8,
    onModel,
    onLora,
    onStrength,
    videoEngines = null,
    listLoras = false,
}) {
    const [catalog, setCatalog] = useState(null);
    const [error, setError] = useState("");
    const [query, setQuery] = useState("");
    const [useId, setUseId] = useState("");
    const [shelf, setShelf] = useState("nude");
    const [moreActs, setMoreActs] = useState(false);
    const [installing, setInstalling] = useState(false);
    const didAutoModel = useRef(false);

    async function load() {
        try {
            const r = await api.get("/nude/catalog");
            setCatalog(r.data);
            setError("");
        } catch (err) {
            setError("No se pudo cargar el menú Nude.");
        }
    }

    useEffect(() => {
        load();
    }, []);

    useEffect(() => {
        if (!listLoras || modelId || !catalog) return;
        const available = medium === "video"
            ? (catalog.video_models || []).filter(
                (m) => !videoEngines || videoEngines.includes(m.video_engine || "wan5b"),
            )
            : [];
        const pick = available.find((m) => m.installed !== false) || available[0];
        if (pick) onModel?.(pick);
    }, [listLoras, modelId, catalog, medium, videoEngines]);

    useEffect(() => {
        if (didAutoModel.current || listLoras || modelId || medium === "video" || !catalog) return;
        const available = (catalog.image_models || []).filter(
            (m) => m.installed !== false || m.id === "z_image_turbo",
        );
        const pick = available.find((m) => m.id === "lustify_v9") || available[0];
        if (!pick) return;
        didAutoModel.current = true;
        onModel?.(pick);
    }, [catalog, modelId, listLoras, medium]);

    const models = medium === "video"
        ? (catalog?.video_models || []).filter(
            (m) => !videoEngines || videoEngines.includes(m.video_engine || "wan5b"),
        )
        : (catalog?.image_models || []);
    const selected = models.find((m) => m.id === modelId) || null;
    const family = selected?.family || "";
    const uses = medium === "video" ? (catalog?.video_uses || []) : (catalog?.image_uses || []);

    useEffect(() => {
        setUseId("");
        setQuery("");
    }, [modelId]);

    useEffect(() => {
        if (catalog?.z_image?.state !== "downloading") return undefined;
        const t = setInterval(load, 8000);
        return () => clearInterval(t);
    }, [catalog?.z_image?.state]);

    const groupedLoras = useMemo(() => {
        const all = catalog?.loras || [];
        const q = query.trim().toLowerCase();
        return uses
            .map((use) => ({
                ...use,
                items: all.filter((lora) => {
                    if (!family || !(lora.families || []).includes(family)) return false;
                    if (lora.use !== use.id) return false;
                    if (!q) return true;
                    return `${lora.label} ${lora.filename} ${lora.does || ""}`.toLowerCase().includes(q);
                }),
            }))
            .filter((use) => use.items.length > 0);
    }, [catalog, family, useId, query, uses]);
    const loras = useMemo(
        () => groupedLoras.flatMap((group) => group.items),
        [groupedLoras],
    );

    const typeOptions = useMemo(() => {
        const all = catalog?.loras || [];
        return uses
            .map((use) => ({
                ...use,
                count: all.filter((lora) => (lora.families || []).includes(family) && lora.use === use.id).length,
            }))
            .filter((use) => use.count > 0);
    }, [catalog, uses, family]);

    const listedFamily = family || (listLoras ? (models[0]?.family || "") : "");
    const listedGroups = useMemo(() => {
        if (!listLoras || !listedFamily) return [];
        const all = catalog?.loras || [];
        const q = query.trim().toLowerCase();
        return uses
            .map((use) => ({
                ...use,
                items: all.filter((lora) => {
                    if (!(lora.families || []).includes(listedFamily) || lora.use !== use.id) return false;
                    if (listedFamily === "wan14b" && isFastVideoLora(lora)) return false;
                    if (!q) return true;
                    return `${lora.label} ${lora.filename}`.toLowerCase().includes(q);
                }),
            }))
            .filter((use) => use.items.length > 0);
    }, [catalog, listLoras, listedFamily, query, uses]);
    const lockedVideoLoras = useMemo(() => {
        if (!listLoras || listedFamily !== "wan14b") return [];
        const q = query.trim().toLowerCase();
        return (catalog?.loras || []).filter((lora) => {
            const fams = lora.families || [];
            const video = fams.includes("wan") || fams.includes("wan14b");
            if (!video) return false;
            const blocked = fams.includes("wan") && !fams.includes("wan14b");
            if (!blocked && !isFastVideoLora(lora)) return false;
            if (!q) return true;
            return `${lora.label} ${lora.filename}`.toLowerCase().includes(q);
        });
    }, [catalog, listLoras, listedFamily, query]);
    async function prepareZImage() {
        setInstalling(true);
        try {
            await api.post("/nude/z-image/install");
            await load();
        } catch {
            setError("No se pudo empezar la descarga de Z-Image Turbo.");
        } finally {
            setInstalling(false);
        }
    }

    const zState = catalog?.z_image?.state;
    const showPrepare = selected?.id === "z_image_turbo" && zState !== "ready";
    const pool = listLoras ? listedGroups.flatMap((group) => group.items) : loras;
    const selectedLora = pool.find((lora) => lora.filename === loraName) || null;
    const activeType = selectedLora?.use || useId;
    const explicit = activeType === "explicito" || activeType === "video_explicito";
    const actPool = pool.filter((lora) => lora.use === "explicito" || lora.use === "video_explicito");
    const acts = assignActLoras(actPool);
    const typeChips = listLoras ? listedGroups : typeOptions;
    const typeLoras = pool.filter((lora) => lora.use === activeType && lora.use !== "explicito" && lora.use !== "video_explicito");

    function pickType(id) {
        setUseId(id);
        if (selectedLora && selectedLora.use !== id) onLora?.("");
        setShelf(id === "explicito" || id === "video_explicito" ? "acto" : "nude");
    }

    function pickLora(filename) {
        onLora?.(loraName === filename ? "" : filename);
    }

    return (
        <section className="cf-lib nude-menu" data-testid="nude-menu">
            <div className="cf-lib-rail" role="tablist" aria-label="Nude">
                {[
                    ["modelo", "Modelo"],
                    ["nude", "Nude"],
                    ["acto", "Acto"],
                ].map(([id, label]) => (
                    <button
                        key={id}
                        type="button"
                        role="tab"
                        data-active={shelf === id || undefined}
                        aria-selected={shelf === id}
                        onClick={() => setShelf(id)}
                    >
                        {label}
                    </button>
                ))}
            </div>
            <div className="cf-lib-main" data-testid={listLoras ? "nude-lora-list" : undefined}>
                {shelf === "modelo" && (
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">Modelo</div>
                        <div className="cf-lib-pills" data-testid="nude-model">
                            {models.map((model) => {
                                const blocked = model.installed === false && model.id !== "z_image_turbo";
                                return (
                                    <button
                                        key={model.id}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={modelId === model.id || undefined}
                                        disabled={blocked}
                                        title={blocked ? "No instalado" : model.hint}
                                        onClick={() => {
                                            if (blocked || model.id === modelId) return;
                                            didAutoModel.current = true;
                                            onModel?.(model);
                                        }}
                                    >
                                        {MODEL_SHORT[model.id] || model.label}
                                    </button>
                                );
                            })}
                        </div>
                        {selected?.hint && <p className="cf-lib-note">{selected.hint}</p>}
                        {showPrepare && (
                            <button
                                type="button"
                                className="cf-foto-chip"
                                data-testid="nude-zimage-prepare"
                                disabled={installing || zState === "downloading"}
                                onClick={prepareZImage}
                            >
                                {zState === "downloading" || installing ? "Descargando Z-Image…" : "Preparar Z-Image Turbo"}
                            </button>
                        )}
                    </div>
                )}

                {shelf === "nude" && (
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">Nude</div>
                        <div className="cf-lib-pills" data-testid="nude-type">
                            <button
                                type="button"
                                className="cf-foto-chip"
                                data-active={!loraName || undefined}
                                data-testid="nude-lora-none"
                                onClick={() => onLora?.("")}
                            >
                                Sin LoRA
                            </button>
                            {typeChips.map((type) => (
                                <button
                                    key={type.id}
                                    type="button"
                                    className="cf-foto-chip"
                                    data-active={activeType === type.id || undefined}
                                    data-testid={`nude-type-${type.id}`}
                                    onClick={() => pickType(type.id)}
                                >
                                    {TYPE_LABEL[type.id] || type.label}
                                </button>
                            ))}
                        </div>
                        {(typeChips.find((type) => type.id === activeType)?.hint) && (
                            <p className="cf-lib-note">{typeChips.find((type) => type.id === activeType).hint}</p>
                        )}
                        {explicit && <p className="cf-lib-note">El acto está en la pestaña Acto.</p>}
                        {!explicit && activeType && (
                            <div className="cf-lib-pills">
                                {typeLoras.map((lora) => (
                                    <button
                                        key={lora.filename}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={loraName === lora.filename || undefined}
                                        data-testid="nude-lora-option"
                                        title={lora.filename}
                                        onClick={() => pickLora(lora.filename)}
                                    >
                                        {shortLoraLabel(lora)}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {shelf === "acto" && (
                    <div data-testid="nude-lora">
                        {!explicit && (
                            <p className="cf-lib-note">El acto solo se abre con Explícito.</p>
                        )}
                        {explicit && ["Boca", "Postura", "Escena"].map((group) => (
                            <div key={group} className="cf-lib-group">
                                <div className="cf-lib-group__label">{group}</div>
                                <div className="cf-lib-pills">
                                    {[
                                        ["Boca", [["profunda", "Profunda"], ["mamada", "Mamada"], ["cara", "En la cara"], ["paja", "Paja"]]],
                                        ["Postura", [["encima", "Encima"], ["misionero", "Misionero"], ["detras", "Por detrás"], ["anal", "Anal"]]],
                                        ["Escena", [["trio", "Trío"], ["come", "Come el coño"], ["corrida", "Corrida"]]],
                                    ].find((row) => row[0] === group)[1].map(([id, label]) => {
                                        const lora = acts.byChip[id];
                                        return (
                                            <button
                                                key={id}
                                                type="button"
                                                className="cf-foto-chip"
                                                data-active={!!lora && loraName === lora.filename || undefined}
                                                disabled={!lora}
                                                data-testid="nude-lora-option"
                                                title={lora ? shortLoraLabel(lora) : "No hay un LoRA de este acto"}
                                                onClick={() => lora && pickLora(lora.filename)}
                                            >
                                                {label}
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>
                        ))}
                        {explicit && acts.rest.length > 0 && (
                            <button type="button" className="cf-lib-more" onClick={() => setMoreActs((open) => !open)}>
                                {moreActs ? "Ocultar otros actos" : `Otros actos (${acts.rest.length})`}
                            </button>
                        )}
                        {explicit && moreActs && (
                            <div className="cf-lib-pills">
                                {acts.rest.map((lora) => (
                                    <button
                                        key={lora.filename}
                                        type="button"
                                        className="cf-foto-chip"
                                        data-active={loraName === lora.filename || undefined}
                                        data-testid="nude-lora-option"
                                        onClick={() => pickLora(lora.filename)}
                                    >
                                        {shortLoraLabel(lora)}
                                    </button>
                                ))}
                            </div>
                        )}
                        <input
                            className="input text-xs w-full"
                            placeholder="Buscar…"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            data-testid="nude-lora-search"
                            style={{ marginTop: 8 }}
                        />
                    </div>
                )}

                {loraName && (
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">Fuerza</div>
                        <div className="cf-lib-pills" data-testid="nude-lora-strength">
                            {[
                                ["suave", "Suave", 0.7],
                                ["normal", "Normal", 1],
                                ["fuerte", "Fuerte", 1.2],
                            ].map(([id, label, value]) => (
                                <button
                                    key={id}
                                    type="button"
                                    className="cf-foto-chip"
                                    data-active={strengthId(loraStrength) === id || undefined}
                                    onClick={() => onStrength?.(value)}
                                >
                                    {label}
                                </button>
                            ))}
                        </div>
                    </div>
                )}

                {lockedVideoLoras.length > 0 && (
                    <div data-testid="nude-lora-locked">
                        <div className="cf-lib-group__label">No se pueden marcar aquí</div>
                        <p className="cf-lib-note">Son del modelo Rápido. En este vídeo no actúan.</p>
                    </div>
                )}
                {!listLoras && medium === "video" && (catalog?.video_loras_wrong_model || []).length > 0 && (
                    <details className="cf-lib-file" data-testid="nude-video-wrong-model">
                        <summary>{catalog.video_loras_wrong_model.length} LoRA de otro modelo</summary>
                        <span>Son de Wan 14B. Con el modelo rápido no hacen efecto.</span>
                    </details>
                )}
                {error && <p className="cf-lib-note cf-lib-note--err">{error}</p>}
            </div>
        </section>
    );
}
