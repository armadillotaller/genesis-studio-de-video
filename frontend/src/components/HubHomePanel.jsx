import { ArrowUpRight, Film, Palette, Sparkles, Video, Wand2, Wifi, WifiOff, Settings } from "lucide-react";
import { absUrl } from "../lib/api";
import { displayJobTitle } from "../lib/jobDisplay";
import HomeProjectOnboarding from "./HomeProjectOnboarding";
import "./hub-lovable.css";


function HubRule({ title, count, actionLabel, onAction }) {
    return (
        <div className="cf-hub-rule">
            <div className="cf-hub-rule__title">{title}</div>
            {count && <div className="cf-hub-rule__count">{count}</div>}
            <div className="cf-hub-rule__line" />
            {actionLabel && onAction && (
                <button type="button" className="cf-hub-rule__link" onClick={onAction}>
                    {actionLabel} <ArrowUpRight size={11} />
                </button>
            )}
        </div>
    );
}

export default function HubHomePanel({
    onNavigate,
    onPresetT2v,
    onEffect,
    onIllustration,
    presets = [],
    effects = [],
    illustrationPresets = [],
    quickActions = [],
    recentJobs = [],
    jobCount = 0,
    onFirstImage,
    engineStatus,
}) {
    const motorOk = engineStatus?.connected;

    return (
        <div className="cf-hub-lov" data-testid="hub-home-lov">

            {/* ── Estado del motor ── */}
            <div className={`cf-hub-motor-bar ${motorOk ? "cf-hub-motor-bar--ok" : "cf-hub-motor-bar--off"}`}>
                {motorOk
                    ? <><Wifi size={12} /> Motor conectado · {engineStatus?.mode || "local_comfyui"} · listo para generar</>
                    : <><WifiOff size={12} /> Motor no conectado — activa ComfyUI para generar imágenes.{" "}
                        <button type="button" className="cf-hub-motor-bar__cta" onClick={() => onNavigate?.("settings_hub")}>
                            <Settings size={11} /> Configurar motor
                        </button>
                    </>
                }
            </div>

            <HomeProjectOnboarding onNavigate={onNavigate} jobCount={jobCount} onFirstImage={onFirstImage} />

            {/* ── Accesos principales ── */}
            <section className="cf-hub-main-access">
                <div className="cf-hub-main-access__grid">
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--primary" onClick={() => onNavigate?.("foto")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <Sparkles size={18} />
                        <strong>Crear Fotografía</strong>
                        <span>Genera imágenes con motor local</span>
                    </button>
                    <button type="button" className="cf-hub-access-card" onClick={() => onNavigate?.("effects")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <Palette size={18} />
                        <strong>Mejora IA</strong>
                        <span>Editar y aplicar efectos</span>
                    </button>
                    <button type="button" className="cf-hub-access-card" onClick={() => onNavigate?.("characters")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <Video size={18} />
                        <strong>Personajes</strong>
                        <span>LoRA e identidad visual</span>
                    </button>
                    <button type="button" className="cf-hub-access-card" onClick={() => onNavigate?.("camera_ia")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--demo">DEMO</span>
                        <Film size={18} />
                        <strong>Cámara IA</strong>
                        <span>Variantes de encuadre · modo demo</span>
                    </button>
                </div>
            </section>

            {quickActions.length > 0 && (
                <>
                    <HubRule title="Accesos rápidos" count="HERRAMIENTAS" />
                    <div className="cf-hub-quick">
                        {quickActions.map((qa) => {
                            const Icon = qa.icon;
                            return (
                                <button
                                    key={qa.id}
                                    type="button"
                                    className="cf-hub-quick__btn"
                                    onClick={() => onNavigate?.(qa.view)}
                                    data-testid={`hub-quick-${qa.id}`}
                                >
                                    <Icon size={13} /> {qa.label}
                                </button>
                            );
                        })}
                    </div>
                </>
            )}

            <HubRule title="Presets vídeo" count={`${String(presets.length).padStart(2, "0")} ESTILOS`} actionLabel="Texto → Vídeo" onAction={() => onNavigate?.("t2v")} />
            <div className="cf-hub-grid">
                {presets.slice(0, 6).map((p) => {
                    const Icon = p.icon;
                    return (
                        <button
                            key={p.id}
                            type="button"
                            className="cf-hub-card"
                            onClick={() => onPresetT2v?.(p.id)}
                            title="Abrir Texto → Vídeo con este estilo"
                        >
                            <div className="cf-hub-card__img">
                                {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : <div style={{ height: "100%", display: "grid", placeItems: "center" }}><Icon size={22} /></div>}
                            </div>
                            <div className="cf-hub-card__body">
                                <div className="cf-hub-card__title">{p.title}</div>
                                <div className="cf-hub-card__desc">{p.desc}</div>
                            </div>
                        </button>
                    );
                })}
            </div>

            <HubRule title="Efectos" count={`${String(effects.length).padStart(2, "0")} FILTROS`} actionLabel="Laboratorio" onAction={() => onNavigate?.("effects")} />
            <div className="cf-hub-grid">
                {effects.slice(0, 6).map((p) => (
                    <button
                        key={p.id}
                        type="button"
                        className="cf-hub-card"
                        onClick={() => onEffect?.(p.id)}
                    >
                        <div className="cf-hub-card__img">
                            {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : null}
                        </div>
                        <div className="cf-hub-card__body">
                            <div className="cf-hub-card__title">{p.title}</div>
                            <div className="cf-hub-card__desc">{p.desc}</div>
                        </div>
                    </button>
                ))}
            </div>

            <HubRule title="Ilustración" count="PRESETS" actionLabel="Generar imagen" onAction={() => onNavigate?.("img_gen")} />
            <div className="cf-hub-grid">
                {illustrationPresets.slice(0, 4).map((p) => (
                    <button
                        key={p.id}
                        type="button"
                        className="cf-hub-card"
                        onClick={() => onIllustration?.(p.id)}
                    >
                        <div className="cf-hub-card__img">
                            {p.thumb ? <img src={p.thumb} alt="" loading="lazy" /> : null}
                        </div>
                        <div className="cf-hub-card__body">
                            <div className="cf-hub-card__title">{p.title}</div>
                            <div className="cf-hub-card__desc">{p.desc}</div>
                        </div>
                    </button>
                ))}
            </div>

            <HubRule title="Estudio editorial" count="DESTACADOS" />
            <div className="cf-hub-grid">
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("artist_styles")}>
                    <div className="cf-hub-card__img"><img src="/assets/artists/artists/style_rita_cabellut.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Artistas</div>
                        <div className="cf-hub-card__desc">Colecciones y referentes</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("narrative_prompt")}>
                    <div className="cf-hub-card__img"><img src="/examples/example_director.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Director prompts</div>
                        <div className="cf-hub-card__desc">Briefings estructurados</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("characters")}>
                    <div className="cf-hub-card__img"><img src="/assets/characters/characters/example_sculptor.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Personajes</div>
                        <div className="cf-hub-card__desc">LoRA e identidad</div>
                    </div>
                </button>
                <button type="button" className="cf-hub-card" onClick={() => onNavigate?.("extend")}>
                    <div className="cf-hub-card__img"><img src="/assets/presets/presets/preset_loop.jpg" alt="" loading="lazy" /></div>
                    <div className="cf-hub-card__body">
                        <div className="cf-hub-card__title">Extender clip</div>
                        <div className="cf-hub-card__desc"><Film size={11} style={{ display: "inline", verticalAlign: "-2px" }} /> Continuidad temporal</div>
                    </div>
                </button>
            </div>

            {recentJobs.length > 0 && (
                <>
                    <HubRule title="Reciente" count={`${String(recentJobs.length).padStart(2, "0")} TRABAJOS`} actionLabel="Historial" onAction={() => onNavigate?.("gallery")} />
                    <div className="cf-hub-grid">
                        {recentJobs.slice(0, 4).map((j) => (
                            <button
                                key={j.id}
                                type="button"
                                className="cf-hub-card"
                                onClick={() => onNavigate?.(j.type === "flux_image" ? "img_gen" : "i2v")}
                            >
                                <div className="cf-hub-card__img">
                                    {j.thumbnail_url ? (
                                        <img src={absUrl(j.thumbnail_url)} alt="" />
                                    ) : null}
                                </div>
                                <div className="cf-hub-card__body">
                                    <div className="cf-hub-card__title">{displayJobTitle(j, 32)}</div>
                                    <div className="cf-hub-card__desc">{j.type} · {j.status}</div>
                                </div>
                            </button>
                        ))}
                    </div>
                </>
            )}
        </div>
    );
}
