import { absUrl } from "../lib/api";

function rowStyle(on) {
    return {
        textAlign: "left",
        fontSize: 12,
        padding: "6px 8px",
        borderRadius: 8,
        border: "1px solid var(--border, #333)",
        background: on ? "color-mix(in srgb, var(--accent, #e11d48) 22%, transparent)" : "transparent",
        color: "inherit",
        cursor: "pointer",
    };
}

export function LoraThumb({ url }) {
    if (!url) {
        return (
            <span
                aria-hidden
                style={{
                    width: 48,
                    height: 48,
                    borderRadius: 6,
                    flexShrink: 0,
                    background: "rgba(255,255,255,0.08)",
                }}
            />
        );
    }
    return (
        <img
            src={absUrl(url)}
            alt=""
            width={48}
            height={48}
            style={{
                width: 48,
                height: 48,
                objectFit: "cover",
                borderRadius: 6,
                flexShrink: 0,
                background: "#111",
            }}
        />
    );
}

/**
 * Lista de LoRAs con la foto de ejemplo al lado del nombre.
 * Un <select> no puede enseñar esa imagen.
 */
export default function LoraPickList({ loras = [], value = "", onChange, testId, emptyLabel = "Sin LoRA" }) {
    return (
        <div
            data-testid={testId}
            style={{ display: "flex", flexDirection: "column", gap: 4, maxHeight: 280, overflowY: "auto" }}
        >
            <button
                type="button"
                aria-pressed={!value}
                onClick={() => onChange?.("")}
                style={rowStyle(!value)}
            >
                {emptyLabel}
            </button>
            {loras.map((lora) => {
                const on = value === lora.filename;
                const extra = lora.in_comfy === false ? " · se enlaza al generar" : "";
                return (
                    <button
                        key={lora.filename}
                        type="button"
                        data-testid="lora-example-option"
                        aria-pressed={on}
                        onClick={() => onChange?.(lora.filename)}
                        style={{ ...rowStyle(on), display: "flex", gap: 8, alignItems: "center" }}
                    >
                        {lora.example_url ? <LoraThumb url={lora.example_url} /> : null}
                        <span style={{ display: "flex", flexDirection: "column", minWidth: 0, whiteSpace: "normal" }}>
                            <span>{lora.label}{extra}</span>
                            {lora.prompt ? (
                                <span style={{ fontSize: 10, opacity: 0.7, overflow: "hidden", textOverflow: "ellipsis" }}>
                                    {lora.prompt}
                                </span>
                            ) : null}
                        </span>
                    </button>
                );
            })}
        </div>
    );
}
