/**
 * ASSISTANT BRIDGE — Génesis/Halia
 *
 * Motor real: POST /api/assistant/chat (Ollama local + contexto por pantalla).
 * Fallback: mock contextual si el backend no está disponible.
 */

import { api } from "../../lib/api";
import {
    getAssistantProviderMeta,
    isCloudProviderConfigured,
    loadAssistantProvider,
} from "../../lib/assistantProviderStore";
import { getScreenInfo } from "./screenMap";

export const ASSISTANT_COMMANDS = {
    GENERATE_SCENE: "generate_scene",
    CONTINUE_STORY: "continue_story",
    REVISE_DIALOGUE: "revise_dialogue",
    STRUCTURE_CHAPTER: "structure_chapter",
    IMPROVE_DESCRIPTION: "improve_description",
};

const MOCK_REPLIES = [
    "Interesante dirección. ¿Qué pasaría si dejaras respirar el plano al inicio?",
    "Puedo estructurarlo en tres bloques editoriales. ¿Quieres que lo prepare?",
    "Sugiero un tono más sepia, con luz lateral cálida. ¿Lo apunto al brief?",
    "Eso encaja con la continuidad actual. Lo dejo listo para el generador.",
    "Buena intuición. Añadiría textura de película 35 mm y una pausa más larga.",
];

function resolveViewId(context) {
    const raw = context?.screen ?? context?.route?.replace(/^\//, "") ?? "";
    return raw || "global";
}

function buildRequestContext(context) {
    const viewId = resolveViewId(context);
    const info = getScreenInfo(viewId);
    return {
        screen_label: info.label,
        output_target: info.outputTarget,
        chips: info.chips ?? [],
        mode: context?.mode,
        creation_mode: context?.creation_mode,
        character_name: context?.character_name,
        selected_character: context?.selected_character,
        job_metadata: context?.job_metadata,
    };
}

function normalizeActions(actions) {
    if (!Array.isArray(actions)) return [];
    return actions.map((a, i) => ({
        id: a.id || a.action || `action-${i}`,
        label: a.label || a.action || "Acción",
        type: a.type || a.action || "suggest",
        action: a.action,
        enabled: a.enabled === true,
    }));
}

function assistantReply(data, context) {
    return {
        role: "assistant",
        content: data.text || "El asistente no devolvió texto. Vuelve a intentarlo.",
        createdAt: new Date().toISOString(),
        mode: context?.mode ?? "conversar",
        engine: data.engine,
        model: data.model,
        suggestions: data.suggestions || [],
        actions: normalizeActions(data.actions),
    };
}

function honestUnavailableReply(context, reason) {
    return {
        role: "assistant",
        content: reason,
        createdAt: new Date().toISOString(),
        mode: context?.mode ?? "conversar",
        engine: "sin_conexion",
        model: "local",
        source: "fallback",
        suggestions: [],
        actions: [],
    };
}

function mockReply(content, context) {
    return {
        role: "assistant",
        content,
        createdAt: new Date().toISOString(),
        mode: context?.mode ?? "conversar",
        engine: "fallback_demo",
        model: "mock",
        source: "fallback",
        suggestions: [],
        actions: [
            { id: "insert", label: "Insertar en pantalla", type: "insert", enabled: false, target: context?.outputTarget ?? "editor" },
            { id: "save", label: "Guardar en brief", type: "save", enabled: false, target: "brief" },
        ],
    };
}

function resolveUnavailableMessage(providerId) {
    const meta = getAssistantProviderMeta(providerId);
    if (providerId === "ollama") {
        return (
            "Asistente no conectado: el backend no respondió o Ollama no está activo. "
            + "Inicia el servidor API (puerto 8000) y ejecuta «ollama serve». "
            + "Luego pulsa Probar en el selector de proveedor."
        );
    }
    if (meta.storeId && !isCloudProviderConfigured(providerId)) {
        return (
            `${meta.label}: proveedor no configurado. Añade tu API key en Configurar motores → APIs cloud. `
            + "El chat cloud sigue en Preview (sin llamadas de pago)."
        );
    }
    return "No se pudo contactar con el servidor del asistente. Comprueba que el backend esté en marcha.";
}

/** Motor real — POST /api/assistant/chat → Ollama + contexto screenMap. */
export function createRealEngine(_config) {
    return {
        async sendMessage(text, context) {
            const viewId = resolveViewId(context);
            try {
                const r = await api.post("/assistant/chat", {
                    message: text,
                    current_view: viewId,
                    provider_id: loadAssistantProvider(),
                    context: buildRequestContext(context),
                });
                const pid = loadAssistantProvider();
                if (r.data?.engine === "mock" && pid !== "mock") {
                    return honestUnavailableReply(
                        context,
                        "Ollama está apagado o no tiene un modelo cargado, así que no hay respuesta real. "
                        + "Abre Ollama (o ejecuta «ollama serve») y vuelve a preguntar.",
                    );
                }
                const reply = assistantReply(r.data, context);
                reply.source = r.data?.engine === "mock" ? "fallback" : "backend";
                return reply;
            } catch (_err) {
                const pid = loadAssistantProvider();
                if (pid === "mock") {
                    return mockReply(MOCK_REPLIES[Math.floor(Math.random() * MOCK_REPLIES.length)], context);
                }
                return honestUnavailableReply(context, resolveUnavailableMessage(pid));
            }
        },

        async runCommand(commandId, context) {
            const viewId = resolveViewId(context);
            try {
                const r = await api.post("/assistant/chat", {
                    message: `Comando: ${commandId}`,
                    current_view: viewId,
                    provider_id: loadAssistantProvider(),
                    context: { ...buildRequestContext(context), mode: "comandos" },
                });
                if (r.data?.engine === "mock" && loadAssistantProvider() !== "mock") {
                    return {
                        ...honestUnavailableReply(
                            context,
                            `Comando «${commandId}»: Ollama está apagado, no se puede ejecutar. Ábrelo y repite.`,
                        ),
                        mode: "comandos",
                    };
                }
                const reply = { ...assistantReply(r.data, context), mode: "comandos" };
                reply.source = r.data?.engine === "mock" ? "fallback" : "backend";
                return reply;
            } catch (_err) {
                return {
                    ...honestUnavailableReply(
                        context,
                        `Comando «${commandId}»: ${resolveUnavailableMessage(loadAssistantProvider())}`,
                    ),
                    mode: "comandos",
                };
            }
        },
    };
}

/** Mock — tests y entornos sin backend. */
export function createMockEngine(_config) {
    return {
        async sendMessage(_text, context) {
            await new Promise(r => setTimeout(r, 650));
            return mockReply(MOCK_REPLIES[Math.floor(Math.random() * MOCK_REPLIES.length)], context);
        },
        async runCommand(commandId) {
            await new Promise(r => setTimeout(r, 800));
            return {
                role: "assistant",
                content: `Comando "${commandId}" preparado (mock). Pendiente de motor real.`,
                createdAt: new Date().toISOString(),
                mode: "comandos",
            };
        },
    };
}
