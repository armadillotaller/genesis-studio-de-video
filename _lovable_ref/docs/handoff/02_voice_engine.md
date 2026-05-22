# 02 · Voice Engine

Paquete `02_VOICE_ENGINE/` **no integrado** en Lovable. Cursor lo enchufa después sin tocar `AssistantTripleMenu.tsx`.

---

## 1. Estado actual

- **STT**: `webkitSpeechRecognition` con `lang = "es-ES"`. Fallback visual si la API no existe.
- **TTS**: `speechSynthesis` nativo del navegador, español.
- Ambos viven dentro de `AssistantTripleMenu.tsx` como placeholders. **No tocar ese archivo.**

## 2. Futuro: Whisper + ElevenLabs (u otros)

Cursor crea un archivo nuevo:

```
src/assistant/voiceEngine.ts
```

Que exporta:

```ts
export function createVoiceEngine(config): AssistantEngine {
  return {
    sendMessage, runCommand,
    async startVoice() { /* abrir mic, stream a Whisper */ },
    async stopVoice()  { /* cerrar stream */ },
  };
}
```

Y se inyecta en `AssistantTripleMenu.tsx` cambiando solo la línea:

```ts
const engine = useMemo(() => createVoiceEngine(config), []);
```

## 3. Reglas

1. **No tocar `AssistantTripleMenu.tsx`** salvo el `useMemo` del engine.
2. La UI ya gestiona estado visual (`isListening`, `voiceEnabled`). El motor real solo expone `startVoice/stopVoice`.
3. TTS debe respetar `voiceEnabled` de `localStorage("genesis.assistant.v1")`.
4. STT debe respetar el idioma del usuario (por defecto `es-ES`).
5. Streaming preferible a request-response para latencia baja.

## 4. Punto de inserción única

Todo se resuelve cambiando una factory. Cero refactor en UI. Cero refactor en bridge.
