/** Mensajes UX para códigos de error del backend Génesis. */

const COMFY_HINT =
    "Arranca ComfyUI con Abrir-Génesis.bat y espera «ComfyUI OK» en la ventana ComfyUI · Génesis.";

const CHECKPOINT_HINT =
    "Instala un checkpoint SDXL (p. ej. EpicRealism o Juggernaut XL) en ComfyUI/models/checkpoints. No se usará cloud.";

/** @type {Record<string, { message: string, hint?: string }>} */
const BY_CODE = {
    reactor_nsfw_blocked: {
        message: "ReActor bloqueó la imagen con su filtro NSFW interno (salida negra 512×512).",
        hint: "Ejecuta scripts/Patch-ReActor-DisableNSFW.ps1 y reinicia ComfyUI.",
    },
    local_no_checkpoint: {
        message: "No hay checkpoint SDXL compatible en ComfyUI.",
        hint: CHECKPOINT_HINT,
    },
    privado_local_no_checkpoint: {
        message: "Modo privado local: falta checkpoint SDXL en ComfyUI.",
        hint: CHECKPOINT_HINT,
    },
    prompt_blocked: {
        message: "Contenido no permitido en el prompt.",
        hint: "Reformula la descripción o usa Ollama / Gemma Uncensored en el asistente.",
    },
    generation_black_output: {
        message: "El motor devolvió una imagen negra.",
        hint: "Revisa VRAM, la consola de ComfyUI y que la foto base sea válida.",
    },
    comfy_unreachable: {
        message: "ComfyUI no responde.",
        hint: COMFY_HINT,
    },
    comfyui_start_failed: {
        message: "No se pudo arrancar ComfyUI.",
        hint: COMFY_HINT,
    },
    character_evolution_requires_comfyui: {
        message: "Espejo de edad requiere ComfyUI activo.",
        hint: COMFY_HINT,
    },
    character_evolution_not_operational: {
        message: "Motor de espejo de edad no operativo.",
        hint: "Comprueba workflows, LoRAs de edad y la consola de ComfyUI.",
    },
    local_refs_requires_comfyui: {
        message: "Referencias y contenido privado requieren ComfyUI.",
        hint: COMFY_HINT,
    },
    personaje_lora_requires_comfyui: {
        message: "LoRA de personaje requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    reference_mode_requires_comfyui: {
        message: "Modo con referencias requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    identity_edit_requires_comfyui: {
        message: "Edición de identidad requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    identity_face_auto_requires_comfyui: {
        message: "Face swap automático requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    identity_face_swap_requires_comfyui: {
        message: "ReActor (face swap) requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    identity_body_edit_requires_comfyui: {
        message: "Edición corporal requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    identity_body_zone_requires_comfyui: {
        message: "Zona corporal requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    klein_edit_requires_comfyui: {
        message: "Tu foto + texto requiere ComfyUI.",
        hint: COMFY_HINT,
    },
    reactor_not_operational: {
        message: "ReActor no está operativo en ComfyUI.",
        hint: "Instala el nodo ReActor y reinicia ComfyUI.",
    },
};

function compose(entry, fallbackMessage = "") {
    const message = (entry?.message || fallbackMessage || "").trim();
    const hint = (entry?.hint || "").trim();
    if (message && hint) return `${message} ${hint}`;
    return message || hint;
}

/**
 * @param {string} [code]
 * @param {string} [fallbackMessage]
 */
export function humanizeErrorCode(code, fallbackMessage = "") {
    const c = String(code || "").trim();
    if (!c) return String(fallbackMessage || "").trim();

    const entry = BY_CODE[c];
    if (entry) return compose(entry, fallbackMessage);

    if (c.endsWith("_requires_comfyui") || c.includes("comfyui")) {
        return compose(
            { message: fallbackMessage || "ComfyUI no está disponible.", hint: COMFY_HINT },
            fallbackMessage,
        );
    }

    const msg = String(fallbackMessage || "").trim();
    if (msg) return msg.includes(c) ? msg : `${msg} (${c})`;
    return c.replace(/_/g, " ");
}

/**
 * @param {unknown} detail — objeto FastAPI `detail` o cuerpo de error
 */
export function formatApiDetailObject(detail) {
    if (!detail) return "";
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
        return detail
            .map((x) => (typeof x === "string" ? x : x?.msg || JSON.stringify(x)))
            .join(" · ");
    }
    if (typeof detail !== "object") return String(detail);

    const code = detail.code || detail.error || "";
    const message = detail.message || "";
    if (code) return humanizeErrorCode(code, message);
    if (message) return message;
    return JSON.stringify(detail);
}

/**
 * @param {{ error?: string, message?: string, status?: string }|null|undefined} job
 */
export function formatJobFailure(job) {
    if (!job) return "La generación falló.";
    const code = String(job.error || "").trim();
    const message = String(job.message || "").trim();
    const text = humanizeErrorCode(code, message);
    return text || "La generación falló.";
}
