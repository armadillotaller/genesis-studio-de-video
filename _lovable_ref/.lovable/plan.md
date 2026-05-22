# TAREA — Arquitectura pro de navegación + pantallas stub

**Estado:** pendiente · guardado para mañana.

Solo UI/stub. **Cero backend, motores, endpoints, pagos, auth, export real, marketplace real.** Páginas cerradas no se tocan salvo por su nueva ruta en el sidebar.

---

## 1. Reorganizar `src/app/nav.tsx` en 7 bloques

Sustituir el array `NAV` actual (6 bloques antiguos) por exactamente:

```
1. Crear        → Inicio, Crear Fotografía, Retrato con alma, Onírico, Imagen→Vídeo, Texto→Vídeo, Extender clip, Director
2. Laboratorio  → Efectos, Upscale, Focus Stacking, Cámara IA, Escultor, Personalizador
3. Referentes   → Artistas, Colecciones, Movimientos
4. Personajes   → Personajes, Entrenar LoRA, Continuidad (nuevo)
5. Proyectos    → Proyectos, Story Bible (nuevo), Sala de revisión (nuevo), Entrega / Export Studio (nuevo), Libros / Proyectos narrativos
6. Biblioteca   → Biblioteca de oficio (nuevo), Historial, Assets, LoRAs / Marketplace (nuevo)
7. Sistema      → Cola de motores, Ajustes, Apariencia, Academia / Recetario
```

- Retrato con alma y Onírico se mantienen dentro de **Crear** (no salen en el listado del brief pero son páginas cerradas; quedan accesibles).
- `FOOTER_NAV` queda vacío: Ajustes, Apariencia y Academia pasan a **Sistema**.

## 2. Actualizar `src/app/Sidebar.tsx` (rail desktop)

Reemplazar el array hardcoded `GROUPS` por 7 botones nuevos:

```
Crear       → /foto
Laboratorio → /effects
Referentes  → /referentes/artistas
Personajes  → /characters
Proyectos   → /projects
Biblioteca  → /biblioteca-oficio
Sistema     → /queue
```

Iconos: `GCrear, GLab, GReferentes, GMask, GProjects, GBook, GSettings`. El botón inferior de Ajustes desaparece (ya vive en Sistema). El toggle de tema se queda.

## 3. Iconos nuevos en `src/app/icons.tsx`

Line-art 24×24, stroke 1.5:
- `GContinuity` — rectángulos enlazados con cadena
- `GStoryBible` — libro con marca-página + estrella
- `GReview` — paneles A/B con tick
- `GExport` — bandeja con flecha + capas
- `GCraft` — paleta + regla técnica
- `GMarketplace` — etiqueta/tag con nodo

(`GBooks` ya existe.)

## 4. Crear 6 pantallas stub canónicas

Todas: `page` + `CanonHero` + `paper-panel`/`surface` + cards + chips cobre. Cada una con chip **"Mock visual · motor pendiente"** + panel **"Función futura"**.

| Archivo | Ruta | Contenido clave |
|---|---|---|
| `src/screens/Continuity.tsx` | `/continuidad` | 4 cards: Character lock · Seed lock · Reference lock · Style lock. Tira de 4 thumbs encadenados con halo cobre. |
| `src/screens/StoryBible.tsx` | `/story-bible` | 6 cards: Personajes · Lugares · Props · Paleta · LUT · Tono visual. Panel "Escenas del proyecto" con timeline horizontal mock. |
| `src/screens/ReviewRoom.tsx` | `/review` | Comparador A/B/C (3 thumbs grandes). Chips estado: Borrador · Propuesta · Aprobado · Entregado. Panel "Anotaciones" mock. Botón "Compartir enlace de revisión". |
| `src/screens/ExportStudio.tsx` | `/export` | Grid 2×4: PSD · TIFF 16-bit · Lightroom · Capture One · DaVinci LUT · Frame.io · Perfil ICC · Fine-art print. Panel "Preset de oficio" con 3 perfiles ficticios. Botón "Exportar selección" inactivo. |
| `src/screens/CraftLibrary.tsx` | `/biblioteca-oficio` | 6 cards: LoRAs · LUTs · Papeles · Películas · Lentes · Recetas de luz. Panel "Últimas adiciones" con 5 ítems mock. |
| `src/screens/Marketplace.tsx` | `/marketplace` | Tabs: Mis LoRAs · Comprados · Publicados. Grid 6 cards LoRA con chips privado/público, autor, "0 ventas". Aviso "Sin pagos reales — preparación para Cursor". |

## 5. Mejorar `src/screens/Queue.tsx` (Cola de motores)

Upgrade visual al canon (sigue siendo mock):
- `PageHeader` → `CanonHero` (eyebrow "Sistema · Cola de motores", título "Render farm").
- Fila de chips de motor: FLUX · WAN · Veo · Kling · Topaz (uno activo cobre).
- Cada job mock muestra: motor, créditos consumidos, prioridad (P0/P1/P2), botones mock `Reintentar · Log`.
- No tocar `mocks/data.ts` salvo añadir esos campos cosméticos.

## 6. Registrar rutas en `src/App.tsx`

```
/continuidad        → Continuity
/story-bible        → StoryBible
/review             → ReviewRoom
/export             → ExportStudio
/biblioteca-oficio  → CraftLibrary
/marketplace        → Marketplace
```

## 7. `src/app/Shell.tsx`

Añadir las 6 rutas nuevas + `/books` al array `NO_ASIDE` (páginas largas tipo Projects, sin `PreviewRail`).

---

## Lo que NO se toca

Inicio, Retrato con alma, Onírico, Foto, I2V, T2V, Extender clip, Director, Cámara IA, Escultor, Effects, Upscale, Focus Stacking, Personalizador, Characters, Training, Artists, ReferentesColecciones, ReferentesMovimientos, Gallery, Projects, Assets, Books, Academia, Settings, Appearance. Topbar, PreviewRail, ThemeProvider. Backend, motores, endpoints, lógica real.

## Canon obligatorio

`page` · `CanonHero` · `paper-panel`/`surface` oscuros · `card card-hover` · `chip` · `btn-primary` cobre · `eyebrow` · `h-display` · `font-mono` para metadatos. Nada de fondos claros genéricos, ni UI infantil.

## Entrega esperada

- Build OK (`tsc --noEmit` limpio).
- Lista exacta de archivos tocados.
- Mapa de navegación final (7 bloques con rutas).
- Capturas: sidebar con flyout abierto (Proyectos y Sistema), Story Bible, Export Studio, Biblioteca de oficio, Continuidad, Sala de revisión, Marketplace, Cola de motores.
- Confirmación: todo UI/stub, marcado "motor pendiente", preparado para que Cursor enchufe lógica después.

## Riesgo

Bajo. Cambios concentrados en `nav.tsx`, `Sidebar.tsx`, `App.tsx`, `Shell.tsx`, `icons.tsx` y 6 archivos nuevos. Cero refactor de pantallas existentes salvo el lavado de cara de Queue.
