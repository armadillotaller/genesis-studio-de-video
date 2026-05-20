import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import {
    Camera, ChevronRight, ClipboardCopy, Copy, ExternalLink, FolderOpen,
    Image as ImageIcon, Layers, Loader2, SlidersHorizontal, Sparkles, SunMedium, UserCircle,
} from "lucide-react";

const WEBUI_KEY = "genesis_personalizador_webui_url";

/** Apariencia de edad solo como texto en el prompt (adultos). El modelo HF/Comfy interpreta lo que pueda. */
const AGE_LOOK = [
    { id: "none", label: "Sin tocar edad", en: "" },
    { id: "youth", label: "Más joven (adulto)", en: "young adult appearance, smooth skin, late twenties look" },
    { id: "mature", label: "Maduro/a", en: "mature adult appearance, natural skin texture, forties look" },
    { id: "senior", label: "Mayor", en: "older adult appearance, natural age lines, dignified, sixties look" },
];

const SUBJECT = [
    { id: "solo", label: "Un sujeto", en: "single subject, one person" },
    { id: "center", label: "Centrado", en: "centered composition" },
    { id: "portrait", label: "Retrato", en: "portrait framing" },
    { id: "full", label: "Cuerpo completo", en: "full body shot" },
    { id: "threeq", label: "Tres cuartos", en: "three quarter view" },
];

const SILHOUETTE = [
    { id: "slim", label: "Delgada", en: "slim build" },
    { id: "avg", label: "Media", en: "average build" },
    { id: "ath", label: "Atlética", en: "athletic build" },
    { id: "curvy", label: "Curvy", en: "curvy silhouette" },
];

const SKIN = [
    { id: "fair", label: "Clara", en: "fair skin tone" },
    { id: "olive", label: "Oliva", en: "olive skin tone" },
    { id: "tan", label: "Bronceada", en: "tan skin" },
    { id: "deep", label: "Oscura", en: "deep brown skin" },
    { id: "illus", label: "Ilustración", en: "stylized illustration skin" },
];

const HAIR = [
    { id: "short", label: "Corta", en: "short hair" },
    { id: "med", label: "Media", en: "medium length hair" },
    { id: "long", label: "Larga", en: "long hair" },
    { id: "up", label: "Recogido", en: "hair tied up, neat bun" },
    { id: "buzz", label: "Muy corta", en: "buzz cut" },
];

const WARDROBE = [
    { id: "casual", label: "Casual", en: "casual everyday clothes" },
    { id: "formal", label: "Formal", en: "formal elegant outfit" },
    { id: "sport", label: "Deporte", en: "sportswear" },
    { id: "evening", label: "Noche", en: "evening wear" },
    { id: "fantasy", label: "Fantasía", en: "fantasy costume" },
    { id: "scifi", label: "Sci‑fi", en: "sci-fi outfit" },
];

const SCENE = [
    { id: "studio_w", label: "Estudio claro", en: "white studio backdrop, soft lighting" },
    { id: "studio_d", label: "Estudio oscuro", en: "dark moody studio" },
    { id: "outdoor", label: "Exterior", en: "outdoor natural environment" },
    { id: "urban", label: "Urbano", en: "urban city background" },
    { id: "nature", label: "Naturaleza", en: "lush nature background" },
    { id: "beach", label: "Playa", en: "beach setting, open sky" },
];

const LIGHT = [
    { id: "soft", label: "Suave", en: "soft diffused light" },
    { id: "golden", label: "Hora dorada", en: "golden hour warm light" },
    { id: "blue", label: "Hora azul", en: "blue hour cinematic light" },
    { id: "neon", label: "Neón", en: "neon rim light" },
    { id: "hard", label: "Contraste", en: "high contrast dramatic lighting" },
];

const CAMERA = [
    { id: "85", label: "85 mm retrato", en: "85mm lens shallow depth of field" },
    { id: "35", label: "35 mm", en: "35mm wide environmental portrait" },
    { id: "macro", label: "Macro", en: "macro detail shot" },
    { id: "cine", label: "Cine", en: "cinematic widescreen composition" },
];

const SECTIONS = [
    { id: "subject", label: "Sujeto", icon: ImageIcon },
    { id: "edad", label: "Edad (prompt)", icon: UserCircle },
    { id: "silhouette", label: "Silueta", icon: Layers },
    { id: "skin", label: "Piel", icon: SunMedium },
    { id: "hair", label: "Cabello", icon: Sparkles },
    { id: "wardrobe", label: "Vestuario", icon: SlidersHorizontal },
    { id: "scene", label: "Escena", icon: FolderOpen },
    { id: "light", label: "Luz", icon: SunMedium },
    { id: "camera", label: "Cámara", icon: Camera },
    { id: "datasets", label: "Carpetas locales", icon: FolderOpen },
];

function pick(map, id) {
    const x = map.find((o) => o.id === id);
    return x ? x.en : "";
}

function buildPrompt(state) {
    const parts = [
        pick(SUBJECT, state.subject),
        pick(AGE_LOOK, state.ageLook),
        pick(SILHOUETTE, state.silhouette),
        pick(SKIN, state.skin),
        pick(HAIR, state.hair),
        pick(WARDROBE, state.wardrobe),
        pick(SCENE, state.scene),
        pick(LIGHT, state.light),
        pick(CAMERA, state.camera),
    ].filter(Boolean);
    let s = parts.join(", ");
    if (state.extra.trim()) {
        s = s ? `${s}, ${state.extra.trim()}` : state.extra.trim();
    }
    s = `${s}, professional photography, highly detailed, sharp focus, 8k uhd`;
    return s.replace(/\s+,/g, ",").replace(/,\s*,/g, ",").trim();
}

export default function PersonalizadorPanel({ onApplyT2v, onApplyI2v, onError }) {
    const [section, setSection] = useState("subject");
    const [state, setState] = useState({
        subject: "solo",
        ageLook: "none",
        silhouette: "avg",
        skin: "olive",
        hair: "med",
        wardrobe: "casual",
        scene: "studio_w",
        light: "soft",
        camera: "85",
        extra: "",
    });
    const [webuiUrl, setWebuiUrl] = useState(() => localStorage.getItem(WEBUI_KEY) || "http://127.0.0.1:7860");
    const [dsRoot, setDsRoot] = useState("");
    const [dsPath, setDsPath] = useState("");
    const [dsEntries, setDsEntries] = useState([]);
    const [dsLoading, setDsLoading] = useState(false);

    const prompt = useMemo(() => buildPrompt(state), [state]);

    useEffect(() => {
        localStorage.setItem(WEBUI_KEY, webuiUrl);
    }, [webuiUrl]);

    const loadBrowse = useCallback(async (relPath) => {
        setDsLoading(true);
        try {
            const r = await api.get("/datasets/browse", { params: { path: relPath || "" } });
            setDsRoot(r.data.root || "");
            setDsPath(r.data.path ?? "");
            setDsEntries(Array.isArray(r.data.entries) ? r.data.entries : []);
        } catch (e) {
            onError?.(e?.response?.data?.detail || e.message || "No se pudo leer datasets");
            setDsEntries([]);
        } finally {
            setDsLoading(false);
        }
    }, [onError]);

    useEffect(() => {
        if (section === "datasets") loadBrowse(dsPath);
    }, [section, dsPath, loadBrowse]);

    function setField(key, val) {
        setState((prev) => ({ ...prev, [key]: val }));
    }

    async function copyPrompt() {
        try {
            await navigator.clipboard.writeText(prompt);
        } catch {
            onError?.("No se pudo copiar al portapapeles");
        }
    }

    return (
        <div className="pz-shell" data-testid="personalizador-panel">
            <div className="pz-side">
                <div className="pz-side__header">
                    <div className="pz-side__title">
                        <SlidersHorizontal size={18} />
                        Personalizador
                    </div>
                    <p className="pz-side__hint">
                        Arma tu prompt visual eligiendo encuadre, silueta, vestuario, luz y cámara.
                        El prompt resultante se envía al generador de imagen o vídeo.
                    </p>
                    <div className="pz-side__steps">
                        <div className="pz-step"><span className="pz-step__n">1</span> Elige atributos</div>
                        <div className="pz-step"><span className="pz-step__n">2</span> Revisa prompt</div>
                        <div className="pz-step"><span className="pz-step__n">3</span> Envía a imagen / vídeo</div>
                    </div>
                </div>
                {/* ── nav secciones ── */}
                <nav className="pz-nav">
                    {SECTIONS.map((s) => {
                        const Icon = s.icon;
                        return (
                            <button
                                key={s.id}
                                type="button"
                                className={`pz-nav__item${section === s.id ? " pz-nav__item--active" : ""}`}
                                onClick={() => setSection(s.id)}
                                data-testid={`pz-section-${s.id}`}
                            >
                                <Icon size={16} />
                                {s.label}
                            </button>
                        );
                    })}
                </nav>
            </div>

            <div className="pz-main">
                {section !== "datasets" && (
                    <>
                        <div className="pz-grid">
                            {section === "subject" && (
                                <ChipRow label="Encuadre" options={SUBJECT} value={state.subject} onChange={(id) => setField("subject", id)} />
                            )}
                            {section === "edad" && (
                                <ChipRow
                                    label="Apariencia de edad (solo adultos, en el prompt)"
                                    options={AGE_LOOK}
                                    value={state.ageLook}
                                    onChange={(id) => setField("ageLook", id)}
                                />
                            )}
                            {section === "silhouette" && (
                                <ChipRow label="Silueta / complexión" options={SILHOUETTE} value={state.silhouette} onChange={(id) => setField("silhouette", id)} />
                            )}
                            {section === "skin" && (
                                <ChipRow label="Tono de piel (o estilo)" options={SKIN} value={state.skin} onChange={(id) => setField("skin", id)} />
                            )}
                            {section === "hair" && (
                                <ChipRow label="Cabello" options={HAIR} value={state.hair} onChange={(id) => setField("hair", id)} />
                            )}
                            {section === "wardrobe" && (
                                <ChipRow label="Vestuario" options={WARDROBE} value={state.wardrobe} onChange={(id) => setField("wardrobe", id)} />
                            )}
                            {section === "scene" && (
                                <ChipRow label="Escena" options={SCENE} value={state.scene} onChange={(id) => setField("scene", id)} />
                            )}
                            {section === "light" && (
                                <ChipRow label="Luz" options={LIGHT} value={state.light} onChange={(id) => setField("light", id)} />
                            )}
                            {section === "camera" && (
                                <ChipRow label="Cámara / lente" options={CAMERA} value={state.camera} onChange={(id) => setField("camera", id)} />
                            )}
                        </div>

                        <div className="pz-field">
                            <div className="label">Texto libre (se añade al final)</div>
                            <textarea
                                className="textarea mt-1"
                                rows={3}
                                placeholder="Detalles adicionales que quieras en el prompt…"
                                value={state.extra}
                                onChange={(e) => setField("extra", e.target.value)}
                                data-testid="pz-extra"
                            />
                        </div>
                    </>
                )}

                {section === "datasets" && (
                    <div className="pz-datasets">
                        <div className="label mb-2">Referencias en disco (no se suben a Git)</div>
                        <p className="pz-muted mb-2">
                            Raíz configurada: <code className="pz-code">{dsRoot || "…"}</code>
                        </p>
                        <p className="pz-muted mb-3">
                            Copia aquí tu carpeta <strong>entrenamiento</strong> (con subcarpetas): colócala en{" "}
                            <code className="pz-code">backend\data\datasets\entrenamiento</code> dentro del proyecto,
                            o define <code className="pz-code">GENESIS_DATASETS_DIR</code> en <code className="pz-code">backend\.env</code> apuntando a tu ruta absoluta.
                        </p>
                        <div className="flex items-center gap-2 mb-2 flex-wrap">
                            <button type="button" className="g2-btn g2-btn--ghost" onClick={() => setDsPath("")} disabled={!dsPath}>
                                Raíz
                            </button>
                            {dsPath && (
                                <span className="pz-muted text-sm flex items-center gap-1">
                                    <ChevronRight size={14} /> {dsPath}
                                </span>
                            )}
                            {dsLoading && <Loader2 size={16} className="animate-spin" />}
                        </div>
                        <ul className="pz-ds-list">
                            {dsEntries.map((e) => (
                                <li key={e.path}>
                                    {e.dir ? (
                                        <button
                                            type="button"
                                            className="pz-ds-row"
                                            onClick={() => setDsPath(e.path)}
                                            data-testid={`pz-ds-${e.name}`}
                                        >
                                            <FolderOpen size={16} />
                                            <span className="pz-ds-name">{e.name}</span>
                                            {e.image_count_estimate != null && (
                                                <span className="pz-ds-meta">~{e.image_count_estimate} imgs</span>
                                            )}
                                        </button>
                                    ) : (
                                        <div className="pz-ds-row pz-ds-row--file">
                                            <ImageIcon size={16} />
                                            <span className="pz-ds-name">{e.name}</span>
                                        </div>
                                    )}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                <div className="pz-preview">
                    <div className="flex items-center justify-between mb-2">
                        <span className="label">Prompt generado</span>
                        <button type="button" className="g2-btn g2-btn--ghost" onClick={copyPrompt} data-testid="pz-copy">
                            <Copy size={14} /> Copiar
                        </button>
                    </div>
                    <pre className="pz-preview__box" data-testid="pz-prompt">{prompt}</pre>
                </div>

                <div className="pz-actions">
                    <button type="button" className="g2-btn g2-btn--primary" onClick={() => onApplyT2v?.(prompt)} data-testid="pz-send-t2v">
                        <ClipboardCopy size={14} /> Usar en Texto → Vídeo
                    </button>
                    <button type="button" className="g2-btn g2-btn--ghost" onClick={() => onApplyI2v?.(prompt)} data-testid="pz-send-i2v">
                        Usar en Imagen → Vídeo
                    </button>
                    <div className="pz-webui">
                        <input
                            className="input pz-webui__input"
                            value={webuiUrl}
                            onChange={(e) => setWebuiUrl(e.target.value)}
                            placeholder="http://127.0.0.1:7860"
                            aria-label="URL WebUI / Comfy"
                        />
                        <a className="g2-btn g2-btn--ghost" href={webuiUrl.replace(/\/$/, "")} target="_blank" rel="noopener noreferrer" data-testid="pz-open-webui">
                            <ExternalLink size={14} /> Abrir WebUI
                        </a>
                    </div>
                </div>
            </div>
        </div>
    );
}

function ChipRow({ label, options, value, onChange }) {
    return (
        <div className="pz-field">
            <div className="label mb-2">{label}</div>
            <div className="pz-chips">
                {options.map((o) => (
                    <button
                        key={o.id}
                        type="button"
                        className={`chip ${value === o.id ? "active" : ""}`}
                        onClick={() => onChange(o.id)}
                        data-testid={`pz-chip-${o.id}`}
                    >
                        {o.label}
                    </button>
                ))}
            </div>
        </div>
    );
}
