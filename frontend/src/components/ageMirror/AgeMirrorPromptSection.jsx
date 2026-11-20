import { Bot, Layers, Loader2, Wand2 } from "lucide-react";
import { ollamaReadySummary, pickDisplayGemmaModel } from "../../lib/ollamaStatus";

/**
 * Sección 3 · Detalles y asistente de prompts (espejo de edad).
 */
export default function AgeMirrorPromptSection({
    promptAssistProviders,
    promptProvider,
    onPromptProviderChange,
    ollamaStatus,
    ollamaOk,
    assistantProviderStatus,
    isCloudProviderConfigured,
    detailIntent,
    onDetailIntentChange,
    anatomyPreserveIntent,
    nippleReferenceIntent,
    autoRefinePrompt,
    onAutoRefineChange,
    autoUpscaleAfter,
    onAutoUpscaleChange,
    refiningPrompt,
    onRefinePrompt,
    extraPrompt,
    onExtraPromptChange,
    executionPrompt,
}) {
    return (
        <section className="cf-sculptor-card" data-testid="age-mirror-details">
            <h2 className="cf-sculptor-card__title">3 · Detalles</h2>
            <p className="text-sm text-muted mb-3">
                Explica en tus palabras qué quieres lograr. La IA lo convierte en instrucciones para el motor
                y se envían al pulsar <strong>Generar</strong>.
            </p>
            <label className="label mb-2">
                Asistente de redacción
                <select
                    className="input"
                    value={promptProvider}
                    onChange={(e) => onPromptProviderChange(e.target.value)}
                    data-testid="age-mirror-prompt-provider"
                >
                    {promptAssistProviders.map((p) => {
                        const ollamaSummary = p.id === "ollama" ? ollamaReadySummary(ollamaStatus) : null;
                        const st = p.id === "ollama"
                            ? { state: ollamaSummary?.ok ? "ok" : "warn", label: ollamaSummary?.label || "Comprobar" }
                            : assistantProviderStatus(p.id, { ollamaOk });
                        const cloudOk = p.storeId ? isCloudProviderConfigured(p.id) : true;
                        const suffix = p.id === "ollama"
                            ? ` · ${st.label}`
                            : cloudOk ? " · clave OK" : " · configura clave";
                        return (
                            <option key={p.id} value={p.id}>
                                {p.label}{suffix}
                            </option>
                        );
                    })}
                </select>
                {promptProvider === "ollama" && (
                    <span className="text-xs text-muted block mt-1" data-testid="age-mirror-ollama-model">
                        {ollamaStatus?.ollama_reachable
                            ? `Modelo: ${pickDisplayGemmaModel(ollamaStatus)}`
                            : "Ollama no responde — arráncalo para refinar prompts con Gemma Uncensored."}
                    </span>
                )}
                <span className="text-xs text-muted">
                    Gemma E4B Uncensored vía Ollama (local, sin censura). Gemini / Qwen usan tu clave en Ajustes → Motores.
                </span>
            </label>
            <label className="label mb-2">
                ¿Qué quieres conseguir?
                <textarea
                    className="input"
                    rows={3}
                    value={detailIntent}
                    onChange={(e) => onDetailIntentChange(e.target.value)}
                    placeholder="Ej. La foto ya muestra mis pezones muy grandes y abultados — conservar exactamente igual, solo cambiar edad de la piel…"
                    data-testid="age-mirror-detail-intent"
                />
            </label>
            {anatomyPreserveIntent && (
                <div
                    className="cf-sculptor-alert mb-3"
                    role="note"
                    style={{ borderColor: "var(--accent)" }}
                    data-testid="age-mirror-anatomy-hint"
                >
                    <Bot size={16} />
                    <div>
                        {nippleReferenceIntent ? (
                            <>
                                La foto <strong>ya muestra</strong> tus pezones grandes: el motor copiará
                                ese tamaño fielmente (denoise bajo, sin normalizar a pequeño).
                                Escribe en español en este cuadro; no hace falta pedir «más grandes».
                            </>
                        ) : (
                            <>
                                Detectamos que quieres <strong>conservar anatomía</strong> (pezones, forma…).
                                El motor añade etiquetas en inglés automáticamente. Si «Refinar automáticamente»
                                distorsiona el texto, desactívalo y escribe directamente en{" "}
                                <strong>Instrucciones para el motor</strong> debajo.
                            </>
                        )}
                    </div>
                </div>
            )}
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
                <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem", margin: 0 }}>
                    <input
                        type="checkbox"
                        checked={autoRefinePrompt}
                        onChange={(e) => onAutoRefineChange(e.target.checked)}
                        data-testid="age-mirror-auto-refine"
                    />
                    Refinar automáticamente al generar
                </label>
                <label className="label" style={{ display: "flex", alignItems: "center", gap: "0.5rem", margin: 0 }}>
                    <input
                        type="checkbox"
                        checked={autoUpscaleAfter}
                        onChange={(e) => onAutoUpscaleChange(e.target.checked)}
                        data-testid="age-mirror-auto-upscale"
                    />
                    <Layers size={14} /> Upscale 4× al terminar (más definición)
                </label>
            </div>
            <button
                type="button"
                className="btn btn-secondary mb-3"
                onClick={onRefinePrompt}
                disabled={refiningPrompt || !detailIntent.trim()}
                data-testid="age-mirror-refine-prompt"
            >
                {refiningPrompt ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />}
                Refinar ahora (vista previa)
            </button>
            <label className="label">
                Instrucciones para el motor
                <span className="text-xs text-muted" style={{ display: "block", fontWeight: 400 }}>
                    {autoRefinePrompt
                        ? "Se refina solo al pulsar Generar. Puedes editar el resultado aquí."
                        : "Sin auto-refinar: se envía tu texto de arriba tal cual."}
                </span>
                <textarea
                    className="input"
                    rows={2}
                    value={extraPrompt}
                    onChange={(e) => onExtraPromptChange(e.target.value)}
                    placeholder="wrinkles, silver hair, tired eyes, natural skin texture…"
                    data-testid="age-mirror-execution-prompt"
                />
            </label>
            {executionPrompt && (
                <p className="text-xs mt-2" style={{ color: "var(--accent)" }}>
                    <Bot size={12} style={{ display: "inline", verticalAlign: "-2px", marginRight: 4 }} />
                    Al generar se usará: «{executionPrompt.length > 120 ? `${executionPrompt.slice(0, 120)}…` : executionPrompt}»
                </p>
            )}
        </section>
    );
}
