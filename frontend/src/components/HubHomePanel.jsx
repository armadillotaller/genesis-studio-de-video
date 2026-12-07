import { ArrowUpRight, Camera, Film, Palette, Sparkles, Users, Video, Wand2, Wifi, WifiOff, Settings } from "lucide-react";
import { displayJobTitle } from "../lib/jobDisplay";
import { getJobPreviewThumb, previewSrcIsImage } from "../lib/jobMedia";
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
    onOpenRecentJob,
    jobCount = 0,
    onFirstImage,
    engineStatus,
}) {
    const motorOk = engineStatus?.connected;

    return (
        <div className="cf-hub-lov" data-testid="hub-home-lov">

            {/* ── Cabecera de estudio ── */}
            <section className="cf-hub-canon">
                <div className="cf-hub-canon__inner">
                    <div className="cf-hub-canon__copy">
                        <span className="cf-hub-canon__eyebrow">
                            <Sparkles size={11} /> Tu estudio visual con IA
                        </span>
                        <h1 className="cf-hub-canon__title">
                            Génesis<br /><em>Studio.</em>
                        </h1>
                        <p className="cf-hub-canon__sub">
                            Fotografía realista, edición con IA, personajes y vídeo.<br />
                            Motor local — sin límites de nube.
                        </p>
                        <div className={`cf-hub-canon__motor-status ${motorOk ? "cf-hub-canon__motor-status--ok" : "cf-hub-canon__motor-status--off"}`}>
                            {motorOk
                                ? <><Wifi size={11} /> Motor activo · {engineStatus?.mode === "hf_space" ? "nube" : engineStatus?.mode === "mock" ? "demo" : "ComfyUI local"}</>
                                : <><WifiOff size={11} /> Motor no conectado{" "}
                                    <button type="button" className="cf-hub-motor-bar__cta" onClick={() => onNavigate?.("settings_hub")}>
                                        <Settings size={10} /> Configurar
                                    </button>
                                  </>
                            }
                        </div>
                        <div className="cf-hub-canon__actions">
                            <button type="button" className="cf-hub-btn-primary" onClick={() => onNavigate?.("crear")}>
                                <Sparkles size={14} /> Crear
                            </button>
                            <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("effects")}>
                                <Palette size={14} /> Mejorar imagen
                            </button>
                            <button type="button" className="cf-hub-btn-ghost" onClick={() => onNavigate?.("artist_styles")}>
                                Ver referentes
                            </button>
                        </div>
                    </div>
                    <div className="cf-hub-canon__art" aria-hidden="true">
                        <img src="/examples/example_foto.jpg" alt="" />
                        <span className="cf-hub-canon__halo" />
                    </div>
                </div>
            </section>

            <HomeProjectOnboarding onNavigate={onNavigate} jobCount={jobCount} onFirstImage={onFirstImage} />

            {/* ── Accesos principales ── */}
            <section className="cf-hub-main-access">
                <div className="cf-hub-main-access__grid">
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--foto" onClick={() => onNavigate?.("crear")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Sparkles size={22} /></div>
                        <strong>Crear</strong>
                        <span>Foto con Z-Image o Lustify. Escribes la escena y subes tu foto</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--foto" onClick={() => onNavigate?.("foto")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Camera size={22} /></div>
                        <strong>Crear Fotografía</strong>
                        <span>Menú completo, el de siempre</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--video" onClick={() => onNavigate?.("i2v")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Video size={22} /></div>
                        <strong>Crear vídeo</strong>
                        <span>Anima una fotografía. El texto dice cómo se mueve</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--foto" onClick={() => onNavigate?.("foto_refs")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Wand2 size={22} /></div>
                        <strong>Tú en otra escena</strong>
                        <span>Tus fotos + escenas a imitar · te coloca en esas poses</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--foto" onClick={() => onNavigate?.("klein_edit")} data-testid="hub-card-klein-edit">
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Camera size={22} /></div>
                        <strong>Tu foto + texto</strong>
                        <span>Tu foto + botones: desnudo, mamada, trío, DP, bukkake</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--effects" onClick={() => onNavigate?.("effects")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Palette size={22} /></div>
                        <strong>Mejora IA</strong>
                        <span>Editar, aplicar efectos y presets</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--chars" onClick={() => onNavigate?.("characters")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--real">REAL</span>
                        <div className="cf-hub-access-card__icon"><Users size={22} /></div>
                        <strong>Personajes</strong>
                        <span>LoRA, identidad y coherencia visual</span>
                    </button>
                    <button type="button" className="cf-hub-access-card cf-hub-access-card--demo" onClick={() => onNavigate?.("motion")}>
                        <span className="cf-hub-access-card__badge cf-hub-access-card__badge--demo">BETA</span>
                        <div className="cf-hub-access-card__icon"><Film size={22} /></div>
                        <strong>Control de movimiento</strong>
                        <span>Tu foto repite el movimiento de un vídeo</span>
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
                        {recentJobs.slice(0, 4).map((j) => {
                            const thumb = getJobPreviewThumb(j);
                            const isImage = previewSrcIsImage(thumb, j);
                            return (
                            <button
                                key={j.id}
                                type="button"
                                className="cf-hub-card"
                                onClick={() => onOpenRecentJob?.(j)}
                                data-testid={`hub-recent-${j.id}`}
                            >
                                <div className="cf-hub-card__img">
                                    {thumb ? (
                                        isImage ? (
                                            <img src={thumb} alt="" />
                                        ) : (
                                            <video src={thumb} muted preload="metadata" playsInline />
                                        )
                                    ) : null}
                                </div>
                                <div className="cf-hub-card__body">
                                    <div className="cf-hub-card__title">{displayJobTitle(j, 32)}</div>
                                    <div className="cf-hub-card__desc">{j.type} · {j.status}</div>
                                </div>
                            </button>
                            );
                        })}
                    </div>
                </>
            )}
        </div>
    );
}
