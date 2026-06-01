/**
 * ASSISTANT BRIDGE — Génesis/Halia
 *
 * Motor real: POST /api/assistant/chat (Ollama local via backend).
 * Fallback: mock si el backend no está disponible.
 * Contrato: sustituir createMockEngine por createRealEngine sin tocar la UI.
 */

import { api } from "../../lib/api";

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

function mockReply(content, context) {
    return {
        role: "assistant",
        content,
        createdAt: new Date().toISOString(),
        mode: context?.mode ?? "conversar",
        actions: [
            { id: "insert", label: "Insertar en pantalla", type: "insert", target: context?.outputTarget ?? "editor" },
            { id: "save",   label: "Guardar en brief",     type: "save",   target: "brief" },
        ],
    };
}

/** Motor real — POST /api/assistant/chat → Ollama local vía backend. */
export function createRealEngine(_config) {
    return {
        async sendMessage(text, context) {
            try {
                const r = await api.post("/assistant/chat", {
                    message: text,
                    current_view: context?.screen ?? context?.route?.replace("/", "") ?? "",
                    context: {
                        outputTarget: context?.outputTarget,
                        mode: context?.mode,
                    },
                });
                const data = r.data;
                return {
                    role: "assistant",
                    content: data.text || MOCK_REPLIES[0],
                    createdAt: new Date().toISOString(),
                    mode: context?.mode ?? "conversar",
                    engine: data.engine,
                    actions: data.actions || [],
                };
            } catch (_err) {
                // Backend no disponible: fallback silencioso
                const fallback = MOCK_REPLIES[Math.floor(Math.random() * MOCK_REPLIES.length)];
                return mockReply(fallback, context);
            }
        },

        async runCommand(commandId, context) {
            try {
                const r = await api.post("/assistant/chat", {
                    message: `Comando: ${commandId}`,
                    current_view: context?.screen ?? "",
                    context: { mode: "comandos", outputTarget: context?.outputTarget },
                });
                const data = r.data;
                return {
                    role: "assistant",
                    content: data.text || `Comando "${commandId}" procesado.`,
                    createdAt: new Date().toISOString(),
                    mode: "comandos",
                    engine: data.engine,
                    actions: data.actions || [],
                };
            } catch (_err) {
                return {
                    role: "assistant",
                    content: `Comando "${commandId}" preparado. (Backend no disponible — fallback local.)`,
                    createdAt: new Date().toISOString(),
                    mode: "comandos",
                };
            }
        },
    };
}

/** Mock — se mantiene para tests y entornos sin backend. */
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
