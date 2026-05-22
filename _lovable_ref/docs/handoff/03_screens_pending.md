# 03 · Pantallas pendientes

Todas las pantallas siguientes están **cerradas visualmente** en Lovable y marcadas con el chip `Mock visual · motor pendiente`. Cursor enchufa el motor sin alterar el canon visual.

| Pantalla       | Archivo                          | Ruta               | Motor pendiente                                                 | Estado |
|----------------|----------------------------------|--------------------|------------------------------------------------------------------|--------|
| Continuity     | `src/screens/Continuity.tsx`     | `/continuidad`     | Character lock · Seed lock · Reference lock · Style lock         | Mock   |
| StoryBible     | `src/screens/StoryBible.tsx`     | `/story-bible`     | Persistencia + timeline editable de escenas                      | Mock   |
| ReviewRoom     | `src/screens/ReviewRoom.tsx`     | `/review`          | Comparador A/B/C, anotaciones, share link de revisión            | Mock   |
| ExportStudio   | `src/screens/ExportStudio.tsx`   | `/export`          | PSD · TIFF 16-bit · Lightroom · Capture One · DaVinci LUT · Frame.io · ICC · Fine-art | Mock   |
| CraftLibrary   | `src/screens/CraftLibrary.tsx`   | `/biblioteca-oficio` | Índice real de LoRAs, LUTs, papeles, películas, lentes, recetas | Mock   |
| Marketplace    | `src/screens/Marketplace.tsx`    | `/marketplace`     | Publicación + compra de LoRAs (Stripe vía Cursor)                | Mock   |
| Queue          | `src/screens/Queue.tsx`          | `/queue`           | Jobs reales de FLUX/WAN/Veo/Kling/Topaz                          | Mock   |

## Reglas

1. Mantener la estructura visual: `CanonHero`, `paper-panel`, cards, chips cobre.
2. Mantener el chip `Mock visual · motor pendiente` hasta que el motor esté en producción.
3. Si el motor requiere campos extra, ampliar tipos en `mocks/data.ts` sin romper consumidores.
4. Cualquier cambio que rompa el canon visual se devuelve a Lovable.
