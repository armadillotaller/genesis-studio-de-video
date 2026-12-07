import { useEffect, useMemo, useRef, useState } from "react";
import { Box, Crop, Heart, PersonStanding, Users } from "lucide-react";
import { api } from "../lib/api";

const SHELVES = [
    { id: "modelo", label: "Modelo", Icon: Box },
    { id: "nude", label: "Nude", Icon: Heart },
    { id: "cuerpo", label: "Cuerpo", Icon: PersonStanding },
    { id: "acto", label: "Acto", Icon: Users },
    { id: "marco", label: "Marco", Icon: Crop },
];

const MODEL_SHORT = {
    lustify_v9: "Lustify",
    z_image_nsfw: "Z-Image",
    juggernaut_xl_v9: "Juggernaut",
    z_image_turbo: "Turbo",
    epicrealism: "Epic",
    realvis_xl: "RealVis",
    cocksxl: "CocksXL",
};

const NUDE_TYPES = [
    { id: "desnudo", label: "Desnudo" },
    { id: "explicito", label: "Explícito" },
    { id: "mejorar", label: "Mejorar piel" },
];

/** Lo más concreto primero: «profunda» no puede caer dentro de «mamada». */
const ACT_CHIPS = [
    { group: "Boca", id: "profunda", label: "Profunda", keys: ["deepthroat", "deep throat"] },
    { group: "Boca", id: "mamada", label: "Mamada", keys: ["blowjob", "fellatio", "bbcblow", "bbc blow"] },
    { group: "Boca", id: "cara", label: "En la cara", keys: ["facial", "on_her_face", "penis on face"] },
    { group: "Boca", id: "paja", label: "Paja", keys: ["handjob"] },
    { group: "Postura", id: "encima", label: "Encima", keys: ["reverse cowgirl", "cowgirl", "riding"] },
    { group: "Postura", id: "misionero", label: "Misionero", keys: ["missionary"] },
    { group: "Postura", id: "detras", label: "Por detrás", keys: ["doggy"] },
    { group: "Postura", id: "anal", label: "Anal", keys: ["side anal", "anal"] },
    { group: "Escena", id: "trio", label: "Trío", keys: ["threesome", "gangbang", "gang bang", "gang_bang"] },
    { group: "Escena", id: "come", label: "Come el coño", keys: ["cunnilingus", "facesit"] },
    { group: "Escena", id: "corrida", label: "Corrida", keys: ["creampie"] },
];

const BODY_ROWS = [
    {
        id: "pecho",
        label: "Pecho",
        options: [
            { id: "pecho-s", label: "Pequeño", phrase: "small breasts" },
            { id: "pecho-m", label: "Mediano", phrase: "medium breasts" },
            { id: "pecho-l", label: "Grande", phrase: "large breasts" },
            { id: "pecho-xl", label: "Enorme", phrase: "huge breasts" },
        ],
    },
    {
        id: "pezones",
        label: "Pezones",
        options: [
            { id: "pez-n", label: "Normales", phrase: "natural nipples" },
            { id: "pez-g", label: "Grandes", phrase: "large nipples" },
            { id: "pez-xl", label: "Muy marcados", phrase: "very large puffy nipples" },
        ],
    },
    {
        id: "culo",
        label: "Culo",
        options: [
            { id: "culo-m", label: "Medio", phrase: "medium ass" },
            { id: "culo-g", label: "Grande", phrase: "large ass" },
            { id: "culo-a", label: "Atlético", phrase: "athletic ass" },
        ],
    },
    {
        id: "vulva",
        label: "Vulva",
        options: [
            { id: "vul-n", label: "Natural", phrase: "natural vulva" },
            { id: "vul-p", label: "Prominente", phrase: "prominent vulva" },
            { id: "vul-xl", label: "Muy marcada", phrase: "very prominent vulva" },
        ],
    },
    {
        id: "piel",
        label: "Piel",
        options: [
            { id: "piel-c", label: "Clara", phrase: "pale skin" },
            { id: "piel-m", label: "Morena", phrase: "tan skin" },
            { id: "piel-b", label: "Bronceada", phrase: "bronzed skin" },
        ],
    },
];

const LIGHTS = [
    { id: "luz-calida", label: "Cálida", phrase: "warm light" },
    { id: "luz-ventana", label: "Ventana", phrase: "window light" },
    { id: "luz-noche", label: "Noche", phrase: "low night light" },
    { id: "luz-estudio", label: "Estudio", phrase: "studio lighting" },
];

const PLACES = [
    { id: "sit-cama", label: "Cama", phrase: "on a bed" },
    { id: "sit-ducha", label: "Ducha", phrase: "in the shower" },
    { id: "sit-sofa", label: "Sofá", phrase: "on a sofa" },
    { id: "sit-fuera", label: "Fuera", phrase: "outdoors" },
];

const FRAMES = [
    { id: "portrait", label: "Retrato" },
    { id: "medium_shot", label: "Medio" },
    { id: "full_body", label: "Entero" },
    { id: "landscape", label: "Escena" },
];

const STRENGTHS = [
    { id: "suave", label: "Suave", value: 0.7 },
    { id: "normal", label: "Normal", value: 1 },
    { id: "fuerte", label: "Fuerte", value: 1.2 },
];

function partsOf(text) {
    return String(text || "").split(",").map((part) => part.trim()).filter(Boolean);
}

function hasPhrase(text, phrase) {
    const needle = phrase.toLowerCase();
    return partsOf(text).some((part) => part.toLowerCase() === needle);
}

/** Una sola pastilla por fila. Quita las hermanas y enciende o apaga la elegida. */
export function togglePhrase(text, phrase, siblings) {
    const ban = new Set(siblings.map((item) => item.toLowerCase()));
    const kept = partsOf(text).filter((part) => !ban.has(part.toLowerCase()));
    if (!hasPhrase(text, phrase)) kept.push(phrase);
    return kept.join(", ");
}

function appendPhrase(text, phrase) {
    const clean = phrase.trim();
    if (!clean || hasPhrase(text, clean)) return text;
    const kept = partsOf(text);
    kept.push(clean);
    return kept.join(", ");
}

function loraHaystack(lora) {
    return `${lora?.filename || ""} ${lora?.does || ""} ${lora?.label || ""}`.toLowerCase();
}

export function assignActLoras(loras) {
    const used = new Set();
    const byChip = {};
    for (const chip of ACT_CHIPS) {
        const hit = loras.find((lora) => (
            !used.has(lora.filename)
            && chip.keys.some((key) => loraHaystack(lora).includes(key))
        ));
        if (!hit) continue;
        used.add(hit.filename);
        byChip[chip.id] = hit;
    }
    return {
        byChip,
        rest: loras.filter((lora) => !used.has(lora.filename)),
    };
}

function shortLoraLabel(lora) {
    const does = String(lora?.does || "").split(".")[0].trim();
    if (does && !does.startsWith("el nombre no dice")) return does.slice(0, 36);
    return String(lora?.label || lora?.filename || "")
        .replace(/\s*\([^)]*\)\s*$/, "")
        .slice(0, 36);
}

function strengthId(value) {
    const n = Number(value);
    if (n <= 0.85) return "suave";
    if (n >= 1.1) return "fuerte";
    return "normal";
}

function Pill({ active, disabled, title, testId, onClick, children }) {
    return (
        <button
            type="button"
            className="cf-foto-chip"
            data-active={active || undefined}
            data-testid={testId}
            disabled={disabled}
            title={title}
            aria-pressed={!!active}
            onClick={onClick}
        >
            {children}
        </button>
    );
}

function PlusPhrase({ onAdd, testId }) {
    const [open, setOpen] = useState(false);
    const [text, setText] = useState("");
    if (!open) {
        return (
            <button
                type="button"
                className="cf-lib-plus"
                data-testid={testId}
                title="Añadir una palabra a la frase"
                onClick={() => setOpen(true)}
            >
                +
            </button>
        );
    }
    return (
        <form
            className="cf-lib-plus-form"
            onSubmit={(event) => {
                event.preventDefault();
                const next = text.trim();
                if (next) onAdd(next);
                setText("");
                setOpen(false);
            }}
        >
            <input
                autoFocus
                value={text}
                placeholder="Una palabra"
                onChange={(event) => setText(event.target.value)}
                onBlur={() => {
                    if (!text.trim()) setOpen(false);
                }}
            />
        </form>
    );
}

function PhraseRow({ label, options, value, onChange, onAddWord }) {
    const phrases = options.map((option) => option.phrase);
    return (
        <div className="cf-lib-group">
            <div className="cf-lib-group__label">{label}</div>
            <div className="cf-lib-pills">
                {options.map((option) => (
                    <Pill
                        key={option.id}
                        active={hasPhrase(value, option.phrase)}
                        testId={`nude-phrase-${option.id}`}
                        onClick={() => onChange(togglePhrase(value, option.phrase, phrases))}
                    >
                        {option.label}
                    </Pill>
                ))}
                <PlusPhrase
                    testId={`nude-plus-${label}`}
                    onAdd={(phrase) => onAddWord(phrase)}
                />
            </div>
        </div>
    );
}

export default function NudeLibrary({
    modelId = "",
    loraName = "",
    loraStrength = 1,
    narrative = "",
    onNarrative,
    tags = "",
    onTags,
    narrativeRef = null,
    onImprove,
    improving = false,
    styleTabs = [],
    stylePreset = "",
    onStyle,
    compositionHint = "",
    onComposition,
    aspect = "1:1",
    aspectOptions = [],
    onAspect,
    outputCount = 1,
    countOptions = [],
    onOutputCount,
    onLoadFace,
    onModel,
    onLora,
    onStrength,
}) {
    const [catalog, setCatalog] = useState(null);
    const [error, setError] = useState("");
    const [shelf, setShelf] = useState("nude");
    const [useId, setUseId] = useState("explicito");
    const [moreActs, setMoreActs] = useState(false);
    const [installing, setInstalling] = useState(false);
    const didAutoModel = useRef(false);

    async function load() {
        try {
            const response = await api.get("/nude/catalog");
            setCatalog(response.data);
            setError("");
        } catch {
            setError("No se pudo cargar la biblioteca.");
        }
    }

    useEffect(() => {
        load();
    }, []);

    useEffect(() => {
        if (didAutoModel.current || modelId || !catalog) return;
        const available = (catalog.image_models || []).filter(
            (model) => model.installed !== false || model.id === "z_image_turbo",
        );
        const pick = available.find((model) => model.id === "lustify_v9") || available[0];
        if (!pick) return;
        didAutoModel.current = true;
        onModel?.(pick);
    }, [catalog, modelId, onModel]);

    const models = catalog?.image_models || [];
    const selectedModel = models.find((model) => model.id === modelId) || null;
    const family = selectedModel?.family || "";
    const familyLoras = useMemo(() => {
        if (!family) return [];
        return (catalog?.loras || []).filter((lora) => (lora.families || []).includes(family));
    }, [catalog, family]);
    const selectedLora = familyLoras.find((lora) => lora.filename === loraName)
        || (catalog?.loras || []).find((lora) => lora.filename === loraName)
        || null;
    const activeType = ["desnudo", "explicito", "mejorar", "estilo", "cuerpo"].includes(selectedLora?.use)
        ? selectedLora.use
        : useId;
    const explicito = activeType === "explicito";

    const actLoras = useMemo(
        () => familyLoras.filter((lora) => lora.use === "explicito"),
        [familyLoras],
    );
    const acts = useMemo(() => assignActLoras(actLoras), [actLoras]);
    const typeLoras = useMemo(
        () => familyLoras.filter((lora) => lora.use === activeType && activeType !== "explicito" && activeType !== "cuerpo"),
        [familyLoras, activeType],
    );
    const bodyLoras = useMemo(
        () => familyLoras.filter((lora) => lora.use === "cuerpo"),
        [familyLoras],
    );
    const estiloCount = familyLoras.filter((lora) => lora.use === "estilo").length;

    function pickModel(model) {
        if (!model || model.id === modelId) return;
        didAutoModel.current = true;
        onModel?.(model);
        setUseId("explicito");
        setShelf("nude");
    }

    function pickType(id) {
        setUseId(id);
        if (selectedLora && selectedLora.use !== id) onLora?.("");
        setShelf(id === "explicito" ? "acto" : "nude");
    }

    function pickLora(filename) {
        onLora?.(loraName === filename ? "" : filename);
    }

    const zState = catalog?.z_image?.state;
    const showPrepare = selectedModel?.id === "z_image_turbo" && zState !== "ready";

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

    const armed = selectedLora ? shortLoraLabel(selectedLora) : (explicito ? "Sin acto" : "Sin LoRA");

    return (
        <section className="cf-lib" data-testid="nude-library">
            <div className="cf-lib-rail" role="tablist" aria-label="Biblioteca">
                {SHELVES.map(({ id, label, Icon }) => (
                    <button
                        key={id}
                        type="button"
                        role="tab"
                        aria-selected={shelf === id}
                        data-active={shelf === id || undefined}
                        data-testid={`nude-shelf-${id}`}
                        title={id === "acto" && !explicito ? "Primero elige Explícito" : label}
                        onClick={() => setShelf(id)}
                    >
                        <Icon size={16} />
                        {label}
                    </button>
                ))}
            </div>

            <div className="cf-lib-main">
                {onLoadFace && (
                    <button type="button" className="cf-lib-face" onClick={onLoadFace}>
                        Cargar cara
                    </button>
                )}

                <div className="cf-lib-frase">
                    <div className="cf-lib-frase__head">
                        <span>Frase</span>
                        {onImprove && (
                            <button
                                type="button"
                                className="cf-foto-chip"
                                data-testid="foto-improve-prompt"
                                title="Reescribe el prompt con Gemma 4 E4B uncensored (Ollama local)"
                                disabled={!narrative.trim() || improving}
                                onClick={onImprove}
                            >
                                {improving ? "Mejorando…" : "Ayúdame con el prompt"}
                            </button>
                        )}
                    </div>
                    <textarea
                        ref={narrativeRef}
                        className="cf-foto-composer__textarea cf-prompt-hero"
                        rows={3}
                        placeholder="Opcional. Las pastillas hacen la foto. Si escribes, ese texto la corrige."
                        value={narrative}
                        onChange={(event) => onNarrative?.(event.target.value)}
                        data-testid="foto-narrative"
                    />
                </div>

                <div className="cf-lib-card">
                    <div className="cf-lib-card__title">Biblioteca</div>
                    {error && <p className="cf-lib-note cf-lib-note--err">{error}</p>}
                    {!catalog && !error && <p className="cf-lib-note">Cargando…</p>}

                    {shelf === "modelo" && (
                        <>
                            <div className="cf-lib-group">
                                <div className="cf-lib-group__label">Modelo</div>
                                <div className="cf-lib-pills">
                                    {models.map((model) => {
                                        const blocked = model.installed === false && model.id !== "z_image_turbo";
                                        return (
                                            <Pill
                                                key={model.id}
                                                active={modelId === model.id}
                                                disabled={blocked}
                                                title={blocked ? "No instalado" : model.hint}
                                                testId={`nude-model-${model.id}`}
                                                onClick={() => pickModel(model)}
                                            >
                                                {MODEL_SHORT[model.id] || model.label}
                                            </Pill>
                                        );
                                    })}
                                </div>
                            </div>
                            {selectedModel?.hint && <p className="cf-lib-note">{selectedModel.hint}</p>}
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
                        </>
                    )}

                    {shelf === "nude" && (
                        <>
                            <div className="cf-lib-group">
                                <div className="cf-lib-group__label">Nude</div>
                                <div className="cf-lib-pills">
                                    {NUDE_TYPES.map((type) => (
                                        <Pill
                                            key={type.id}
                                            active={activeType === type.id}
                                            testId={`nude-type-${type.id}`}
                                            onClick={() => pickType(type.id)}
                                        >
                                            {type.label}
                                        </Pill>
                                    ))}
                                    {estiloCount > 0 && (
                                        <Pill
                                            active={activeType === "estilo"}
                                            testId="nude-type-estilo"
                                            onClick={() => pickType("estilo")}
                                        >
                                            Estilo
                                        </Pill>
                                    )}
                                </div>
                            </div>
                            {activeType === "explicito" && (
                                <p className="cf-lib-note">El acto está en la barra, en Acto. Aquí solo decides que la foto es explícita.</p>
                            )}
                            {activeType !== "explicito" && activeType !== "cuerpo" && (
                                <div className="cf-lib-group">
                                    <div className="cf-lib-group__label">
                                        {activeType === "mejorar" ? "Piel y detalle" : activeType === "estilo" ? "Estilo" : "Desnudo"}
                                    </div>
                                    {typeLoras.length === 0 ? (
                                        <p className="cf-lib-note">
                                            {family ? "No hay LoRAs de este tipo para el modelo." : "Primero elige el modelo."}
                                        </p>
                                    ) : (
                                        <div className="cf-lib-pills">
                                            {typeLoras.map((lora) => (
                                                <Pill
                                                    key={lora.filename}
                                                    active={loraName === lora.filename}
                                                    title={lora.filename}
                                                    testId="nude-lora-option"
                                                    onClick={() => pickLora(lora.filename)}
                                                >
                                                    {shortLoraLabel(lora)}
                                                </Pill>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </>
                    )}

                    {shelf === "cuerpo" && (
                        <>
                            {BODY_ROWS.map((row) => (
                                <PhraseRow
                                    key={row.id}
                                    label={row.label}
                                    options={row.options}
                                    value={tags}
                                    onChange={onTags}
                                    onAddWord={(phrase) => onNarrative?.(appendPhrase(narrative, phrase))}
                                />
                            ))}
                            {bodyLoras.length > 0 && (
                                <div className="cf-lib-group">
                                    <div className="cf-lib-group__label">LoRA de cuerpo</div>
                                    <p className="cf-lib-note">Sustituye al acto. Las tallas de arriba se quedan en la frase.</p>
                                    <div className="cf-lib-pills">
                                        {bodyLoras.map((lora) => (
                                            <Pill
                                                key={lora.filename}
                                                active={loraName === lora.filename}
                                                title={lora.filename}
                                                testId="nude-body-lora"
                                                onClick={() => {
                                                    setUseId("cuerpo");
                                                    pickLora(lora.filename);
                                                }}
                                            >
                                                {shortLoraLabel(lora)}
                                            </Pill>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </>
                    )}

                    {shelf === "acto" && (
                        <>
                            {!explicito && (
                                <div className="cf-lib-group">
                                    <p className="cf-lib-note">El acto solo se abre con Explícito. Desnudo y explícito no se mezclan.</p>
                                    <Pill testId="nude-type-explicito" onClick={() => pickType("explicito")}>
                                        Explícito
                                    </Pill>
                                </div>
                            )}
                            {explicito && !family && (
                                <p className="cf-lib-note">Primero elige el modelo.</p>
                            )}
                            {explicito && family && ["Boca", "Postura", "Escena"].map((group) => {
                                const chips = ACT_CHIPS.filter((chip) => chip.group === group);
                                return (
                                    <div key={group} className="cf-lib-group">
                                        <div className="cf-lib-group__label">{group}</div>
                                        <div className="cf-lib-pills">
                                            {chips.map((chip) => {
                                                const lora = acts.byChip[chip.id];
                                                return (
                                                    <Pill
                                                        key={chip.id}
                                                        active={!!lora && loraName === lora.filename}
                                                        disabled={!lora}
                                                        title={lora ? shortLoraLabel(lora) : "No hay un LoRA de este acto para el modelo"}
                                                        testId={`nude-act-${chip.id}`}
                                                        onClick={() => lora && pickLora(lora.filename)}
                                                    >
                                                        {chip.label}
                                                    </Pill>
                                                );
                                            })}
                                            {group === "Boca" && (
                                                <PlusPhrase
                                                    testId="nude-plus-acto"
                                                    onAdd={(phrase) => onNarrative?.(appendPhrase(narrative, phrase))}
                                                />
                                            )}
                                        </div>
                                    </div>
                                );
                            })}
                            {explicito && acts.rest.length > 0 && (
                                <div className="cf-lib-group">
                                    <button
                                        type="button"
                                        className="cf-lib-more"
                                        onClick={() => setMoreActs((open) => !open)}
                                    >
                                        {moreActs ? "Ocultar otros actos" : `Otros actos (${acts.rest.length})`}
                                    </button>
                                    {moreActs && (
                                        <div className="cf-lib-pills">
                                            {acts.rest.map((lora) => (
                                                <Pill
                                                    key={lora.filename}
                                                    active={loraName === lora.filename}
                                                    title={lora.filename}
                                                    testId="nude-lora-option"
                                                    onClick={() => pickLora(lora.filename)}
                                                >
                                                    {shortLoraLabel(lora)}
                                                </Pill>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </>
                    )}

                    {shelf === "marco" && (
                        <>
                            <div className="cf-lib-group">
                                <div className="cf-lib-group__label">Encuadre</div>
                                <div className="cf-lib-pills">
                                    {FRAMES.map((frame) => (
                                        <Pill
                                            key={frame.id}
                                            active={compositionHint === frame.id}
                                            testId={`nude-frame-${frame.id}`}
                                            onClick={() => onComposition?.(compositionHint === frame.id ? "" : frame.id)}
                                        >
                                            {frame.label}
                                        </Pill>
                                    ))}
                                </div>
                            </div>
                            <PhraseRow
                                label="Luz"
                                options={LIGHTS}
                                value={tags}
                                onChange={onTags}
                                onAddWord={(phrase) => onNarrative?.(appendPhrase(narrative, phrase))}
                            />
                            <PhraseRow
                                label="Sitio"
                                options={PLACES}
                                value={tags}
                                onChange={onTags}
                                onAddWord={(phrase) => onNarrative?.(appendPhrase(narrative, phrase))}
                            />
                            {styleTabs.length > 0 && (
                                <div className="cf-lib-group">
                                    <div className="cf-lib-group__label">Estilo</div>
                                    <div className="cf-lib-pills">
                                        {styleTabs.map((tab) => (
                                            <Pill
                                                key={tab.label}
                                                active={stylePreset === tab.preset}
                                                onClick={() => onStyle?.(tab)}
                                            >
                                                {tab.label}
                                            </Pill>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </>
                    )}

                    {loraName && (
                        <div className="cf-lib-group">
                            <div className="cf-lib-group__label">Fuerza · {armed}</div>
                            <div className="cf-lib-pills" data-testid="nude-lora-strength">
                                {STRENGTHS.map((item) => (
                                    <Pill
                                        key={item.id}
                                        active={strengthId(loraStrength) === item.id}
                                        title={item.id === "suave" ? "La frase puede ganar" : item.id === "fuerte" ? "El LoRA aplasta la frase" : "El LoRA hace el acto y la frase el sitio"}
                                        onClick={() => onStrength?.(item.value)}
                                    >
                                        {item.label}
                                    </Pill>
                                ))}
                            </div>
                            <details className="cf-lib-file">
                                <summary>Archivo</summary>
                                <span>{loraName}</span>
                            </details>
                        </div>
                    )}
                </div>

                <div className="cf-lib-foot">
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">Formato</div>
                        <div className="cf-lib-pills">
                            {aspectOptions.map((item) => (
                                <Pill
                                    key={item.id}
                                    active={aspect === item.id}
                                    onClick={() => onAspect?.(item.id)}
                                >
                                    {item.label}
                                </Pill>
                            ))}
                        </div>
                    </div>
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">Fotos</div>
                        <div className="cf-lib-pills">
                            {countOptions.map((count) => (
                                <Pill
                                    key={count}
                                    active={outputCount === count}
                                    onClick={() => onOutputCount?.(count)}
                                >
                                    {count}
                                </Pill>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
}
