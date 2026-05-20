import { useState, useEffect, useRef, useCallback } from "react";
import { api, loraPreviewUrl } from "../lib/api";
import { Sparkles, RefreshCw, X, ChevronDown, Check, Wand2 } from "lucide-react";
import ModelPicker from "./ModelPicker";

/**
 * LoraRecommender — bloque inteligente de selección de LoRA para Crear Fotografía.
 *
 * Props:
 *   prompt, stylePreset, paintingStylePrompt, colorMode, hasSubjectRefs
 *   → inputs para el motor de recomendación
 *
 *   value         → LoRA filename actualmente seleccionada
 *   strength      → fuerza actual
 *   onChange(fn)  → callback cuando cambia la LoRA
 *   onStrengthChange(n) → callback fuerza
 */
export default function LoraRecommender({
    prompt = "",
    stylePreset = "",
    paintingStylePrompt = "",
    colorMode = "color",
    hasSubjectRefs = false,
    value = "",
    strength = 0.72,
    onChange,
    onStrengthChange,
}) {
    const [rec, setRec] = useState(null);          // resultado del motor
    const [loading, setLoading] = useState(false);
    const [showAlts, setShowAlts] = useState(false);
    const [showManual, setShowManual] = useState(false);
    const [userOverride, setUserOverride] = useState(false); // el usuario cambió manualmente
    const debounceRef = useRef(null);

    const fetchRec = useCallback(async () => {
        if (!prompt.trim() && !stylePreset && !paintingStylePrompt) {
            setRec(null);
            return;
        }
        setLoading(true);
        try {
            const r = await api.post("/loras/recommend", {
                prompt,
                style_preset: stylePreset,
                painting_style_prompt: paintingStylePrompt,
                color_mode: colorMode,
                has_subject_refs: hasSubjectRefs,
                max_alternatives: 5,
            });
            setRec(r.data);
            if (!userOverride && r.data.recommended) {
                onChange?.(r.data.recommended.filename);
                onStrengthChange?.(r.data.recommended.strength);
            }
        } catch {
            setRec(null);
        } finally {
            setLoading(false);
        }
    }, [
        prompt,
        stylePreset,
        paintingStylePrompt,
        colorMode,
        hasSubjectRefs,
        userOverride,
        onChange,
        onStrengthChange,
    ]);

    useEffect(() => {
        clearTimeout(debounceRef.current);
        debounceRef.current = setTimeout(() => {
            fetchRec();
        }, 600);
        return () => clearTimeout(debounceRef.current);
    }, [prompt, stylePreset, paintingStylePrompt, colorMode, hasSubjectRefs, fetchRec]);

    function applyLora(filename, str) {
        onChange?.(filename);
        onStrengthChange?.(str);
        setUserOverride(true);
        setShowAlts(false);
    }

    function clearLora() {
        onChange?.("");
        setUserOverride(true);
        setShowAlts(false);
    }

    function resetToRec() {
        if (rec?.recommended) {
            onChange?.(rec.recommended.filename);
            onStrengthChange?.(rec.recommended.strength);
            setUserOverride(false);
        }
    }

    const hasRec = rec && rec.recommended && !rec.no_match;
    const isUsingRec = hasRec && value === rec.recommended.filename;
    const isExplicit = rec?.recommended?.content_tier === "explicit";
    const confPct = rec ? Math.round((rec.confidence || 0) * 100) : 0;

    return (
        <div className="space-y-2">
            {/* ── Cabecera ── */}
            <div className="flex items-center gap-2">
                <Wand2 size={12} style={{ color: "var(--accent)", flexShrink: 0 }} />
                <span className="text-xs font-semibold">LoRA</span>
                {loading && (
                    <RefreshCw size={10} className="animate-spin opacity-50" />
                )}
                {hasRec && !loading && (
                    <span
                        className="text-[9px] px-1.5 py-px rounded font-medium"
                        style={{
                            background: confPct >= 80
                                ? "color-mix(in srgb, var(--accent) 20%, transparent)"
                                : "var(--surface-3)",
                            color: confPct >= 80 ? "var(--accent)" : "var(--text-muted)",
                        }}
                    >
                        {rec.intent_label}
                    </span>
                )}
                {userOverride && value && (
                    <span className="text-[9px] px-1.5 py-px rounded" style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}>
                        Manual
                    </span>
                )}
                <button
                    type="button"
                    className="ml-auto text-[10px] opacity-50 hover:opacity-100"
                    onClick={() => setShowManual(v => !v)}
                    title="Selector manual completo"
                >
                    {showManual ? "Ocultar biblioteca" : "Biblioteca completa"}
                </button>
            </div>

            {/* ── Sin intención clara ── */}
            {rec && rec.no_match && !loading && (
                <div className="rounded-lg px-3 py-2 text-[11px]" style={{ background: "var(--surface-2)", color: "var(--text-muted)", border: "1px solid var(--border)" }}>
                    No se encontró una LoRA clara para este tipo de imagen.
                    Usa el selector manual o genera sin LoRA.
                </div>
            )}

            {/* ── Recomendación principal ── */}
            {hasRec && !loading && (
                <div
                    className="rounded-xl overflow-hidden"
                    style={{
                        border: `1px solid ${isUsingRec ? "var(--accent)" : "var(--border)"}`,
                        background: isUsingRec
                            ? "color-mix(in srgb, var(--accent) 8%, var(--surface-2))"
                            : "var(--surface-2)",
                    }}
                >
                    {/* Fila principal */}
                    <div className="flex items-center gap-2 px-3 py-2">
                        {/* Preview */}
                        {rec.recommended.preview_url ? (
                            <img
                                src={rec.recommended.preview_url}
                                alt=""
                                className="w-10 h-10 rounded object-cover shrink-0"
                            />
                        ) : (
                            <div className="w-10 h-10 rounded shrink-0 flex items-center justify-center text-[9px]"
                                style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}>LoRA</div>
                        )}

                        {/* Info */}
                        <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-1.5 min-w-0">
                                <span className="text-xs font-medium truncate">
                                    {rec.recommended.display_name.replace(/\.safetensors$/i, "")}
                                </span>
                                {isExplicit && (
                                    <span className="shrink-0 text-[8px] font-bold px-1 rounded"
                                        style={{ background: "#7f1d1d55", color: "#fca5a5" }}>18+</span>
                                )}
                                {isUsingRec && (
                                    <Check size={10} style={{ color: "var(--accent)", flexShrink: 0 }} />
                                )}
                            </div>
                            <div className="text-[10px] opacity-60 truncate">{rec.reason}</div>
                            {rec.recommended.trigger_word && (
                                <div className="text-[9px] truncate" style={{ color: "var(--text-muted)" }}>
                                    trigger: {rec.recommended.trigger_word.slice(0, 40)}
                                </div>
                            )}
                        </div>

                        {/* Acciones */}
                        <div className="flex flex-col gap-1 shrink-0">
                            {!isUsingRec ? (
                                <button
                                    type="button"
                                    onClick={() => applyLora(rec.recommended.filename, rec.recommended.strength)}
                                    className="text-[10px] font-semibold px-2 py-1 rounded"
                                    style={{ background: "var(--accent)", color: "#fff" }}
                                >
                                    Usar
                                </button>
                            ) : (
                                <button
                                    type="button"
                                    onClick={clearLora}
                                    className="text-[10px] px-2 py-1 rounded flex items-center gap-1"
                                    style={{ background: "var(--surface-3)", color: "var(--text-muted)" }}
                                >
                                    <X size={9} /> Quitar
                                </button>
                            )}
                        </div>
                    </div>

                    {/* Slider de fuerza (solo si está activa) */}
                    {isUsingRec && (
                        <div className="px-3 pb-2">
                            <div className="flex justify-between text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>
                                <span>Fuerza</span>
                                <span className="font-mono">{strength.toFixed(2)}</span>
                            </div>
                            <input
                                type="range" min={0} max={2} step={0.05}
                                value={strength}
                                onChange={e => onStrengthChange?.(+e.target.value)}
                                className="w-full"
                            />
                        </div>
                    )}

                    {/* LoRA activa diferente a la recomendada */}
                    {value && !isUsingRec && (
                        <div className="px-3 pb-2 flex items-center justify-between text-[10px]" style={{ color: "var(--text-muted)" }}>
                            <span>Activa: <span className="font-medium" style={{ color: "var(--text)" }}>{value.replace(/\.safetensors$/i, "").slice(0, 30)}</span></span>
                            <button type="button" onClick={resetToRec} className="hover:opacity-100 opacity-60 underline">
                                volver a recomendada
                            </button>
                        </div>
                    )}

                    {/* Alternativas */}
                    {rec.alternatives?.length > 0 && (
                        <div style={{ borderTop: "1px solid var(--border)" }}>
                            <button
                                type="button"
                                className="w-full flex items-center justify-between px-3 py-1.5 text-[10px]"
                                style={{ color: "var(--text-muted)" }}
                                onClick={() => setShowAlts(v => !v)}
                            >
                                <span>Ver alternativas ({rec.alternatives.length})</span>
                                <ChevronDown size={11} style={{ transform: showAlts ? "rotate(180deg)" : "rotate(0)", transition: "transform 0.15s" }} />
                            </button>
                            {showAlts && (
                                <div className="pb-1">
                                    {rec.alternatives.map(alt => (
                                        <button
                                            key={alt.filename}
                                            type="button"
                                            onClick={() => applyLora(alt.filename, alt.strength)}
                                            className="w-full text-left px-3 py-1.5 flex items-center gap-2 hover:bg-white/5 transition-colors"
                                            style={{ borderTop: "1px solid var(--border)" }}
                                        >
                                            {alt.preview_url ? (
                                                <img src={alt.preview_url} alt="" className="w-8 h-8 rounded object-cover shrink-0" />
                                            ) : (
                                                <div className="w-8 h-8 rounded shrink-0" style={{ background: "var(--surface-3)" }} />
                                            )}
                                            <div className="min-w-0 flex-1">
                                                <div className="text-[11px] font-medium truncate">
                                                    {alt.display_name.replace(/\.safetensors$/i, "")}
                                                </div>
                                                <div className="text-[9px] opacity-50 truncate">{alt.category}</div>
                                            </div>
                                            {value === alt.filename && <Check size={10} style={{ color: "var(--accent)" }} />}
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>
            )}

            {/* LoRA activa sin recomendación */}
            {value && (!hasRec || loading) && !showManual && (
                <div className="flex items-center justify-between px-3 py-2 rounded-lg text-xs"
                    style={{ background: "var(--surface-2)", border: "1px solid var(--border)" }}>
                    <span className="truncate font-medium">{value.replace(/\.safetensors$/i, "").slice(0, 40)}</span>
                    <div className="flex items-center gap-2 shrink-0">
                        <span className="font-mono text-[10px] opacity-60">{strength.toFixed(2)}</span>
                        <button type="button" onClick={clearLora}><X size={11} /></button>
                    </div>
                </div>
            )}

            {/* Selector manual completo */}
            {showManual && (
                <ModelPicker
                    kind="loras"
                    value={value}
                    onChange={(fn) => { onChange?.(fn); setUserOverride(true); }}
                    strength={strength}
                    onStrengthChange={onStrengthChange}
                    label="LoRA"
                    testid="foto-lora-manual"
                    richMetadata
                    loraSplitExplicit
                />
            )}

            {/* Generar sin LoRA */}
            {value && (
                <button
                    type="button"
                    onClick={clearLora}
                    className="text-[10px] w-full py-1 rounded opacity-50 hover:opacity-100 transition-opacity"
                    style={{ color: "var(--text-muted)" }}
                >
                    Generar sin LoRA
                </button>
            )}
        </div>
    );
}
