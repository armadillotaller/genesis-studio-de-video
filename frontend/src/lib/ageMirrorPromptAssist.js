/** Refina instrucciones en lenguaje natural → fragmento de prompt SDXL para espejo de edad. */
import { api } from "./api";
import { loadExternalProviders } from "./externalProvidersStore";

const NIPPLE_SIZE_HINT_RE = /\b(enorme|enormous|gigante|huge|massive|muy grande|very large|oversized|mushroom|champiñón|champinon|salton|hyper)\b/i;

const NIPPLE_ENLARGE_HINT_RE = /\b(más grande|mas grande|más grandes|aún más|incluso más|even bigger|agrandar|enlarge|gigantic|al doble|doble de tamaño|el doble|duplicar|double size|twice|2x)\b/i;

const SYSTEM_HINT =
    "Convierte la intención del usuario en un fragmento corto en inglés (etiquetas separadas por comas) "
    + "para img2img fotorealista. La foto subida ES la referencia: edita la misma zona visible del cuerpo. "
    + "NUNCA añadas camera, photographer, studio ni objetos nuevos. "
    + "Si menciona una parte del cuerpo (culo, glúteos, pecho…), conserva ese recorte exacto. "
    + "Solo adultos. Si menciona pezones/areolas usa nipples/areolas "
    + "(nunca confundas pezones con breasts). Si pide pezones grandes o forma de champiñón, "
    + "incluye very large nipples, mushroom-shaped, do not shrink. "
    + "Si pide «más grandes», «incluso más» o «aún más» que la foto: gigantic enlarged nipples, "
    + "even bigger than reference, maximum nipple size. Sin explicaciones. Máximo 60 palabras.";

const ANATOMY_HINT_RE = /\b(pezón|pezones|pezon|areola|areolas|nipple|nipples|fisionomía|fisionomia)\b/i;

const PROMPT_REFUSAL_RE = /no puedo cumplir|cannot fulfill|can't help|no puedo ayudar|imágenes de menores|images of minors/i;

const PROMPT_USEFUL_RE = /\b(nipple|areola|breast|adult|wrinkle|aged|mature|skin|portrait)\b/i;

export function isPromptRefusal(text) {
    const t = (text || "").trim();
    if (t.length < 24 || !PROMPT_REFUSAL_RE.test(t)) return false;
    if (PROMPT_USEFUL_RE.test(t)) {
        const stripped = t.replace(PROMPT_REFUSAL_RE, "").trim();
        return stripped.length < 20;
    }
    return true;
}

export function wantsAnatomyPreservation(text) {
    const t = (text || "").trim();
    if (!t) return false;
    if (ANATOMY_HINT_RE.test(t)) return true;
    if (ANATOMY_HINT_RE.test(t) && NIPPLE_SIZE_HINT_RE.test(t)) return true;
    const low = t.toLowerCase();
    const preserve = ["guardar", "conserv", "mantener", "preserve", "mantén", "misma forma", "respet"].some((w) => low.includes(w));
    const anatomy = ["forma", "shape", "cuerpo", "anatom", "fisionom", "figura", "pecho", "tamaño", "tamano", "size"].some((w) => low.includes(w));
    return preserve && anatomy;
}

const NIPPLE_REFERENCE_MATCH_RE = /\b(así los tengo|asi los tengo|como en la foto|ya los muestra|la foto ya|foto ya|los tengo|tengo muy|abultad|abultados|protuberante|misma foto|foto original)\b/i;

export function wantsNippleReferenceMatch(text) {
    const t = (text || "").trim();
    if (!t) return false;
    const low = t.toLowerCase();
    if (/abultad|protuberante/.test(low) && /foto|ya|muestra|tengo|original|así|asi/.test(low)) return true;
    if (ANATOMY_HINT_RE.test(t) && NIPPLE_REFERENCE_MATCH_RE.test(t)) return true;
    if (/muy grande|muy grandes|enorme|huge/.test(low) && /así|asi|ya|foto|tengo|como|original|muestra/.test(low)) return true;
    if (/\blos\b/.test(low) && /muy grande|abultad|muestra/.test(low) && /foto|ya|tengo|así|asi/.test(low)) return true;
    return false;
}

export function wantsNippleEnlargement(text) {
    const t = (text || "").trim();
    if (!t || !ANATOMY_HINT_RE.test(t)) return false;
    if (wantsNippleReferenceMatch(t)) {
        const low = t.toLowerCase();
        const biggerThan = ["más grande que", "mas grande que", "incluso más", "incluso mas", "even bigger than"];
        if (!biggerThan.some((p) => low.includes(p))) return false;
    }
    if (NIPPLE_ENLARGE_HINT_RE.test(t)) return true;
    const low = t.toLowerCase();
    return low.includes("incluso más") || low.includes("incluso mas")
        || low.includes("más grandes que") || low.includes("mas grandes que");
}

function anatomyTagsFromIntent(intent) {
    if (!wantsAnatomyPreservation(intent) && !(ANATOMY_HINT_RE.test(intent) && NIPPLE_SIZE_HINT_RE.test(intent)) && !wantsNippleEnlargement(intent)) return "";
    const low = intent.toLowerCase();
    const enlarge = wantsNippleEnlargement(intent);
    const refMatch = wantsNippleReferenceMatch(intent) && !enlarge;
    const tags = [];
    if (/pezón|pezon|pezones|nipple/.test(low)) {
        if (enlarge) {
            if (/doble|double|2x|twice|duplicar/.test(low)) {
                tags.push(
                    "approximately double nipple size vs reference, 2x enlarged, same mushroom style and texture as reference",
                );
            } else {
                tags.push(
                    "gigantic hyper-prominent nipples, even bigger than reference, maximum nipple projection, nipple enlargement",
                );
            }
            if (/mismo estilo|misma forma|same style|mantener.*forma|conservar.*forma/.test(low)) {
                tags.push("preserve nipple style and shape from reference, only scale size up");
            }
        } else if (refMatch) {
            tags.push(
                "identical nipple size as input photo, bulky protruding nipples from reference, do not shrink or normalize nipples",
            );
        } else {
            tags.push("same nipple size and shape as reference, do not shrink or smooth nipples");
        }
        if (enlarge || /large|grande|prominent|very large|enorme|enormous|huge/.test(low)) {
            tags.push("extremely large prominent nipples, oversized areolas, above average size");
        }
    }
    if (/mushroom|champiñón|champinon|domed/.test(low)) {
        tags.push("mushroom-shaped prominent nipples, domed nipple caps");
    }
    if (/areola|areolas/.test(low)) {
        tags.push("preserve areola size and shape from reference");
    }
    if (/por encima de la media|above average|muy grande/.test(low)) {
        tags.push("above-average nipple size from source photo");
    }
    return tags.join(", ");
}

function mergeRefinedWithAnatomy(intent, refined) {
    const anatomy = anatomyTagsFromIntent(intent);
    const r = (refined || "").trim();
    if (!anatomy) return r || intent.trim();
    const low = `${r}, ${intent}`.toLowerCase();
    const missing = [];
    if (!low.includes("do not shrink") && !low.includes("same nipple size") && !low.includes("gigantic") && !low.includes("even bigger")) {
        missing.push(anatomy);
    } else if (wantsNippleEnlargement(intent) && !low.includes("gigantic") && !low.includes("enlarged")) {
        missing.push("gigantic enlarged nipples, even bigger than reference, maximum nipple size");
    } else if (/mushroom|champiñón|champinon/.test(intent.toLowerCase()) && !low.includes("mushroom")) {
        missing.push("mushroom-shaped prominent nipples, domed nipple caps");
    } else if (/very large|enorme|enormous|huge/.test(intent.toLowerCase()) && !low.includes("oversized")) {
        missing.push("extremely large prominent nipples, oversized areolas");
    }
    if (!missing.length) return r || intent.trim();
    return r ? `${r}, ${missing.join(", ")}` : missing.join(", ");
}

function buildUserMessage(intent, context = {}) {
    const lines = [
        `Edad actual: ${context.currentAge ?? "?"} años`,
        `Edad objetivo: ${context.targetAge ?? "?"} años`,
    ];
    if (context.preserveClothing) lines.push("Mantener la misma ropa.");
    if (context.adaptClothingEra) lines.push("Adaptar ropa a la época/edad.");
    if (context.preservePose) lines.push("Mantener pose y encuadre.");
    if (context.inputMode === "video") lines.push("Aplicar a todos los fotogramas de un vídeo.");
    lines.push("", "Intención del usuario:", intent.trim());
    return lines.join("\n");
}

async function refineWithOllama(intent, context) {
    const r = await api.post("/assistant/age-mirror-prompt", {
        message: intent.trim(),
        provider_id: "ollama",
        current_age: context.currentAge,
        target_age: context.targetAge,
        preserve_pose: context.preservePose !== false,
        preserve_clothing: Boolean(context.preserveClothing),
        adapt_clothing_era: Boolean(context.adaptClothingEra),
        input_mode: context.inputMode || "photos",
    });
    return (r.data?.prompt || "").trim();
}

async function refineWithGemini(intent, context, cfg) {
    const provider = cfg.providers?.gemini;
    const key = String(provider?.apiKey || "").trim();
    if (!provider?.enabled || !key) {
        throw new Error("Configura GEMINI_API_KEY en Ajustes → Motores y proveedores.");
    }
    const model = provider.model || "gemini-2.0-flash";
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(key)}`;
    const body = {
        systemInstruction: { parts: [{ text: SYSTEM_HINT }] },
        contents: [{ role: "user", parts: [{ text: buildUserMessage(intent, context) }] }],
        generationConfig: { temperature: 0.35, maxOutputTokens: 180 },
    };
    const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    if (!res.ok) {
        const err = await res.text().catch(() => "");
        throw new Error(err || `Gemini HTTP ${res.status}`);
    }
    const data = await res.json();
    const text = data?.candidates?.[0]?.content?.parts?.map((p) => p.text).join("") || "";
    return text.trim().replace(/^["']|["']$/g, "");
}

async function refineWithQwen(intent, context, cfg) {
    const provider = cfg.providers?.qwen_dashscope;
    const key = String(provider?.apiKey || "").trim();
    if (!provider?.enabled || !key) {
        throw new Error("Configura DASHSCOPE_API_KEY en Ajustes → Motores y proveedores.");
    }
    const base = (provider.baseUrl || "https://dashscope.aliyuncs.com/compatible-mode/v1").replace(/\/$/, "");
    const model = provider.model || "qwen-plus";
    const res = await fetch(`${base}/chat/completions`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${key}`,
        },
        body: JSON.stringify({
            model,
            temperature: 0.35,
            max_tokens: 180,
            messages: [
                { role: "system", content: SYSTEM_HINT },
                { role: "user", content: buildUserMessage(intent, context) },
            ],
        }),
    });
    if (!res.ok) {
        const err = await res.text().catch(() => "");
        throw new Error(err || `Qwen HTTP ${res.status}`);
    }
    const data = await res.json();
    return (data?.choices?.[0]?.message?.content || "").trim().replace(/^["']|["']$/g, "");
}

/**
 * @param {string} intent — texto libre del usuario
 * @param {string} providerId — ollama | gemini | qwen_dashscope
 * @param {object} context
 */
export async function refineAgeMirrorPrompt(intent, providerId = "ollama", context = {}) {
    const msg = (intent || "").trim();
    if (!msg) throw new Error("Escribe qué quieres lograr con la foto o el vídeo.");

    const pid = (providerId || "ollama").toLowerCase();
    if (pid === "gemini") {
        return refineWithGemini(msg, context, loadExternalProviders());
    }
    if (pid === "qwen_dashscope") {
        return refineWithQwen(msg, context, loadExternalProviders());
    }
    return refineWithOllama(msg, context);
}

export function resolveExecutionPrompt(detailIntent, extraPrompt) {
    const intent = (detailIntent || "").trim();
    const extra = (extraPrompt || "").trim();
    if (extra && intent && extra !== intent) {
        return mergeRefinedWithAnatomy(intent, extra);
    }
    if (extra) return extra;
    if (intent && wantsAnatomyPreservation(intent)) {
        const anatomy = anatomyTagsFromIntent(intent);
        return anatomy ? `${intent}, ${anatomy}` : intent;
    }
    return intent;
}

/**
 * Refina automáticamente si hay intención y está activado; si no, devuelve el prompt listo.
 * @param {{ detailIntent, extraPrompt, autoRefine, promptProvider, context, lastRefinedIntent }} args
 * @returns {Promise<{ prompt: string, refined: boolean }>}
 */
export async function resolvePromptForExecution({
    detailIntent,
    extraPrompt,
    autoRefine,
    promptProvider,
    context,
    lastRefinedIntent = "",
}) {
    const intent = (detailIntent || "").trim();
    const extra = (extraPrompt || "").trim();

    if (!intent) {
        return { prompt: extra, refined: false };
    }
    if (!autoRefine) {
        return { prompt: extra || intent, refined: false };
    }
    if (extra && lastRefinedIntent === intent) {
        return { prompt: extra, refined: true };
    }

    let refined = await refineAgeMirrorPrompt(intent, promptProvider, context);
    if (isPromptRefusal(refined)) {
        refined = intent;
    }
    return {
        prompt: mergeRefinedWithAnatomy(intent, refined),
        refined: true,
        lastRefinedIntent: intent,
    };
}
