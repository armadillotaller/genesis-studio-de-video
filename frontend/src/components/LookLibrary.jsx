import { useEffect, useState } from "react";
import { api } from "../lib/api";

/** La puerta de Crear Fotografía. Una pastilla es un patrón, no un archivo. */
export const LOOKS = [
    { group: "Fotografía", id: "foto", label: "Realista", kind: "foto", preset: "", hint: "Foto real. La frase pone la escena." },
    { group: "Fotografía", id: "cine", label: "Cine", kind: "foto", preset: "cinematic", hint: "Plano de cine, color graduado." },
    { group: "Fotografía", id: "bn", label: "Blanco y negro", kind: "foto", preset: "bw", colorMode: "bw", hint: "Foto en blanco y negro." },
    { group: "Fotografía", id: "vintage", label: "Vintage", kind: "foto", preset: "vintage", hint: "Película vieja, grano y calor." },
    { group: "Fotografía", id: "fine", label: "Fine art", kind: "foto", preset: "fine_art", hint: "Retrato de estudio." },
    { group: "Ilustración", id: "oleo", label: "Óleo realista", kind: "draw", preset: "paint_oil_realism", hint: "Pintura realista, no una foto." },
    { group: "Ilustración", id: "acuarela", label: "Acuarela", kind: "draw", preset: "paint_watercolor_classic", hint: "Agua y papel." },
    { group: "Ilustración", id: "lapiz", label: "Lápiz", kind: "draw", preset: "pencil", period: "dibujo", hint: "Trazo de lápiz." },
    { group: "Ilustración", id: "carbon", label: "Carboncillo", kind: "draw", preset: "charcoal", period: "dibujo", hint: "Dibujo a carboncillo." },
    { group: "Ilustración", id: "grabado", label: "Grabado", kind: "draw", preset: "engraving", period: "grabado", hint: "Estampa a buril." },
    { group: "Ilustración", id: "tinta", label: "Tinta", kind: "draw", preset: "ink_blue", hint: "Tinta azul." },
    { group: "Ilustración", id: "medieval", label: "Medieval", kind: "draw", preset: "paint_tempera_medieval", period: "medieval", hint: "Manuscrito y temple." },
    { group: "Ilustración", id: "nordico", label: "Nórdico", kind: "draw", preset: "illus_nordic_folk_forest", hint: "Ilustración nórdica." },
    { group: "Mundos", id: "space", label: "Universo", kind: "space", preset: "", hint: "Planetas y figuras de otro mundo." },
    { group: "Mundos", id: "future", label: "Futuro", kind: "future", preset: "", hint: "Ciudad de neón o mechas." },
    { group: "Mundos", id: "nude", label: "Foto desnuda", kind: "nude", preset: "", hint: "El desnudo y el acto están en la biblioteca de debajo." },
];

const PACKS = {
    draw: { endpoint: "/illustration/catalog", download: "/illustration/download", empty: "No se pudo cargar la ilustración." },
    space: { endpoint: "/space/catalog", download: "/space/download", empty: "No se pudo cargar el universo." },
    future: { endpoint: "/future/catalog", download: "/future/download", empty: "No se pudo cargar el futuro." },
};

const FOTO_PRESETS = new Set(["", "color", "bw", "fine_art", "cinematic", "vintage"]);

const SHELVES = [
    ["foto", "Foto"],
    ["ilustracion", "Ilustración"],
    ["dibujo", "Dibujo"],
    ["historia", "Historia"],
    ["modelo", "Modelo"],
];

const SHELF_GROUPS = {
    foto: ["Fotografía"],
    ilustracion: ["Óleo", "Acuarela", "Pastel / Acrílico / Témpera"],
    dibujo: ["Dibujo / Grabado", "Tinta Azul / Cianotipia"],
    historia: ["Folk Nórdico", "Nórdico Moderno"],
};

export function lookFor(kind, preset) {
    return LOOKS.find((look) => look.kind === kind && look.preset === (preset || ""))
        || (kind === "foto" ? LOOKS[0] : null);
}

function Pill({ active, testId, title, index = 0, onClick, children }) {
    return (
        <button
            type="button"
            className="cf-foto-chip cf-look-pill"
            style={{ "--i": index }}
            data-active={active || undefined}
            data-testid={testId}
            title={title}
            aria-pressed={!!active}
            onClick={onClick}
        >
            {children}
        </button>
    );
}

export default function LookLibrary({
    kind = "foto",
    stylePreset = "",
    styleGroups = [],
    loraName = "",
    onLook,
    onPreset,
    onLora,
}) {
    const [shelf, setShelf] = useState("foto");
    const [catalog, setCatalog] = useState(null);
    const [error, setError] = useState("");
    const [periodId, setPeriodId] = useState("");
    const catalogKey = shelf === "historia"
        ? "draw"
        : (shelf === "modelo" && (kind === "space" || kind === "future") ? kind : "");
    const pack = PACKS[catalogKey] || null;
    const active = lookFor(kind, stylePreset);

    useEffect(() => {
        setPeriodId(active?.period || "");
    }, [active?.id]);

    useEffect(() => {
        if (!pack) {
            setCatalog(null);
            setError("");
            return undefined;
        }
        let alive = true;
        function load() {
            api.get(pack.endpoint)
                .then((response) => {
                    if (alive) {
                        setCatalog(response.data);
                        setError("");
                    }
                })
                .catch(() => {
                    if (alive) setError(pack.empty);
                });
        }
        load();
        const timer = setInterval(() => {
            if (catalog?.download?.state === "downloading") load();
        }, 4000);
        return () => {
            alive = false;
            clearInterval(timer);
        };
    }, [pack, catalog?.download?.state]);

    const loras = (catalog?.loras || []).filter((lora) => lora.installed !== false);
    const missing = (catalog?.loras || []).filter((lora) => lora.installed === false);
    const visible = periodId ? loras.filter((lora) => lora.period === periodId) : loras;
    const downloading = catalog?.download?.state === "downloading";

    async function downloadPack() {
        if (!pack || downloading) return;
        try {
            await api.post(pack.download);
            const response = await api.get(pack.endpoint);
            setCatalog(response.data);
        } catch {
            setError("No se pudo empezar la descarga.");
        }
    }

    return (
        <section className="cf-look" data-testid="look-library">
            <div className="cf-look-rail" role="tablist" aria-label="Tipo de imagen">
                {SHELVES.map(([id, label]) => (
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
            <div className="cf-look-body">
                {SHELF_GROUPS[shelf] && styleGroups
                    .filter((group) => SHELF_GROUPS[shelf].includes(group.label))
                    .map((group) => (
                        <div key={group.label} className="cf-lib-group">
                            <div className="cf-lib-group__label">{group.label}</div>
                            <div className="cf-lib-pills">
                                {group.presets.map((preset, index) => (
                                    <Pill
                                        key={preset.id || preset.label}
                                        index={index}
                                        active={stylePreset === preset.id && (FOTO_PRESETS.has(preset.id) ? kind === "foto" : kind === "draw")}
                                        onClick={() => onPreset?.(preset)}
                                    >
                                        {preset.label}
                                    </Pill>
                                ))}
                            </div>
                        </div>
                    ))}
                {shelf === "foto" && (
                    <div className="cf-lib-group">
                        <div className="cf-lib-group__label">También</div>
                        <div className="cf-lib-pills">
                            {LOOKS.filter((look) => look.group === "Mundos").map((look, index) => (
                                <Pill
                                    key={look.id}
                                    index={index}
                                    active={active?.id === look.id}
                                    title={look.hint}
                                    testId={`foto-kind-${look.kind}`}
                                    onClick={() => onLook?.(look)}
                                >
                                    {look.label}
                                </Pill>
                            ))}
                        </div>
                    </div>
                )}
                {active?.hint && shelf !== "modelo" && <p className="cf-lib-note">{active.hint}</p>}

                {shelf === "modelo" && !pack && (
                    <p className="cf-lib-note">
                        {kind === "nude"
                            ? "Los modelos del desnudo están en la biblioteca de debajo."
                            : kind === "draw"
                                ? "Dibujo, ilustración e historia usan Juggernaut. El modelo de estilo, si hace falta, está en Historia."
                                : "Foto realista con Juggernaut. No hace falta bajar otro modelo para este patrón."}
                    </p>
                )}
                {(shelf === "historia" || shelf === "modelo") && pack && (
                    <>
                        {error && <p className="cf-lib-note cf-lib-note--err">{error}</p>}
                        {(catalog?.periods || []).length > 0 && (
                            <div className="cf-lib-pills">
                                <Pill active={!periodId} onClick={() => setPeriodId("")}>Todos</Pill>
                                {catalog.periods.map((period) => (
                                    <Pill
                                        key={period.id}
                                        active={periodId === period.id}
                                        title={period.hint}
                                        onClick={() => setPeriodId(period.id)}
                                    >
                                        {period.label}
                                    </Pill>
                                ))}
                            </div>
                        )}
                        <div className="cf-lib-pills">
                            <Pill active={!loraName} onClick={() => onLora?.(null)}>Sin modelo de estilo</Pill>
                            {visible.map((lora, index) => (
                                <Pill
                                    key={lora.filename}
                                    index={index}
                                    active={loraName === lora.filename}
                                    title={lora.prompt}
                                    onClick={() => onLora?.(loraName === lora.filename ? null : lora)}
                                >
                                    {lora.label}
                                </Pill>
                            ))}
                        </div>
                        {missing.length > 0 && (
                            <button
                                type="button"
                                className="cf-foto-chip"
                                data-testid="look-download"
                                disabled={downloading}
                                onClick={downloadPack}
                            >
                                {downloading ? "Descargando modelos…" : `Descargar ${missing.length} modelos`}
                            </button>
                        )}
                        {catalog?.download?.detail && (
                            <p className="cf-lib-note">{catalog.download.detail}</p>
                        )}
                        <p className="cf-lib-note">
                            Son LoRAs pequeñas, para la tarjeta de 16 GB. El modelo base de la foto sigue siendo Juggernaut.
                        </p>
                    </>
                )}
            </div>
        </section>
    );
}
