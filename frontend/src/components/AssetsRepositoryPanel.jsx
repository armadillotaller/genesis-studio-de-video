import { useCallback, useEffect, useMemo, useState } from "react";
import {
    ArrowUpRight, Clapperboard, Copy, ExternalLink, FolderOpen,
    History, Image as ImageIcon, Layers, Moon, Palette, RefreshCw, Sparkles,
} from "lucide-react";
import { shouldShowJobInHistory } from "../lib/api";
import { displayJobTitle } from "../lib/jobDisplay";
import { listContinuityProfiles } from "../lib/continuityStore";
import { loadProjects, formatProjectDate, projectTypeLabel } from "../lib/projectsStore";
import { loadLoraPack } from "../lib/genesisLoraPack";
import { ONEIRIC_PRESETS } from "../lib/oneiricPresets";
import { COLLECTION_CARDS, MOVEMENT_CARDS } from "../lib/curatorHubCatalog";
import { ILLUSTRATION_PRESETS } from "../stylePresetCatalog";
import { getJobAssetUrl } from "./ExportStudioPanel";
import "./assets-repository-lovable.css";

const FUTURE_ACTIONS = [
    { id: "tag", label: "Etiquetar asset" },
    { id: "folder", label: "Mover a carpeta" },
    { id: "cloud", label: "Sincronizar nube" },
    { id: "export_lib", label: "Exportar biblioteca" },
    { id: "dedupe", label: "Deduplicar" },
    { id: "share", label: "Compartir asset" },
    { id: "db", label: "Asset database real" },
];

const NAV_SHORTCUTS = [
    { viewId: "gallery", label: "Gallery", icon: History },
    { viewId: "export_studio", label: "Export Studio", icon: Layers },
    { viewId: "projects", label: "Proyectos", icon: FolderOpen },
    { viewId: "continuity", label: "Continuidad", icon: Clapperboard },
    { viewId: "marketplace", label: "Marketplace", icon: Sparkles },
];

function formatJobDate(iso) {
    if (!iso) return "—";
    try {
        return new Date(iso).toLocaleString(undefined, { dateStyle: "short", timeStyle: "short" });
    } catch {
        return String(iso).slice(0, 16);
    }
}

function buildJobMetadata(job) {
    if (!job) return "";
    const lines = [
        `id: ${job.id || ""}`,
        `type: ${job.type || ""}`,
        `status: ${job.status || ""}`,
        `created: ${job.created_at || job.createdAt || ""}`,
        `prompt: ${(job.prompt || "").slice(0, 800)}`,
    ];
    if (job.video_url) lines.push(`video_url: ${job.video_url}`);
    if (job.image_url) lines.push(`image_url: ${job.image_url}`);
    if (job.thumbnail_url) lines.push(`thumbnail_url: ${job.thumbnail_url}`);
    return lines.join("\n");
}

function AssetSection({ title, count, children, action }) {
    return (
        <section className="cf-assets-section" data-testid={`assets-section-${title}`}>
            <header className="cf-assets-section__head">
                <h2 className="cf-assets-section__title">{title}</h2>
                <span className="cf-assets-section__count">{count}</span>
                {action}
            </header>
            <div className="cf-assets-section__body">{children}</div>
        </section>
    );
}

export default function AssetsRepositoryPanel({
    jobs = [],
    onNavigate,
    onOpenJob,
    onRefreshParent,
    onCopyPrompt,
}) {
    const [copyHint, setCopyHint] = useState("");
    const [localVersion, setLocalVersion] = useState(0);

    const refreshLocal = useCallback(() => {
        setLocalVersion((v) => v + 1);
        onRefreshParent?.();
    }, [onRefreshParent]);

    useEffect(() => {
        const onStorage = () => setLocalVersion((v) => v + 1);
        window.addEventListener("storage", onStorage);
        return () => window.removeEventListener("storage", onStorage);
    }, []);

    const recentJobs = useMemo(
        () => jobs.filter(shouldShowJobInHistory).slice(0, 12),
        [jobs],
    );

    const projects = useMemo(() => loadProjects(), [localVersion]);
    const profiles = useMemo(() => listContinuityProfiles(), [localVersion]);
    const loraPack = useMemo(() => loadLoraPack(), [localVersion]);

    const visualRefs = useMemo(() => {
        const fromCurator = [...COLLECTION_CARDS.slice(0, 3), ...MOVEMENT_CARDS.slice(0, 3)];
        const fromIllus = ILLUSTRATION_PRESETS.slice(0, 4).map((p) => ({
            id: p.id,
            title: p.title,
            desc: p.desc,
            thumb: p.thumb,
            tags: ["ilustración"],
        }));
        return [...fromCurator, ...fromIllus];
    }, []);

    const loraItems = useMemo(() => {
        const items = [];
        if (loraPack.loraName) {
            items.push({ id: "main", label: loraPack.loraName, meta: "LoRA activo en sesión" });
        }
        if (loraPack.ageLoraName) {
            items.push({
                id: "age",
                label: loraPack.ageLoraName,
                meta: `Edad · fuerza ${loraPack.ageLoraStrength ?? 0}`,
            });
        }
        if (loraPack.identityStrength != null && loraPack.loraName) {
            items.push({
                id: "id",
                label: "Fuerza identidad",
                meta: String(loraPack.identityStrength),
            });
        }
        return items;
    }, [loraPack]);

    function flashCopy(msg) {
        setCopyHint(msg);
        setTimeout(() => setCopyHint(""), 2000);
    }

    function copyText(text, msg) {
        if (!text) return;
        navigator.clipboard?.writeText(text).then(() => flashCopy(msg || "Copiado")).catch(() => {});
    }

    return (
        <div className="cf-assets-lov" data-testid="assets-repository-panel">
            <header className="cf-assets-hero">
                <p className="cf-assets-hero__eyebrow">Biblioteca · Activos</p>
                <h1 className="cf-assets-hero__title">Repositorio local de recursos</h1>
                <p className="cf-assets-hero__sub">
                    Agrega lo que ya existe en este navegador / sesión: trabajos recientes, proyectos,
                    perfiles de continuidad, presets curatoriales y referencias del catálogo.
                </p>
                <p className="cf-assets-hero__note">
                    Gestión avanzada de assets pendiente — sin sincronización en nube ni biblioteca centralizada.
                    {copyHint && <span className="cf-assets-toast">{copyHint}</span>}
                </p>
                <div className="cf-assets-toolbar" style={{ marginTop: "0.85rem" }}>
                    <button type="button" className="cf-assets-btn" onClick={refreshLocal}>
                        <RefreshCw size={14} aria-hidden />
                        Actualizar vista
                    </button>
                    {NAV_SHORTCUTS.map((s) => (
                        <button
                            key={s.viewId}
                            type="button"
                            className="cf-assets-btn cf-assets-btn--primary"
                            onClick={() => onNavigate?.(s.viewId)}
                        >
                            <s.icon size={14} aria-hidden />
                            {s.label}
                        </button>
                    ))}
                </div>
            </header>

            <AssetSection
                title="Resultados recientes / jobs"
                count={`${recentJobs.length} visibles`}
                action={
                    <button type="button" className="cf-assets-btn" onClick={() => onNavigate?.("gallery")}>
                        Abrir Gallery
                    </button>
                }
            >
                {recentJobs.length === 0 ? (
                    <p className="cf-assets-empty">
                        No hay trabajos en historial en esta sesión. Genera desde Foto, Vídeo o Laboratorio
                        y vuelve a actualizar.
                    </p>
                ) : (
                    <div className="cf-assets-list">
                        {recentJobs.map((j) => {
                            const url = getJobAssetUrl(j);
                            return (
                                <div key={j.id} className="cf-assets-row" data-testid={`asset-job-${j.id}`}>
                                    {url ? (
                                        <img src={url} alt="" className="cf-assets-row__thumb" loading="lazy" />
                                    ) : (
                                        <div className="cf-assets-row__thumb" aria-hidden />
                                    )}
                                    <div className="cf-assets-row__main">
                                        <p className="cf-assets-row__title">{displayJobTitle(j)}</p>
                                        <p className="cf-assets-row__meta">
                                            {j.type || "job"} · {j.status || "—"} · {formatJobDate(j.created_at)}
                                        </p>
                                    </div>
                                    <div className="cf-assets-row__actions">
                                        {url && (
                                            <a
                                                href={url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="cf-assets-btn"
                                            >
                                                <ExternalLink size={12} aria-hidden />
                                                Abrir
                                            </a>
                                        )}
                                        <button
                                            type="button"
                                            className="cf-assets-btn"
                                            onClick={() => onCopyPrompt?.(j) || copyText(j.prompt || "", "Prompt copiado")}
                                        >
                                            <Copy size={12} aria-hidden />
                                            Prompt
                                        </button>
                                        <button
                                            type="button"
                                            className="cf-assets-btn"
                                            onClick={() => copyText(buildJobMetadata(j), "Metadatos copiados")}
                                        >
                                            Metadatos
                                        </button>
                                        <button
                                            type="button"
                                            className="cf-assets-btn"
                                            onClick={() => onOpenJob?.(j)}
                                        >
                                            <ArrowUpRight size={12} aria-hidden />
                                            Ver
                                        </button>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                )}
            </AssetSection>

            <AssetSection
                title="Proyectos locales"
                count={`${projects.length}`}
                action={
                    <button type="button" className="cf-assets-btn" onClick={() => onNavigate?.("projects")}>
                        Abrir Proyectos
                    </button>
                }
            >
                {projects.length === 0 ? (
                    <p className="cf-assets-empty">Sin proyectos guardados en localStorage.</p>
                ) : (
                    <div className="cf-assets-list">
                        {projects.slice(0, 8).map((p) => (
                            <div key={p.id} className="cf-assets-row">
                                <div className="cf-assets-row__main">
                                    <p className="cf-assets-row__title">{p.name}</p>
                                    <p className="cf-assets-row__meta">
                                        {projectTypeLabel(p.type)} · {formatProjectDate(p.updatedAt)}
                                    </p>
                                </div>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() => onNavigate?.("projects")}
                                >
                                    Abrir proyecto
                                </button>
                            </div>
                        ))}
                    </div>
                )}
            </AssetSection>

            <AssetSection
                title="Perfiles de continuidad"
                count={`${profiles.length}`}
                action={
                    <button type="button" className="cf-assets-btn" onClick={() => onNavigate?.("continuity")}>
                        Abrir Continuidad
                    </button>
                }
            >
                {profiles.length === 0 ? (
                    <p className="cf-assets-empty">Crea un perfil en Continuidad para reutilizar seed y estilo.</p>
                ) : (
                    <div className="cf-assets-list">
                        {profiles.slice(0, 8).map((p) => (
                            <div key={p.id} className="cf-assets-row">
                                <div className="cf-assets-row__main">
                                    <p className="cf-assets-row__title">{p.name}</p>
                                    <p className="cf-assets-row__meta">
                                        {[p.characterName, p.seed].filter(Boolean).join(" · ") || formatJobDate(p.updatedAt)}
                                    </p>
                                </div>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() =>
                                        copyText(
                                            [p.name, p.stylePrompt, p.paletteNotes, p.seed].filter(Boolean).join("\n"),
                                            "Perfil copiado",
                                        )
                                    }
                                >
                                    <Copy size={12} aria-hidden />
                                    Copiar
                                </button>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() => onNavigate?.("continuity")}
                                >
                                    Abrir
                                </button>
                            </div>
                        ))}
                    </div>
                )}
            </AssetSection>

            <AssetSection
                title="LoRAs / modelos en sesión"
                count={loraItems.length ? `${loraItems.length}` : "pack vacío"}
                action={
                    <button type="button" className="cf-assets-btn" onClick={() => onNavigate?.("marketplace")}>
                        Abrir Marketplace
                    </button>
                }
            >
                {loraItems.length === 0 ? (
                    <p className="cf-assets-empty">
                        No hay LoRA seleccionado en genesis_lora_pack_v1. Configura en Entrenar LoRA o vídeo,
                        o explora el Marketplace.
                    </p>
                ) : (
                    <div className="cf-assets-list">
                        {loraItems.map((item) => (
                            <div key={item.id} className="cf-assets-row">
                                <div className="cf-assets-row__main">
                                    <p className="cf-assets-row__title">{item.label}</p>
                                    <p className="cf-assets-row__meta">{item.meta}</p>
                                </div>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() => copyText(`${item.label}\n${item.meta}`, "LoRA copiado")}
                                >
                                    Copiar
                                </button>
                            </div>
                        ))}
                    </div>
                )}
            </AssetSection>

            <AssetSection title="Presets curatoriales" count={`${COLLECTION_CARDS.length + MOVEMENT_CARDS.length} catálogo`}>
                <div className="cf-assets-grid">
                    {[...COLLECTION_CARDS, ...MOVEMENT_CARDS].slice(0, 8).map((c) => (
                        <article key={c.id} className="cf-assets-card">
                            <div className="cf-assets-card__img">
                                {c.thumb ? <img src={c.thumb} alt="" loading="lazy" /> : null}
                            </div>
                            <div className="cf-assets-card__body">
                                <p className="cf-assets-card__title">{c.title}</p>
                                <p className="cf-assets-card__desc">{c.desc}</p>
                            </div>
                            <div style={{ padding: "0 0.55rem 0.55rem" }}>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() => copyText(c.desc, "Preset copiado")}
                                >
                                    Copiar guía
                                </button>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    style={{ marginLeft: "0.35rem" }}
                                    onClick={() => onNavigate?.("ref_collections")}
                                >
                                    Colecciones
                                </button>
                            </div>
                        </article>
                    ))}
                </div>
            </AssetSection>

            <AssetSection title="Presets oníricos" count={`${ONEIRIC_PRESETS.length}`}>
                <div className="cf-assets-list">
                    {ONEIRIC_PRESETS.map((p) => (
                        <div key={p.id} className="cf-assets-row">
                            <Moon size={16} aria-hidden style={{ opacity: 0.5 }} />
                            <div className="cf-assets-row__main">
                                <p className="cf-assets-row__title">{p.title}</p>
                                <p className="cf-assets-row__meta">{p.desc}</p>
                            </div>
                            <button
                                type="button"
                                className="cf-assets-btn"
                                onClick={() => copyText(p.prompt, "Prompt onírico copiado")}
                            >
                                Copiar prompt
                            </button>
                            <button
                                type="button"
                                className="cf-assets-btn"
                                onClick={() => onNavigate?.("oneiric")}
                            >
                                Hub Onírico
                            </button>
                        </div>
                    ))}
                </div>
            </AssetSection>

            <AssetSection title="Referencias visuales" count={`${visualRefs.length} muestras`}>
                <div className="cf-assets-grid">
                    {visualRefs.map((c) => (
                        <article key={c.id} className="cf-assets-card">
                            <div className="cf-assets-card__img">
                                {c.thumb ? <img src={c.thumb} alt="" loading="lazy" /> : <ImageIcon />}
                            </div>
                            <div className="cf-assets-card__body">
                                <p className="cf-assets-card__title">{c.title}</p>
                                <p className="cf-assets-card__desc">{c.desc}</p>
                            </div>
                            <div style={{ padding: "0 0.55rem 0.55rem" }}>
                                <button
                                    type="button"
                                    className="cf-assets-btn"
                                    onClick={() => onNavigate?.("artist_styles")}
                                >
                                    <Palette size={12} aria-hidden />
                                    Artistas
                                </button>
                            </div>
                        </article>
                    ))}
                </div>
            </AssetSection>

            <footer className="cf-assets-future" data-testid="assets-future-actions">
                <p className="cf-assets-future__title">Requiere módulo futuro</p>
                <div className="cf-assets-future__list">
                    {FUTURE_ACTIONS.map((a) => (
                        <button
                            key={a.id}
                            type="button"
                            className="cf-assets-future__chip"
                            disabled
                            title="Requiere módulo futuro"
                        >
                            {a.label}
                        </button>
                    ))}
                </div>
            </footer>
        </div>
    );
}
