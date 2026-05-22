# 06 · No tocar

Lista negra de archivos y pantallas que Cursor **no debe modificar** sin orden explícita del propietario del proyecto.

---

## 1. Asistente IA

- `src/assistant/AssistantTripleMenu.tsx` — UI canónica del botón triple. **Bloqueado.**
- `src/assistant/screenMap.ts` — mapeo ruta→contexto. Bloqueado salvo añadir rutas nuevas.
- `src/assistant/assistantBridge.ts` — **única excepción**: se puede reemplazar `createMockEngine` por el motor real. El resto del contrato no se toca.

## 2. Layout y navegación

- `src/app/Shell.tsx`
- `src/app/Sidebar.tsx`
- `src/app/Topbar.tsx`
- `src/app/PreviewRail.tsx`
- `src/app/UserMenu.tsx`
- `src/app/nav.tsx`
- `src/app/icons.tsx`

## 3. Canon visual

- `src/styles/tokens.css`
- `src/styles/base.css`
- `tailwind.config.ts`
- `src/theme/ThemeProvider.tsx`
- `src/theme/presets.ts`
- `src/components/ui.tsx`

## 4. Pantallas cerradas

Estas pantallas están cerradas visualmente. Solo se tocan para enchufar su motor, sin alterar layout, copy ni canon:

```
Hub · Foto · SoulPortrait · Oneiric · I2V · T2V · Extend · Director
Effects · Upscale · FocusStacking · CameraIA · Sculptor · Personalizador
Artists · ReferentesColecciones · ReferentesMovimientos
Characters · Training · Continuity
Projects · StoryBible · ReviewRoom · ExportStudio · Books
CraftLibrary · Marketplace
Queue · Settings · Appearance · Academia · Gallery · Assets
```

## 5. Reglas

1. Si una integración requiere cambio de UI, se devuelve a Lovable.
2. No introducir nuevos componentes globales (FAB, drawer, chatbot). Hay **uno solo**: `AssistantTripleMenu`.
3. No tocar `package.json` sin justificación explícita.
4. No introducir librerías que rompan el canon (Material UI, Chakra, etc.).
5. Cualquier asset nuevo debe respetar el manifest de `public/assets/`.
