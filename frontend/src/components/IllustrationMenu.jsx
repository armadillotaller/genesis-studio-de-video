import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import LoraPickList from "./LoraPickList";
import MenuGuide from "./MenuGuide";

/**
 * Un tema y solo las LoRAs de ese tema. SDXL. No comparte lista con Nude.
 */
export default function IllustrationMenu({
    loraName = "",
    onPick,
    endpoint = "/illustration/catalog",
    title = "Ilustración histórica",
    subtitle = "SDXL · Juggernaut",
    periodLabel = "Época",
    loraLabel = "LoRA de esta época",
    emptyPeriod = "Elige la época",
    emptyLora = "Sin LoRA de ilustración",
    testId = "illustration-menu",
    periodTestId = "illustration-period",
    loraTestId = "illustration-lora",
    accent = "#b45309",
    loadError = "No se pudo cargar el menú de ilustración.",
    guide = "",
}) {
    const [catalog, setCatalog] = useState(null);
    const [error, setError] = useState("");
    const [periodId, setPeriodId] = useState("");

    useEffect(() => {
        let alive = true;
        api.get(endpoint)
            .then((r) => {
                if (alive) setCatalog(r.data);
            })
            .catch(() => {
                if (alive) setError(loadError);
            });
        return () => {
            alive = false;
        };
    }, [endpoint, loadError]);

    const periods = catalog?.periods || [];
    const all = catalog?.loras || [];

    const periodOptions = useMemo(() => {
        return periods
            .map((period) => ({
                ...period,
                count: all.filter((lora) => lora.period === period.id && lora.installed !== false).length,
            }))
            .filter((period) => period.count > 0);
    }, [periods, all]);

    const groupedLoras = useMemo(() => {
        return periodOptions
            .map((period) => ({
                ...period,
                items: all.filter((lora) => {
                    if (lora.installed === false) return false;
                    if (lora.period !== period.id) return false;
                    if (periodId && lora.period !== periodId) return false;
                    return true;
                }),
            }))
            .filter((period) => period.items.length > 0);
    }, [all, periodId, periodOptions]);
    const loras = useMemo(
        () => groupedLoras.flatMap((group) => group.items),
        [groupedLoras],
    );
    const active = periodOptions.find((period) => period.id === periodId) || null;

    return (
        <section
            data-testid={testId}
            style={{
                border: `1px solid color-mix(in srgb, ${accent} 45%, var(--border, #333))`,
                background: `color-mix(in srgb, ${accent} 8%, var(--surface-2, #1a1a1a))`,
                borderRadius: 12,
                padding: "12px 14px",
                display: "flex",
                flexDirection: "column",
                gap: 8,
            }}
        >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "baseline" }}>
                <MenuGuide title={title} text={guide}>
                    <strong style={{ fontSize: 13, cursor: guide ? "help" : undefined }}>{title}</strong>
                </MenuGuide>
                <span style={{ fontSize: 11, opacity: 0.75 }}>{subtitle}</span>
            </div>
            <label style={{ fontSize: 11, display: "flex", flexDirection: "column", gap: 4 }}>
                {periodLabel}
                <select
                    className="input text-xs w-full"
                    data-testid={periodTestId}
                    value={periodId}
                    onChange={(e) => {
                        setPeriodId(e.target.value);
                    }}
                >
                    <option value="">{emptyPeriod}</option>
                    {periodOptions.map((period) => (
                        <option key={period.id} value={period.id}>
                            {period.label} ({period.count})
                        </option>
                    ))}
                </select>
            </label>
            {active?.hint && (
                <p style={{ margin: 0, fontSize: 11, opacity: 0.8 }}>{active.hint}</p>
            )}
            <div style={{ fontSize: 11, display: "flex", flexDirection: "column", gap: 4 }}>
                {loraLabel}
                <select
                    className="input text-xs w-full"
                    data-testid={loraTestId}
                    value={loraName && all.some((lora) => lora.filename === loraName) ? loraName : ""}
                    disabled={!catalog}
                    onChange={(e) => {
                        const filename = e.target.value;
                        if (!filename) {
                            onPick?.(null);
                            return;
                        }
                        const row = all.find((lora) => lora.filename === filename) || null;
                        onPick?.(row);
                    }}
                    style={{ cursor: catalog ? "pointer" : "not-allowed" }}
                >
                    <option value="">{`${emptyLora} · ${loras.length}`}</option>
                    {groupedLoras.length === 1
                        ? groupedLoras[0].items.map((lora) => (
                            <option key={lora.filename} value={lora.filename}>
                                {lora.label}
                            </option>
                        ))
                        : groupedLoras.map((group) => (
                            <optgroup key={group.id} label={`${group.label} (${group.items.length})`}>
                                {group.items.map((lora) => (
                                    <option key={lora.filename} value={lora.filename}>
                                        {lora.label}
                                    </option>
                                ))}
                            </optgroup>
                        ))}
                </select>
            </div>
            {error && <p style={{ margin: 0, fontSize: 11, color: "var(--err, #e11d48)" }}>{error}</p>}
        </section>
    );
}
