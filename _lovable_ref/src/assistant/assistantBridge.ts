/**
 * ASSISTANT BRIDGE — Génesis/Halia
 * Contrato mock. Cursor reemplazará createMockEngine por el motor real
 * de 02_VOICE_ENGINE sin tocar la UI.
 */

export type AssistantMode =
  | "conversar" | "comandos" | "voz" | "guiar"
  | "escribir" | "revisar" | "estructurar";

export type OutputTarget =
  | "prompt" | "brief" | "shotlist" | "scene"
  | "export" | "continuity" | "editor";

export interface AssistantContext {
  screen: string;
  route: string;
  projectId?: string;
  outputTarget?: OutputTarget;
  selection?: string;
  cursorPosition?: number;
  mode?: AssistantMode;
  metadata?: Record<string, unknown>;
}

export interface AssistantAction {
  id: string;
  label: string;
  type: "insert" | "save" | "execute" | "export";
  target?: OutputTarget;
  payload?: unknown;
  icon?: string;
}

export interface AssistantMessage {
  role: "user" | "assistant" | "system";
  content: string;
  createdAt: string;
  mode?: AssistantMode;
  actions?: AssistantAction[];
}

export interface AssistantConfig {
  tone?: number;
  character?: number;
  rhythm?: number;
  voiceEnabled?: boolean;
  sttLang?: string;
  ttsLang?: string;
  ttsRate?: number;
  ttsPitch?: number;
}

export interface AssistantEngine {
  sendMessage: (text: string, context: AssistantContext) => Promise<AssistantMessage>;
  runCommand: (commandId: string, context: AssistantContext) => Promise<AssistantMessage>;
  startVoice?: () => Promise<void>;
  stopVoice?: () => Promise<void>;
  insertIntoCurrentScreen?: (content: string, target?: OutputTarget) => Promise<void>;
  getCurrentContext?: () => AssistantContext;
}

export const ASSISTANT_COMMANDS = {
  GENERATE_SCENE: "generate_scene",
  CONTINUE_STORY: "continue_story",
  REVISE_DIALOGUE: "revise_dialogue",
  STRUCTURE_CHAPTER: "structure_chapter",
  IMPROVE_DESCRIPTION: "improve_description",
} as const;
export type AssistantCommandId = typeof ASSISTANT_COMMANDS[keyof typeof ASSISTANT_COMMANDS];

const MOCK_REPLIES = [
  "Interesante dirección. ¿Qué pasaría si dejaras respirar el plano al inicio?",
  "Puedo estructurarlo en tres bloques editoriales. ¿Quieres que lo prepare?",
  "Sugiero un tono más sepia, con luz lateral cálida. ¿Lo apunto al brief?",
  "Eso encaja con la continuidad actual. Lo dejo listo para el generador.",
  "Buena intuición. Añadiría textura de película 35 mm y una pausa más larga.",
];

export function createMockEngine(_config?: AssistantConfig): AssistantEngine {
  return {
    async sendMessage(_text, context) {
      await new Promise(r => setTimeout(r, 650));
      return {
        role: "assistant",
        content: MOCK_REPLIES[Math.floor(Math.random() * MOCK_REPLIES.length)],
        createdAt: new Date().toISOString(),
        mode: context.mode ?? "conversar",
        actions: [
          { id: "insert", label: "Insertar en pantalla", type: "insert", target: context.outputTarget ?? "editor", icon: "FileEdit" },
          { id: "save",   label: "Guardar en brief",     type: "save",   target: "brief",                            icon: "Save" },
        ],
      };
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
