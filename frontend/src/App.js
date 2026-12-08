import { useCallback, useEffect, useMemo, useRef, useState, lazy, Suspense } from "react";
import { api, absUrl, formatAxiosDetail, isUnserviceableLocalVideoPath, shouldShowJobInHistory } from "./lib/api";
import { formatJobFailure } from "./lib/apiErrors";
import { useJobPoll } from "./lib/useJobPoll";
import { displayJobTitle } from "./lib/jobDisplay";
import { canPreviewJob } from "./lib/jobMedia";
import { saveLoraPack } from "./lib/genesisLoraPack";
import EngineDialog from "./components/EngineDialog";
import { Img2VidPanel, Text2VidPanel, ExtendPanel, MotionPanel } from "./components/Panels";
import CameraAnglePanel from "./components/CameraAnglePanel";
import KleinEditPanel from "./components/KleinEditPanel";
import PersonalizadorPanel from "./components/PersonalizadorPanel";
import SculptorPanel from "./components/SculptorPanel";
import IdentityEditPanel from "./components/IdentityEditPanel";
const CharacterEvolutionPanel = lazy(() => import("./components/CharacterEvolutionPanel"));
const NarrativePromptDirectorPanel = lazy(() => import("./components/NarrativePromptDirectorPanel"));
const TrainingPanel = lazy(() => import("./components/TrainingPanel"));
import Gallery from "./components/Gallery";
import ImageLabPanel from "./components/ImageLabPanel";
import CrearFotografiaPanel from "./components/CrearFotografiaPanel";
import CrearAsistentePanel from "./components/CrearAsistentePanel";
import EstudioPersonajePanel from "./components/EstudioPersonajePanel";
import CrearGuiadoPanel from "./components/CrearGuiadoPanel";
import ImageLightbox from "./components/ImageLightbox";
import JobPreviewModal from "./components/JobPreviewModal";
import CharactersWorkshop from "./components/CharacterPanel";
import ArtistStylePanel from "./components/ArtistStylePanel";
import NgnCarboncilloPanel from "./components/NgnCarboncilloPanel";
import LoraMarketplace from "./components/LoraMarketplace";
import ExportStudioPanel from "./components/ExportStudioPanel";
import AcademiaHubPanel from "./components/AcademiaHubPanel";
import BooksHubPanel from "./components/BooksHubPanel";
import ProjectsHubPanel from "./components/ProjectsHubPanel";
import ActiveProjectBanner from "./components/ActiveProjectBanner";
import StoryBiblePanel from "./components/StoryBiblePanel";
import ReviewRoomPanel from "./components/ReviewRoomPanel";
import CraftLibraryPanel from "./components/CraftLibraryPanel";
import SettingsHubPanel from "./components/SettingsHubPanel";
import AppearanceHubPanel from "./components/AppearanceHubPanel";
import OneiricHubPanel from "./components/OneiricHubPanel";
import CollectionsHubPanel from "./components/CollectionsHubPanel";
import MovementsHubPanel from "./components/MovementsHubPanel";
import ContinuityPanel from "./components/ContinuityPanel";
import QueuePanel from "./components/QueuePanel";
import AssetsRepositoryPanel from "./components/AssetsRepositoryPanel";
import {
    buildContinuityDirectorApplication,
    buildContinuityExtendApplication,
    buildContinuityFotoApplication,
    buildContinuityGuide,
    buildContinuityJobMetadata,
    buildContinuitySummary,
    continuityLockStatus,
} from "./lib/continuityEngine";
import { getContinuityProfile, setSelectedContinuityProfileId } from "./lib/continuityStore";
import { getActiveProjectId, getActiveProject, ensureDefaultActiveProject } from "./lib/projectsStore";
import { applyDocumentTheme, readStoredTheme } from "./lib/themeBootstrap";
import { assignJobToProject, getJobProject } from "./lib/jobProjectStore";
import "./components/continuity-lovable.css";
import AssistantTripleMenu from "./components/assistant/AssistantTripleMenu";
import StudioShell from "./components/shell/StudioShell";
import StudioTopbar from "./components/shell/StudioTopbar";
import StudioSidebar from "./components/shell/StudioSidebar";
import StudioPreviewRail from "./components/shell/StudioPreviewRail";
import StudioNavRail from "./components/shell/StudioNavRail";
import {
    BookOpen, Bot, Brush, Camera, ChevronLeft, ChevronRight, Cloud, Cpu, Download, Film, FolderOpen,
    GraduationCap, History, Home, Image as ImageIcon, Landmark, Layers, Loader2, Maximize2, Moon, Palette,
    PenLine, Play, Scroll, Settings2, SlidersHorizontal, Sparkles, Sun, Trash2, Users, Video, Wand2, X, Zap,
    Aperture, Pencil,
} from "lucide-react";
import {
    EFFECT_THUMBS,
    ILLUSTRATION_CAROUSEL_TO_STYLE,
    ILLUSTRATION_PRESETS,
    ILLUSTRATION_PROMPTS,
    PRESET_THUMBS,
} from "./stylePresetCatalog";
import "./App.css";
import PageNav from "./components/studio/PageNav";
import { HOME_VIEW, parentViewFor } from "./lib/navigation";
import HubHomePanel from "./components/HubHomePanel";
import LovableStubPanel from "./components/LovableStubPanel";
import GenesisTopbar from "./components/shell/GenesisTopbar";
import { isStubView } from "./lib/lovableStubRegistry";
import { shouldShowPreviewRail } from "./lib/shellLayout";

const ILLUSTRATION_ICONS = { Landmark, Scroll, BookOpen, Layers, PenLine };

const CONTINUITY_LOCK_LABELS = {
    character: "Personaje",
    seed: "Seed",
    style: "Estilo",
    palette: "Paleta",
    reference: "Referencia",
    negative: "Negativo",
};

function ContinuityGuideBanner({ guide, onDismiss, onCopy }) {
    if (!guide?.text) return null;
    const activeLocks = guide.locks
        ? Object.entries(guide.locks).filter(([, on]) => on).map(([k]) => CONTINUITY_LOCK_LABELS[k] || k)
        : [];
    return (
        <div className="cf-continuity-banner" data-testid="continuity-guide-banner">
            <div className="cf-continuity-banner__body">
                <p className="cf-continuity-banner__label">
                    Perfil activo · {guide.name}
                    {guide.summary ? ` · ${guide.summary}` : ""}
                </p>
                {activeLocks.length > 0 && (
                    <p className="cf-continuity-banner__locks" data-testid="continuity-guide-locks">
                        {activeLocks.map((label) => (
                            <span key={label} className="cf-continuity-banner__chip">{label}</span>
                        ))}
                    </p>
                )}
                <p className="cf-continuity-banner__text">{guide.text}</p>
            </div>
            <div className="cf-continuity-banner__actions">
                <button type="button" className="cf-continuity-btn" onClick={onCopy}>Copiar</button>
                <button type="button" className="cf-continuity-btn" onClick={onDismiss}>Cerrar</button>
            </div>
        </div>
    );
}

/* ══════════════════════════════════════════════════════════
   Datos de UI (nav, módulos del ecosistema, presets, efectos)
   ══════════════════════════════════════════════════════════ */

/* TopBar: módulos principales del ecosistema */
const TOP_MENU = [
    { id: "home",       label: "Inicio",     icon: Home,       view: "i2v" },
    { id: "foto",       label: "Crear Foto", icon: Camera,     view: "foto", highlight: true },
    { id: "sculptor",   label: "Escultor",   icon: Brush,      view: "sculptor" },
    { id: "characters", label: "Personajes", icon: Users,      view: "characters" },
    { id: "camera_ia",   label: "Cámara IA",  icon: Camera,     view: "camera_ia" },
    { id: "n_prompt",    label: "Director",   icon: PenLine,       view: "narrative_prompt" },
    { id: "training",   label: "Entrenar",   icon: GraduationCap, view: "training" },
    { id: "effects",    label: "Efectos",    icon: Palette,       view: "effects" },
    { id: "upscale",    label: "Upscale",    icon: Maximize2,     view: "upscale" },
    { id: "artists",    label: "Artistas",   icon: Palette,       view: "artist_styles", highlight: true },
    { id: "ngn",        label: "Carboncillo", icon: Pencil,       view: "ngn_carboncillo" },
    { id: "history",    label: "Historial",  icon: History,       view: "gallery" },
];

/* Sidebar izquierdo: accesos a sub-herramientas */
const NAV_ITEMS = [
    { id: "foto",             label: "Crear Foto",       icon: Camera, highlight: true },
    { id: "i2v",              label: "Imagen → Vídeo",   icon: Video },
    { id: "t2v",              label: "Texto → Vídeo",    icon: Sparkles },
    { id: "extend",           label: "Extender clip",    icon: Film },
    { id: "sculptor",         label: "Escultor",          icon: Brush },
    { id: "characters",       label: "Personajes",       icon: Users },
    { id: "camera_ia",        label: "Cámara IA",        icon: Camera },
    { id: "narrative_prompt", label: "Director prompts", icon: PenLine },
    { id: "training",         label: "Entrenar LoRA",    icon: GraduationCap },
    { id: "personalizador",   label: "Personalizador",   icon: SlidersHorizontal },
    { id: "effects",          label: "Efectos",          icon: Palette },
    { id: "upscale",          label: "Upscale 4K",       icon: Maximize2 },
    { id: "artist_styles",    label: "Colecciones Artista", icon: Palette },
    { id: "ngn_carboncillo",  label: "Carboncillo NGN-01", icon: Pencil },
    { id: "gallery",          label: "Historial",        icon: History },
];

const MODE_TABS = [
    { id: "foto",  label: "Fotografía", icon: Camera,    match: ["foto", "crear", "crear_guiado"],                                                               target: "crear", highlight: true },
    { id: "video", label: "Vídeo",      icon: Video,     match: ["i2v", "t2v", "extend", "motion"],                                                               target: "i2v" },
    { id: "image", label: "Imagen",     icon: ImageIcon, match: ["img_gen", "effects", "upscale", "gallery", "artist_styles", "ngn_carboncillo"],                               target: "img_gen" },
    { id: "agent", label: "Agente",     icon: Bot,       match: ["characters", "personalizador", "sculptor", "camera_ia", "narrative_prompt", "training"],        target: "narrative_prompt" },
];

const QUICK_ACTIONS = [
    { id: "crear", label: "Crear", icon: Aperture, view: "crear" },
    { id: "img_gen", label: "Generar imagen", icon: Wand2, view: "img_gen" },
    { id: "i2v",         label: "Imagen → Vídeo",  icon: Video,     view: "i2v" },
    { id: "t2v",         label: "Texto → Vídeo",   icon: Sparkles,  view: "t2v" },
    { id: "extend",      label: "Extender clip",   icon: Film,      view: "extend" },
    { id: "sculptor",    label: "Escultor",         icon: Brush,     view: "sculptor" },
    { id: "characters",  label: "Personajes",      icon: Users,     view: "characters" },
    { id: "camera_ia",   label: "Cámara IA",       icon: Camera,    view: "camera_ia" },
    { id: "n_prompt",    label: "Director prompts", icon: PenLine,  view: "narrative_prompt" },
    { id: "personalizador", label: "Personalizador", icon: SlidersHorizontal, view: "personalizador" },
    { id: "upscale",     label: "Upscale 4K",      icon: Maximize2, view: "upscale" },
    { id: "effects",     label: "Efectos",         icon: Palette,   view: "effects" },
    { id: "gallery",     label: "Historial",       icon: History,   view: "gallery" },
    { id: "artist_styles", label: "Artistas",      icon: Landmark,  view: "artist_styles" },
    { id: "ngn_carboncillo", label: "Carboncillo",  icon: Pencil,    view: "ngn_carboncillo" },
    { id: "projects",    label: "Proyectos",       icon: FolderOpen, view: "projects" },
    { id: "continuity",  label: "Continuidad",     icon: Film,      view: "continuity" },
    { id: "assets",      label: "Activos",         icon: FolderOpen, view: "assets" },
    { id: "queue",       label: "Cola",            icon: Layers,    view: "queue" },
    { id: "oneiric",     label: "Onírico",         icon: Wand2,     view: "oneiric" },
    { id: "marketplace", label: "Marketplace",     icon: Sparkles,  view: "marketplace" },
];

const PRESETS = [
    { id: "cinema",   title: "Cinematográfico", desc: "Cine, teal-orange", icon: Film,      tone: 0, thumb: PRESET_THUMBS.cinema },
    { id: "anime",    title: "Anime",            desc: "Trazo limpio",       icon: Sparkles,  tone: 1, thumb: PRESET_THUMBS.anime },
    { id: "portrait", title: "Retrato",          desc: "Primer plano, dof",  icon: Users,     tone: 2, thumb: PRESET_THUMBS.portrait },
    { id: "wide",     title: "Plano general",    desc: "Gran angular",       icon: Layers,    tone: 3, thumb: PRESET_THUMBS.wide },
    { id: "macro",    title: "Macro",            desc: "Detalle extremo",    icon: ImageIcon, tone: 4, thumb: PRESET_THUMBS.macro },
    { id: "loop",     title: "Loop perfecto",    desc: "Bucle natural",      icon: Play,      tone: 5, thumb: PRESET_THUMBS.loop },
];

const PRESET_PROMPTS = {
    cinema:
        "Plano cinematográfico, luz dorada, teal y naranja, profundidad de campo, grano de película sutil, encuadre anamórfico",
    anime: "Estilo anime limpio, trazos nítidos, colores saturados equilibrados, cámara estable, sin deformaciones",
    portrait: "Retrato cinematográfico, luz suave en el rostro, poca profundidad de campo, bokeh delicado, piel natural",
    wide: "Plano general gran angular, horizonte estable, atmósfera épica, detalle del entorno, sin distorsión excesiva",
    macro: "Macro extremo, textura detallada, profundidad de campo muy reducida, luz lateral dramática",
    loop: "Bucle visual coherente, movimiento cíclico natural, continuidad perfecta al cerrar el ciclo",
    ...ILLUSTRATION_PROMPTS,
};

const EFFECTS = [
    { id: "filmgrain", title: "Film grain",     desc: "Grano fotoquímico",  icon: Sparkles, tone: 0, thumb: EFFECT_THUMBS.filmgrain },
    { id: "bw",        title: "Blanco y negro", desc: "Alto contraste",     icon: Layers,   tone: 4, thumb: EFFECT_THUMBS.bw },
    { id: "bloom",     title: "Bloom suave",    desc: "Brillo difuminado",  icon: Zap,      tone: 1, thumb: EFFECT_THUMBS.bloom },
    { id: "vintage",   title: "Vintage",        desc: "Color vintage 70s",  icon: Palette,  tone: 3, thumb: EFFECT_THUMBS.vintage },
    { id: "lowlight",  title: "Low light",      desc: "Atmósfera nocturna", icon: Moon,     tone: 2, thumb: EFFECT_THUMBS.lowlight },
    { id: "vivid",     title: "Vivid",          desc: "Saturación viva",    icon: Sparkles, tone: 5, thumb: EFFECT_THUMBS.vivid },
];

const TOOLS = [
    { id: "i2v",         title: "Imagen → Vídeo",   desc: "Anima fotos",            icon: Video,     view: "i2v" },
    { id: "t2v",         title: "Texto → Vídeo",    desc: "Genera desde prompt",    icon: Sparkles,  view: "t2v" },
    { id: "sculptor",    title: "Escultor de Cuerpo", desc: "Inpaint con sliders anatómicos", icon: Brush, view: "sculptor" },
    { id: "characters",  title: "Personajes",       desc: "Ficha maestra, dataset, Kohya y uso en generadores", icon: Users, view: "characters" },
    { id: "camera_ia",   title: "Cámara IA",        desc: "Nuevas vistas y ángulos desde una foto", icon: Camera, view: "camera_ia" },
    { id: "klein_edit",  title: "Tu foto + texto",  desc: "Tu foto + botones: desnudo, mamada, trío, DP. Mantiene tu cara", icon: Wand2, view: "klein_edit" },
    { id: "n_prompt",    title: "Director de prompts", desc: "IA textual: narrativa, prompts y briefings para foto/serie/vídeo", icon: PenLine, view: "narrative_prompt" },
    { id: "extend",      title: "Extender clip",    desc: "Continúa una toma",      icon: Film,      view: "extend" },
    { id: "personalizador", title: "Personalizador", desc: "Prompts y carpetas locales", icon: SlidersHorizontal, view: "personalizador" },
    { id: "gallery",     title: "Historial",        desc: "Tus generaciones",       icon: History,   view: "gallery" },
    { id: "effects",     title: "Efectos",          desc: "Estilos y filtros",      icon: Palette,   view: "effects" },
    { id: "upscale",     title: "Upscale 4K",       desc: "Mejora resolución",      icon: Maximize2, view: "upscale" },
];

const HERO_COPY = {
    estudio_personaje: { title: "Estudio de personaje",          sub: "De las fotos al personaje listo: recortes, canónigo y LoRA, en orden." },
    crear: { title: "Crear",                                   sub: "Dime qué quieres y el programa elige el motor. Te lo cuenta antes de generar." },
    crear_guiado: { title: "Crear (ilustración guiada)",                            sub: "Ilustración o fotografía. Una pregunta y el motor prepara el resto." },
    foto:        { title: "Crear Fotografía",                      sub: "Texto + modelo + pose + lugar + estilo → imagen real. FLUX y ComfyUI como motores invisibles." },
    foto_refs:   { title: "Tú en otra escena",                   sub: "Tus fotos (tu cara y cuerpo) + fotos de la escena a imitar · ComfyUI te coloca en esas poses y situaciones. Álbum: una imagen por cada escena." },
    i2v:         { title: "Crea a la velocidad del pensamiento",  sub: "Anima imágenes, escribe escenas o construye personajes — todo en un solo lugar." },
    t2v:         { title: "Convierte ideas en vídeo",              sub: "Describe la escena y deja que Génesis la genere por ti." },
    extend:      { title: "Continúa cualquier vídeo",              sub: "Sube un clip y prolonga la narrativa con coherencia visual." },
    characters:  { title: "Personajes",                            sub: "La ficha es el archivo maestro: biblioteca, referencias y dataset por personaje; el entrenamiento LoRA (Kohya) es una fase dentro de esa ficha." },
    camera_ia:   { title: "Cámara IA · Multiángulo",              sub: "Foto multiángulo por proveedor externo (mock hoy; fal/Replicate después). ComfyUI solo legacy opcional." },
    narrative_prompt: { title: "Director de prompts · IA textual", sub: "Modelo seleccionable (p. ej. Gemma Aggressive E4B vía Ollama): narrativa, prompts maestros, shot list y briefings. El motor de imagen/vídeo consume el texto; aquí no se generan píxeles." },
    img_gen:     { title: "Laboratorio de imagen",                 sub: "Efectos y upscale locales; FLUX (HF o local) para texto→imagen. Exporta PNG a Imagen → Vídeo o personajes." },
    gallery:     { title: "Historia · Galería",                    sub: "Todas tus generaciones en una vista." },
    effects:     { title: "Efectos fotográficos",                  sub: "Estilos, look y filtros aplicables a cualquier resultado." },
    upscale:     { title: "Upscale y mejora",                      sub: "Aumenta resolución y limpia ruido con un clic." },
    personalizador: { title: "Personalizador de prompts",          sub: "Arma prompts para imagen/vídeo, revisa la carpeta local de referencias y envía al generador." },
    sculptor:      { title: "Escultor de Cuerpo",                  sub: "Pinta la zona, ajusta los sliders y genera: inpaint + LoRA sliders aplicados solo a la máscara." },
    training:      { title: "Entrenamiento LoRA (Kohya)",          sub: "Prepara el dataset, lanza Kohya sd-scripts y ajusta los sliders de LoRA de identidad y edad." },
    char_evolution: { title: "Evolución de personaje", sub: "Cambia la edad en una foto: sube imagen, elige edad objetivo y genera. Solo local · ComfyUI." },
    ngn_carboncillo: { title: "Carboncillo NGN-01", sub: "Convierte tus fotografías en dibujo a grafito y plumilla con el perfil Naturalismo gráfico nórdico." },
    artist_styles: { title: "Colecciones de Artista",              sub: "Genera imágenes en el estilo de artistas seleccionados, convierte fotos a ese estilo o crea series completas." },
};

/* ══════════════════════════════════════════════════════════
   Auxiliares
   ══════════════════════════════════════════════════════════ */

function StageBar({ job }) {
    if (!job) return null;
    const pct = job.progress || 0;
    const isDone = job.status === "completed";
    const isErr  = job.status === "failed";
    const color  = isErr ? "var(--err)" : isDone ? "var(--ok)" : "var(--accent)";
    return (
        <div className="g2-stagebar">
            <div className="g2-stagebar__top">
                <div className="flex items-center gap-2 min-w-0">
                    {!isDone && !isErr && <Loader2 size={13} className="animate-spin" style={{ color }} />}
                    <span className="g2-stagebar__label">{job.stage || job.status}</span>
                </div>
                <span className="g2-stagebar__pct" style={{ color }}>{pct}%</span>
            </div>
            <div className="g2-stagebar__msg">{job.message}</div>
            <div className="g2-stagebar__track">
                <div className="g2-stagebar__fill" style={{ width: `${pct}%`, background: color }} />
            </div>
        </div>
    );
}

function HorizontalCarousel({ title, action, children, testid }) {
    const trackRef = useRef(null);
    const scroll = (dir) => {
        const el = trackRef.current;
        if (!el) return;
        el.scrollBy({ left: dir * (el.clientWidth * 0.8), behavior: "smooth" });
    };
    return (
        <section className="g2-carousel" data-testid={testid}>
            <header className="g2-carousel__head">
                <h3 className="g2-carousel__title">{title}</h3>
                <div className="g2-carousel__ctrls">
                    {action}
                    <button className="g2-carousel__arrow" onClick={() => scroll(-1)} aria-label="Anterior">
                        <ChevronLeft size={16} />
                    </button>
                    <button className="g2-carousel__arrow" onClick={() => scroll(1)} aria-label="Siguiente">
                        <ChevronRight size={16} />
                    </button>
                </div>
            </header>
            <div className="g2-carousel__track" ref={trackRef}>
                {children}
            </div>
        </section>
    );
}

function ThemeToggle({ theme, onToggle }) {
    return (
        <button
            className="g2-theme-toggle"
            onClick={onToggle}
            aria-label={`Cambiar a tema ${theme === "dark" ? "claro" : "oscuro"}`}
            title={`Tema: ${theme === "dark" ? "oscuro" : "claro"}`}
            data-testid="theme-toggle"
        >
            <span className={`g2-theme-toggle__thumb${theme === "dark" ? " g2-theme-toggle__thumb--right" : ""}`}>
                {theme === "dark" ? <Moon size={13}/> : <Sun size={13}/>}
            </span>
            <span className="g2-theme-toggle__icon"><Sun size={12} /></span>
            <span className="g2-theme-toggle__icon"><Moon size={12} /></span>
        </button>
    );
}

/* ══════════════════════════════════════════════════════════
   App
   ══════════════════════════════════════════════════════════ */

export default function App() {
    const [theme,        setTheme]        = useState(() => readStoredTheme());
    const [view,         setView]         = useState(HOME_VIEW);
    const [engineStatus, setEngineStatus] = useState(null);
    const [dialogOpen,   setDialogOpen]   = useState(false);
    const [jobs,         setJobs]         = useState([]);
    const [currentJob,   setCurrentJob]   = useState(null);
    const [submitting,   setSubmitting]   = useState(false);
    const [apiError,     setApiError]     = useState(null);
    const [comfyUiBusy,  setComfyUiBusy]  = useState(false);
    const [promptPrefill, setPromptPrefill] = useState({ text: "", nonce: 0 });
    const [fotoPrefill, setFotoPrefill] = useState({ characterId: null, nonce: 0 });
    const [fotoRefsPrefill, setFotoRefsPrefill] = useState({ nonce: 0 });
    /** Pestaña inicial del taller Personajes (también alias legacy: char_lib | char_create | lora_train). */
    const [charactersTab, setCharactersTab] = useState("char_lib");
    const [imageLabEffectId, setImageLabEffectId] = useState(null);
    const [illusStylePrefill, setIllusStylePrefill] = useState({ id: "", nonce: 0 });
    const [fluxPromptPrefill, setFluxPromptPrefill] = useState({ text: "", nonce: 0 });
    const [directorScene, setDirectorScene] = useState({ text: "", nonce: 0 });
    const [continuityGuide, setContinuityGuide] = useState(null);
    const [continuityPrefill, setContinuityPrefill] = useState({
        target: null,
        nonce: 0,
        narrative: "",
        styleRef: "",
        negativeAppend: "",
        profileName: "",
        profileId: "",
        instruction: "",
        goal: "",
    });
    const [previewMediaError, setPreviewMediaError] = useState(false);
    const [lightboxImageUrl, setLightboxImageUrl] = useState(null);
    const [previewJob, setPreviewJob] = useState(null);
    const localVideoPathWarnedRef = useRef(null);

    useEffect(() => {
        ensureDefaultActiveProject();
    }, []);

    const refreshStatus = useCallback(async () => {
        try {
            const r = await api.get("/engine/status");
            setEngineStatus(r.data);
        } catch { /* ignore */ }
    }, []);

    const handleComfyUiAction = useCallback(async (restart = false) => {
        setComfyUiBusy(true);
        setApiError(null);
        try {
            await api.post("/engine/comfyui/start", null, {
                params: { restart: Boolean(restart), wait_sec: 120 },
                timeout: 150000,
            });
            await refreshStatus();
        } catch (err) {
            const detail = err?.response?.data?.detail;
            const msg = typeof detail === "object"
                ? [
                    detail.message || detail.error,
                    detail.launch_detail,
                    detail.comfyui_url,
                ].filter(Boolean).join(" · ") || "ComfyUI no arrancó."
                : (detail || err?.message || "ComfyUI no arrancó.");
            setApiError(msg);
        } finally {
            setComfyUiBusy(false);
        }
    }, [refreshStatus]);

    const refreshJobs = useCallback(async () => {
        try {
            const r = await api.get("/jobs?limit=40");
            const list = Array.isArray(r.data) ? r.data.filter(shouldShowJobInHistory) : [];
            setJobs(list);
        } catch { /* ignore */ }
    }, []);

    const activeJobId = currentJob?.id && !["completed", "failed", "cancelled"].includes(currentJob.status)
        ? currentJob.id
        : null;

    useEffect(() => {
        if (currentJob) return;
        const fresh = jobs.filter((j) => {
            if (j.status !== "running" && j.status !== "queued") return false;
            const t = Date.parse(j.created_at || "");
            return Number.isFinite(t) && Date.now() - t < 3 * 60 * 60 * 1000;
        });
        fresh.sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
        if (fresh[0]) setCurrentJob(fresh[0]);
    }, [jobs, currentJob]);

    useJobPoll(activeJobId, {
        enabled: Boolean(activeJobId),
        intervalMs: 1200,
        onUpdate: (j) => {
            setCurrentJob(j);
            setJobs((prev) => [j, ...prev.filter((x) => x.id !== j.id)]);
        },
        onTerminal: async (j) => {
            setSubmitting(false);
            if (j.status === "completed") {
                const pid = getActiveProjectId();
                if (pid && !getJobProject(j.id)) {
                    assignJobToProject(j.id, pid);
                }
            }
            if (j.status === "failed") {
                const msg = formatJobFailure(j);
                setApiError(msg);
                if (j.type === "i2v") {
                    console.error("[I2V] job failed", { id: j.id, message: j.message, error: j.error });
                }
            }
            await refreshJobs();
        },
        onError: (e) => {
            setSubmitting(false);
            setApiError(formatAxiosDetail(e) || "No se pudo leer el estado del trabajo (¿API caída?).");
        },
    });

    const goHome = useCallback(() => setView(HOME_VIEW), []);
    const goBack = useCallback(() => setView(parentViewFor(view)), [view]);

    const openJobPreview = useCallback((job) => {
        if (!job || !canPreviewJob(job)) return;
        setCurrentJob(job);
        setPreviewJob(job);
    }, []);

    const closeJobPreview = useCallback(() => {
        setPreviewJob(null);
    }, []);

    const openCharacters = useCallback((tab = "char_lib") => {
        setCharactersTab(tab);
        setView("characters");
    }, []);

    const openOneiricFlux = useCallback(({ styleId = "", prompt = "" } = {}) => {
        setIllusStylePrefill({ id: styleId, nonce: Date.now() });
        setFluxPromptPrefill({ text: prompt, nonce: Date.now() });
        setView("img_gen");
    }, []);

    const applyContinuityToMotor = useCallback((targetView, profile) => {
        if (!profile) return;
        setSelectedContinuityProfileId(profile.id);
        const guideText = buildContinuityGuide(profile);
        const nonce = Date.now();
        if (targetView === "extend") {
            const ext = buildContinuityExtendApplication(profile);
            if (ext.prompt) setPromptPrefill({ text: ext.prompt, nonce });
        }
        if (targetView === "foto") {
            const foto = buildContinuityFotoApplication(profile);
            setContinuityPrefill({
                target: "foto",
                nonce,
                narrative: foto.narrative,
                styleRef: foto.styleRef,
                negativeAppend: foto.negativeAppend,
                profileName: foto.profileName,
                profileId: profile.id,
                instruction: "",
                goal: "",
            });
        } else if (targetView === "narrative_prompt") {
            const dir = buildContinuityDirectorApplication(profile);
            setContinuityPrefill({
                target: "narrative_prompt",
                nonce,
                narrative: "",
                styleRef: "",
                negativeAppend: "",
                profileName: dir.profileName,
                profileId: profile.id,
                instruction: dir.instruction,
                goal: dir.goal,
            });
        } else if (targetView === "extend") {
            setContinuityPrefill({
                target: "extend",
                nonce,
                narrative: "",
                styleRef: "",
                negativeAppend: "",
                profileName: profile.name,
                profileId: profile.id,
                instruction: "",
                goal: "",
            });
        } else {
            setContinuityPrefill({
                target: null,
                nonce: 0,
                narrative: "",
                styleRef: "",
                negativeAppend: "",
                profileName: "",
                profileId: "",
                instruction: "",
                goal: "",
            });
        }
        setContinuityGuide(
            guideText
                ? {
                    name: profile.name,
                    text: guideText,
                    summary: buildContinuitySummary(profile),
                    locks: continuityLockStatus(profile),
                    target: targetView,
                }
                : null,
        );
        setView(targetView);
    }, []);

    const dismissContinuityGuide = useCallback(() => setContinuityGuide(null), []);

    const copyContinuityGuide = useCallback(() => {
        if (!continuityGuide?.text) return;
        navigator.clipboard?.writeText(continuityGuide.text).catch(() => {});
    }, [continuityGuide]);

    const handleWorkshopNav = useCallback((navId) => {
        if (navId === "char_create" || navId === "char_lib" || navId === "lora_train") {
            setCharactersTab(navId);
            setView("characters");
            return;
        }
        setView(navId);
    }, []);

    /** Rutas legacy: mismas vistas internas del taller, una sola pantalla `characters`. */
    useEffect(() => {
        if (view === "char_lib" || view === "char_create" || view === "lora_train") {
            setCharactersTab(view);
            setView("characters");
        }
    }, [view]);

    useEffect(() => {
        applyDocumentTheme(theme);
    }, [theme]);

    useEffect(() => {
        refreshStatus();
        refreshJobs();
        const intervalMs = comfyUiBusy ? 3000 : 8000;
        const t = setInterval(refreshStatus, intervalMs);
        return () => clearInterval(t);
    }, [refreshStatus, refreshJobs, comfyUiBusy]);

    useEffect(() => {
        if (view !== "effects") setImageLabEffectId(null);
    }, [view]);

    useEffect(() => {
        if (!continuityGuide) return;
        if (view !== continuityGuide.target) setContinuityGuide(null);
    }, [view, continuityGuide]);

    useEffect(() => {
        if (!continuityPrefill.target) return;
        if (view !== continuityPrefill.target) {
            setContinuityPrefill({
                target: null,
                nonce: 0,
                narrative: "",
                styleRef: "",
                negativeAppend: "",
                profileName: "",
                profileId: "",
                instruction: "",
                goal: "",
            });
        }
    }, [view, continuityPrefill.target]);

    const mergeContinuityIntoPayload = useCallback((payload, motorTarget) => {
        if (continuityPrefill.target !== motorTarget || !continuityPrefill.profileId) {
            return payload;
        }
        const profile = getContinuityProfile(continuityPrefill.profileId);
        if (!profile) return payload;
        const meta = buildContinuityJobMetadata(profile);
        if (!Object.keys(meta).length) return payload;
        return { ...payload, ...meta };
    }, [continuityPrefill.target, continuityPrefill.profileId]);

    useEffect(() => {
        setPreviewMediaError(false);
    }, [currentJob?.id]);

    useEffect(() => {
        if (currentJob?.status !== "completed" || currentJob?.type === "flux_image") return;
        const v = String(currentJob.video_url || "").trim();
        if (!v || !isUnserviceableLocalVideoPath(v)) return;
        if (localVideoPathWarnedRef.current === currentJob.id) return;
        localVideoPathWarnedRef.current = currentJob.id;
        setApiError(
            "El backend devolvió una ruta local no servible como vídeo (reinicia el servidor tras actualizar). " +
                `Valor: ${v.slice(0, 160)}`,
        );
        console.error("[I2V] unserviceable video_url", v);
    }, [currentJob?.id, currentJob?.status, currentJob?.type, currentJob?.video_url]);

    async function submit(endpoint, payload) {
        setApiError(null);
        setSubmitting(true);
        const path = `/generate/${endpoint}`;
        const fullUrl = `${api.defaults.baseURL || ""}${path}`;
        const body = endpoint === "extend"
            ? mergeContinuityIntoPayload(payload, "extend")
            : payload;
        if (endpoint === "i2v") {
            console.info("[I2V] POST", fullUrl, "method=POST");
        }
        try {
            const r = await api.post(path, body);
            if (endpoint === "i2v") {
                console.info("[I2V] backend response", { id: r.data?.id, status: r.data?.status, stage: r.data?.stage });
                console.info("[I2V] backend response data", r.data);
            }
            setCurrentJob(r.data);
            setJobs(prev => [r.data, ...prev]);
        } catch (e) {
            if (endpoint === "i2v") {
                console.error("[I2V] generate failed", e?.response?.status, formatAxiosDetail(e));
            }
            setApiError(formatAxiosDetail(e));
            setSubmitting(false);
        }
    }

    async function stopCurrentJob() {
        const id = currentJob?.id;
        if (!id) return;
        try {
            await api.post(`/jobs/${id}/cancel`);
        } catch (e) {
            if (e?.response?.status !== 409) setApiError(formatAxiosDetail(e));
        }
    }

    async function deleteJob(id) {
        await api.delete(`/jobs/${id}`);
        setJobs(prev => prev.filter(j => j.id !== id));
        if (currentJob?.id === id) setCurrentJob(null);
        if (previewJob?.id === id) setPreviewJob(null);
    }

    async function submitPhoto(payload, onResult, endpoint = "/generate/photo") {
        setApiError(null);
        setSubmitting(true);
        const body = mergeContinuityIntoPayload(payload, "foto");
        const lockedSeed = payload?.continuity_seed;
        if (lockedSeed != null && lockedSeed !== "") {
            body.continuity_seed = lockedSeed;
        }
        try {
            const r = await api.post(endpoint, body);
            const job = r.data;
            if (job?.id) {
                setCurrentJob(job);
                setJobs(prev => [job, ...prev]);
            }

            if (onResult && job?.series_id && !job?.id) {
                const seriesId = job.series_id;
                let attempts = 0;
                const pollSeries = async () => {
                    while (attempts < 400) {
                        await new Promise(res => setTimeout(res, 3000));
                        try {
                            const s = await api.get(`/photo-series/${seriesId}/results`);
                            const data = s.data || {};
                            const frames = data.frame_results || {};
                            const urls = Object.entries(frames)
                                .sort(([a], [b]) => Number(a) - Number(b))
                                .map(([, fr]) => fr?.image_url)
                                .filter(Boolean);
                            if (urls.length) onResult(urls);
                            if (["done", "completed", "error", "failed", "cancelled"].includes(data.status)) {
                                if (!urls.length && data.status !== "cancelled") {
                                    setApiError("La serie ha terminado sin imágenes.");
                                }
                                setSubmitting(false);
                                return;
                            }
                        } catch (_) {}
                        attempts++;
                    }
                    setSubmitting(false);
                };
                pollSeries();
            } else if (onResult) {
                const seriesId = body.series_id || body._series_id;
                const want = Math.max(1, Number(body.output_count) || 1);
                let attempts = 0;
                const poll = async () => {
                    const limit = want > 1 ? 400 : 180;
                    while (attempts < limit) {
                        await new Promise(res => setTimeout(res, 3000));
                        try {
                            if (want > 1 && seriesId) {
                                const list = await api.get("/jobs?limit=40");
                                const mine = (list.data || []).filter((j) => j?.params?._series_id === seriesId);
                                const done = mine.filter((j) => j.status === "completed" || j.status === "done" || j.status === "error" || j.status === "failed");
                                if (mine.length >= want && done.length >= want) {
                                    const urls = mine
                                        .filter((j) => j.status === "completed" || j.status === "done")
                                        .sort((a, b) => (a.params?._batch_index || 0) - (b.params?._batch_index || 0))
                                        .map((j) => j.image_url || j.thumbnail_url)
                                        .filter(Boolean);
                                    if (urls.length) onResult(urls);
                                    const failed = mine.find((j) => j.status === "error" || j.status === "failed");
                                    if (failed) setApiError(failed.error || "Una página de la serie ha fallado.");
                                    setJobs(prev => {
                                        const ids = new Set(prev.map((j) => j.id));
                                        return [...mine.filter((j) => !ids.has(j.id)), ...prev];
                                    });
                                    setSubmitting(false);
                                    return;
                                }
                            } else {
                                const s = await api.get(`/jobs/${job.id}`);
                                const j = s.data;
                                if (j.status === "completed" || j.status === "done") {
                                    const url = j.image_url || j.thumbnail_url || j.result?.image_url || j.result?.video_url;
                                    if (url) onResult([url]);
                                    setSubmitting(false);
                                    return;
                                }
                                if (j.status === "error" || j.status === "failed") {
                                    setApiError(j.error || "Error generando fotografía.");
                                    setSubmitting(false);
                                    return;
                                }
                            }
                        } catch (_) {}
                        attempts++;
                    }
                    setSubmitting(false);
                };
                poll();
            } else {
                setSubmitting(false);
            }
        } catch (e) {
            // 422 del backend incluye detail.message explicando por qué falló el routing
            const detail422 = e?.response?.data?.detail;
            const msg = (detail422 && typeof detail422 === "object" && detail422.message)
                ? detail422.message
                : (formatAxiosDetail(e) || "Error generando fotografía.");
            setApiError(msg);
            setSubmitting(false);
        }
    }

    function applyPersonalizadorT2v(text) {
        setPromptPrefill({ text, nonce: Date.now() });
        setView("t2v");
    }
    function applyPersonalizadorI2v(text) {
        setPromptPrefill({ text, nonce: Date.now() });
        setView("i2v");
    }

    function useCharacterForVideo(detail) {
        if (detail?.lora_library_filename) saveLoraPack({ loraName: detail.lora_library_filename });
        const tw = (detail?.trigger_word || "").trim();
        if (tw) setPromptPrefill({ text: `${tw}, `, nonce: Date.now() });
        setView("i2v");
    }

    function useCharacterForImage(detail) {
        if (detail?.id) {
            setFotoPrefill({ characterId: detail.id, nonce: Date.now() });
        }
        setView("foto");
    }

    const openFotoReferencias = useCallback(() => {
        setFotoRefsPrefill({ nonce: Date.now() });
        setView("foto");
    }, []);

    const handleNavigate = useCallback((id) => {
        if (id === "characters") {
            openCharacters("char_lib");
            return;
        }
        if (id === "foto_refs") {
            openFotoReferencias();
            return;
        }
        setView(id);
    }, [openCharacters, openFotoReferencias]);

    function applyNarrativeToImage(text) {
        setDirectorScene({ text: String(text || ""), nonce: Date.now() });
        setView("foto");
    }
    function applyNarrativeToVideo(text) {
        setPromptPrefill({ text, nonce: Date.now() });
        setView("t2v");
    }

    const rawVideoPath = String(currentJob?.video_url || "").trim();
    const localVideoUnserviceable =
        Boolean(currentJob) &&
        currentJob.type !== "flux_image" &&
        isUnserviceableLocalVideoPath(rawVideoPath);
    const videoUrl =
        rawVideoPath && !localVideoUnserviceable ? absUrl(currentJob.video_url) : null;
    const fluxImageUrl =
        currentJob?.type === "flux_image" && currentJob?.thumbnail_url ? absUrl(currentJob.thumbnail_url) : null;
    const refThumbUrl = currentJob?.thumbnail_url ? absUrl(currentJob.thumbnail_url) : "";
    const showVideo = Boolean(videoUrl) && currentJob?.type !== "flux_image" && !previewMediaError;
    const downloadMediaUrl = videoUrl || fluxImageUrl;
    const jobInProgress = currentJob && ["queued", "running"].includes(currentJob.status);
    const completedBadLocalVideo =
        currentJob?.status === "completed" &&
        currentJob?.type !== "flux_image" &&
        localVideoUnserviceable;
    const completedNoVideo =
        currentJob?.status === "completed" &&
        currentJob?.type !== "flux_image" &&
        !String(currentJob?.video_url || "").trim() &&
        !fluxImageUrl;

    const eMode  = engineStatus?.mode;
    const eColor = eMode === "hf_space" ? "var(--hf)" : eMode === "local_comfyui" ? "var(--ok)" : "var(--accent)";
    const eLabel = eMode === "hf_space"
        ? "HF Space"
        : eMode === "local_comfyui"
            ? (engineStatus?.connected ? "Local" : "Local OFF")
            : "Demo";
    const EIcon  = eMode === "hf_space" ? Cloud : eMode === "local_comfyui" ? Cpu : Sparkles;

    const recent = jobs.filter(shouldShowJobInHistory).slice(0, 8);
    const historyJobCount = jobs.filter(shouldShowJobInHistory).length;
    const isComposerView = ["i2v", "t2v", "extend", "motion", "img_gen"].includes(view);
    const showPreviewRail = shouldShowPreviewRail(view);
    const videoActiveJob =
        submitting
        && currentJob
        && ["i2v", "t2v", "extend", "motion"].includes(currentJob.type)
        && !["completed", "failed"].includes(currentJob.status)
            ? currentJob
            : null;
    const hubProps = {
        onNavigate: handleNavigate,
        engineStatus,
        jobCount: historyJobCount,
        onFirstImage: () => {
            try {
                sessionStorage.setItem("genesis_focus_foto_prompt", "1");
            } catch {
                /* private mode */
            }
            setView("foto");
        },
        onPresetT2v: id => {
            const hint = PRESET_PROMPTS[id] || "";
            if (hint) {
                setPromptPrefill({ text: hint, nonce: Date.now() });
                setView("t2v");
            }
        },
        onEffect: id => {
            setImageLabEffectId(id);
            setView("effects");
        },
        onIllustration: id => {
            const styleId = ILLUSTRATION_CAROUSEL_TO_STYLE[id] || "";
            const hint = ILLUSTRATION_PROMPTS[id] || "";
            if (styleId) {
                setIllusStylePrefill({ id: styleId, nonce: Date.now() });
                setPromptPrefill({ text: "", nonce: Date.now() });
                setView("img_gen");
            } else if (hint) {
                setPromptPrefill({ text: hint, nonce: Date.now() });
                setView("t2v");
            }
        },
        presets: PRESETS,
        effects: EFFECTS,
        illustrationPresets: ILLUSTRATION_PRESETS,
        quickActions: QUICK_ACTIONS,
        recentJobs: recent.map(j => ({
            ...j,
            thumbnail_url: j.thumbnail_url ? absUrl(j.thumbnail_url) : null,
            image_url: j.image_url ? absUrl(j.image_url) : null,
        })),
        onOpenRecentJob: openJobPreview,
    };

    return (
        <>
        <StudioShell showAside={showPreviewRail} theme={theme}>

            <StudioTopbar>
            {apiError && (
                <div className="g2-alert">
                    <span className="flex-1">{apiError}</span>
                    <button onClick={() => setApiError(null)} className="g2-alert__close" aria-label="Cerrar">
                        <X size={15}/>
                    </button>
                </div>
            )}

            <GenesisTopbar
                view={view}
                onHome={goHome}
                onNewProject={() => setView("foto")}
                onOpenSettings={() => setDialogOpen(true)}
                onOpenAppearance={() => setView("appearance_hub")}
                engineStatus={engineStatus}
                engineColor={eColor}
                engineLabel={eLabel}
                EngineIcon={EIcon}
                theme={theme}
                onToggleTheme={() => setTheme(t => t === "dark" ? "light" : "dark")}
                onComfyUiAction={handleComfyUiAction}
                comfyUiBusy={comfyUiBusy}
            />
            </StudioTopbar>

            <StudioSidebar>
                <StudioNavRail
                    view={view}
                    onNavigate={handleNavigate}
                    onGroupAction={(action) => {
                        if (action === "engine_dialog") setDialogOpen(true);
                    }}
                />
            </StudioSidebar>

                {/* ═══════════════════ CONTENT ═══════════════════ */}
                <div className={`g2-content studio-shell__main${showPreviewRail ? "" : " studio-shell__main--wide"}`}>

                    <main className="g2-main" data-testid="main">

                        {view === HOME_VIEW && (
                            <div className="page page--home-wide">
                                <HubHomePanel {...hubProps} />
                            </div>
                        )}

                        {isComposerView && (
                            <section
                                className="g2-page g2-page--flush page page--lov-panel"
                                data-testid={`page-composer-${view}`}
                            >
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <div className="page page--tool">
                                <ActiveProjectBanner />
                                {view === "i2v" && (
                                    <Img2VidPanel
                                        onSubmit={p => submit("i2v", p)}
                                        submitting={submitting}
                                        activeJob={videoActiveJob}
                                        onUploadError={setApiError}
                                        initialPrompt={promptPrefill.text}
                                        initialPromptNonce={promptPrefill.nonce}
                                    />
                                )}
                                {view === "t2v" && (
                                    <Text2VidPanel
                                        onSubmit={p => submit("t2v", p)}
                                        submitting={submitting}
                                        activeJob={videoActiveJob}
                                        initialPrompt={promptPrefill.text}
                                        initialPromptNonce={promptPrefill.nonce}
                                    />
                                )}
                                {view === "extend" && (
                                    <>
                                        {continuityGuide?.target === "extend" && (
                                            <ContinuityGuideBanner
                                                guide={continuityGuide}
                                                onDismiss={dismissContinuityGuide}
                                                onCopy={copyContinuityGuide}
                                            />
                                        )}
                                        <ExtendPanel
                                            onSubmit={p => submit("extend", p)}
                                            submitting={submitting}
                                            activeJob={videoActiveJob}
                                            onUploadError={setApiError}
                                            initialPrompt={promptPrefill.text}
                                            initialPromptNonce={promptPrefill.nonce}
                                        />
                                    </>
                                )}
                                {view === "motion" && (
                                    <MotionPanel
                                        onSubmit={p => submit("motion", p)}
                                        submitting={submitting}
                                        activeJob={videoActiveJob}
                                        onUploadError={setApiError}
                                        initialPrompt={promptPrefill.text}
                                        initialPromptNonce={promptPrefill.nonce}
                                    />
                                )}
                                {view === "img_gen" && (
                                    <>
                                        <ImageLabPanel
                                            variant="studio"
                                            initialTab="flux"
                                            engineStatus={engineStatus}
                                            onError={setApiError}
                                            onFluxSubmit={(p) => submit("flux-image", p)}
                                            submitting={submitting}
                                            initialIllustrationStyleId={illusStylePrefill.id}
                                            initialIllustrationStyleNonce={illusStylePrefill.nonce}
                                            initialFluxPrompt={fluxPromptPrefill.text}
                                            initialFluxPromptNonce={fluxPromptPrefill.nonce}
                                        />
                                        <p className="g2-muted-sm page--tool__note">
                                            <button type="button" className="g2-link" onClick={() => setView("narrative_prompt")}>
                                                Director de prompts (IA textual)
                                            </button>
                                            {" · "}
                                            Briefings y prompts para foto/serie antes del laboratorio.
                                        </p>
                                    </>
                                )}
                                </div>
                            </section>
                        )}

                        {isStubView(view) && (
                            <section
                                className="g2-page g2-page--flush page page--lov-panel page--stub-shell"
                                data-testid={`page-${view}`}
                            >
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <div className="page page--stub-full">
                                    <LovableStubPanel
                                        stubId={view}
                                        onNavigate={setView}
                                        onOpenEngineSettings={() => setDialogOpen(true)}
                                        onToggleTheme={() => setTheme(t => t === "dark" ? "light" : "dark")}
                                        theme={theme}
                                    />
                                </div>
                            </section>
                        )}

                        {/* PÁGINAS COMPLETAS */}
                        {view === "gallery" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-gallery">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <Gallery
                                    variant="grid"
                                    jobs={jobs}
                                    selectedId={currentJob?.id}
                                    onSelect={openJobPreview}
                                    onDelete={deleteJob}
                                    onCopyPrompt={j => navigator.clipboard?.writeText(j.prompt || "")}
                                />
                            </section>
                        )}

                        {view === "estudio_personaje" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-estudio-personaje">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <div className="studio-workspace-card">
                                <ActiveProjectBanner />
                                <EstudioPersonajePanel
                                    onError={setApiError}
                                    onNavigate={handleNavigate}
                                />
                                </div>
                            </section>
                        )}

                        {view === "crear" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-crear">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <div className="studio-workspace-card">
                                <ActiveProjectBanner />
                                <CrearAsistentePanel
                                    onSubmit={submitPhoto}
                                    submitting={submitting}
                                    onError={setApiError}
                                    onNavigate={handleNavigate}
                                />
                                </div>
                            </section>
                        )}

                        {view === "crear_guiado" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-crear-guiado">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <div className="studio-workspace-card">
                                <ActiveProjectBanner />
                                <CrearGuiadoPanel
                                    onSubmit={submitPhoto}
                                    submitting={submitting}
                                    engineStatus={engineStatus}
                                    onError={setApiError}
                                    onNavigate={handleNavigate}
                                />
                                </div>
                            </section>
                        )}

                        {view === "foto" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-foto">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                {continuityGuide?.target === "foto" && (
                                    <ContinuityGuideBanner
                                        guide={continuityGuide}
                                        onDismiss={dismissContinuityGuide}
                                        onCopy={copyContinuityGuide}
                                    />
                                )}
                                <div className="studio-workspace-card">
                                <ActiveProjectBanner />
                                <CrearFotografiaPanel
                                    onSubmit={submitPhoto}
                                    submitting={submitting}
                                    engineStatus={engineStatus}
                                    onError={setApiError}
                                    onNavigate={handleNavigate}
                                    initialRefsModeNonce={fotoRefsPrefill.nonce}
                                    initialCharacterId={fotoPrefill.nonce > 0 ? fotoPrefill.characterId : null}
                                    initialCharacterNonce={fotoPrefill.nonce}
                                    initialDirectorScene={directorScene.text}
                                    initialDirectorSceneNonce={directorScene.nonce}
                                    initialContinuityNarrative={
                                        continuityPrefill.target === "foto" ? continuityPrefill.narrative : ""
                                    }
                                    initialContinuityNarrativeNonce={
                                        continuityPrefill.target === "foto" ? continuityPrefill.nonce : 0
                                    }
                                    initialContinuityStyleRef={
                                        continuityPrefill.target === "foto" ? continuityPrefill.styleRef : ""
                                    }
                                    initialContinuityNegativeAppend={
                                        continuityPrefill.target === "foto" ? continuityPrefill.negativeAppend : ""
                                    }
                                    initialContinuityProfileName={
                                        continuityPrefill.target === "foto" ? continuityPrefill.profileName : ""
                                    }
                                />
                                </div>
                                {currentJob && currentJob.type === "flux_image" && (
                                    <div className="mt-6">
                                        <Gallery
                                            jobs={jobs.filter(j => j.type === "flux_image")}
                                            onDelete={deleteJob}
                                            selectedId={currentJob?.id}
                                            onSelect={openJobPreview}
                                            onCopyPrompt={(j) => navigator.clipboard?.writeText(j.prompt || "")}
                                        />
                                    </div>
                                )}
                            </section>
                        )}

                        {view === "characters" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-characters">
                                <div className="page--lov-panel__nav page--lov-panel__nav--row">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                    <button type="button" className="g2-btn g2-btn--primary" onClick={() => openCharacters("char_create")}>
                                        Crear personaje
                                    </button>
                                </div>
                                <div className="g2-assets-bar">
                                    <button type="button" className="g2-chip-action" onClick={() => setView("personalizador")}>
                                        <FolderOpen size={14} /> Personalizador / carpetas
                                    </button>
                                    <button type="button" className="g2-chip-action" onClick={() => openCharacters("lora_train")}>
                                        <GraduationCap size={14} /> Entrenar LoRA
                                    </button>
                                    <span className="g2-assets-bar__sep" />
                                    <span className="g2-assets-bar__note">
                                        Dataset, captions y carpeta de entrenamiento: abre un personaje y usa la pestaña «Fotos y dataset» dentro de la ficha.
                                    </span>
                                </div>
                                <CharactersWorkshop
                                    initialAppView={charactersTab}
                                    onUseInVideo={useCharacterForVideo}
                                    onUseInImage={useCharacterForImage}
                                    onError={setApiError}
                                    onNavigateView={handleWorkshopNav}
                                />
                            </section>
                        )}

                        {view === "effects" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-effects">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ImageLabPanel
                                    variant="effects"
                                    initialEffectId={imageLabEffectId}
                                    engineStatus={engineStatus}
                                    onError={setApiError}
                                />
                            </section>
                        )}

                        {view === "upscale" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-upscale">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ImageLabPanel variant="upscale" engineStatus={engineStatus} onError={setApiError} />
                            </section>
                        )}

                        {view === "personalizador" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-personalizador">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <PersonalizadorPanel
                                    onApplyT2v={applyPersonalizadorT2v}
                                    onApplyI2v={applyPersonalizadorI2v}
                                    onError={setApiError}
                                />
                            </section>
                        )}

                        {view === "sculptor" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-sculptor">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <SculptorPanel onError={setApiError} engineStatus={engineStatus} />
                            </section>
                        )}

                        {view === "identity_edit" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-identity-edit">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <IdentityEditPanel onError={setApiError} engineStatus={engineStatus} />
                            </section>
                        )}

                        {view === "char_evolution" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-character-evolution">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <Suspense fallback={<p className="p-4 text-muted">Cargando espejo de edad…</p>}>
                                    <CharacterEvolutionPanel
                                        onError={setApiError}
                                        engineStatus={engineStatus}
                                        onNavigateView={handleWorkshopNav}
                                    />
                                </Suspense>
                            </section>
                        )}

                        {view === "camera_ia" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-camera-ia">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <CameraAnglePanel onError={setApiError} engineStatus={engineStatus} />
                            </section>
                        )}

                        {view === "klein_edit" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-klein-edit">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <KleinEditPanel onError={setApiError} />
                            </section>
                        )}

                        {view === "narrative_prompt" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-narrative-prompt">
                                <div className="page--lov-panel__nav page--lov-panel__nav--row">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                    <button type="button" className="g2-btn g2-btn--ghost" onClick={() => setView("img_gen")}>
                                        Laboratorio imagen
                                    </button>
                                </div>
                                {continuityGuide?.target === "narrative_prompt" && (
                                    <ContinuityGuideBanner
                                        guide={continuityGuide}
                                        onDismiss={dismissContinuityGuide}
                                        onCopy={copyContinuityGuide}
                                    />
                                )}
                                <ActiveProjectBanner />
                                <Suspense fallback={<p className="p-4 text-muted">Cargando director…</p>}>
                                    <NarrativePromptDirectorPanel
                                    onError={setApiError}
                                    onSendToImage={applyNarrativeToImage}
                                    onSendToVideo={applyNarrativeToVideo}
                                    initialContinuityInstruction={
                                        continuityPrefill.target === "narrative_prompt"
                                            ? continuityPrefill.instruction
                                            : ""
                                    }
                                    initialContinuityGoal={
                                        continuityPrefill.target === "narrative_prompt"
                                            ? continuityPrefill.goal
                                            : ""
                                    }
                                    initialContinuityNonce={
                                        continuityPrefill.target === "narrative_prompt"
                                            ? continuityPrefill.nonce
                                            : 0
                                    }
                                    initialContinuityProfileId={
                                        continuityPrefill.target === "narrative_prompt"
                                            ? continuityPrefill.profileId
                                            : ""
                                    }
                                    />
                                </Suspense>
                            </section>
                        )}

                        {view === "training" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-training">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={() => setView("characters")} backLabel="Personajes" />
                                </div>
                                <Suspense fallback={<p className="p-4 text-muted">Cargando entrenamiento…</p>}>
                                    <TrainingPanel onError={setApiError} />
                                </Suspense>
                            </section>
                        )}

                        {view === "artist_styles" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-artist-styles">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ArtistStylePanel onError={setApiError} engineStatus={engineStatus} />
                            </section>
                        )}

                        {view === "ngn_carboncillo" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-ngn-carboncillo">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <NgnCarboncilloPanel onError={setApiError} />
                            </section>
                        )}

                        {view === "marketplace" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-marketplace-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <LoraMarketplace mode="page" />
                            </section>
                        )}

                        {view === "export_studio" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-export-studio-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ExportStudioPanel
                                    jobs={jobs}
                                    onCopyPrompt={j => navigator.clipboard?.writeText(j.prompt || "")}
                                />
                            </section>
                        )}

                        {view === "queue" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-queue-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <QueuePanel
                                    onNavigate={setView}
                                    onRefreshParent={refreshJobs}
                                    onCopyPrompt={j => navigator.clipboard?.writeText(j.prompt || "")}
                                    onOpenJob={openJobPreview}
                                />
                            </section>
                        )}

                        {view === "academia" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-academia-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <AcademiaHubPanel
                                    onNavigate={handleNavigate}
                                />
                            </section>
                        )}

                        {view === "books" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-books-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <BooksHubPanel
                                    onNavigate={handleNavigate}
                                />
                            </section>
                        )}

                        {view === "projects" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-projects-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ProjectsHubPanel
                                    onNavigate={handleNavigate}
                                />
                            </section>
                        )}

                        {view === "story_bible" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-story-bible-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <StoryBiblePanel
                                    onNavigate={handleNavigate}
                                />
                            </section>
                        )}

                        {view === "review_room" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-review-room-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ReviewRoomPanel jobs={jobs} onNavigate={setView} />
                            </section>
                        )}

                        {view === "craft_library" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-craft-library-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <CraftLibraryPanel onNavigate={setView} onError={setApiError} />
                            </section>
                        )}

                        {view === "settings_hub" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-settings-hub-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <SettingsHubPanel
                                    engineStatus={engineStatus}
                                    onOpenEngineSettings={() => setDialogOpen(true)}
                                />
                            </section>
                        )}

                        {view === "appearance_hub" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-appearance-hub-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <AppearanceHubPanel
                                    theme={theme}
                                    onToggleTheme={() => setTheme(t => (t === "dark" ? "light" : "dark"))}
                                />
                            </section>
                        )}

                        {view === "oneiric" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-oneiric-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <OneiricHubPanel onOpenFlux={openOneiricFlux} />
                            </section>
                        )}

                        {view === "continuity" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-continuity-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <ContinuityPanel
                                    onNavigate={setView}
                                    onApplyToMotor={applyContinuityToMotor}
                                />
                            </section>
                        )}

                        {view === "assets" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-assets-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <AssetsRepositoryPanel
                                    jobs={jobs}
                                    onNavigate={setView}
                                    onRefreshParent={refreshJobs}
                                    onCopyPrompt={j => navigator.clipboard?.writeText(j.prompt || "")}
                                    onOpenJob={openJobPreview}
                                />
                            </section>
                        )}

                        {view === "ref_collections" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-ref-collections-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <CollectionsHubPanel onOpenArtists={() => setView("artist_styles")} />
                            </section>
                        )}

                        {view === "ref_movements" && (
                            <section className="g2-page g2-page--flush page page--lov-panel" data-testid="page-ref-movements-shell">
                                <div className="page--lov-panel__nav">
                                    <PageNav onHome={goHome} onBack={goBack} />
                                </div>
                                <MovementsHubPanel onOpenArtists={() => setView("artist_styles")} />
                            </section>
                        )}

                    </main>

                    {/* ═══════════════════ ASIDE pequeño ═══════════════════ */}
                </div>

                {showPreviewRail && (
                    <StudioPreviewRail>
                        <aside className="g2-aside" data-testid="aside">
                            <div className="g2-aside__card">
                                <header className="g2-aside__head">
                                    <span>Preview</span>
                                    {jobInProgress && (
                                        <button
                                            type="button"
                                            className="g2-btn g2-btn--ghost"
                                            style={{ fontSize: "11px", padding: "0.25rem 0.5rem", color: "var(--err)", fontWeight: 700 }}
                                            onClick={stopCurrentJob}
                                            data-testid="preview-stop"
                                        >
                                            Parar
                                        </button>
                                    )}
                                    {currentJob && !jobInProgress && (
                                        <button
                                            type="button"
                                            className="g2-btn g2-btn--ghost"
                                            style={{ fontSize: "11px", padding: "0.25rem 0.5rem", gap: "0.25rem" }}
                                            onClick={() => setCurrentJob(null)}
                                            title="Cerrar preview"
                                        >
                                            Cerrar
                                        </button>
                                    )}
                                </header>

                                <div className="g2-aside__preview">
                                    {showVideo ? (
                                        <video
                                            key={videoUrl}
                                            src={videoUrl}
                                            controls
                                            autoPlay
                                            loop
                                            playsInline
                                            onError={() => setPreviewMediaError(true)}
                                            data-testid="preview-video"
                                        />
                                    ) : fluxImageUrl ? (
                                        <img
                                            key={fluxImageUrl}
                                            src={fluxImageUrl}
                                            alt="FLUX"
                                            data-testid="preview-flux-image"
                                            onClick={() => currentJob && openJobPreview(currentJob)}
                                            title="Ver en grande"
                                            style={{ width: "100%", height: "100%", objectFit: "contain", background: "#111", cursor: "zoom-in" }}
                                        />
                                    ) : previewMediaError && videoUrl ? (
                                        <div className="g2-aside__placeholder">
                                            <Play size={26} strokeWidth={1.5} />
                                            <span>No se pudo cargar el vídeo (red, CORS o formato).</span>
                                            <a href={videoUrl} target="_blank" rel="noopener noreferrer" className="g2-link g2-link--sm">
                                                Abrir URL en pestaña nueva
                                            </a>
                                        </div>
                                    ) : currentJob?.status === "failed" ? (
                                        <div className="g2-aside__placeholder g2-aside__preview-miss__msg">
                                            <span style={{ color: "var(--err)", fontWeight: 600 }}>Error en la generación</span>
                                            <span className="g2-aside__preview-hint" style={{ whiteSpace: "pre-wrap" }}>
                                                {(currentJob.message || currentJob.error || "Sin detalle").slice(0, 1200)}
                                            </span>
                                        </div>
                                    ) : completedBadLocalVideo ? (
                                        <div className="g2-aside__placeholder g2-aside__preview-miss__msg">
                                            <span style={{ color: "var(--err)", fontWeight: 600 }}>Vídeo no reproducible</span>
                                            <span className="g2-aside__preview-hint">
                                                El backend devolvió una ruta de disco local (p. ej. C:\…\Temp\…). El navegador no puede cargarla. Actualiza el backend: el vídeo debe publicarse bajo /static/videos/.
                                            </span>
                                        </div>
                                    ) : jobInProgress ? (
                                        <div className="g2-aside__placeholder">
                                            <Loader2 size={28} className="animate-spin" />
                                            <span>{currentJob?.status === "queued" ? "En cola…" : "Generando…"}</span>
                                        </div>
                                    ) : completedNoVideo ? (
                                        <div className="g2-aside__preview-miss">
                                            {refThumbUrl ? (
                                                <img src={refThumbUrl} alt="" className="g2-aside__preview-ref" />
                                            ) : null}
                                            <div className="g2-aside__placeholder g2-aside__preview-miss__msg">
                                                <span>Trabajo completado sin vídeo.</span>
                                                <span className="g2-aside__preview-hint">
                                                    Comprueba el motor (Demo / HF / Comfy) y que el Space devuelva URL de vídeo.
                                                </span>
                                            </div>
                                        </div>
                                    ) : (
                                        <div className="g2-aside__placeholder g2-aside__placeholder--empty">
                                            <div className="g2-aside__empty-icon">
                                                <Sparkles size={22} />
                                            </div>
                                            <span className="g2-aside__empty-title">Tu resultado aquí</span>
                                            <span className="g2-aside__empty-hint">Genera desde cualquier módulo y el resultado aparecerá en este panel</span>
                                        </div>
                                    )}
                                </div>

                                {currentJob && <StageBar job={currentJob} />}

                                {downloadMediaUrl && !completedNoVideo && (
                                    <a href={downloadMediaUrl} download className="g2-btn g2-btn--ghost g2-btn--block">
                                        <Download size={14}/> Descargar
                                    </a>
                                )}
                            </div>

                            <div className="g2-aside__card">
                                <header className="g2-aside__head">
                                    <span>Recientes</span>
                                    {jobs.length > 0 && (
                                        <button className="g2-link g2-link--sm" onClick={() => setView("gallery")}>
                                            Todos
                                        </button>
                                    )}
                                </header>
                                {jobs.length === 0 ? (
                                    <div className="g2-aside__empty studio-empty" style={{ padding: "1.5rem 1rem" }}>
                                        <Sparkles size={22} style={{ color: "var(--accent)", marginBottom: "0.5rem" }} />
                                        <p className="text-sm font-semibold">Sin preview aún</p>
                                        <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                                            Genera desde Imagen → Vídeo o Crear Foto y el resultado aparecerá aquí.
                                        </p>
                                    </div>
                                ) : (
                                    <ul className="g2-mini-list">
                                        {jobs.slice(0, 5).map(j => {
                                            const thumb = absUrl(j.thumbnail_url || j.image_url);
                                            const url   = absUrl(j.video_url);
                                            const canPreview = canPreviewJob(j) && j.status === "completed";
                                            return (
                                                <li key={j.id}>
                                                    <button
                                                        className={`g2-mini-row${currentJob?.id === j.id ? " g2-mini-row--active" : ""}`}
                                                        onClick={() => openJobPreview(j)}
                                                        data-testid={`mini-${j.id}`}
                                                    >
                                                        <div className="g2-mini-row__thumb">
                                                            {canPreview && thumb ? (
                                                                <img
                                                                    src={thumb}
                                                                    alt=""
                                                                    title="Ver en grande"
                                                                    style={{ cursor: "zoom-in" }}
                                                                />
                                                            ) : url ? (
                                                                <video src={url} muted preload="metadata" playsInline />
                                                            ) : thumb ? (
                                                                <img
                                                                    src={thumb}
                                                                    alt=""
                                                                    title="Ver en grande"
                                                                    style={{ cursor: "zoom-in" }}
                                                                />
                                                            ) : (
                                                                <Play size={12} />
                                                            )}
                                                        </div>
                                                        <div className="g2-mini-row__meta">
                                                            <span className="g2-mini-row__title">
                                                                {displayJobTitle(j, 30)}
                                                            </span>
                                                            <span className="g2-mini-row__sub">
                                                                {j.type} · {j.status}
                                                            </span>
                                                        </div>
                                                        <span
                                                            role="button"
                                                            tabIndex={0}
                                                            className="g2-icon-btn"
                                                            onClick={(e) => { e.stopPropagation(); deleteJob(j.id); }}
                                                            onKeyDown={(e) => {
                                                                if (e.key === "Enter" || e.key === " ") {
                                                                    e.preventDefault();
                                                                    e.stopPropagation();
                                                                    deleteJob(j.id);
                                                                }
                                                            }}
                                                            aria-label="Eliminar"
                                                        >
                                                            <Trash2 size={12} />
                                                        </span>
                                                    </button>
                                                </li>
                                            );
                                        })}
                                    </ul>
                                )}
                            </div>

                            <div className="g2-aside__card">
                                <header className="g2-aside__head">
                                    <span>Atajos</span>
                                </header>
                                <button className="g2-aside__link" onClick={() => setView("camera_ia")}>
                                    <Camera size={14}/> Cámara IA
                                </button>
                                <button className="g2-aside__link" onClick={() => openCharacters("char_lib")}>
                                    <Users size={14}/> Personajes
                                </button>
                                <button className="g2-aside__link" onClick={() => openCharacters("lora_train")}>
                                    <GraduationCap size={14}/> Entrenar LoRA
                                </button>
                                <button className="g2-aside__link" onClick={() => setView("sculptor")}>
                                    <Brush size={14}/> Escultor
                                </button>
                                <button className="g2-aside__link" onClick={() => setView("personalizador")}>
                                    <SlidersHorizontal size={14}/> Personalizador
                                </button>
                                <button className="g2-aside__link" onClick={() => setView("effects")}>
                                    <Palette size={14}/> Efectos
                                </button>
                                <button className="g2-aside__link" onClick={() => setView("upscale")}>
                                    <Maximize2 size={14}/> Upscale
                                </button>
                                <button className="g2-aside__link" onClick={() => setDialogOpen(true)}>
                                    <Settings2 size={14}/> Configurar motor
                                </button>
                            </div>
                        </aside>
                    </StudioPreviewRail>
                )}
        </StudioShell>

            <EngineDialog open={dialogOpen} onClose={() => setDialogOpen(false)} onSaved={s => setEngineStatus(s)} />
            <AssistantTripleMenu
                view={view}
                theme={theme}
                onOpenEngineSettings={() => setDialogOpen(true)}
            />
            <ImageLightbox url={lightboxImageUrl} onClose={() => setLightboxImageUrl(null)} />
            <JobPreviewModal
                job={previewJob}
                onClose={closeJobPreview}
                onDelete={deleteJob}
            />
        </>
    );
}
