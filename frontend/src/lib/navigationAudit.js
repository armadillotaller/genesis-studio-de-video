/**
 * Inventario menú visible → viewId → componente (Fase 6E).
 * Referencia única; no sustituye wiring en App.js.
 *
 * Estados: PRODUCTIVO_REAL | HUB_FRONTEND_OK | PREVIEW_FUTURO_OK | ROTO | DUPLICADO | FALTA_PAGINA
 */

export const NAV_STATUS = {
    PRODUCTIVO_REAL: "PRODUCTIVO_REAL",
    HUB_FRONTEND_OK: "HUB_FRONTEND_OK",
    PREVIEW_FUTURO_OK: "PREVIEW_FUTURO_OK",
    ROTO: "ROTO",
    DUPLICADO: "DUPLICADO",
    FALTA_PAGINA: "FALTA_PAGINA",
};

/** Entradas del flyout rail (navGroups NAV_EQUIVALENCE) + vistas internas. */
export const NAV_INVENTORY = [
    { menu: "Inicio", viewId: "home", component: "HubHomePanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Crear", viewId: "crear_guiado", component: "CrearGuiadoPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Crear Fotografía", viewId: "foto", component: "CrearFotografiaPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Retrato con alma", viewId: "stub_soul_portrait", component: "LovableStubPanel", status: NAV_STATUS.PREVIEW_FUTURO_OK },
    { menu: "Onírico", viewId: "oneiric", component: "OneiricHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Imagen → Vídeo", viewId: "i2v", component: "Img2VidPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Texto → Vídeo", viewId: "t2v", component: "Text2VidPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Extender clip", viewId: "extend", component: "ExtendPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Control de movimiento", viewId: "motion", component: "MotionPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Generar imagen", viewId: "img_gen", component: "ImageLabPanel (FLUX)", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Director prompts", viewId: "narrative_prompt", component: "NarrativePromptDirectorPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Efectos", viewId: "effects", component: "ImageLabPanel (effects)", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Upscale", viewId: "upscale", component: "ImageLabPanel (upscale)", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Focus Stacking", viewId: "stub_focus_stacking", component: "LovableStubPanel", status: NAV_STATUS.PREVIEW_FUTURO_OK },
    { menu: "Cámara IA", viewId: "camera_ia", component: "CameraAnglePanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Tu foto + texto", viewId: "klein_edit", component: "KleinEditPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Escultor", viewId: "sculptor", component: "SculptorPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Personalizador", viewId: "personalizador", component: "PersonalizadorPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Artistas", viewId: "artist_styles", component: "ArtistStylePanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Carboncillo NGN-01", viewId: "ngn_carboncillo", component: "NgnCarboncilloPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Colecciones", viewId: "ref_collections", component: "CollectionsHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Movimientos", viewId: "ref_movements", component: "MovementsHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Personajes", viewId: "characters", component: "CharactersWorkshop", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Entrenar LoRA", viewId: "training", component: "TrainingPanel", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Continuidad", viewId: "continuity", component: "ContinuityPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Proyectos", viewId: "projects", component: "ProjectsHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    /* projects: crear/editar/activo localStorage; enlaces a motores reales */
    { menu: "Story Bible", viewId: "story_bible", component: "StoryBiblePanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Sala de revisión", viewId: "review_room", component: "ReviewRoomPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Export Studio", viewId: "export_studio", component: "ExportStudioPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Libros", viewId: "books", component: "BooksHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Biblioteca de oficio", viewId: "craft_library", component: "CraftLibraryPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Historial", viewId: "gallery", component: "Gallery", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Activos", viewId: "assets", component: "AssetsRepositoryPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "LoRAs / Marketplace", viewId: "marketplace", component: "LoraMarketplace", status: NAV_STATUS.PRODUCTIVO_REAL },
    { menu: "Cola de motores", viewId: "queue", component: "QueuePanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Ajustes", viewId: "settings_hub", component: "SettingsHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Apariencia", viewId: "appearance_hub", component: "AppearanceHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    { menu: "Academia", viewId: "academia", component: "AcademiaHubPanel", status: NAV_STATUS.HUB_FRONTEND_OK },
    /* Vistas internas (no flyout principal) */
    { menu: "(interno)", viewId: "char_lib", component: "→ characters", status: NAV_STATUS.DUPLICADO },
    { menu: "(interno)", viewId: "char_create", component: "→ characters", status: NAV_STATUS.DUPLICADO },
    { menu: "(interno)", viewId: "lora_train", component: "→ characters / training", status: NAV_STATUS.DUPLICADO },
];

export function inventoryByViewId(viewId) {
    return NAV_INVENTORY.find((r) => r.viewId === viewId) || null;
}
