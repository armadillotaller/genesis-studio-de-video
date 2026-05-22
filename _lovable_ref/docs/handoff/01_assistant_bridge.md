# 01 · Assistant Bridge

Punto único de integración del Asistente IA. Toda la UI vive en `src/assistant/AssistantTripleMenu.tsx` y consume el contrato definido en `src/assistant/assistantBridge.ts`.

**Regla:** no se toca la UI. Solo se reemplaza la implementación del motor.

---

## 1. Contrato

```ts
// src/assistant/assistantBridge.ts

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

export interface AssistantMessage {
  role: "user" | "assistant" | "system";
  content: string;
  createdAt: string;
  mode?: AssistantMode;
  actions?: AssistantAction[];
}

export interface AssistantEngine {
  sendMessage: (text: string, context: AssistantContext) => Promise<AssistantMessage>;
  runCommand: (commandId: string, context: AssistantContext) => Promise<AssistantMessage>;
  startVoice?: () => Promise<void>;
  stopVoice?: () => Promise<void>;
  insertIntoCurrentScreen?: (content: string, target?: OutputTarget) => Promise<void>;
  getCurrentContext?: () => AssistantContext;
}
```

## 2. Sustituir `createMockEngine`

En `assistantBridge.ts`, la función `createMockEngine` devuelve un `AssistantEngine` con respuestas aleatorias. Cursor la reemplaza por una implementación real:

```ts
export function createRealEngine(config?: AssistantConfig): AssistantEngine {
  return {
    async sendMessage(text, context) {
      const reply = await callLLM({ text, context, config });
      return {
        role: "assistant",
        content: reply.content,
        createdAt: new Date().toISOString(),
        mode: context.mode ?? "conversar",
        actions: reply.actions,
      };
    },
    async runCommand(commandId, context) { /* ... */ },
    async insertIntoCurrentScreen(content, target) { /* ver §3 */ },
  };
}
```

Y en `AssistantTripleMenu.tsx` solo cambia el factory en el `useMemo`:

```ts
const engine = useMemo(() => createRealEngine(), []);
```

Nada más se toca de la UI.

## 3. Conectar "Insertar en pantalla"

El botón "Insertar en pantalla" emite una acción con `type: "insert"` y `target: OutputTarget`. Cursor debe:

1. Implementar `insertIntoCurrentScreen(content, target)` en el motor real.
2. Cada pantalla relevante (Director, Foto, Books, StoryBible) registra un handler global:

```ts
window.__GENESIS_INSERT__ = (content, target) => { /* setState local */ };
```

3. `insertIntoCurrentScreen` resuelve el handler activo según `target` y lo invoca.

Alternativa más limpia: un `AssistantInsertContext` con `Provider` en `Shell.tsx` (Cursor decide cuando enchufe).

## 4. Sliders de personalidad

Se persisten en `localStorage("genesis.assistant.v1")` con forma:

```ts
{ tone: number, character: number, rhythm: number, voiceEnabled: boolean }
```

El motor real debe leerlos al instanciarse y mapearlos al system prompt:

- `tone`: 0 profesional → 100 entusiasta
- `character`: 0 formal → 100 informal
- `rhythm`: 0 pausado → 100 dinámico

## 5. Comandos rápidos

Definidos en `ASSISTANT_COMMANDS`. La UI ya muestra: "Generar escena", "Continuar historia", "Revisar diálogo". Para añadir más comandos, ampliar el enum y la lista en `AssistantTripleMenu.tsx` — **esta es la única excepción** donde se puede tocar la UI.
